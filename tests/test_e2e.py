"""End-to-end API tests: every feature path, through real HTTP, with real signatures."""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "edge"))
os.environ["CANDOR_DATA"] = tempfile.mkdtemp()
os.environ["CANDOR_ANCHOR_EVERY_S"] = "3600"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from candor_edge import Signer  # noqa: E402
from server.app import app  # noqa: E402
from server.ledger import merkle_proof, merkle_root, verify_merkle  # noqa: E402


@pytest.fixture(scope="module")
def c():
    with TestClient(app) as client:
        yield client


def login(c, role):
    c.cookies.clear()
    r = c.post("/api/auth/demo", json={"role": role})
    assert r.status_code == 200, r.text
    return r.json()["user"]


def test_merkle_roundtrip():
    hs = [f"{i:064x}" for i in range(1, 12)]
    root = merkle_root(hs)
    for i, h in enumerate(hs):
        assert verify_merkle(h, merkle_proof(hs, i), root)
    assert not verify_merkle(hs[0], merkle_proof(hs, 1), root)


def test_public_endpoints(c):
    c.cookies.clear()
    assert c.get("/api/health").json()["ok"]
    assert c.get("/api/config").status_code == 200
    assert c.get("/api/devices").status_code == 401           # factory data is private
    assert c.get("/api/devices/cnc-07/passport").status_code == 200  # passport is public by design
    for page in ["/", "/floor", "/factory", "/login", "/sensor", "/watch", "/settings", "/bank", "/passport/cnc-07", "/verify/x"]:
        assert c.get(page).status_code == 200, page


def test_owner_full_flow(c):
    u = login(c, "owner")
    assert u["factory"]["name"] == "Pithampur Forge Works"
    devs = c.get("/api/devices").json()
    assert len(devs) == 5
    for d in devs:
        did = d["device_id"]
        assert c.get(f"/api/devices/{did}/chain").json()["ok"]
        s = c.get(f"/api/devices/{did}/summary").json()
        assert s["records"] > 100
        for role in ("maintenance", "cbam"):
            a = c.get(f"/api/devices/{did}/agents/{role}").json()
            assert a["claims"] and all(x["verdict"] == "verified" for x in a["claims"]), a
        assert c.get(f"/api/devices/{did}/briefing").json()["text"]
        assert "score" in c.get(f"/api/devices/{did}/green").json()
        assert "peers" in c.get(f"/api/devices/{did}/benchmark").json()
        assert c.get(f"/api/devices/{did}/fixes").status_code == 200
    assert c.get("/api/alerts").json()
    f = c.get("/api/factory").json()
    assert f["invite"] and len(f["members"]) >= 2


def test_certificate_zk_and_proofs(c):
    login(c, "owner")
    cert = c.post("/api/devices/press-02/certificate", json={"threshold_kg_per_part": 0.5}).json()
    assert cert["zk"]["status"] == "proved" and cert["zk"]["self_check"] is True
    assert c.get(f"/api/certificates/{cert['id']}").json()["payload"] == cert["payload"]
    head = c.get(f"/api/proof/{cert['records']['head']}").json()
    assert verify_merkle(cert["records"]["head"], head["path"], head["anchor"]["root"])
    # a false claim is refused, not issued
    r = c.post("/api/devices/press-02/certificate", json={"threshold_kg_per_part": 0.01})
    assert r.status_code == 422


def test_tamper_is_caught_and_agents_flag_it(c):
    login(c, "owner")
    r = c.post("/api/demo/tamper/cnc-07").json()
    assert r["chain"]["ok"] is False
    a = c.get("/api/devices/cnc-07/agents/maintenance").json()
    assert all(x["verdict"] == "mismatch" for x in a["claims"])
    assert c.post("/api/demo/restore/cnc-07").json()["chain"]["ok"] is True


def test_roles_and_consent(c):
    login(c, "operator")
    assert c.post("/api/devices/press-02/certificate", json={}).status_code == 403
    assert c.post("/api/demo/tamper/cnc-07").status_code == 403
    assert c.get("/api/devices").status_code == 200
    login(c, "bank")
    assert c.get("/api/devices/cnc-07/summary").status_code == 200   # consented factory
    p = c.get("/api/bank/portfolio").json()
    assert p and p[0]["machines"]
    login(c, "owner")
    cons = c.get("/api/factory").json()["consents"]
    c.delete(f"/api/consents/{cons[0]['id']}")
    login(c, "bank")
    assert c.get("/api/bank/portfolio").json() == []
    assert c.get("/api/devices/cnc-07/summary").status_code == 403
    login(c, "owner")
    c.post("/api/consents", json={"grantee": "bank@demo.candor"})


def test_new_factory_isolated_and_device_signing(c):
    c.cookies.clear()
    # a brand-new owner (simulating a Google user) creates a factory
    from server.app import auth
    auth.upsert("newowner@example.com", "New Owner", "", "google")
    from server.app import _login  # noqa
    r = c.post("/api/auth/demo", json={"role": "owner"})  # get a valid session format, then swap user
    c.cookies.clear()
    tok = auth._sign({"email": "newowner@example.com", "exp": 9e12})
    c.cookies.set("candor_session", tok)
    me = c.post("/api/onboard", json={"mode": "create", "name": "Dewas Castings", "city": "Dewas"}).json()
    assert me["role"] == "owner" and me["factory"]["name"] == "Dewas Castings"
    assert c.get("/api/devices").json() == []   # cannot see the demo factory
    assert c.get("/api/devices/cnc-07/summary").status_code == 403
    # register a device and stream signed records
    s = Signer("dewas-01")
    assert c.post("/api/devices", json={"device_id": "dewas-01", "pubkey": s.pubkey, "machine": "Induction furnace", "kind": "edge"}).status_code == 200
    batch = [s.sign({"health": 90, "score": 1, "state": "run", "fault": "none", "rms": .3, "kw": 50, "kwh": 0.07, "parts": 1, "src": "metered"}) for _ in range(20)]
    assert c.post("/api/records", json=batch).status_code == 200
    # replaying the same batch is idempotent (offline sync retries)
    assert c.post("/api/records", json=batch).status_code == 200
    # a forged record is rejected
    bad = s.sign({"health": 99}); bad["sig"] = batch[0]["sig"]
    assert c.post("/api/records", json=bad).status_code == 400
    assert len(c.get("/api/devices").json()) == 1
    # edge box joining by invite code
    inv = c.get("/api/factory").json()["invite"]
    c.cookies.clear()
    s2 = Signer("dewas-02")
    assert c.post("/api/devices", json={"device_id": "dewas-02", "pubkey": s2.pubkey, "machine": "Press", "kind": "edge", "invite": inv}).status_code == 200
    assert c.post("/api/devices", json={"device_id": "dewas-03", "pubkey": s2.pubkey, "machine": "Press", "kind": "edge", "invite": "WRONG"}).status_code == 403


def test_second_wave_features(c):
    os.environ["CANDOR_OTS"] = "0"
    login(c, "owner")
    b = c.get("/api/devices/press-02/border").json()
    assert b["default_inr"] > b["actual_inr"] and b["saving_inr_year"] > 0
    pf = c.get("/api/devices/press-02/power").json()
    assert pf["avg_pf"] < 0.9 and pf["penalty_pct"] > 0
    assert "text" in c.get("/api/devices/cnc-07/counterfactual").json()
    a = c.post("/api/devices/lathe-11/ask", json={"q": "why so much idling?"}).json()
    assert "Idle" in a["answer"] and a["facts"][0]["cites"]
    assert c.post("/api/devices/cnc-07/ask", json={"q": "कब रुकेगी?"}).json()["facts"][0]["fact"] == "ttf"
    h = c.get("/api/devices/cnc-07/integrity").json()
    assert h["altered"] == 0 and h["cells"]
    c.post("/api/demo/tamper/cnc-07")
    assert c.get("/api/devices/cnc-07/integrity").json()["altered"] == 1
    c.post("/api/demo/restore/cnc-07")
    d1 = c.post("/api/devices/cnc-07/approvals", json={"action": "Replace spindle bearing set"}).json()
    d2 = c.post("/api/devices/cnc-07/approvals", json={"action": "Auto-shutdown", "decision": "rejected"}).json()
    assert d2["prev"] == d1["hash"]
    assert len(c.get("/api/devices/cnc-07/approvals").json()) >= 2
    cap = c.post("/api/capsule").json()
    assert len(cap["sha256"]) == 64 and cap["doc"]["machines"]
    assert len(c.get("/api/tags").json()) == 5
    assert c.get("/api/anchors").status_code == 200
    login(c, "operator")
    assert c.get("/api/devices/press-02/border").status_code == 403
    assert c.post("/api/devices/cnc-07/approvals", json={"action": "x"}).status_code == 403


def test_wave3(c):
    import base64, hashlib, json as js
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from server import wave3
    login(c, "owner")
    # 27: VC with a verifiable eddsa-jcs-2022 proof
    cert = c.post("/api/devices/press-02/certificate", json={"threshold_kg_per_part": 0.5}).json()
    vc = c.get(f"/api/certificates/{cert['id']}/vc").json()
    assert "VerifiableCredential" in vc["type"] and vc["proof"]["cryptosuite"] == "eddsa-jcs-2022"
    proof = dict(vc.pop("proof")); pv = proof.pop("proofValue")[1:]
    msg = hashlib.sha256(wave3.jcs(proof).encode()).digest() + hashlib.sha256(wave3.jcs(vc).encode()).digest()
    pub = c.get("/api/issuer").json()["pubkey"]
    Ed25519PublicKey.from_public_bytes(base64.b64decode(pub)).verify(base64.urlsafe_b64decode(pv + "=" * (-len(pv) % 4)), msg)
    # 43, 44, 12, 14, 79, 66
    assert "drift" in c.get("/api/devices/vmc-03/drift").json()
    assert c.get("/api/devices/cnc-07/conflicts").json()
    th = c.get("/api/devices/press-02/thermal").json()
    assert th["trend_c_per_hr"] > 0 and th["now_c"] > 41
    w0 = c.get("/api/devices/cnc-07/toolwear").json()
    assert w0["cutting_min"] > 0
    c.post("/api/devices/cnc-07/toolchange", json={"tool": "CNMG insert"})
    assert c.get("/api/devices/cnc-07/toolwear").json()["cutting_min"] == 0
    assert c.get("/api/spec").json()["required"]
    assert any(a.get("safety") for a in c.get("/api/alerts").json())
    # 25: rotation keeps history valid, old key rejected, new key accepted; revocation blocks everything
    s_old = Signer("rot-01")
    c.post("/api/devices", json={"device_id": "rot-01", "pubkey": s_old.pubkey, "machine": "Rotation test"})
    for _ in range(3):
        assert c.post("/api/records", json=s_old.sign({"health": 90, "state": "run", "kwh": 0.01, "parts": 0})).status_code == 200
    s_new = Signer("rot-01", seq=s_old.seq, prev=s_old.prev)
    r = c.post("/api/devices/rot-01/rotate", json={"pubkey": s_new.pubkey}).json()
    assert r["from_seq"] == 4
    assert c.post("/api/records", json=Signer("rot-01", key=s_old.key, seq=s_old.seq, prev=s_old.prev).sign({"health": 1})).status_code == 400
    assert c.post("/api/records", json=s_new.sign({"health": 88, "state": "run", "kwh": 0.01, "parts": 0})).status_code == 200
    assert c.get("/api/devices/rot-01/chain").json()["ok"]
    assert len(c.get("/api/devices/rot-01/keys").json()) == 2
    c.post("/api/devices/rot-01/revoke")
    assert c.post("/api/records", json=s_new.sign({"health": 87})).status_code == 400


def test_wave4_money(c):
    login(c, "owner")
    p = c.get("/api/devices/cnc-07/parts").json()
    assert p["orders"] and p["orders"][0]["recommended"]["fault"] == "bearing"
    sc = c.get("/api/devices/press-02/schedule").json()
    assert sc["energy_cost_inr"] > 0 and sc["move_to"]
    rc = c.get("/api/devices/press-02/rootcause").json()
    assert rc["factors"]
    w = c.get("/api/devices/cnc-07/warranty").json()
    assert w["evidence"]["ledger_intact"] and w["fault_onset_record"]
    assert c.get("/api/devices/cnc-07/insurance").json()["risk_score"] > 0
    assert c.get("/api/devices/press-02/ccts").json()["indirect_intensity_t_per_t"] > 0
    so = c.get("/api/devices/press-02/solar?kwp=10").json()
    assert 0 <= so["solar_share"] <= 1 and so["co2_with_solar_kg"] <= so["co2_grid_only_kg"]
    assert c.get("/api/devices/vmc-03/lease?rate=400").json()["verified_run_hours"] > 0
    assert any(o["eligible"] for o in c.get("/api/devices/press-02/loans").json()["offers"])
    a = c.post("/api/devices/press-02/certificate", json={"threshold_kg_per_part": 0.5, "invoice": {"irn": "IRN-TEST-1", "qty": 85}}).json()
    assert json.loads(a["payload"])["invoice"]["irn"] == "IRN-TEST-1"
    b = c.post("/api/devices/vmc-03/certificate", json={"threshold_kg_per_part": 0.4}).json()
    r = c.post("/api/rollup", json={"own_certificate": a["id"], "upstream_certificates": [b["id"]]}).json()
    assert r["total_kg_per_part"] == 0.9


def test_wave5_people_cluster(c):
    login(c, "owner")
    assert "शंभर" in c.get("/api/devices/cnc-07/briefing/mr").json()["text"]
    assert c.get("/api/devices/cnc-07/briefing/malwi").json()["voice"] == "hi-IN"
    notes = c.get("/api/devices/cnc-07/notes").json()
    assert notes and "बेयरिंग" in notes[0]["note"]
    sp = c.get("/api/operators/operator@demo.candor/passport").json()
    assert sp["verified_run_hours"] > 0 and sp["machines"]
    # SMS from the registered number
    r = c.post("/api/sms/inbound", data={"From": "+919800000001", "Body": "STATUS lathe 07"})
    assert "CNC Lathe 07" in r.text and "/100" in r.text
    assert "not registered" in c.post("/api/sms/inbound", data={"From": "+911111", "Body": "STATUS"}).text
    assert "<Response>" in c.post("/api/sms/inbound?twiml=1", data={"From": "+919800000001", "Body": "STATUS"}).text
    # night guardian (forced) → outbox, deduplicated on rerun
    g = c.post("/api/guardian/run").json()
    assert g and g[0]["status"] in ("simulated", "sent")
    assert all(x["status"] == "deduplicated" for x in c.post("/api/guardian/run").json())
    assert c.get("/api/outbox").json()
    # fitter job lifecycle, closure hash-chained into decisions
    j = c.post("/api/devices/cnc-07/jobs", json={"fault": "bearing"}).json()
    done = c.post(f"/api/jobs/{j['id']}/complete", json={"notes": "replaced bearings"}).json()
    assert done["status"] == "done" and len(done["close_hash"]) == 64
    cl = c.get("/api/cluster").json()
    assert len(cl["units"]) >= 3 and any(u["you"] for u in cl["units"])
    assert "items" in c.get("/api/cluster/parts").json()
    gr = c.get("/api/grid").json()
    assert 0 < gr["stress"] <= 1 and "sheddable_kw" in gr
    assert c.post("/api/grid/commit", json={"kw": 5}).json()["committed_kw"] == 5
    b = c.get("/api/factories/pfw/badge.json").json()
    assert b["doc"]["ledger_intact"] and b["sig"]
    assert c.get("/api/factories/pfw/badge.svg").text.startswith("<svg")
    fl = c.post("/api/fl/round").json()
    assert fl["factories"] >= 3 and "bearing" in fl["classes"]
    login(c, "operator")
    assert c.get("/api/operators/sunita@demo.candor/passport").status_code == 403


def test_wave6_sensing_trust(c):
    import base64 as b64
    from server import wave6
    login(c, "owner")
    pq = c.get("/api/devices/press-02/powerquality").json()
    assert pq["sag_count"] >= 2 and pq["min_v"] < 380
    # 22 room reference: spectrum in signed records, subtraction is power-domain
    s = Signer("ref-room")
    c.post("/api/devices", json={"device_id": "ref-room", "pubkey": s.pubkey, "machine": "Room reference"})
    c.post("/api/records", json=s.sign({"health": 100, "state": "off", "kwh": 0, "parts": 0, "bands": [-60.0] * 12}))
    assert c.get("/api/devices/ref-room/bands").json()["bands"][0] == -60.0
    assert wave6.subtract_reference([-50.0], [-60.0])[0] < -50.0
    # 24 26 23 phone signals
    c.post("/api/records", json=s.sign({"health": 100, "state": "run", "kwh": 0, "parts": 0, "rpm": 742, "oil_pct": 63, "mag_ut": 51.2}))
    sig = c.get("/api/devices/ref-room/signals").json()
    assert sig["rpm"]["latest"] == 742 and sig["oil_pct"]["latest"] == 63 and sig["mag_ut"]["latest"] == 51.2
    # 32 witness co-signing: ref-room witnesses vmc-03's head with its own key
    before = c.get("/api/devices/vmc-03/witnesses").json()["witnessed_records"]
    head = c.get("/api/devices/vmc-03/head").json()["hash"]
    wsig = b64.b64encode(s.key.sign(wave6.witness_message(head))).decode()
    assert c.post("/api/witness", json={"target_hash": head, "witness_device": "ref-room", "sig": wsig, "evidence": {"audio_db": -41}}).status_code == 200
    assert c.post("/api/witness", json={"target_hash": head, "witness_device": "ref-room", "sig": "AAAA"}).status_code == 400
    assert c.get("/api/devices/vmc-03/witnesses").json()["witnessed_records"] == before + 1
    # 33 attestation: challenge issued; a forged registration is rejected
    ch = c.get("/api/devices/vmc-03/attest/challenge").json()["challenge"]
    cd = b64.urlsafe_b64encode(json.dumps({"type": "webauthn.create", "challenge": "wrong", "origin": "http://testserver"}).encode()).decode()
    assert c.post("/api/devices/vmc-03/attest", json={"clientDataJSON": cd, "attestationObject": "oA=="}).status_code == 400
    assert c.get("/api/devices/vmc-03/attestation").json()["bound"] is False
    # 35 selective disclosure: maintenance scope hides energy fields
    d = c.post("/api/devices/cnc-07/disclosures", json={"audience": "insurer@example.com", "scope": "maintenance", "hours": 1}).json()
    c.cookies.clear()
    r = c.get(d["url"]).json()
    assert r["records"] and "kwh" not in r["records"][0]["m"] and "health" in r["records"][0]["m"]
    login(c, "owner")
    c.delete(f"/api/disclosures/{d['token']}")
    assert c.get(d["url"]).status_code == 404
    # 37 ZK uptime credential + 40 offline bundle
    u = c.post("/api/devices/vmc-03/uptime-certificate", json={"threshold_pct": 50}).json()
    assert u["zk"]["status"] == "proved" and u["zk"]["self_check"] is True
    assert c.post("/api/devices/lathe-11/uptime-certificate", json={"threshold_pct": 99}).status_code == 422
    html = c.get(f"/api/certificates/{u['id']}/offline.html").text
    assert "snarkjs" in html and u["payload_sha256"] in html.replace("\\\\", "")


def test_wave7_http(c):
    """Supplier Room, Machine Doctor, Candor Mini and the camera witness, over real HTTP with real signatures."""
    c.cookies.clear()
    r = c.get("/api/trust/room")
    assert r.status_code == 200 and r.json()["credibility"]["score"] > 0
    assert c.get("/api/trust/doctor/CNC-01").json()["wear"]
    assert c.get("/api/trust/doctor/CNC-09").status_code == 404
    assert c.get("/api/trust/options/spindle_bearing").json()["recommended"]
    assert c.post("/api/trust/whatif", json={"machine": "CNC-01", "component": "spindle_bearing", "in_days": 2}).json()["orders"]
    assert c.post("/api/mini/ask", json={"q": " "}).status_code == 400
    a = c.post("/api/mini/ask", json={"q": "Will NF-2612 be late?"}).json()
    assert a["intent"] == "order_risk" and "NF-2612" in a["answer"]
    assert c.get("/api/mini/model").json()["params"] > 10000
    # a phone camera joins the demo floor and signs a frame
    assert c.post("/api/trust/camera/register", json={"device_id": "cam-1", "pubkey": "x", "machine": "CNC-01"}).status_code == 400
    s = Signer("twin-cam-test01")
    assert c.post("/api/trust/camera/register", json={"device_id": s.device, "pubkey": s.pubkey, "machine": "CNC-01"}).status_code == 200
    rec = s.sign({"type": "camera.witness", "machine": "CNC-01", "activity": 41, "cycles": 3, "frame_sha256": "ab" * 32, "thumb": None})
    assert c.post("/api/records", json=rec).status_code == 200
    cams = c.get("/api/trust/camera").json()
    assert cams and cams[0]["activity"] == 41 and cams[0]["hash"] == rec["hash"] if "hash" in rec else cams[0]["activity"] == 41
    for u in ("/buyer", "/doctor", "/camera", "/impact"):
        assert c.get(u).status_code == 200
