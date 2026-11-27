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
from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import agents, analytics, zk
from .ledger import Ledger, LedgerError

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
DATA = Path(os.environ.get("CANDOR_DATA", ROOT / "data"))
DATA.mkdir(exist_ok=True)
ANCHOR_EVERY_S = int(os.environ.get("CANDOR_ANCHOR_EVERY_S", "60"))

ledger = Ledger(str(DATA / "candor.db"))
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
            ledger.anchor()
        except Exception as e:  # never kill the loop
            print("anchor failed:", e)


@asynccontextmanager
async def lifespan(_):
    if os.environ.get("CANDOR_SEED", "1") == "1" and not ledger.devices():
        from .seed import seed
        seed(ledger)
    task = asyncio.create_task(_anchor_loop())
    yield
    task.cancel()


app = FastAPI(title="Candor", version="0.1", lifespan=lifespan)


@app.exception_handler(LedgerError)
async def _ledger_err(_, e: LedgerError):
    return JSONResponse({"error": str(e)}, status_code=400)


# ---------------------------------------------------------------- pages
PAGES = {"/": "index.html", "/sensor": "sensor.html", "/watch": "watch.html", "/benchmark": "index.html"}
for route, page in PAGES.items():
    app.add_api_route(route, (lambda p=page: FileResponse(WEB / p)), methods=["GET"], include_in_schema=False)


@app.get("/verify/{cert_id}", include_in_schema=False)
def verify_page(cert_id: str):
    return FileResponse(WEB / "verify.html")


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


@app.post("/api/devices")
def register(r: Register):
    ledger.register(r.device_id, r.pubkey, r.machine, r.kind, r.meta)
    seq, h = ledger.head(r.device_id)
    return {"ok": True, "head": {"seq": seq, "hash": h}}


@app.get("/api/devices")
def devices():
    out = []
    for d in ledger.devices():
        s = analytics.summarize(d, ledger.records(d["device_id"], limit=300))
        f = s.get("facts", {})
        out.append({"device_id": d["device_id"], "machine": d["machine"], "kind": d["kind"], "meta": d["meta"],
                    "records": ledger.head(d["device_id"])[0], "last_ts": s.get("last_ts"),
                    "health": f.get("health_now", {}).get("value"), "state": f.get("state_now", {}).get("value"),
                    "faults": f.get("faults", {}).get("value", {}), "ttf": f.get("ttf", {}).get("value")})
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
def summary(device_id: str):
    return _summary(device_id)


@app.get("/api/devices/{device_id}/chain")
def chain(device_id: str):
    return ledger.verify_chain(device_id).__dict__


# ---------------------------------------------------------------- anchoring & proofs
@app.post("/api/anchor")
def anchor_now():
    return ledger.anchor() or {"note": "nothing new to anchor"}


@app.get("/api/anchors")
def anchors():
    return ledger.anchors()


@app.get("/api/proof/{h}")
def proof(h: str):
    p = ledger.inclusion(h)
    if not p:
        raise HTTPException(404, "record not anchored yet")
    return p


# ---------------------------------------------------------------- agents & insights
@app.get("/api/devices/{device_id}/agents/{role}")
def agent(device_id: str, role: str):
    if role not in ("maintenance", "cbam"):
        raise HTTPException(404, "role must be maintenance or cbam")
    return agents.run(role, _summary(device_id), ledger, device_id)


@app.get("/api/devices/{device_id}/briefing")
def briefing(device_id: str):
    return {"lang": "hi-IN", "text": agents.hindi_briefing(_summary(device_id))}


@app.get("/api/devices/{device_id}/fixes")
def fixes(device_id: str):
    return analytics.fix_plan(_summary(device_id))


@app.get("/api/devices/{device_id}/cbam")
def cbam(device_id: str):
    return analytics.cbam(_summary(device_id))


@app.get("/api/devices/{device_id}/green")
def green(device_id: str):
    return analytics.green_loan_score(_summary(device_id), ledger.verify_chain(device_id).ok, _anchored_share(device_id))


@app.get("/api/devices/{device_id}/benchmark")
def bench(device_id: str):
    sums = [analytics.summarize(d, ledger.records(d["device_id"], limit=2000)) for d in ledger.devices()]
    return analytics.benchmark(sums, device_id)


@app.get("/api/devices/{device_id}/passport")
def passport(device_id: str):
    d = _dev(device_id)
    return analytics.passport(d, _summary(device_id), ledger.verify_chain(device_id).__dict__,
                              len({r["anchor_id"] for r in ledger.records(device_id, limit=5000) if r["anchor_id"]}))


@app.get("/api/alerts")
def alerts(since: float = 0):
    """Feed for the watch (#19). Severity drives the haptic pattern."""
    out = []
    for d in ledger.devices():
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
            out.append({"device": d["device_id"], "machine": d["machine"], "severity": sev, "message": msg, "ts": s["last_ts"]})
    return sorted(out, key=lambda a: -a["severity"])


# ---------------------------------------------------------------- carbon certificate (#11, #12, #17)
class CertReq(BaseModel):
    threshold_kg_per_part: float = 2.0
    buyer: str = "EU importer"


@app.post("/api/devices/{device_id}/certificate")
def certificate(device_id: str, req: CertReq):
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
def tamper(device_id: str):
    rows = ledger.records(device_id, limit=50)
    if not rows:
        raise HTTPException(400, "no records")
    r = rows[len(rows) // 2]
    _tamper_backup[device_id] = (r["hash"], r["body"])
    info = ledger.tamper(device_id, field="kwh", factor=0.5)
    return {"tampered": info, "chain": ledger.verify_chain(device_id).__dict__}


@app.post("/api/demo/restore/{device_id}")
def restore(device_id: str):
    b = _tamper_backup.pop(device_id, None)
    if b:
        with ledger.lock, ledger.db:
            ledger.db.execute("UPDATE records SET body=? WHERE hash=?", (b[1], b[0]))
    return {"chain": ledger.verify_chain(device_id).__dict__}


@app.get("/api/health")
def health():
    return {"ok": True, "devices": len(ledger.devices()), "zk": zk.backend()}


app.mount("/static", StaticFiles(directory=WEB), name="static")
