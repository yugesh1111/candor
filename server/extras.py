"""Second-wave features (docs/IDEAS.md): EU border cost (#51, #52), ask-your-machine (#44),
counterfactual (#47), human sign-off (#50), tamper heatmap (#39), power-factor finder (#59),
Bitcoin timestamping via OpenTimestamps (#31), 2036 capsule (#73)."""
from __future__ import annotations

import base64
import hashlib
import json
import re
import time

import httpx

from . import analytics

# All market numbers are configurable per factory (device meta) — defaults are illustrative.
MARKET = {
    "eu_ets_eur_t": 75.0,            # EU carbon price, € per tonne CO2 (CBAM certificate price tracks it)
    "eur_inr": 90.0,
    # Illustrative CBAM default intensity (indirect, electricity) for this product, t CO2e per t of product.
    # Replace with the value for your CN code from the EU's published default values.
    "cbam_default_indirect_t_per_t": 0.45,
    "pf_threshold": 0.90,            # DISCOM power-factor floor
    "pf_penalty_pct_per_0_01": 1.0,  # illustrative surcharge on energy charges per 0.01 below floor
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS approvals (id INTEGER PRIMARY KEY AUTOINCREMENT, device_id TEXT NOT NULL, action TEXT NOT NULL,
  detail TEXT NOT NULL, approver TEXT NOT NULL, decision TEXT NOT NULL, ts REAL NOT NULL, prev TEXT NOT NULL, hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ots (anchor_id INTEGER PRIMARY KEY, root TEXT NOT NULL, calendar TEXT, proof TEXT, status TEXT NOT NULL, ts REAL NOT NULL);
CREATE TABLE IF NOT EXISTS capsule (id INTEGER PRIMARY KEY AUTOINCREMENT, doc TEXT NOT NULL, ts REAL NOT NULL);
"""


def init(ledger):
    ledger.db.executescript(SCHEMA)


def market(meta: dict) -> dict:
    return {**MARKET, **{k: v for k, v in (meta or {}).items() if k in MARKET}}


# ---------------------------------------------------------------- #51 #52 EU border bill
def border_bill(summary: dict, meta: dict) -> dict:
    if summary.get("empty"):
        return {}
    m, c = market(meta), analytics.cbam(summary)
    mass = c["mass_t"]
    if not mass:
        return {}
    actual_t = c["indirect_emissions_kg"] / 1000
    default_t = m["cbam_default_indirect_t_per_t"] * mass
    inr_t = m["eu_ets_eur_t"] * m["eur_inr"]
    year_scale = 16 * 3600 * 300 / max(1.0, summary["span_s"])
    return {
        "mass_t": mass, "actual_t": round(actual_t, 5), "default_t": round(default_t, 5),
        "actual_inr": round(actual_t * inr_t), "default_inr": round(default_t * inr_t),
        "saving_inr": round((default_t - actual_t) * inr_t),
        "saving_inr_year": round((default_t - actual_t) * inr_t * year_scale),
        "assumptions": {k: m[k] for k in ("eu_ets_eur_t", "eur_inr", "cbam_default_indirect_t_per_t")},
        "note": "Indirect (electricity) emissions only. The buyer pays CBAM on emissions embedded in your product; "
                "verified actuals replace the EU's pessimistic default values.",
    }


# ---------------------------------------------------------------- #59 power factor
def power_factor(device: dict, records: list[dict]) -> dict | None:
    m = market(device.get("meta", {}))
    pfs = [(json.loads(r["body"])["m"].get("pf"), r["hash"]) for r in records]
    pfs = [(p, h) for p, h in pfs if isinstance(p, (int, float))]
    if not pfs:
        return None
    avg = sum(p for p, _ in pfs) / len(pfs)
    gap = max(0.0, m["pf_threshold"] - avg)
    pct = round(gap / 0.01 * m["pf_penalty_pct_per_0_01"], 1)
    return {"avg_pf": round(avg, 3), "threshold": m["pf_threshold"], "penalty_pct": pct,
            "advice": "Add a capacitor bank sized to the motor's reactive load" if pct else "Power factor is healthy",
            "cites": [pfs[0][1], pfs[-1][1]]}


# ---------------------------------------------------------------- #47 counterfactual
def counterfactual(summary: dict) -> dict | None:
    if summary.get("empty"):
        return None
    series = summary["series"]
    first = next((p for p in series if p["fault"] and p["fault"] != "none"), None)
    if not first:
        return None
    c = summary["config"]
    spec = analytics.FAULT_FIX.get(first["fault"], analytics.FAULT_FIX["looseness"])
    early = spec["parts_inr"] + spec["hours"] * c["downtime_inr_hr"]
    late = early + spec["risk_hrs_if_ignored"] * c["downtime_inr_hr"]
    hours = (summary["last_ts"] - first["ts"]) / 3600
    return {"fault": first["fault"], "first_seen": first["ts"], "first_hash": first["hash"], "hours_since": round(hours, 1),
            "fix_then_inr": round(early), "if_it_breaks_inr": round(late), "difference_inr": round(late - early),
            "text": f"Candor first heard {first['fault']} {hours:.1f} h ago (record {first['hash'][:10]}…). "
                    f"Fixing it then costs ₹{early:,.0f}; letting it fail costs about ₹{late:,.0f}."}


# ---------------------------------------------------------------- #44 ask your machine
INTENTS = [
    (r"idl|waste|khali|खाली", ["idle_share", "idle_inr", "idle_inr_year"]),
    (r"health|condition|sehat|सेहत|ok\b|fine", ["health_now", "state_now", "ttf"]),
    (r"fail|break|stop|when|kab|कब", ["ttf", "health_now", "faults"]),
    (r"carbon|co2|emission|cbam|green", ["co2_kg", "co2_per_part_kg", "energy_kwh"]),
    (r"energy|power|kwh|bill|bijli|बिजली", ["energy_kwh", "idle_kwh"]),
    (r"part|output|produc|units", ["parts", "co2_per_part_kg"]),
    (r"fault|problem|wrong|issue|kharab|खराब", ["faults", "health_now"]),
]


def ask(summary: dict, question: str) -> dict:
    if summary.get("empty"):
        return {"answer": "No records yet for this machine.", "facts": []}
    f = summary["facts"]
    q = question.lower()
    keys = []
    for pat, ks in INTENTS:
        if re.search(pat, q):
            keys += [k for k in ks if k not in keys]
    if not keys:
        keys = ["health_now", "state_now", "idle_inr", "co2_per_part_kg"]
    lines, used = [], []
    label = {"idle_share": "Share of time idling", "idle_inr": "Rupees lost to idling (this window)", "idle_inr_year": "Idle burn per year",
             "health_now": "Health now", "state_now": "State now", "ttf": "Time to alarm line", "co2_kg": "CO2e (electricity)",
             "co2_per_part_kg": "CO2e per part", "energy_kwh": "Energy used", "idle_kwh": "Energy while idling", "parts": "Parts made",
             "faults": "Fault observations"}
    for k in keys:
        v = f[k]["value"]
        if k == "ttf":
            v = "already below" if v and v.get("minutes") == 0 else (f"~{v['minutes']:.0f} min" if v and v.get("minutes") else "stable")
        elif k == "idle_share":
            v = f"{v * 100:.0f}%"
        elif k in ("idle_inr", "idle_inr_year"):
            v = f"₹{v:,.0f}"
        elif k == "faults":
            v = ", ".join(f"{a}: {b}" for a, b in v.items()) or "none"
        unit = f[k].get("unit", "") if k in ("co2_kg", "co2_per_part_kg", "energy_kwh", "idle_kwh", "health_now") else ""
        lines.append(f"{label[k]}: {v} {unit}".strip())
        used.append({"fact": k, "cites": f[k]["cites"][:3]})
    return {"question": question, "answer": " · ".join(lines), "facts": used,
            "note": "Answered only from signed records; every line cites the records it came from."}


# ---------------------------------------------------------------- #50 human sign-off (hash-chained)
def approve(ledger, device_id: str, action: str, detail: dict, approver: str, decision: str) -> dict:
    with ledger.lock, ledger.db:
        last = ledger.db.execute("SELECT hash FROM approvals ORDER BY id DESC LIMIT 1").fetchone()
        prev = last["hash"] if last else "0" * 64
        ts = time.time()
        body = json.dumps({"device": device_id, "action": action, "detail": detail, "approver": approver,
                           "decision": decision, "ts": ts, "prev": prev}, sort_keys=True, separators=(",", ":"))
        h = hashlib.sha256(body.encode()).hexdigest()
        ledger.db.execute("INSERT INTO approvals(device_id,action,detail,approver,decision,ts,prev,hash) VALUES(?,?,?,?,?,?,?,?)",
                          (device_id, action, json.dumps(detail), approver, decision, ts, prev, h))
    return {"hash": h, "prev": prev, "ts": ts, "decision": decision}


def approvals(ledger, device_id: str) -> list[dict]:
    return [dict(r) | {"detail": json.loads(r["detail"])} for r in
            ledger.db.execute("SELECT * FROM approvals WHERE device_id=? ORDER BY id DESC LIMIT 50", (device_id,))]


# ---------------------------------------------------------------- #39 tamper heatmap
def heatmap(ledger, device_id: str, buckets: int = 60) -> dict:
    dev = ledger.device(device_id)
    rows = ledger.records(device_id, limit=5000)
    from .ledger import sha256_hex, verify_sig
    bad = []
    prev = None
    for r in rows:
        h = sha256_hex(r["body"].encode())
        ok = h == r["hash"] and verify_sig(ledger.key_at(device_id, r["seq"]) or dev["pubkey"], h, r["sig"])
        if ok and prev is not None:
            ok = json.loads(r["body"]).get("prev") == prev
        bad.append(not ok)
        prev = r["hash"]
    n = len(rows)
    size = max(1, -(-n // buckets))
    cells = []
    for i in range(0, n, size):
        chunk = rows[i:i + size]
        cells.append({"from_seq": chunk[0]["seq"], "to_seq": chunk[-1]["seq"], "from_ts": chunk[0]["ts"],
                      "altered": sum(bad[i:i + size])})
    return {"records": n, "altered": sum(bad), "cells": cells}


# ---------------------------------------------------------------- #31 OpenTimestamps (Bitcoin)
CALENDARS = ["https://a.pool.opentimestamps.org", "https://b.pool.opentimestamps.org", "https://a.pool.eternitywall.com"]


def ots_stamp(ledger, anchor: dict) -> dict:
    """Submit the Merkle root to public OpenTimestamps calendars; they commit it into Bitcoin within hours.
    The returned bytes are the pending timestamp proof (upgradeable to a full Bitcoin proof)."""
    digest = bytes.fromhex(anchor["root"])
    status, cal, proof = "failed", None, None
    for url in CALENDARS:
        try:
            r = httpx.post(f"{url}/digest", content=digest, timeout=8,
                           headers={"Accept": "application/vnd.opentimestamps.v1", "User-Agent": "candor-anchor"})
            if r.status_code == 200 and r.content:
                status, cal, proof = "pending-bitcoin", url, base64.b64encode(r.content).decode()
                break
        except Exception:
            continue
    with ledger.lock, ledger.db:
        ledger.db.execute("INSERT OR REPLACE INTO ots(anchor_id,root,calendar,proof,status,ts) VALUES(?,?,?,?,?,?)",
                          (anchor["id"], anchor["root"], cal, proof, status, time.time()))
    return {"anchor_id": anchor["id"], "status": status, "calendar": cal}


def ots_info(ledger, anchor_id: int) -> dict | None:
    r = ledger.db.execute("SELECT * FROM ots WHERE anchor_id=?", (anchor_id,)).fetchone()
    return dict(r) if r else None


def ots_file(anchor_root: str, proof_b64: str) -> bytes:
    """A standard .ots file: header magic, version, SHA256 op tag, the digest, then the calendar's proof bytes.
    Verify with the official client:  ots verify -d <root-hex> candor-anchor.ots"""
    magic = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94"
    return magic + b"\x01" + b"\x08" + bytes.fromhex(anchor_root) + base64.b64decode(proof_b64)


# ---------------------------------------------------------------- #73 2036 capsule
def seal_capsule(ledger, factory: dict, summaries: list[dict], issuer_sign) -> dict:
    anchors = ledger.anchors()
    doc = {
        "type": "candor.capsule-2036.v1", "sealed": time.time(), "factory": factory["name"], "city": factory["city"],
        "message": "Sealed at BUILD 2036. Re-verify at the TiE Global Summit, 2036: every number below must still check out.",
        "latest_anchor": anchors[0] if anchors else None,
        "machines": [{"machine": s["machine"], "records": s.get("records", 0),
                      "health": s.get("facts", {}).get("health_now", {}).get("value"),
                      "co2_per_part_kg": s.get("facts", {}).get("co2_per_part_kg", {}).get("value")} for s in summaries],
    }
    payload = json.dumps(doc, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode()).digest()
    out = {"doc": doc, "payload": payload, "sha256": digest.hex(), "sig": issuer_sign(digest)}
    with ledger.lock, ledger.db:
        ledger.db.execute("INSERT INTO capsule(doc,ts) VALUES(?,?)", (json.dumps(out), time.time()))
    return out
