"""Sixth wave (docs/IDEAS.md) — sensing & trust:
power-quality sentry (#28), room-noise reference (#22), witness co-signing (#32), device attestation via WebAuthn (#33),
selective disclosure (#35), ZK uptime credential (#37, see zk.prove_uptime), offline verification bundle (#40).
Camera tachometer (#24), oil level (#26) and magnetometer load (#23) are measured on the phone (web/sensor.html)
and arrive here as signed fields rpm / oil_pct / mag_ut; summaries below read them back."""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
import struct
import time

from .ledger import b64d, sha256_hex, verify_sig

SCHEMA = """
CREATE TABLE IF NOT EXISTS witnesses (id INTEGER PRIMARY KEY AUTOINCREMENT, target_hash TEXT NOT NULL, target_device TEXT NOT NULL,
  witness_device TEXT NOT NULL, sig TEXT NOT NULL, evidence TEXT, ts REAL NOT NULL, UNIQUE(target_hash, witness_device));
CREATE TABLE IF NOT EXISTS attestations (device_id TEXT PRIMARY KEY, fmt TEXT, aaguid TEXT, credential_id TEXT, raw TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS challenges (c TEXT PRIMARY KEY, device_id TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS disclosures (token TEXT PRIMARY KEY, factory_id TEXT, device_id TEXT, audience TEXT, scope TEXT,
  from_ts REAL, to_ts REAL, expires REAL, created REAL, revoked REAL);
"""


def init(ledger):
    ledger.db.executescript(SCHEMA)


def _m(records):
    return [(json.loads(r["body"]), r["hash"]) for r in records]


# ---------------------------------------------------------------- #28 power-quality sentry
def power_quality(records: list[dict], nominal_v: float = 415.0) -> dict | None:
    pts = [(d, h) for d, h in _m(records) if isinstance(d["m"].get("v"), (int, float))]
    if not pts:
        return None
    sags, swells, cur = [], [], None
    for d, h in pts:
        v = d["m"]["v"]
        kind = "sag" if v < 0.9 * nominal_v else "swell" if v > 1.1 * nominal_v else None
        if kind and (not cur or cur["kind"] != kind):
            cur = {"kind": kind, "start": d["ts"], "min_v": v, "max_v": v, "hash": h, "faults_after": 0}
            (sags if kind == "sag" else swells).append(cur)
        elif kind:
            cur["min_v"], cur["max_v"] = min(cur["min_v"], v), max(cur["max_v"], v)
        else:
            cur = None
    # do faults follow sags? count fault readings in the 15 minutes after each sag starts
    for e in sags:
        e["faults_after"] = sum(1 for d, _ in pts if e["start"] <= d["ts"] <= e["start"] + 900 and d["m"].get("fault") not in (None, "none"))
    vs = [d["m"]["v"] for d, _ in pts]
    return {"nominal_v": nominal_v, "avg_v": round(sum(vs) / len(vs), 1), "min_v": min(vs), "sags": sags[-10:], "swells": swells[-10:],
            "sag_count": len(sags), "advice": "Repeated sags precede faults: fit a voltage stabiliser / check the DISCOM feeder." if any(e["faults_after"] for e in sags)
            else "No damaging voltage events linked to faults."}


# ---------------------------------------------------------------- #22 room-noise reference
def latest_bands(records: list[dict]) -> dict | None:
    for d, h in reversed(_m(records)):
        if isinstance(d["m"].get("bands"), list):
            return {"ts": d["ts"], "bands": d["m"]["bands"], "hash": h}
    return None


def subtract_reference(machine_db: list[float], room_db: list[float]) -> list[float]:
    """Power-domain subtraction: what's left of the machine's spectrum once the room's noise is removed."""
    out = []
    for m, r in zip(machine_db, room_db):
        pm, pr = 10 ** (m / 10), 10 ** (r / 10)
        out.append(round(10 * __import__("math").log10(max(pm - pr, pm * 0.01)), 2))
    return out


# ---------------------------------------------------------------- #32 witness co-signing
def witness_message(target_hash: str) -> bytes:
    return hashlib.sha256(b"candor-witness:" + bytes.fromhex(target_hash)).digest()


def add_witness(ledger, target_hash: str, witness_device: str, sig: str, evidence: dict | None) -> dict:
    rec = ledger.record(target_hash)
    if not rec:
        raise ValueError("unknown record")
    if rec["device_id"] == witness_device:
        raise ValueError("a machine cannot witness itself")
    wd, td = ledger.device(witness_device), ledger.device(rec["device_id"])
    if not wd or wd["meta"].get("factory") != td["meta"].get("factory"):
        raise ValueError("witness must be a machine in the same factory")
    key = ledger.active_key(witness_device)
    if not key or not verify_sig(key, witness_message(target_hash).hex(), sig):
        raise ValueError("bad witness signature")
    with ledger.lock, ledger.db:
        ledger.db.execute("INSERT OR IGNORE INTO witnesses(target_hash,target_device,witness_device,sig,evidence,ts) VALUES(?,?,?,?,?,?)",
                          (target_hash, rec["device_id"], witness_device, sig, json.dumps(evidence or {}), time.time()))
    return {"target": target_hash, "witness": witness_device}


def witnesses(ledger, device_id: str) -> dict:
    rows = [dict(r) for r in ledger.db.execute("SELECT * FROM witnesses WHERE target_device=? ORDER BY id DESC LIMIT 200", (device_id,))]
    total = ledger.head(device_id)[0]
    covered = len({r["target_hash"] for r in rows})
    return {"witnessed_records": covered, "records": total, "by": sorted({r["witness_device"] for r in rows}),
            "latest": [{**r, "evidence": json.loads(r["evidence"] or "{}")} for r in rows[:10]]}


# ---------------------------------------------------------------- #33 device attestation (WebAuthn)
def challenge(ledger, device_id: str) -> str:
    c = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip("=")
    with ledger.lock, ledger.db:
        ledger.db.execute("INSERT INTO challenges(c,device_id,ts) VALUES(?,?,?)", (c, device_id, time.time()))
    return c


def _cbor(b: bytes, i: int = 0):
    """Minimal CBOR decoder: enough for WebAuthn attestationObject (maps, arrays, bytes, text, ints)."""
    ib = b[i]; mt, ai = ib >> 5, ib & 31; i += 1
    if ai < 24: val = ai
    elif ai == 24: val = b[i]; i += 1
    elif ai == 25: val = struct.unpack(">H", b[i:i + 2])[0]; i += 2
    elif ai == 26: val = struct.unpack(">I", b[i:i + 4])[0]; i += 4
    elif ai == 27: val = struct.unpack(">Q", b[i:i + 8])[0]; i += 8
    else: raise ValueError("indefinite CBOR not supported")
    if mt == 0: return val, i
    if mt == 1: return -1 - val, i
    if mt == 2: return b[i:i + val], i + val
    if mt == 3: return b[i:i + val].decode(), i + val
    if mt == 4:
        out = []
        for _ in range(val):
            x, i = _cbor(b, i); out.append(x)
        return out, i
    if mt == 5:
        out = {}
        for _ in range(val):
            k, i = _cbor(b, i); v, i = _cbor(b, i); out[k] = v
        return out, i
    if mt == 7: return {20: False, 21: True, 22: None}.get(val, val), i
    raise ValueError("unsupported CBOR type")


def attest(ledger, device_id: str, client_data_b64: str, attestation_b64: str, origin: str) -> dict:
    cd = json.loads(b64d(client_data_b64.replace("-", "+").replace("_", "/")))
    if cd.get("type") != "webauthn.create":
        raise ValueError("not a WebAuthn registration")
    row = ledger.db.execute("SELECT * FROM challenges WHERE c=? AND device_id=?", (cd.get("challenge"), device_id)).fetchone()
    if not row or time.time() - row["ts"] > 300:
        raise ValueError("challenge missing or expired")
    if cd.get("origin") != origin:
        raise ValueError(f"origin mismatch ({cd.get('origin')})")
    att, _ = _cbor(b64d(attestation_b64.replace("-", "+").replace("_", "/")))
    ad = att["authData"]
    flags = ad[32]
    if not flags & 0x01:
        raise ValueError("user presence not asserted")
    aaguid = ad[37:53].hex() if flags & 0x40 else None
    cred_len = struct.unpack(">H", ad[53:55])[0] if flags & 0x40 else 0
    cred_id = base64.urlsafe_b64encode(ad[55:55 + cred_len]).decode().rstrip("=") if cred_len else None
    with ledger.lock, ledger.db:
        ledger.db.execute("DELETE FROM challenges WHERE c=?", (row["c"],))
        ledger.db.execute("INSERT OR REPLACE INTO attestations(device_id,fmt,aaguid,credential_id,raw,ts) VALUES(?,?,?,?,?,?)",
                          (device_id, att.get("fmt"), aaguid, cred_id, attestation_b64[:4000], time.time()))
    return attestation(ledger, device_id)


def attestation(ledger, device_id: str) -> dict:
    r = ledger.db.execute("SELECT device_id,fmt,aaguid,credential_id,ts FROM attestations WHERE device_id=?", (device_id,)).fetchone()
    if not r:
        return {"bound": False}
    r = dict(r)
    return {"bound": True, **r, "level": {"android-key": "hardware keystore", "android-safetynet": "Play Integrity", "apple": "Secure Enclave",
                                          "tpm": "TPM", "packed": "authenticator (packed)", "none": "platform authenticator (no attestation statement)"}.get(r["fmt"], r["fmt"]),
            "note": "Registration challenge, origin and user presence are verified. Vendor certificate-chain validation of the statement is the next hardening step."}


# ---------------------------------------------------------------- #35 selective disclosure
SCOPES = {
    "maintenance": ("health", "fault", "state", "note"),
    "energy": ("kw", "kwh", "state", "pf", "v"),
    "production": ("parts", "state"),
}


def create_disclosure(ledger, factory_id: str, device_id: str, audience: str, scope: str, from_ts: float, to_ts: float, days: int) -> dict:
    if scope not in SCOPES and scope != "full":
        raise ValueError("scope must be maintenance, energy, production or full")
    tok = secrets.token_urlsafe(12)
    with ledger.lock, ledger.db:
        ledger.db.execute("INSERT INTO disclosures VALUES(?,?,?,?,?,?,?,?,?,NULL)",
                          (tok, factory_id, device_id, audience, scope, from_ts, to_ts, time.time() + days * 86400, time.time()))
    return {"token": tok, "url": f"/api/disclosures/{tok}", "scope": scope, "audience": audience}


def read_disclosure(ledger, token: str) -> dict:
    d = ledger.db.execute("SELECT * FROM disclosures WHERE token=?", (token,)).fetchone()
    if not d or d["revoked"] or d["expires"] < time.time():
        raise ValueError("disclosure not found, expired or revoked")
    recs = [r for r in ledger.records(d["device_id"], limit=5000) if d["from_ts"] <= r["ts"] <= d["to_ts"]]
    if d["scope"] == "full":
        items = [{"body": r["body"], "sig": r["sig"], "hash": r["hash"]} for r in recs]
        mode = "Full signed records: re-verify each with the machine's public key."
    else:
        keep = SCOPES[d["scope"]]
        items = [{"seq": json.loads(r["body"])["seq"], "ts": r["ts"], "hash": r["hash"],
                  "m": {k: v for k, v in json.loads(r["body"])["m"].items() if k in keep}} for r in recs]
        mode = ("Only the fields in scope are shown. Each row carries the hash of its signed record, which is sealed "
                "in the public anchor log, so the records provably exist and are unchanged; the hidden fields stay private.")
    return {"audience": d["audience"], "scope": d["scope"], "device": d["device_id"], "expires": d["expires"],
            "fields": list(SCOPES.get(d["scope"], ["all"])), "records": items, "verification": mode}


def disclosures(ledger, factory_id: str) -> list[dict]:
    return [dict(r) for r in ledger.db.execute("SELECT * FROM disclosures WHERE factory_id=? ORDER BY created DESC", (factory_id,))]


def revoke_disclosure(ledger, factory_id: str, token: str):
    with ledger.lock, ledger.db:
        ledger.db.execute("UPDATE disclosures SET revoked=? WHERE token=? AND factory_id=?", (time.time(), token, factory_id))


# ---------------------------------------------------------------- phone-measured signals (#23 #24 #26)
def phone_signals(records: list[dict]) -> dict:
    out = {}
    for key, label in (("rpm", "Spindle speed (camera tachometer)"), ("oil_pct", "Oil level (camera)"), ("mag_ut", "Motor field (magnetometer)")):
        pts = [(d["ts"], d["m"][key], h) for d, h in _m(records) if isinstance(d["m"].get(key), (int, float))]
        if pts:
            out[key] = {"label": label, "latest": pts[-1][1], "ts": pts[-1][0], "readings": len(pts), "cite": pts[-1][2],
                        "history": [p[1] for p in pts[-20:]]}
    return out


# ---------------------------------------------------------------- #40 offline verification bundle
def offline_bundle(cert: dict, proof: dict | None, head: dict | None, vk: dict | None, snarkjs_src: str, issuer_pub: str) -> str:
    data = json.dumps({"cert": cert, "inclusion": proof, "head": head, "vk": vk, "issuer": issuer_pub}).replace("</", "<\\/")
    return OFFLINE_HTML.replace("__DATA__", data).replace("__SNARKJS__", snarkjs_src.replace("</script", "<\\/script"))


OFFLINE_HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Candor certificate (offline)</title>
<style>body{font:14px/1.5 system-ui,sans-serif;max-width:720px;margin:32px auto;padding:0 16px;background:#f4f3ef;color:#121314}
h1{font:400 30px Georgia,serif;margin:6px 0}.c{display:grid;grid-template-columns:22px 1fr;gap:10px;padding:12px 0;border-bottom:1px solid #e2e0da}
.i{width:20px;height:20px;border-radius:50%;display:grid;place-items:center;font-size:11px;border:1px solid #ccc}.ok .i{background:#1d7a4f;color:#fff;border-color:#1d7a4f}
.bad .i{background:#b3261e;color:#fff;border-color:#b3261e}.m{color:#7a7e85;font-size:12px}code{font-size:11px;word-break:break-all}</style>
<script>__SNARKJS__</script></head><body>
<div class="m">CANDOR · OFFLINE CERTIFICATE · verifies with no internet connection</div><h1 id="claim"></h1><div class="m" id="sub"></div>
<div id="checks" style="margin-top:16px"></div>
<script>
const D = __DATA__;
const unhex = (h) => new Uint8Array(h.match(/../g).map((x) => parseInt(x, 16)));
const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const hex = (b) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");
const sha = async (u8) => new Uint8Array(await crypto.subtle.digest("SHA-256", u8));
async function ed(pub, msgHex, sig) { try { const k = await crypto.subtle.importKey("raw", unb64(pub), { name: "Ed25519" }, false, ["verify"]);
  return await crypto.subtle.verify({ name: "Ed25519" }, k, unb64(sig), unhex(msgHex)); } catch (e) { return null; } }
function row(t, ok, d) { const e = document.createElement("div"); e.className = "c " + (ok ? "ok" : "bad"); e.innerHTML = `<div class="i">${ok ? "✓" : "✕"}</div><div><b>${t}</b><div class="m">${d}</div></div>`; checks.appendChild(e); }
(async () => {
  const P = JSON.parse(D.cert.payload);
  claim.textContent = P.claim + "."; sub.textContent = `${P.machine} · ${P.product} · issued ${new Date(P.issued * 1000).toLocaleString()}`;
  const ph = hex(await sha(new TextEncoder().encode(D.cert.payload)));
  const s1 = await ed(D.issuer, ph, D.cert.issuer_sig);
  row("Signed by the Candor auditor", s1, s1 === null ? "This browser lacks WebCrypto Ed25519; use a current Chrome, Edge, Firefox or Safari." : "Ed25519 over sha256 " + ph.slice(0, 16) + "…");
  if (D.head) { const h = hex(await sha(new TextEncoder().encode(D.head.body))); const s2 = h === P.records.head && await ed(P.device_pubkey, h, D.head.sig);
    row("Latest record signed by the machine", s2, "device key " + P.device_pubkey.slice(0, 16) + "…"); }
  if (D.inclusion) { let cur = await sha(new Uint8Array([0, ...unhex(P.records.head)]));
    for (const st of D.inclusion.path) cur = st.side === "L" ? await sha(new Uint8Array([1, ...unhex(st.hash), ...cur])) : await sha(new Uint8Array([1, ...cur, ...unhex(st.hash)]));
    row("Sealed in the public anchor log", hex(cur) === D.inclusion.anchor.root, "Merkle root " + D.inclusion.anchor.root.slice(0, 16) + "… · compare with the published log when online"); }
  if (P.zk && P.zk.status === "proved" && D.vk) { const ok = await snarkjs.groth16.verify(D.vk, P.zk.publicSignals, P.zk.proof);
    row("Zero-knowledge proof of the claim", ok, "Groth16 · limit " + P.zk.public.threshold_mg_per_part + " mg/part"); }
})();
</script></body></html>"""
