"""Wave 7: Machine Doctor, Supplier Room and Candor Mini. Each judgement is computed from signed records and reacts to
them: tamper with a batch and credibility, order progress and commitments all change."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

from server import mini, trust, twin  # noqa: E402
from server.auth import Auth  # noqa: E402
from server.ledger import Ledger  # noqa: E402


@pytest.fixture()
def L():
    d = tempfile.mkdtemp()
    led = Ledger(os.path.join(d, "t.db"))
    twin.reset(led, Auth(led, Path(d)))
    return led


def test_history_is_signed_deterministic_and_chained(L):
    assert L.verify_chain(trust.HIST).ok
    rows = trust._hist(L)
    assert len(rows) > 100 and all(r["m"].get("synthetic") for r in rows)
    d = tempfile.mkdtemp()
    L2 = Ledger(os.path.join(d, "t.db"))
    twin.reset(L2, Auth(L2, Path(d)))
    assert [r["hash"] for r in trust._hist(L2)] == [r["hash"] for r in rows]     # same seed, same history, same hashes


def test_wear_map_uses_measured_wear_and_history(L):
    w = {c["component"]: c for c in trust.wear(L, "CNC-01")}
    assert w["tool_insert"]["wear_pct"] > 100 and w["tool_insert"]["risk"] == "replace now"          # NASA flank wear past 0.6 mm
    assert "observed life between" in w["spindle_bearing"]["basis"]                                   # 3 failures → its own MTBF
    assert all(c["cites"] for c in w.values())
    assert all(0 <= c["wear_pct"] <= 130 for c in w.values())


def test_fault_history_and_proneness(L):
    h = trust.history(L, "CNC-01")
    top = h["components"][0]
    assert top["component"] == "spindle_bearing" and top["failures"] == 3 and top["per_year"] > top["cluster_median_per_year"]
    assert h["proneness"] > trust.history(L, "CNC-02")["proneness"]


def test_restart_cost_and_market_options(L):
    r = trust.restart_cost(L, "CNC-01", "spindle_bearing")
    assert r["run_to_failure"]["total_inr"] > 5 * r["fix_now"]["total_inr"] and r["saving_inr"] > 0
    op = trust.options("spindle_bearing")
    rec = next(o for o in op["options"] if o["recommended"])
    assert rec["price_inr"] < op["options"][0]["price_inr"]                                           # cheaper than OEM
    assert all(o["lead_days"] <= 2 for o in trust.options("spindle_bearing", urgent=True)["options"] if o["recommended"])


def test_upgrades_are_computed_and_honest(L):
    ups = {u["id"]: u for u in trust.upgrades(L)}
    assert ups["idle_cut"]["payback_months"] < 6
    assert ups["apfc"]["verdict"] == "not needed"                     # the real UCI meter shows PF ≈ 0.92


def test_commitments_are_checked_against_evidence(L):
    cm = {c["id"]: c for c in trust.commitments(L)["commitments"]}
    insp = next(c for c in cm.values() if c["kind"] == "inspection")
    assert insp["status"] == "broken" and "10:53" in insp["detail"] and len(insp["evidence"]) == 2
    assert next(c for c in cm.values() if c["kind"] == "energy")["status"] == "broken"                # B-0249 at 0.211 kWh/good
    assert next(c for c in cm.values() if c["kind"] == "reporting")["status"] == "kept"
    twin.attack(L, "expired_calibration")
    cal = next(c for c in trust.commitments(L)["commitments"] if c["kind"] == "calibration")
    assert cal["status"] == "broken"


def test_credibility_reacts_to_tampering(L):
    before = trust.credibility(L)
    assert before["grade"] in ("A", "B") and len(before["parts"]) == 7
    twin.attack(L, "tamper_scrap")
    after = trust.credibility(L)
    assert after["score"] <= before["score"] - 8 and after["grade"] != before["grade"]


def test_orders_count_only_verified_production(L):
    o = {x["order"]: x for x in trust.orders(L)}
    assert o["RF-2611"]["made_verified"] == 559 and o["RF-2611"]["delivered"] == 400
    twin.attack(L, "tamper_scrap")
    o = {x["order"]: x for x in trust.orders(L)}
    assert o["RF-2611"]["made_claimed"] > o["RF-2611"]["made_verified"]                               # B-0250 no longer counts


def test_finance_and_whatif(L):
    f = trust.finance(L)
    assert set(f["declared"]) == {"invoices", "receivable days", "cash buffer"} and 0 < f["score"] <= 100
    w = trust.whatif(L, "CNC-01", "spindle_bearing", 2)
    nf = next(x for x in w["orders"] if x["order"] == "NF-2612")
    assert nf["after"] < nf["before"] and w["credibility_after"] <= w["credibility_now"]


def test_room_has_everything(L):
    r = trust.room(L)
    for k in ("credibility", "orders", "commitments", "finance", "batches", "alerts", "machines", "camera", "compare"):
        assert k in r
    assert any(s["you"] for s in r["compare"]["suppliers"])


def test_candor_mini_routes_and_refuses(L):
    m = mini.model()
    assert m["heldout_template_accuracy"] >= 0.7 and len(m["intents"]) >= 18
    cases = {"Will NF-2612 be late?": "order_risk", "can I trust this supplier": "credibility", "sasta bearing milega kya": "cheaper_parts",
             "kitni baar kharab hui machine 1": "fault_history", "what if the bearing fails in 3 days": "whatif", "status of B-0250": "batch_status"}
    for q, want in cases.items():
        a = mini.answer(L, q)
        assert a["intent"] == want, (q, a["intent"])
        assert a["answer"] and "I'm not sure" not in a["answer"]
    twin.attack(L, "tamper_scrap")
    q = mini.answer(L, "status of B-0250")
    assert "quarantined" in q["answer"] and "failed:" in q["answer"]
    oo = mini.answer(L, "what's the weather in Paris")
    assert "won't guess" in oo["answer"]
    assert mini.slots("cnc-2 ka bearing") == {**mini.slots("cnc-2 ka bearing"), "machine": "CNC-02", "component": "spindle_bearing"}
