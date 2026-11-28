"""Candor API + web app.  Run:  uvicorn server.app:app --port 8000"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import Body, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import agents, analytics, auth as authmod, extras, mini, trust, twin, wave3, wave4, wave5, wave6, zk
from .ledger import Ledger, LedgerError

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
DATA = Path(os.environ.get("CANDOR_DATA", ROOT / "data"))
DATA.mkdir(exist_ok=True)
ANCHOR_EVERY_S = int(os.environ.get("CANDOR_ANCHOR_EVERY_S", "60"))

ledger = Ledger(str(DATA / "candor.db"))
auth = authmod.Auth(ledger, DATA)
extras.init(ledger)
wave3.init(ledger)
wave5.init(ledger)
wave6.init(ledger)
DEMO_FACTORY = "pfw"
_tamper_backup: dict[str, tuple[str, str]] = {}


def _issuer_key() -> Ed25519PrivateKey:
    """Candor's certificate-signing key, persisted so certificates stay verifiable across restarts."""
    p = DATA / "issuer.key"
    if p.exists():
        return Ed25519PrivateKey.from_private_bytes(p.read_bytes())
    k = Ed25519PrivateKey.generate()
    p.write_bytes(k.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()))
    return k


ISSUER = _issuer_key()
ISSUER_PUB = base64.b64encode(ISSUER.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()


async def _anchor_loop():
    while True:
        await asyncio.sleep(ANCHOR_EVERY_S)
        try:
            for fid in {d["meta"].get("factory") for d in ledger.devices()}:
                await asyncio.to_thread(wave5.guardian, ledger, fid, _alerts_for({fid}))
            a = ledger.anchor()
            if a and os.environ.get("CANDOR_OTS", "1") == "1":
                await asyncio.to_thread(extras.ots_stamp, ledger, a)
        except Exception as e:  # never kill the loop
            print("anchor failed:", e)


@asynccontextmanager
async def lifespan(_):
    _seed_accounts()
    if not ledger.device("twin-gateway"):
        twin.reset(ledger, auth)          # the Factory Twin is deterministic and cheap (~0.1 s)
    if os.environ.get("CANDOR_SEED", "1") == "1" and not ledger.device("cnc-07"):
        from .seed import seed
        if os.environ.get("CANDOR_SEED_ASYNC") == "1":
            # On slow hosts (free tiers) open the port first, then build the demo history in the background.
            asyncio.get_running_loop().run_in_executor(None, seed, ledger)
        else:
            seed(ledger)
    task = asyncio.create_task(_anchor_loop())
    # warm the Supplier Room and Machine Doctor so the first visitor doesn't wait on a slow host
    asyncio.get_running_loop().run_in_executor(None, lambda: [trust.cached("room", trust.room, ledger)] +
                                               [trust.cached("doctor", trust.doctor, ledger, m) for m in trust.SUPPLIER["machines"]])
    yield
    task.cancel()


app = FastAPI(title="Candor", version="0.1", lifespan=lifespan)


@app.exception_handler(LedgerError)
async def _ledger_err(_, e: LedgerError):
    return JSONResponse({"error": str(e)}, status_code=400)


def _seed_accounts():
    """Demo factory and one demo account per role, so judges can try every view without Google."""
    auth.create_factory("Pithampur Forge Works", "Pithampur, Indore", DEMO_FACTORY)
    auth.create_factory("Dewas Castings", "Dewas", "u2")
    auth.create_factory("Sanwer Auto Components", "Sanwer, Indore", "u3")
    if not auth.user("sunita@demo.candor"):
        auth.upsert("sunita@demo.candor", "Sunita (demo operator, shift B)", "", "demo")
        auth.set_role("sunita@demo.candor", "operator", DEMO_FACTORY)
    if not wave5.phones(ledger, DEMO_FACTORY):
        wave5.add_phone(ledger, DEMO_FACTORY, "+919800000001", "Owner (demo number)")
    for email, name, role in [("owner@demo.candor", "Demo Owner", "owner"), ("operator@demo.candor", "Demo Operator", "operator"),
                              ("bank@demo.candor", "Demo Bank (green-loan desk)", "bank"),
                              ("verifier@demo.candor", "Demo Verifier (independent, fictional)", "verifier")]:
        if not auth.user(email):
            auth.upsert(email, name, "", "demo")
            auth.set_role(email, role, DEMO_FACTORY if role in ("owner", "operator") else None)
    if not auth.shared_with("bank@demo.candor"):
        auth.grant(DEMO_FACTORY, "bank@demo.candor")


def _factories_for(u: dict) -> list[str]:
    if u["role"] == "bank":
        return auth.shared_with(u["email"])
    return [u["factory_id"]] if u["factory_id"] else []


def _access(request: Request, device_id: str, *roles: str) -> dict:
    u = auth.require(request, *roles)
    d = _dev(device_id)
    if d["meta"].get("factory") not in _factories_for(u):
        raise HTTPException(403, "this machine belongs to another factory")
    return u


# ---------------------------------------------------------------- pages
PAGES = {"/": "factory.html", "/factory": "factory.html", "/floor": "index.html", "/sensor": "sensor.html", "/watch": "watch.html", "/login": "login.html", "/bank": "bank.html", "/settings": "settings.html", "/tags": "tags.html", "/cluster": "cluster.html", "/doctor": "doctor.html", "/buyer": "buyer.html", "/room": "buyer.html", "/camera": "camera.html", "/impact": "impact.html"}
for route, page in PAGES.items():
    app.add_api_route(route, (lambda p=page: FileResponse(WEB / p)), methods=["GET", "HEAD"], include_in_schema=False)


@app.get("/verify/{cert_id}", include_in_schema=False)
def verify_page(cert_id: str):
    return FileResponse(WEB / "verify.html")


@app.get("/batch/{batch_id}", include_in_schema=False)
def batch_page(batch_id: str):
    return FileResponse(WEB / "batch.html")


@app.get("/passport/{device_id}", include_in_schema=False)
def passport_page(device_id: str):
    return FileResponse(WEB / "passport.html")


# ---------------------------------------------------------------- helpers
def _dev(device_id: str) -> dict:
    d = ledger.device(device_id)
    if not d:
        raise HTTPException(404, "unknown device")
    return d


def _summary(device_id: str, limit: int = 2000) -> dict:
    return analytics.summarize(_dev(device_id), ledger.records(device_id, limit=limit))


def _anchored_share(device_id: str) -> float:
    rows = ledger.records(device_id, limit=2000)
    return sum(1 for r in rows if r["anchor_id"] is not None) / len(rows) if rows else 0.0


# ---------------------------------------------------------------- devices & records
class Register(BaseModel):
    device_id: str
    pubkey: str
    machine: str
    kind: str = "phone"
    meta: dict = {}
    invite: str | None = None   # edge boxes join a factory with its invite code instead of a browser session


@app.post("/api/devices")
def register(r: Register, request: Request):
    if r.invite:
        f = auth.by_invite(r.invite)
        if not f:
            raise HTTPException(403, "invalid factory invite code")
        fid = f["id"]
    else:
        u = auth.require(request, "owner", "operator")
        if not u["factory_id"]:
            raise HTTPException(400, "join or create a factory first")
        fid = u["factory_id"]
    existing = ledger.device(r.device_id)
    if existing and existing["meta"].get("factory") not in (None, fid):
        raise HTTPException(403, "device id already used by another factory")
    ledger.register(r.device_id, r.pubkey, r.machine, r.kind, {**r.meta, "factory": fid})
    seq, h = ledger.head(r.device_id)
    return {"ok": True, "head": {"seq": seq, "hash": h}}


@app.get("/api/devices")
def devices(request: Request):
    u = auth.require(request)
    mine = set(_factories_for(u))
    out = []
    for d in ledger.devices():
        if d["meta"].get("factory") not in mine:
            continue
        s = analytics.summarize(d, ledger.records(d["device_id"], limit=300))
        f = s.get("facts", {})
        out.append({"device_id": d["device_id"], "machine": d["machine"], "kind": d["kind"], "meta": d["meta"],
                    "records": ledger.head(d["device_id"])[0], "last_ts": s.get("last_ts"),
                    "health": f.get("health_now", {}).get("value"), "state": f.get("state_now", {}).get("value"),
                    "faults": f.get("faults", {}).get("value", {}), "ttf": f.get("ttf", {}).get("value"),
                    "spark": [round(p["health"], 1) for p in s.get("series", [])[-60::2]]})
    return out


@app.get("/api/devices/{device_id}/head")
def head(device_id: str):
    _dev(device_id)
    seq, h = ledger.head(device_id)
    return {"seq": seq, "hash": h}


class Signed(BaseModel):
    body: str
    sig: str


@app.post("/api/records")
def append(items: list[Signed] | Signed = Body(...)):
    """Accepts one signed record or a batch (offline store-and-forward sends batches, feature #7)."""
    batch = items if isinstance(items, list) else [items]
    out = []
    for it in batch:
        out.append(ledger.append(it.body, it.sig))
    return {"ok": True, "stored": out}


@app.get("/api/devices/{device_id}/records")
def records(device_id: str, since: int = 0, limit: int = 2000):
    _dev(device_id)
    return ledger.records(device_id, limit=min(limit, 5000), since_seq=since)


@app.get("/api/devices/{device_id}/summary")
def summary(device_id: str, request: Request):
    _access(request, device_id)
    return _summary(device_id)


@app.get("/api/devices/{device_id}/chain")
def chain(device_id: str):
    return ledger.verify_chain(device_id).__dict__


# ---------------------------------------------------------------- anchoring & proofs
@app.post("/api/anchor")
def anchor_now():
    a = ledger.anchor()
    if not a:
        return {"note": "nothing new to anchor"}
    if os.environ.get("CANDOR_OTS", "1") == "1":
        a["ots"] = extras.ots_stamp(ledger, a)
    return a


@app.get("/api/anchors")
def anchors():
    out = []
    for a in ledger.anchors():
        o = extras.ots_info(ledger, a["id"])
        out.append({**a, "ots": o["status"] if o else None})
    return out


@app.get("/api/anchors/{aid}/ots")
def anchor_ots(aid: int):
    """Download the OpenTimestamps proof; verify with:  ots verify -d <root> candor-anchor-<id>.ots"""
    o = extras.ots_info(ledger, aid)
    if not o or not o["proof"]:
        raise HTTPException(404, "no Bitcoin timestamp for this anchor yet")
    return Response(extras.ots_file(o["root"], o["proof"]), media_type="application/octet-stream",
                    headers={"Content-Disposition": f'attachment; filename="candor-anchor-{aid}.ots"'})


@app.get("/api/proof/{h}")
def proof(h: str):
    p = ledger.inclusion(h)
    if not p:
        raise HTTPException(404, "record not anchored yet")
    return p


# ---------------------------------------------------------------- agents & insights
@app.get("/api/devices/{device_id}/agents/{role}")
def agent(device_id: str, role: str, request: Request):
    _access(request, device_id, "owner", "operator")
    if role not in ("maintenance", "cbam"):
        raise HTTPException(404, "role must be maintenance or cbam")
    return agents.run(role, _summary(device_id), ledger, device_id)


@app.get("/api/devices/{device_id}/briefing")
def briefing(device_id: str, request: Request):
    _access(request, device_id)
    return {"lang": "hi-IN", "text": agents.hindi_briefing(_summary(device_id))}


@app.get("/api/devices/{device_id}/fixes")
def fixes(device_id: str, request: Request):
    _access(request, device_id, "owner", "operator")
    return analytics.fix_plan(_summary(device_id))


@app.get("/api/devices/{device_id}/cbam")
def cbam(device_id: str, request: Request):
    _access(request, device_id, "owner")
    return analytics.cbam(_summary(device_id))


@app.get("/api/devices/{device_id}/green")
def green(device_id: str, request: Request):
    _access(request, device_id)
    return analytics.green_loan_score(_summary(device_id), ledger.verify_chain(device_id).ok, _anchored_share(device_id))


@app.get("/api/devices/{device_id}/benchmark")
def bench(device_id: str, request: Request):
    _access(request, device_id)
    sums = [analytics.summarize(d, ledger.records(d["device_id"], limit=2000)) for d in ledger.devices()]
    return analytics.benchmark(sums, device_id)


@app.get("/api/devices/{device_id}/passport")
def passport(device_id: str):
    d = _dev(device_id)
    return analytics.passport(d, _summary(device_id), ledger.verify_chain(device_id).__dict__,
                              len({r["anchor_id"] for r in ledger.records(device_id, limit=5000) if r["anchor_id"]}))


@app.get("/api/alerts")
def alerts(request: Request, since: float = 0):
    """Feed for the watch (#19). Severity drives the haptic pattern."""
    u = auth.require(request)
    return [a for a in _alerts_for(set(_factories_for(u))) if a["ts"] > since]


def _alerts_for(mine: set) -> list[dict]:
    out = []
    since = 0
    for d in ledger.devices():
        if d["meta"].get("factory") not in mine:
            continue
        s = analytics.summarize(d, ledger.records(d["device_id"], limit=120))
        if s.get("empty") or s["last_ts"] <= since:
            continue
        f = s["facts"]
        h, ttf = f["health_now"]["value"], f["ttf"]["value"] or {}
        faults = f["faults"]["value"]
        top = max(faults, key=faults.get) if faults else None
        sev = 3 if h < s["config"]["health_alarm"] else 2 if (ttf.get("minutes") or 999) < 60 else 1 if top else 0
        if sev:
            msg = f"{d['machine']}: {top or 'health'}"
            msg += f", stop within {ttf['minutes']:.0f} min" if ttf.get("minutes") else f", health {h:.0f}"
            a = {"device": d["device_id"], "machine": d["machine"], "severity": sev, "message": msg, "ts": s["last_ts"]}
            a["safety"] = wave3.safety(a)
            out.append(a)
    return sorted(out, key=lambda a: -a["severity"])


# ---------------------------------------------------------------- carbon certificate (#11, #12, #17)
class CertReq(BaseModel):
    threshold_kg_per_part: float = 2.0
    buyer: str = "EU importer"
    invoice: dict | None = None   # #55: e.g. {"irn": "...", "buyer_gstin_or_eori": "...", "qty": 85}


@app.post("/api/devices/{device_id}/certificate")
def certificate(device_id: str, req: CertReq, request: Request):
    _access(request, device_id, "owner")
    d = _dev(device_id)
    ledger.anchor()  # seal everything up to now so the buyer can check inclusion
    recs = ledger.records(device_id, limit=5000)
    s = analytics.summarize(d, recs)
    if s.get("empty") or not s["facts"]["parts"]["value"]:
        raise HTTPException(400, "no production recorded yet")
    chain_rep = ledger.verify_chain(device_id)
    if not chain_rep.ok:
        raise HTTPException(409, f"ledger fails verification: {chain_rep.reason}")
    kwh, parts = s["facts"]["energy_kwh"]["value"], s["facts"]["parts"]["value"]
    proof = zk.prove_intensity(kwh, parts, s["config"]["grid_ef_kg_kwh"], req.threshold_kg_per_part)
    if proof["status"] == "not_met":
        raise HTTPException(422, proof["note"])
    cert_id = secrets.token_urlsafe(9)
    doc = {
        "id": cert_id, "type": "candor.carbon-intensity.v1", "issued": time.time(), "buyer": req.buyer,
        "machine": d["machine"], "device": device_id, "device_pubkey": d["pubkey"],
        "product": s["config"]["product"], "cn_code": s["config"]["cn_code"],
        "period": [s["first_ts"], s["last_ts"]], "records": {"from_seq": json.loads(recs[0]["body"])["seq"],
                                                             "to_seq": json.loads(recs[-1]["body"])["seq"], "head": recs[-1]["hash"]},
        "claim": f"Electricity-related emissions are at most {req.threshold_kg_per_part} kg CO2e per part",
        "threshold_kg_per_part": req.threshold_kg_per_part, "grid_ef_kg_kwh": s["config"]["grid_ef_kg_kwh"],
        "zk": proof, "issuer_pubkey": ISSUER_PUB,
    }
    if req.invoice:
        doc["invoice"] = {k: str(v)[:120] for k, v in req.invoice.items()}
    payload = json.dumps(doc, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode()).digest()
    # The verifier checks the signature over these exact bytes, then trusts only what is inside them.
    out = {**doc, "payload": payload, "payload_sha256": digest.hex(),
           "issuer_sig": base64.b64encode(ISSUER.sign(digest)).decode()}
    ledger.save_certificate(cert_id, out)
    return out


@app.get("/api/certificates/{cert_id}")
def get_cert(cert_id: str):
    c = ledger.certificate(cert_id)
    if not c:
        raise HTTPException(404, "no such certificate")
    return c


@app.get("/api/issuer")
def issuer():
    return {"pubkey": ISSUER_PUB}


# ---------------------------------------------------------------- live tamper demo (#9)
@app.post("/api/demo/tamper/{device_id}")
def tamper(device_id: str, request: Request):
    _access(request, device_id, "owner")
    rows = ledger.records(device_id, limit=50)
    if not rows:
        raise HTTPException(400, "no records")
    r = rows[len(rows) // 2]
    _tamper_backup[device_id] = (r["hash"], r["body"])
    info = ledger.tamper(device_id, field="kwh", factor=0.5)
    return {"tampered": info, "chain": ledger.verify_chain(device_id).__dict__}


@app.post("/api/demo/restore/{device_id}")
def restore(device_id: str, request: Request):
    _access(request, device_id, "owner")
    b = _tamper_backup.pop(device_id, None)
    if b:
        with ledger.lock, ledger.db:
            ledger.db.execute("UPDATE records SET body=? WHERE hash=?", (b[1], b[0]))
    return {"chain": ledger.verify_chain(device_id).__dict__}


# ---------------------------------------------------------------- second-wave features
@app.get("/api/devices/{device_id}/border")
def border(device_id: str, request: Request):
    _access(request, device_id, "owner")
    return extras.border_bill(_summary(device_id), _dev(device_id)["meta"])


@app.get("/api/devices/{device_id}/power")
def power(device_id: str, request: Request):
    _access(request, device_id, "owner", "operator")
    return extras.power_factor(_dev(device_id), ledger.records(device_id, limit=2000)) or {"note": "no power-factor data (needs a CT-clamp meter)"}


@app.get("/api/devices/{device_id}/counterfactual")
def counterfactual(device_id: str, request: Request):
    _access(request, device_id)
    return extras.counterfactual(_summary(device_id)) or {"note": "no fault on record"}


class Ask(BaseModel):
    q: str


@app.post("/api/devices/{device_id}/ask")
def ask(device_id: str, body: Ask, request: Request):
    _access(request, device_id)
    return extras.ask(_summary(device_id), body.q)


@app.get("/api/devices/{device_id}/integrity")
def integrity(device_id: str, request: Request):
    _access(request, device_id)
    return extras.heatmap(ledger, device_id)


class Decision(BaseModel):
    action: str
    detail: dict = {}
    decision: str = "approved"


@app.get("/api/devices/{device_id}/approvals")
def approvals(device_id: str, request: Request):
    _access(request, device_id)
    return extras.approvals(ledger, device_id)


@app.post("/api/devices/{device_id}/approvals")
def approve(device_id: str, d: Decision, request: Request):
    u = _access(request, device_id, "owner")
    if d.decision not in ("approved", "rejected"):
        raise HTTPException(400, "decision must be approved or rejected")
    return extras.approve(ledger, device_id, d.action, d.detail, u["email"], d.decision)


@app.post("/api/capsule")
def capsule(request: Request):
    u = auth.require(request, "owner")
    ledger.anchor()
    sums = [_summary(d["device_id"]) for d in ledger.devices() if d["meta"].get("factory") == u["factory_id"]]
    return extras.seal_capsule(ledger, auth.factory(u["factory_id"]), sums,
                               lambda dg: base64.b64encode(ISSUER.sign(dg)).decode())


@app.get("/api/tags")
def tags(request: Request):
    u = auth.require(request, "owner", "operator")
    return [{"device_id": d["device_id"], "machine": d["machine"]} for d in ledger.devices() if d["meta"].get("factory") == u["factory_id"]]


# ---------------------------------------------------------------- third wave
class NewKey(BaseModel):
    pubkey: str
    reason: str = "phone replaced"


@app.post("/api/devices/{device_id}/rotate")
def rotate(device_id: str, k: NewKey, request: Request):
    _access(request, device_id, "owner")
    return ledger.rotate(device_id, k.pubkey, k.reason)


@app.post("/api/devices/{device_id}/revoke")
def revoke_key(device_id: str, request: Request):
    _access(request, device_id, "owner")
    return ledger.revoke(device_id, "revoked by owner")


@app.get("/api/devices/{device_id}/keys")
def keys(device_id: str):
    _dev(device_id)
    return ledger.keys(device_id)   # public: verifiers need the key history


@app.get("/api/certificates/{cert_id}/vc")
def cert_vc(cert_id: str, request: Request):
    c = ledger.certificate(cert_id)
    if not c:
        raise HTTPException(404, "no such certificate")
    base = str(request.base_url).rstrip("/")
    return wave3.to_vc(c, base, ISSUER_PUB, lambda b: ISSUER.sign(b))


@app.get("/api/devices/{device_id}/drift")
def drift(device_id: str, request: Request):
    _access(request, device_id)
    return wave3.drift(_summary(device_id))


@app.get("/api/devices/{device_id}/conflicts")
def conflicts(device_id: str, request: Request):
    _access(request, device_id, "owner")
    return wave3.conflicts(_summary(device_id))


@app.get("/api/devices/{device_id}/toolwear")
def toolwear(device_id: str, request: Request):
    _access(request, device_id)
    return wave3.tool_wear(ledger, device_id, _dev(device_id)["meta"])


class ToolChange(BaseModel):
    tool: str = "carbide insert"


@app.post("/api/devices/{device_id}/toolchange")
def toolchange(device_id: str, t: ToolChange, request: Request):
    u = _access(request, device_id, "owner", "operator")
    return wave3.tool_change(ledger, device_id, t.tool, u["email"])


@app.get("/api/devices/{device_id}/thermal")
def thermal(device_id: str, request: Request):
    _access(request, device_id)
    return wave3.thermal(ledger.records(device_id, limit=2000)) or {"note": "no temperature probe on this machine"}


@app.get("/api/spec")
def spec():
    return wave3.SPEC


# ---------------------------------------------------------------- fourth wave: money & agents
@app.get("/api/devices/{device_id}/parts")
def parts(device_id: str, request: Request):
    _access(request, device_id, "owner", "operator")
    return wave4.spare_parts(_summary(device_id))


@app.get("/api/devices/{device_id}/schedule")
def schedule(device_id: str, request: Request):
    _access(request, device_id, "owner")
    return wave4.scheduler(ledger.records(device_id, limit=2000), _summary(device_id))


@app.get("/api/devices/{device_id}/rootcause")
def rootcause(device_id: str, request: Request):
    _access(request, device_id)
    return wave4.root_cause(ledger.records(device_id, limit=2000))


@app.get("/api/devices/{device_id}/warranty")
def warranty(device_id: str, request: Request):
    _access(request, device_id, "owner")
    return wave4.warranty_claim(_dev(device_id), _summary(device_id), ledger.verify_chain(device_id).ok, ledger.records(device_id, limit=5000))


@app.get("/api/devices/{device_id}/insurance")
def insurance(device_id: str, request: Request):
    _access(request, device_id, "owner")
    return wave4.insurance(_summary(device_id), ledger.verify_chain(device_id).ok, extras.approvals(ledger, device_id))


@app.get("/api/devices/{device_id}/ccts")
def ccts(device_id: str, request: Request):
    _access(request, device_id, "owner")
    return wave4.ccts(_summary(device_id))


@app.get("/api/devices/{device_id}/solar")
def solar(device_id: str, request: Request, kwp: float | None = None):
    _access(request, device_id, "owner")
    meta = {**_dev(device_id)["meta"], **({"solar_kw_peak": kwp} if kwp else {})}
    return wave4.solar(ledger.records(device_id, limit=2000), _summary(device_id), meta)


@app.get("/api/devices/{device_id}/lease")
def lease(device_id: str, request: Request, rate: float = 350.0):
    _access(request, device_id, "owner")
    return wave4.lease_invoice(ledger.records(device_id, limit=5000), rate)


@app.get("/api/devices/{device_id}/loans")
def loans(device_id: str, request: Request):
    _access(request, device_id)
    s = _summary(device_id)
    return wave4.loan_offers(analytics.green_loan_score(s, ledger.verify_chain(device_id).ok, _anchored_share(device_id))["score"])


class Rollup(BaseModel):
    own_certificate: str
    upstream_certificates: list[str]


@app.post("/api/rollup")
def rollup(r: Rollup, request: Request):
    """#56: combine a part's own certificate with its suppliers' certificates (upper bounds, all verifiable)."""
    auth.require(request, "owner")
    def bound(cid):
        c = ledger.certificate(cid)
        if not c:
            raise HTTPException(404, f"certificate {cid} not found")
        p = json.loads(c["payload"])
        return {"certificate": cid, "machine": p["machine"], "kg_per_part": p["threshold_kg_per_part"], "verify": f"/verify/{cid}"}
    return wave4.rollup(bound(r.own_certificate), [bound(x) for x in r.upstream_certificates])


# ---------------------------------------------------------------- fifth wave: people & cluster
def _factory_summaries(fid: str) -> list[dict]:
    return [_summary(d["device_id"]) for d in ledger.devices() if d["meta"].get("factory") == fid]


@app.get("/api/devices/{device_id}/briefing/{lang}")
def briefing_lang(device_id: str, lang: str, request: Request):
    _access(request, device_id)
    if lang == "hi":
        return {"lang": "hi-IN", "voice": "hi-IN", "text": agents.hindi_briefing(_summary(device_id))}
    if lang not in ("mr", "malwi"):
        raise HTTPException(404, "languages: hi, mr, malwi")
    return wave5.briefing(_summary(device_id), lang)


@app.get("/api/devices/{device_id}/notes")
def notes(device_id: str, request: Request):
    _access(request, device_id)
    return wave5.notes(ledger.records(device_id, limit=5000))


@app.get("/api/operators/{email}/passport")
def op_passport(email: str, request: Request):
    u = auth.require(request)
    fid = u["factory_id"] if u["role"] != "bank" else None
    if not fid or (u["role"] == "operator" and u["email"] != email):
        raise HTTPException(403, "owners see their team; operators see their own")
    devs = [d for d in ledger.devices() if d["meta"].get("factory") == fid]
    return wave5.skill_passport(ledger, devs, email)


@app.get("/api/operators")
def operators(request: Request):
    u = auth.require(request, "owner")
    return [dict(r) for r in ledger.db.execute("SELECT email,name FROM users WHERE factory_id=? AND role='operator'", (u["factory_id"],))]


class Phone(BaseModel):
    phone: str
    name: str = ""


@app.get("/api/phones")
def list_phones(request: Request):
    u = auth.require(request, "owner")
    return wave5.phones(ledger, u["factory_id"])


@app.post("/api/phones")
def add_phone(p: Phone, request: Request):
    u = auth.require(request, "owner")
    wave5.add_phone(ledger, u["factory_id"], p.phone, p.name)
    return wave5.phones(ledger, u["factory_id"])


@app.post("/api/sms/inbound")
async def sms_inbound(request: Request):
    """Twilio-style webhook (form fields From, Body). Replies with TwiML when asked, else plain text."""
    form = dict(await request.form()) if "form" in request.headers.get("content-type", "") else await request.json()
    text = wave5.sms_reply(ledger, str(form.get("From", "")), str(form.get("Body", "")), _summary)
    if "xml" in request.headers.get("accept", "") or request.query_params.get("twiml"):
        from xml.sax.saxutils import escape
        return Response(f"<?xml version='1.0' encoding='UTF-8'?><Response><Message>{escape(text)}</Message></Response>", media_type="application/xml")
    return Response(text, media_type="text/plain; charset=utf-8")


@app.post("/api/guardian/run")
def guardian_run(request: Request):
    u = auth.require(request, "owner")
    return wave5.guardian(ledger, u["factory_id"], _alerts_for({u["factory_id"]}), force=True)


@app.get("/api/outbox")
def get_outbox(request: Request):
    u = auth.require(request, "owner")
    return wave5.outbox(ledger, u["factory_id"])


class JobReq(BaseModel):
    fault: str


@app.post("/api/devices/{device_id}/jobs")
def new_job(device_id: str, jr: JobReq, request: Request):
    _access(request, device_id, "owner")
    try:
        return wave5.open_job(ledger, device_id, jr.fault, _summary(device_id)["facts"]["health_now"]["value"])
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/devices/{device_id}/jobs")
def list_jobs(device_id: str, request: Request):
    _access(request, device_id)
    return wave5.jobs(ledger, device_id)


class JobDone(BaseModel):
    notes: str = ""


@app.post("/api/jobs/{job_id}/complete")
def complete_job(job_id: int, jd: JobDone, request: Request):
    row = ledger.db.execute("SELECT device_id FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not row:
        raise HTTPException(404, "no such job")
    u = _access(request, row["device_id"], "owner", "operator")
    h = _summary(row["device_id"])["facts"]["health_now"]["value"]
    return wave5.close_job(ledger, job_id, jd.notes, h, lambda dev, action, detail: extras.approve(ledger, dev, action, detail, u["email"], "approved"))


@app.get("/api/cluster")
def cluster_view(request: Request):
    u = auth.require(request)
    by = {}
    for d in ledger.devices():
        by.setdefault(d["meta"].get("factory"), []).append(_summary(d["device_id"]))
    return wave5.cluster(ledger, by, u.get("factory_id"), lambda fid: (auth.factory(fid) or {}).get("name", fid))


@app.get("/api/cluster/parts")
def cluster_parts(request: Request):
    auth.require(request)
    return wave5.parts_pool([_summary(d["device_id"]) for d in ledger.devices()])


@app.get("/api/grid")
def grid(request: Request):
    u = auth.require(request, "owner")
    return {**wave5.grid_signal(), **wave5.dr_capacity(_factory_summaries(u["factory_id"]))}


class DR(BaseModel):
    kw: float
    window: str = "17:00–22:00"


@app.post("/api/grid/commit")
def grid_commit(dr: DR, request: Request):
    u = auth.require(request, "owner")
    return wave5.commit_dr(ledger, u["factory_id"], dr.kw, dr.window, u["email"])


def _badge(fid: str) -> dict:
    f = auth.factory(fid)
    if not f:
        raise HTTPException(404, "no such factory")
    devs = [d for d in ledger.devices() if d["meta"].get("factory") == fid]
    return wave5.badge(f, [_summary(d["device_id"]) for d in devs], all(ledger.verify_chain(d["device_id"]).ok for d in devs),
                       lambda dg: base64.b64encode(ISSUER.sign(dg)).decode())


@app.get("/api/factories/{fid}/badge.json")
def badge_json(fid: str):
    return _badge(fid)


@app.get("/api/factories/{fid}/badge.svg")
def badge_svg(fid: str):
    return Response(wave5.badge_svg(_badge(fid)), media_type="image/svg+xml")


@app.post("/api/fl/round")
def fl_round(request: Request):
    """Federated averaging across factories: each factory's update is computed from only its own records."""
    auth.require(request)
    updates, factories = [], set()
    for d in ledger.devices():
        factories.add(d["meta"].get("factory"))
        updates.append(wave5.local_update(ledger.records(d["device_id"], limit=5000)))   # only sums & counts leave
    model = wave5.fed_avg(updates)
    model["factories"] = len(factories)
    return model


# ---------------------------------------------------------------- sixth wave: sensing & trust
@app.get("/api/devices/{device_id}/powerquality")
def powerquality(device_id: str, request: Request):
    _access(request, device_id)
    return wave6.power_quality(ledger.records(device_id, limit=5000)) or {"note": "no voltage readings (needs the Linux edge box meter)"}


@app.get("/api/devices/{device_id}/bands")
def bands(device_id: str, request: Request):
    _access(request, device_id, "owner", "operator")
    return wave6.latest_bands(ledger.records(device_id, limit=50)) or {"note": "no spectrum yet"}


@app.get("/api/devices/{device_id}/signals")
def signals(device_id: str, request: Request):
    _access(request, device_id)
    return wave6.phone_signals(ledger.records(device_id, limit=5000))


class Witness(BaseModel):
    target_hash: str
    witness_device: str
    sig: str
    evidence: dict | None = None


@app.post("/api/witness")
def witness(w: Witness):
    """#32 A neighbouring machine co-signs 'I heard this record's machine at this moment'. Authenticated by its own key."""
    try:
        return wave6.add_witness(ledger, w.target_hash, w.witness_device, w.sig, w.evidence)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/devices/{device_id}/witnesses")
def get_witnesses(device_id: str):
    _dev(device_id)
    return wave6.witnesses(ledger, device_id)


@app.get("/api/devices/{device_id}/attest/challenge")
def attest_challenge(device_id: str, request: Request):
    _access(request, device_id, "owner", "operator")
    return {"challenge": wave6.challenge(ledger, device_id), "rp": request.url.hostname}


class Attest(BaseModel):
    clientDataJSON: str
    attestationObject: str


@app.post("/api/devices/{device_id}/attest")
def attest(device_id: str, a: Attest, request: Request):
    _access(request, device_id, "owner", "operator")
    origin = request.headers.get("origin") or f"{request.url.scheme}://{request.url.netloc}"
    try:
        return wave6.attest(ledger, device_id, a.clientDataJSON, a.attestationObject, origin)
    except (ValueError, KeyError, IndexError) as e:
        raise HTTPException(400, f"attestation rejected: {e}")


@app.get("/api/devices/{device_id}/attestation")
def get_attestation(device_id: str):
    _dev(device_id)
    return wave6.attestation(ledger, device_id)


class Disclose(BaseModel):
    audience: str
    scope: str = "maintenance"
    hours: float = 24
    days: int = 7


@app.post("/api/devices/{device_id}/disclosures")
def disclose(device_id: str, d: Disclose, request: Request):
    u = _access(request, device_id, "owner")
    now = time.time()
    try:
        out = wave6.create_disclosure(ledger, u["factory_id"], device_id, d.audience, d.scope, now - d.hours * 3600, now, d.days)
    except ValueError as e:
        raise HTTPException(400, str(e))
    auth.grant(u["factory_id"], d.audience, f"disclosure:{d.scope}:{device_id}")   # also lands in the consent ledger
    return out


@app.get("/api/disclosures")
def list_disclosures(request: Request):
    u = auth.require(request, "owner")
    return wave6.disclosures(ledger, u["factory_id"])


@app.delete("/api/disclosures/{token}")
def del_disclosure(token: str, request: Request):
    u = auth.require(request, "owner")
    wave6.revoke_disclosure(ledger, u["factory_id"], token)
    return wave6.disclosures(ledger, u["factory_id"])


@app.get("/api/disclosures/{token}")
def read_disclosure(token: str):
    try:
        return wave6.read_disclosure(ledger, token)
    except ValueError as e:
        raise HTTPException(404, str(e))


class UptimeReq(BaseModel):
    threshold_pct: float = 70.0
    audience: str = "lender"


@app.post("/api/devices/{device_id}/uptime-certificate")
def uptime_certificate(device_id: str, req: UptimeReq, request: Request):
    """#37 ZK proof that the machine ran at least X% of observed intervals, hiding the counts."""
    _access(request, device_id, "owner")
    d = _dev(device_id)
    ledger.anchor()
    recs = ledger.records(device_id, limit=5000)
    if not recs:
        raise HTTPException(400, "no records")
    states = [json.loads(r["body"])["m"].get("state") for r in recs]
    run, total = sum(1 for x in states if x == "run"), sum(1 for x in states if x != "off")
    proof = zk.prove_uptime(run, total, req.threshold_pct)
    if proof["status"] == "not_met":
        raise HTTPException(422, proof["note"])
    cid = secrets.token_urlsafe(9)
    doc = {"id": cid, "type": "candor.uptime.v1", "issued": time.time(), "buyer": req.audience, "machine": d["machine"],
           "device": device_id, "device_pubkey": d["pubkey"], "product": d["meta"].get("product", analytics.DEFAULTS["product"]),
           "cn_code": "-", "period": [recs[0]["ts"], recs[-1]["ts"]],
           "records": {"from_seq": json.loads(recs[0]["body"])["seq"], "to_seq": json.loads(recs[-1]["body"])["seq"], "head": recs[-1]["hash"]},
           "claim": f"Ran at least {req.threshold_pct:g}% of its working time", "threshold_pct": req.threshold_pct,
           "zk": proof, "issuer_pubkey": ISSUER_PUB}
    payload = json.dumps(doc, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode()).digest()
    out = {**doc, "payload": payload, "payload_sha256": digest.hex(), "issuer_sig": base64.b64encode(ISSUER.sign(digest)).decode()}
    ledger.save_certificate(cid, out)
    return out


@app.get("/api/certificates/{cert_id}/offline.html")
def offline(cert_id: str):
    """#40 Self-contained HTML that verifies the certificate with no internet connection."""
    c = ledger.certificate(cert_id)
    if not c:
        raise HTTPException(404, "no such certificate")
    p = json.loads(c["payload"])
    head = ledger.record(p["records"]["head"])
    vkf = WEB / "zk" / ("uptime_vk.json" if p.get("type") == "candor.uptime.v1" else "verification_key.json")
    html = wave6.offline_bundle(c, ledger.inclusion(p["records"]["head"]), {"body": head["body"], "sig": head["sig"]} if head else None,
                                json.loads(vkf.read_text()) if vkf.exists() else None, (WEB / "snarkjs.min.js").read_text(), ISSUER_PUB)
    return Response(html, media_type="text/html", headers={"Content-Disposition": f'attachment; filename="candor-certificate-{cert_id}.html"'})


# ---------------------------------------------------------------- Factory Twin (public demo: no login needed)
@app.get("/api/twin/state")
def twin_state():
    return {"factory": auth.factory(twin.FACTORY), "machines": twin.MACHINES, "devices": twin.DEVICES,
            "batches": twin.batches(ledger), "attacks": twin.ATTACKS, "method": twin.METHOD, "factors": twin.FACTORS,
            "shift": {"date": twin.SHIFT_DATE.date().isoformat(), "start": "08:00", "end": "16:00"},
            "alert_score": twin.ALERT_SCORE, "evaluation": twin.evaluation(),
            "provenance": {
                "machine_signals": "NASA Milling dataset (Agogino & Goebel, UC Berkeley BEST Lab; NASA PCoE). Real measured signals, replayed.",
                "plant_meter": "UCI Steel Industry Energy Consumption (CC BY 4.0), 15-min plant load of 8 Jan 2018, replayed as the aggregate plant meter.",
                "factory_records": "Synthetic fixtures: factory, orders, lots, output, scrap, calibration certificates are fictional.",
                "signatures": "Real Ed25519 signatures from deterministic simulation keys."}}


@app.get("/api/twin/events")
def twin_events():
    return twin.stream(ledger)


@app.get("/api/twin/traces")
def twin_traces():
    """300-point previews of the measured spindle vibration for the NASA runs the twin replays."""
    out = {}
    for mach, M in twin.MACHINES.items():
        for r in twin._runs(M["case"]):
            out[f"{M['case']}/{r['run']}"] = r["trace_vib_spindle"]
    return out


@app.post("/api/twin/reset")
def twin_reset():
    return twin.reset(ledger, auth)


@app.post("/api/twin/attack/{name}")
def twin_attack(name: str):
    if name not in twin.ATTACKS:
        raise HTTPException(404, "unknown attack")
    r = twin.attack(ledger, name)
    return {**r, "audit": twin.audit(ledger, r["batch"])}


@app.get("/api/twin/batches/{batch}")
def twin_batch(batch: str):
    a = twin.audit(ledger, batch)
    if not a.get("exists"):
        raise HTTPException(404, "no such batch")
    ev = [e for e in twin._all(ledger) if e["m"].get("batch") == batch]
    return {"audit": a, "attribution": twin.attribution(ledger, batch), "method": twin.METHOD,
            "lineage": [{"device": e["device"], "who": twin.DEVICES[e["device"]][0], "seq": e["seq"], "ts": e["ts"],
                         "hash": e["hash"], "type": e["m"]["type"]} for e in ev],
            "devices": {d: ledger.device(d)["pubkey"] for d in twin.DEVICES}}


@app.get("/api/twin/batches/{batch}/records")
def twin_batch_records(batch: str):
    """Full signed records for every device that contributes to the batch, so a buyer can re-verify in the browser."""
    a = twin.audit(ledger, batch)
    if not a.get("exists"):
        raise HTTPException(404, "no such batch")
    devs = ["twin-gateway", twin.MACHINES[a["machine"]]["device"], "twin-meter", "twin-lab"]
    return {d: {"pubkey": ledger.device(d)["pubkey"], "keys": ledger.keys(d),
                "records": [{"seq": r["seq"], "hash": r["hash"], "body": r["body"], "sig": r["sig"]} for r in ledger.records(d, limit=10000)]}
            for d in devs}


@app.post("/api/twin/batches/{batch}/verify")
def twin_verify(batch: str, request: Request):
    u = auth.require(request, "verifier")
    try:
        return twin.verify_batch(ledger, batch, u["email"], lambda dg: base64.b64encode(ISSUER.sign(dg)).decode())
    except LedgerError as e:
        raise HTTPException(409, str(e))


# ---------------------------------------------------------------- accounts
# ---------------------------------------------------------------- wave 7: Machine Doctor, Supplier Room, Candor Mini
# Public on the demo: they read the Factory Twin's fictional supplier. In production the Supplier Room is a consented,
# scoped disclosure link for one buyer, like the bank view.
class WhatIf(BaseModel):
    machine: str = "CNC-01"
    component: str = "spindle_bearing"
    in_days: float = 2.0


class Ask(BaseModel):
    q: str


class CamReg(BaseModel):
    device_id: str
    pubkey: str
    machine: str = "CNC-01"


@app.get("/api/trust/room")
def trust_room():
    return trust.cached("room", trust.room, ledger)


@app.get("/api/trust/doctor/{machine}")
def trust_doctor(machine: str):
    if machine not in trust.SUPPLIER["machines"]:
        raise HTTPException(404, "unknown machine")
    return trust.cached("doctor", trust.doctor, ledger, machine)


@app.get("/api/trust/credibility")
def trust_cred():
    return trust.cached("cred", trust.credibility, ledger)


@app.get("/api/trust/commitments")
def trust_commitments():
    return trust.cached("commit", trust.commitments, ledger)


@app.get("/api/trust/finance")
def trust_finance():
    return trust.cached("finance", trust.finance, ledger)


@app.get("/api/trust/orders")
def trust_orders():
    return trust.cached("orders", trust.orders, ledger)


@app.get("/api/trust/compare")
def trust_compare():
    return trust.cached("compare", trust.compare, ledger)


@app.get("/api/trust/options/{component}")
def trust_options(component: str, urgent: bool = False):
    if component not in trust.COMPONENTS:
        raise HTTPException(404, "unknown component")
    return trust.options(component, urgent)


@app.post("/api/trust/whatif")
def trust_whatif(w: WhatIf):
    if w.machine not in trust.SUPPLIER["machines"] or w.component not in trust.COMPONENTS:
        raise HTTPException(404, "unknown machine or component")
    return trust.cached("whatif", trust.whatif, ledger, w.machine, w.component, max(0.0, min(60.0, w.in_days)))


@app.get("/api/trust/camera")
def trust_camera():
    return trust.camera(ledger, limit=12)


@app.post("/api/trust/camera/register")
def trust_camera_register(r: CamReg):
    """A phone camera joins the demo floor as a signed witness (keys stay on the phone)."""
    if not r.device_id.startswith("twin-cam-") or len(r.device_id) > 40 or r.machine not in trust.SUPPLIER["machines"]:
        raise HTTPException(400, "camera ids look like twin-cam-xxxx and watch CNC-01 or CNC-02")
    existing = ledger.device(r.device_id)
    if not existing:
        ledger.register(r.device_id, r.pubkey, f"Camera witness on {r.machine}", "camera", {"factory": twin.FACTORY, "role": "camera", "machine": r.machine, "twin": True})
    seq, h = ledger.head(r.device_id)
    return {"ok": True, "head": {"seq": seq, "hash": h}}


@app.post("/api/mini/ask")
def mini_ask(a: Ask):
    q = a.q.strip()[:300]
    if not q:
        raise HTTPException(400, "ask a question")
    return mini.answer(ledger, q)


@app.get("/api/mini/model")
def mini_model():
    m = mini.model()
    return {k: v for k, v in m.items() if not k.startswith("_") and k not in ("W", "b")}


@app.get("/api/config")
def config():
    return {"google_client_id": authmod.GOOGLE_CLIENT_ID, "demo_login": authmod.DEMO}


@app.get("/api/me")
def me(request: Request):
    u = auth.current(request)
    if not u:
        raise HTTPException(401, "not signed in")
    return u


def _login(resp: Response, request: Request, email: str):
    auth.set_session(resp, email, secure=request.url.scheme == "https")


class GoogleLogin(BaseModel):
    credential: str


@app.post("/api/auth/google")
async def login_google(body: GoogleLogin, request: Request, response: Response):
    info = await authmod.verify_google(body.credential)
    u = auth.upsert(info["email"], info["name"], info["picture"], "google")
    _login(response, request, u["email"])
    return {"user": auth.user(u["email"]), "needs_onboarding": not u["factory_id"] and u["role"] != "bank"}


class DemoLogin(BaseModel):
    role: str = "owner"


@app.post("/api/auth/demo")
def login_demo(body: DemoLogin, request: Request, response: Response):
    if not authmod.DEMO:
        raise HTTPException(403, "demo login disabled")
    if body.role not in authmod.ROLES:
        raise HTTPException(400, "unknown role")
    email = f"{body.role}@demo.candor"
    _login(response, request, email)
    return {"user": auth.user(email), "needs_onboarding": False}


@app.post("/api/auth/logout")
def logout(response: Response):
    response.delete_cookie(authmod.COOKIE)
    return {"ok": True}


class Onboard(BaseModel):
    mode: str                 # create | join | bank
    name: str = ""
    city: str = "Indore"
    invite: str = ""


@app.post("/api/onboard")
def onboard(o: Onboard, request: Request):
    u = auth.require(request)
    if o.mode == "create":
        if not o.name.strip():
            raise HTTPException(400, "factory name required")
        f = auth.create_factory(o.name.strip(), o.city.strip() or "Indore")
        auth.set_role(u["email"], "owner", f["id"])
    elif o.mode == "join":
        f = auth.by_invite(o.invite)
        if not f:
            raise HTTPException(404, "no factory with that invite code")
        auth.set_role(u["email"], "operator", f["id"])
    elif o.mode == "bank":
        auth.set_role(u["email"], "bank", None)
    else:
        raise HTTPException(400, "mode must be create, join or bank")
    return auth.user(u["email"])


@app.get("/api/factory")
def factory(request: Request):
    u = auth.require(request, "owner", "operator")
    f = auth.factory(u["factory_id"])
    members = [dict(r) for r in ledger.db.execute("SELECT email,name,role,provider,last_login FROM users WHERE factory_id=?", (f["id"],))]
    return {**f, "invite": f["invite"] if u["role"] == "owner" else None, "members": members,
            "consents": auth.consents(f["id"]) if u["role"] == "owner" else []}


class Grant(BaseModel):
    grantee: str
    scope: str = "green_loan"


@app.post("/api/consents")
def grant(g: Grant, request: Request):
    u = auth.require(request, "owner")
    if "@" not in g.grantee:
        raise HTTPException(400, "grantee must be an email")
    auth.grant(u["factory_id"], g.grantee, g.scope)
    return auth.consents(u["factory_id"])


@app.delete("/api/consents/{cid}")
def revoke(cid: int, request: Request):
    u = auth.require(request, "owner")
    auth.revoke(cid, u["factory_id"])
    return auth.consents(u["factory_id"])


@app.get("/api/bank/portfolio")
def portfolio(request: Request):
    """Green-loan view for a lender: only factories that granted consent, only the scores."""
    u = auth.require(request, "bank")
    out = []
    for fid in auth.shared_with(u["email"]):
        f = auth.factory(fid)
        machines = []
        for d in ledger.devices():
            if d["meta"].get("factory") != fid:
                continue
            s = _summary(d["device_id"])
            g = analytics.green_loan_score(s, ledger.verify_chain(d["device_id"]).ok, _anchored_share(d["device_id"]))
            machines.append({"machine": d["machine"], "device": d["device_id"], "score": g["score"], "parts": g["parts"]})
        avg = round(sum(m["score"] for m in machines) / len(machines)) if machines else 0
        out.append({"factory": f, "score": avg, "machines": machines})
    return out


@app.get("/api/health")
def health():
    return {"ok": True, "devices": len(ledger.devices()), "zk": zk.backend()}


app.mount("/static", StaticFiles(directory=WEB), name="static")
