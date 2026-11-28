"""Factory Twin: every adversarial scenario has an automated test with an expected outcome."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

from server import twin  # noqa: E402
from server.auth import Auth  # noqa: E402
from server.ledger import Ledger  # noqa: E402


@pytest.fixture()
def L():
    d = tempfile.mkdtemp()
    led = Ledger(os.path.join(d, "t.db"))
    twin.reset(led, Auth(led, Path(d)))
    return led


def statuses(L):
    return {b["batch"]: b["status"] for b in twin.batches(L)}


def failing(L, batch):
    return {c["id"]: c["status"] for c in twin.audit(L, batch)["checks"] if c["status"] != "pass"}


def test_clean_shift_is_evidence_checked(L):
    assert statuses(L) == {"B-0248": "evidence checked", "B-0249": "evidence checked", "B-0250": "evidence checked"}


def test_deterministic_same_seed_same_hashes():
    hashes = []
    for _ in range(2):
        d = tempfile.mkdtemp()
        led = Ledger(os.path.join(d, "t.db"))
        twin.reset(led, Auth(led, Path(d)))
        hashes.append([e["hash"] for e in twin.stream(led)])
    assert hashes[0] == hashes[1] and len(hashes[0]) > 100


def test_reset_restores_clean_state(L):
    twin.attack(L, "tamper_scrap")
    assert statuses(L)["B-0250"] == "quarantined"
    twin.reset(L, Auth(L, Path(tempfile.mkdtemp())))
    assert statuses(L)["B-0250"] == "evidence checked"


def test_worn_tool_raises_alert_and_energy_per_unit(L):
    ev = twin.stream(L)
    acks = [e["m"]["batch"] for e in ev if e["m"]["type"] == "maintenance.ack"]
    assert "B-0249" in acks and "B-0250" not in acks
    a, b = twin.attribution(L, "B-0248"), twin.attribution(L, "B-0249")
    assert b["kwh_per_good_unit"] > a["kwh_per_good_unit"] * 1.3      # worn tool draws more spindle current
    assert b["per_good_unit_kg"] > a["per_good_unit_kg"]


def test_attribution_is_reproducible_and_explained(L):
    a = twin.attribution(L, "B-0248")
    assert a["complete"] and a["good"] == 196 and a["scrap"] == 4
    total = sum(l["kg"] for l in a["lines"])
    assert abs(total - a["total_kg"]) < 0.05
    assert abs(a["per_good_unit_kg"] - a["total_kg"] / a["good"]) < 1e-3
    assert all(l["factor"] in twin.FACTORS for l in a["lines"])


@pytest.mark.parametrize("attack,batch,check,status", [
    ("tamper_scrap", "B-0250", "integrity", "quarantined"),
    ("replay_sample", "B-0250", "replay", "calculated"),
    ("sequence_gap", "B-0250", "incidents", "calculated"),
    ("clock_rollback", "B-0250", "clock", "calculated"),
    ("missing_material", "B-0251", "material", "calculated"),
    ("energy_mismatch", "B-0250", "energy", "calculated"),
    ("expired_calibration", "B-0250", "calibration", "calculated"),
])
def test_attack_is_caught_and_isolated(L, attack, batch, check, status):
    r = twin.attack(L, attack)
    assert r["batch"] == batch
    f = failing(L, batch)
    assert set(f) == {check}, f                         # exactly the expected check fires
    assert statuses(L)[batch] == status
    for other in ("B-0248", "B-0249"):                   # other batches are unaffected
        assert statuses(L)[other] == "evidence checked"


def test_tamper_preserves_history_and_names_the_record(L):
    twin.attack(L, "tamper_scrap")
    c = next(c for c in twin.audit(L, "B-0250")["checks"] if c["id"] == "integrity")
    assert "changed after signing" in c["detail"] and c["refs"]


def test_replayed_reading_excluded_from_energy(L):
    before = twin.attribution(L, "B-0250")["electricity_kwh"]
    twin.attack(L, "replay_sample")
    assert twin.attribution(L, "B-0250")["electricity_kwh"] == before


def test_sequence_gap_rejected_and_logged_by_auditor(L):
    r = twin.attack(L, "sequence_gap")
    assert "rejected at ingest" in r["result"]
    inc = [e for e in twin.stream(L) if e["device"] == "twin-auditor"]
    assert inc and inc[-1]["m"]["type"] == "incident"


def test_verifier_can_only_sign_clean_batches(L):
    sign = lambda d: "sig"
    v = twin.verify_batch(L, "B-0248", "verifier@demo.candor", sign)
    assert v["evidence_digest"]
    assert statuses(L)["B-0248"] == "independently verified"
    twin.attack(L, "tamper_scrap")
    with pytest.raises(Exception):
        twin.verify_batch(L, "B-0250", "verifier@demo.candor", sign)


def test_verification_voids_when_evidence_changes(L):
    twin.verify_batch(L, "B-0250", "verifier@demo.candor", lambda d: "sig")
    assert statuses(L)["B-0250"] == "independently verified"
    twin.attack(L, "energy_mismatch")                    # new evidence arrives after verification
    a = twin.audit(L, "B-0250")
    assert a["status"] == "calculated" and a["verifier"]["valid"] is False


def test_evaluation_reports_honest_correlation():
    e = twin.evaluation()
    assert e["runs"] >= 100 and 0.5 < e["median_spearman"] <= 1
    assert any(c["spearman"] < 0.3 for c in e["cases"])  # we report weak cases too, not just the good ones
