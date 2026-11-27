"""Third wave (docs/IDEAS.md): W3C VC export (#27), model-drift guard (#43), agent disagreement log (#44),
safety interlock advice (#66), open data standard (#79), tool-wear clock (#14), thermal proxy (#12)."""
from __future__ import annotations

import base64
import hashlib
import json
import time

from . import analytics

SCHEMA = """
CREATE TABLE IF NOT EXISTS tool_changes (id INTEGER PRIMARY KEY AUTOINCREMENT, device_id TEXT NOT NULL, tool TEXT NOT NULL,
  by TEXT NOT NULL, ts REAL NOT NULL, at_seq INTEGER NOT NULL);
"""


def init(ledger):
    ledger.db.executescript(SCHEMA)


# ---------------------------------------------------------------- #27 W3C Verifiable Credential
def jcs(obj) -> str:
    """JSON Canonicalization (RFC 8785) for the plain data we emit: sorted keys, no whitespace, UTF-8."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def to_vc(cert: dict, base_url: str, issuer_pub: str, sign) -> dict:
    """Wrap a Candor certificate as a W3C Verifiable Credential (VC Data Model 2.0) with a
    DataIntegrityProof using the eddsa-jcs-2022 cryptosuite (Ed25519 over JCS-canonicalised hashes)."""
    p = json.loads(cert["payload"])
    issuer = f"{base_url}/api/issuer"
    vc = {
        "@context": ["https://www.w3.org/ns/credentials/v2"],
        "type": ["VerifiableCredential", "CarbonIntensityCredential"],
        "id": f"{base_url}/verify/{p['id']}",
        "issuer": {"id": issuer, "name": "Candor auditor"},
        "validFrom": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(p["issued"])),
        "credentialSubject": {
            "id": f"{base_url}/passport/{p['device']}",
            "machine": p["machine"], "product": p["product"], "cnCode": p["cn_code"],
            "claim": p["claim"], "maxKgCo2ePerPart": p["threshold_kg_per_part"],
            "gridFactorKgPerKwh": p["grid_ef_kg_kwh"],
            "zkProof": {"system": p["zk"].get("backend"), "commitment": p["zk"].get("commitment"), "status": p["zk"].get("status")},
            "candorCertificateSha256": cert["payload_sha256"],
        },
    }
    proof_cfg = {"type": "DataIntegrityProof", "cryptosuite": "eddsa-jcs-2022", "created": vc["validFrom"],
                 "verificationMethod": f"{issuer}#ed25519:{issuer_pub}", "proofPurpose": "assertionMethod"}
    to_sign = hashlib.sha256(jcs(proof_cfg).encode()).digest() + hashlib.sha256(jcs(vc).encode()).digest()
    vc["proof"] = {**proof_cfg, "proofValue": "u" + base64.urlsafe_b64encode(sign(to_sign)).decode().rstrip("=")}
    return vc


# ---------------------------------------------------------------- #43 model-drift guard
def drift(summary: dict) -> dict:
    """A machine that changed (new tooling, re-mounted phone) looks 'unhealthy' to a stale baseline:
    persistently lower health, but steady and with no fault signature. Ask to re-learn instead of alarming."""
    if summary.get("empty"):
        return {"drift": False}
    pts = [p for p in summary["series"][-120:] if p["state"] == "run"]
    if len(pts) < 20:
        return {"drift": False, "reason": "not enough running data"}
    hs = [p["health"] for p in pts]
    mean = sum(hs) / len(hs)
    spread = (sum((h - mean) ** 2 for h in hs) / len(hs)) ** .5
    faults = sum(1 for p in pts if p["fault"] not in (None, "none"))
    ttf = summary["facts"]["ttf"]["value"] or {}
    slope = abs(ttf.get("slope_per_min") or 0)
    is_drift = 45 <= mean < 80 and spread < 6 and faults / len(pts) < .1 and slope < .2
    return {"drift": is_drift, "mean_health": round(mean, 1), "spread": round(spread, 2), "fault_share": round(faults / len(pts), 3),
            "advice": "Health is steadily lower but stable with no fault signature. The machine probably changed "
                      "(new tooling or the phone moved). Re-learn the baseline instead of raising alarms." if is_drift
            else "Baseline still fits this machine."}


# ---------------------------------------------------------------- #44 agent disagreement log
def conflicts(summary: dict) -> list[dict]:
    """Where agents' goals collide, show both positions and let the owner decide (decisions are logged)."""
    if summary.get("empty"):
        return []
    f, c = summary["facts"], summary["config"]
    out = []
    ttf = f["ttf"]["value"] or {}
    faults = f["faults"]["value"]
    fx = {p["fault"]: p for p in analytics.fix_plan(summary)}
    if ttf.get("minutes") is not None and faults:
        top = max(faults, key=faults.get)
        plan = fx.get(top, {})
        out.append({
            "topic": "Stop now, or finish the batch?",
            "maintenance": f"Stop for '{plan.get('fix', top)}' {'now' if not ttf['minutes'] else 'within %.0f min' % ttf['minutes']}: avoids ~₹{plan.get('downtime_avoided_inr', 0):,} of breakdown losses.",
            "production": f"Every hour stopped costs ~₹{c['downtime_inr_hr']:,} of output; finish the running batch first.",
            "cites": f["ttf"]["cites"][:2] + f["faults"]["cites"][:1],
        })
    if f["idle_share"]["value"] > .2:
        out.append({
            "topic": "Shut down hydraulics when idle?",
            "carbon": f"Idling is {f['idle_share']['value'] * 100:.0f}% of the time: ₹{f['idle_inr_year']['value']:,}/yr and avoidable CO₂ on every part shipped.",
            "maintenance": "Frequent cold starts raise wear on pumps and seals; keep warm-up cycles under 6 per shift.",
            "cites": f["idle_share"]["cites"][:2],
        })
    return out


# ---------------------------------------------------------------- #66 safety interlock advice
def safety(alert: dict) -> dict | None:
    if alert["severity"] < 3:
        return None
    return {"say_hi": f"सावधान! {alert['machine']} तुरंत रोकें। मशीन के पास से हट जाएँ।",
            "say_en": f"Warning. Stop {alert['machine']} now and step away from the machine.",
            "action": "Stop at the next safe point and isolate power before opening guards."}


# ---------------------------------------------------------------- #14 tool-wear clock
def tool_change(ledger, device_id: str, tool: str, by: str) -> dict:
    seq, _ = ledger.head(device_id)
    with ledger.lock, ledger.db:
        ledger.db.execute("INSERT INTO tool_changes(device_id,tool,by,ts,at_seq) VALUES(?,?,?,?,?)", (device_id, tool, by, time.time(), seq))
    return {"device_id": device_id, "tool": tool, "at_seq": seq}


def tool_wear(ledger, device_id: str, meta: dict) -> dict:
    """Cutting seconds since the last insert change, from signed run-state records."""
    life_min = float(meta.get("insert_life_min", 45))
    last = ledger.db.execute("SELECT * FROM tool_changes WHERE device_id=? ORDER BY id DESC LIMIT 1", (device_id,)).fetchone()
    since = last["at_seq"] if last else 0
    recs = ledger.records(device_id, limit=5000, since_seq=since)
    run_s, prev_ts = 0.0, None
    for r in recs:
        d = json.loads(r["body"])
        if prev_ts is not None and d["m"].get("state") == "run":
            run_s += min(120.0, d["ts"] - prev_ts)
        prev_ts = d["ts"]
    used = run_s / 60
    return {"tool": last["tool"] if last else "insert (since records began)", "changed": last["ts"] if last else None,
            "cutting_min": round(used, 1), "life_min": life_min, "remaining_min": round(max(0.0, life_min - used), 1),
            "worn": used >= life_min, "cites": [r["hash"] for r in recs[-2:]]}


# ---------------------------------------------------------------- #12 thermal proxy
def thermal(records: list[dict], alarm_c: float = 70.0) -> dict | None:
    pts = [(json.loads(r["body"]), r["hash"]) for r in records]
    pts = [(d["ts"], d["m"]["temp_c"], h) for d, h in pts if isinstance(d["m"].get("temp_c"), (int, float))]
    if len(pts) < 3:
        return None
    t0 = pts[0][0]
    xs = [(t - t0) / 3600 for t, _, _ in pts]
    ys = [y for _, y, _ in pts]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxx = sum((x - mx) ** 2 for x in xs) or 1
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    hrs = (alarm_c - ys[-1]) / slope if slope > 0.05 and ys[-1] < alarm_c else None
    return {"now_c": ys[-1], "trend_c_per_hr": round(slope, 2), "alarm_c": alarm_c,
            "hours_to_alarm": round(hrs, 1) if hrs else None, "cites": [pts[0][2], pts[-1][2]],
            "source": "DS18B20 probe on the bearing housing via the Linux edge box"}


# ---------------------------------------------------------------- #79 open data standard
SPEC = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "https://candor.example/spec/record-v1.json",
    "title": "Candor signed machine record, v1",
    "description": "Any vendor can emit records Candor (or anyone) can verify. hash = sha256(utf8(body)); "
                   "sig = Ed25519(hash bytes); the body string is transmitted verbatim, never re-serialised.",
    "type": "object",
    "required": ["v", "device", "seq", "prev", "ts", "m"],
    "properties": {
        "v": {"const": 1},
        "device": {"type": "string", "description": "stable device id, registered with an Ed25519 public key"},
        "seq": {"type": "integer", "minimum": 1, "description": "previous seq + 1"},
        "prev": {"type": "string", "pattern": "^[0-9a-f]{64}$", "description": "hash of the previous record, 64 zeros for the first"},
        "ts": {"type": "number", "description": "unix seconds"},
        "m": {"type": "object", "properties": {
            "health": {"type": "number", "minimum": 0, "maximum": 100}, "score": {"type": "number"},
            "state": {"enum": ["off", "idle", "run"]}, "fault": {"enum": ["none", "imbalance", "bearing", "looseness"]},
            "kw": {"type": "number"}, "kwh": {"type": "number"}, "parts": {"type": "integer"},
            "src": {"enum": ["estimated", "metered", "simulated"]}, "pf": {"type": "number"}, "temp_c": {"type": "number"},
            "v": {"type": "number", "description": "supply voltage"}}},
    },
    "merkle": "leaf = sha256(0x00 || hash), node = sha256(0x01 || left || right), odd node promoted",
}
