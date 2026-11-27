"""Fifth wave (docs/IDEAS.md) — people and the cluster:
Malwi & Marathi briefings (#60), voice log (#61), operator skill passport (#62), feature-phone SMS (#64),
fitter marketplace (#65), night-shift guardian (#66), cluster carbon map (#67), shared spare-parts pool (#68),
grid-stress demand response (#69), ONDC trust badge (#70), federated learning (#71).

External services are real integrations behind env vars, with a labelled simulator when unset:
  WhatsApp Cloud API: WHATSAPP_TOKEN + WHATSAPP_PHONE_ID   (night guardian)
  SMS gateway:        any Twilio-style webhook posting From/Body to /api/sms/inbound (reply is plain text / TwiML)
  Grid signal:        CANDOR_GRID_FEED (JSON {"stress": 0..1})
"""
from __future__ import annotations

import hashlib
import json
import os
import time

import httpx

from . import analytics

SCHEMA = """
CREATE TABLE IF NOT EXISTS phones (factory_id TEXT NOT NULL, phone TEXT NOT NULL, name TEXT, PRIMARY KEY (factory_id, phone));
CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, factory_id TEXT, channel TEXT, to_addr TEXT, body TEXT,
  status TEXT, key TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS jobs (id INTEGER PRIMARY KEY AUTOINCREMENT, device_id TEXT, fault TEXT, fitter TEXT, status TEXT,
  opened REAL, closed REAL, health_before REAL, health_after REAL, notes TEXT, close_hash TEXT);
CREATE TABLE IF NOT EXISTS dr_commitments (id INTEGER PRIMARY KEY AUTOINCREMENT, factory_id TEXT, kw REAL, window TEXT, ts REAL, by TEXT);
"""


def init(ledger):
    ledger.db.executescript(SCHEMA)


# ---------------------------------------------------------------- #60 Malwi & Marathi
FAULT = {
    "mr": {"bearing": "बेअरिंग झिजले आहे", "imbalance": "असंतुलन", "looseness": "सैलपणा", "none": "कोणताही दोष नाही"},
    "malwi": {"bearing": "बेरिंग घिसई गयो", "imbalance": "असंतुलन", "looseness": "ढीलो पड़ग्यो", "none": "कोई खराबी नी हे"},
}
STATE = {
    "mr": {"run": "चालू आहे", "idle": "रिकामी चालू आहे", "off": "बंद आहे"},
    "malwi": {"run": "चाली री हे", "idle": "खाली चाली री हे", "off": "बंद हे"},
}


def briefing(summary: dict, lang: str) -> dict:
    """Marathi (mr-IN voice) and Malwi (spoken with the hi-IN voice; Malwi has no TTS voice of its own).
    Malwi phrasing is a draft for review by a native speaker from the Indore belt."""
    if summary.get("empty"):
        return {"lang": lang, "text": "—"}
    f = summary["facts"]
    faults = f["faults"]["value"]
    top = max(faults, key=faults.get) if faults else "none"
    h = f["health_now"]["value"]
    st = f["state_now"]["value"]
    ttf = (f["ttf"]["value"] or {}).get("minutes")
    m = summary["machine"]
    if lang == "mr":
        t = f"{m} ची तब्येत शंभरपैकी {h:.0f} आहे, आणि मशीन {STATE['mr'].get(st, '')}. मुख्य समस्या: {FAULT['mr'].get(top, top)}."
        if ttf:
            t += f" सुमारे {ttf:.0f} मिनिटांत मशीन थांबवावी लागेल."
        if f["idle_inr"]["value"]:
            t += f" रिकामी चालल्याने {f['idle_inr']['value']:.0f} रुपयांची वीज वाया गेली."
        return {"lang": "mr-IN", "voice": "mr-IN", "text": t}
    t = f"{m} की सेहत सौ में से {h:.0f} हे, ने मसीन {STATE['malwi'].get(st, '')}. खास दिक्कत: {FAULT['malwi'].get(top, top)}."
    if ttf:
        t += f" कोई {ttf:.0f} मिनट में मसीन रोकणी पड़ेगी."
    if f["idle_inr"]["value"]:
        t += f" खाली चालवा से {f['idle_inr']['value']:.0f} रुपया की बिजली फालतू गई."
    return {"lang": "malwi", "voice": "hi-IN", "text": t, "note": "Malwi draft: review with a native speaker before production."}


# ---------------------------------------------------------------- #61 voice log
def notes(records: list[dict]) -> list[dict]:
    out = []
    for r in records:
        d = json.loads(r["body"])
        if d["m"].get("note"):
            out.append({"seq": d["seq"], "ts": d["ts"], "note": d["m"]["note"], "op": d["m"].get("op"), "hash": r["hash"]})
    return out[::-1]


# ---------------------------------------------------------------- #62 operator skill passport
def skill_passport(ledger, factory_devices: list[dict], op: str) -> dict:
    """Signed evidence of what an operator actually ran: hours, machines, health under their hands, notes logged."""
    run_s, machines, healths, notes_n, faults_caught = 0.0, set(), [], 0, 0
    for d in factory_devices:
        prev = None
        for r in ledger.records(d["device_id"], limit=5000):
            b = json.loads(r["body"])
            if b["m"].get("op") != op:
                prev = b["ts"]
                continue
            if b["m"].get("note"):
                notes_n += 1
            if prev is not None and b["m"].get("state") == "run":
                run_s += min(120.0, b["ts"] - prev)
                machines.add(d["machine"])
                healths.append(b["m"].get("health", 0))
                if b["m"].get("fault") not in (None, "none"):
                    faults_caught += 1
            prev = b["ts"]
    jobs = ledger.db.execute("SELECT COUNT(*) n FROM tool_changes WHERE by=?", (op,)).fetchone()["n"]
    return {"operator": op, "verified_run_hours": round(run_s / 3600, 2), "machines": sorted(machines),
            "avg_health_while_running": round(sum(healths) / len(healths), 1) if healths else None,
            "fault_readings_on_shift": faults_caught, "voice_notes": notes_n, "tool_changes_logged": jobs,
            "statement": "Built only from records signed by the machines this person ran: a portable, verifiable CV for skilled work."}


# ---------------------------------------------------------------- phones (#64, #66)
def add_phone(ledger, factory_id: str, phone: str, name: str):
    p = "".join(ch for ch in phone if ch.isdigit() or ch == "+")
    with ledger.lock, ledger.db:
        ledger.db.execute("INSERT OR REPLACE INTO phones(factory_id,phone,name) VALUES(?,?,?)", (factory_id, p, name))


def phones(ledger, factory_id: str) -> list[dict]:
    return [dict(r) for r in ledger.db.execute("SELECT * FROM phones WHERE factory_id=?", (factory_id,))]


# ---------------------------------------------------------------- #64 feature-phone SMS
def sms_reply(ledger, sender: str, body: str, summarize) -> str:
    """Owners without a smartphone text 'STATUS' or 'STATUS <machine>' and get one line per machine back."""
    p = "".join(ch for ch in sender if ch.isdigit() or ch == "+")
    row = ledger.db.execute("SELECT factory_id FROM phones WHERE phone=?", (p,)).fetchone()
    if not row:
        return "Candor: this number is not registered with a factory. Ask the owner to add it."
    words = body.strip().split()
    want = " ".join(words[1:]).lower() if len(words) > 1 else ""
    lines = []
    for d in ledger.devices():
        if d["meta"].get("factory") != row["factory_id"]:
            continue
        if want and want not in d["machine"].lower() and want != d["device_id"].lower():
            continue
        s = summarize(d["device_id"])
        if s.get("empty"):
            continue
        f = s["facts"]
        ttf = (f["ttf"]["value"] or {}).get("minutes")
        flag = "STOP" if f["health_now"]["value"] < s["config"]["health_alarm"] else "OK"
        lines.append(f"{d['machine']}: {f['health_now']['value']:.0f}/100 {flag}" + (f", alarm in {ttf:.0f}m" if ttf else ""))
    return "Candor\n" + ("\n".join(lines) if lines else "No matching machine.")


# ---------------------------------------------------------------- #66 night-shift guardian
def send(ledger, factory_id: str, to: str, body: str, key: str) -> dict:
    recent = ledger.db.execute("SELECT 1 FROM outbox WHERE key=? AND to_addr=? AND ts>?", (key, to, time.time() - 7200)).fetchone()
    if recent:
        return {"status": "deduplicated"}
    token, pid = os.environ.get("WHATSAPP_TOKEN"), os.environ.get("WHATSAPP_PHONE_ID")
    status = "simulated"
    if token and pid:
        try:
            r = httpx.post(f"https://graph.facebook.com/v20.0/{pid}/messages", timeout=10,
                           headers={"Authorization": f"Bearer {token}"},
                           json={"messaging_product": "whatsapp", "to": to.lstrip("+"), "type": "text", "text": {"body": body}})
            status = "sent" if r.status_code < 300 else f"failed {r.status_code}"
        except Exception as e:
            status = f"failed {e.__class__.__name__}"
    with ledger.lock, ledger.db:
        ledger.db.execute("INSERT INTO outbox(factory_id,channel,to_addr,body,status,key,ts) VALUES(?,?,?,?,?,?,?)",
                          (factory_id, "whatsapp", to, body, status, key, time.time()))
    return {"status": status}


def guardian(ledger, factory_id: str, alerts: list[dict], force: bool = False) -> list[dict]:
    hour = time.localtime().tm_hour
    if not force and not (hour >= 22 or hour < 6) and os.environ.get("CANDOR_GUARD_ALWAYS") != "1":
        return []
    sent = []
    for a in alerts:
        if a["severity"] < 2:
            continue
        msg = (f"रात की चेतावनी — {a['machine']}: {a['message'].split(': ', 1)[-1]}. "
               f"Night alert — {a['message']}. Open Candor for details.")
        for p in phones(ledger, factory_id):
            sent.append({"to": p["phone"], **send(ledger, factory_id, p["phone"], msg, f"{a['device']}:{a['severity']}")})
    return sent


def outbox(ledger, factory_id: str) -> list[dict]:
    return [dict(r) for r in ledger.db.execute("SELECT * FROM outbox WHERE factory_id=? ORDER BY id DESC LIMIT 30", (factory_id,))]


# ---------------------------------------------------------------- #65 fitter marketplace
FITTERS = [  # illustrative
    {"id": "f1", "name": "Spindle & bearing specialist, Pithampur (illustrative)", "skills": ["bearing", "imbalance"], "km": 3.2, "rating": 4.8},
    {"id": "f2", "name": "Machine-tool fitter, Sanwer Road (illustrative)", "skills": ["looseness", "imbalance", "bearing"], "km": 11.5, "rating": 4.5},
    {"id": "f3", "name": "Hydraulics fitter, Dewas Naka (illustrative)", "skills": ["looseness"], "km": 7.9, "rating": 4.6},
]


def open_job(ledger, device_id: str, fault: str, health: float) -> dict:
    cands = sorted([f for f in FITTERS if fault in f["skills"]], key=lambda f: (f["km"], -f["rating"]))
    if not cands:
        raise ValueError("no fitter for that fault")
    with ledger.lock, ledger.db:
        cur = ledger.db.execute("INSERT INTO jobs(device_id,fault,fitter,status,opened,health_before) VALUES(?,?,?,?,?,?)",
                                (device_id, fault, cands[0]["name"], "assigned", time.time(), health))
    return {"id": cur.lastrowid, "fitter": cands[0], "alternatives": cands[1:]}


def close_job(ledger, job_id: int, notes_: str, health_after: float, approve) -> dict:
    j = ledger.db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not j:
        raise ValueError("no such job")
    rec = approve(j["device_id"], f"Fitter job #{job_id} completed", {"fitter": j["fitter"], "fault": j["fault"], "notes": notes_})
    with ledger.lock, ledger.db:
        ledger.db.execute("UPDATE jobs SET status='done', closed=?, health_after=?, notes=?, close_hash=? WHERE id=?",
                          (time.time(), health_after, notes_, rec["hash"], job_id))
    return dict(ledger.db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone())


def jobs(ledger, device_id: str) -> list[dict]:
    return [dict(r) for r in ledger.db.execute("SELECT * FROM jobs WHERE device_id=? ORDER BY id DESC", (device_id,))]


# ---------------------------------------------------------------- #67 #68 cluster views
def cluster(ledger, summaries_by_factory: dict[str, list[dict]], me: str | None, factory_name) -> dict:
    units = []
    for i, (fid, sums) in enumerate(sorted(summaries_by_factory.items())):
        live = [s for s in sums if not s.get("empty")]
        if not live:
            continue
        kwh = sum(s["facts"]["energy_kwh"]["value"] for s in live)
        co2 = sum(s["facts"]["co2_kg"]["value"] for s in live)
        parts = sum(s["facts"]["parts"]["value"] for s in live)
        units.append({"unit": factory_name(fid) if fid == me else f"Unit {chr(65 + i)}", "you": fid == me, "machines": len(live),
                      "kwh": round(kwh, 2), "co2_kg": round(co2, 2), "co2_per_part_kg": round(co2 / parts, 4) if parts else None,
                      "idle_share": round(sum(s["facts"]["idle_share"]["value"] for s in live) / len(live), 3),
                      "avg_health": round(sum(s["facts"]["health_now"]["value"] for s in live) / len(live), 1)})
    tot = sum(u["co2_kg"] for u in units)
    return {"cluster": "Pithampur industrial area", "units": units, "total_co2_kg": round(tot, 2),
            "note": "Other units are anonymised. Built for MPIDC / the state pollution board: aggregate, never raw."}


def parts_pool(summaries: list[dict], discount: float = 0.12) -> dict:
    need = {}
    for s in summaries:
        if s.get("empty"):
            continue
        ttf = (s["facts"]["ttf"]["value"] or {}).get("minutes")
        for fault, n in s["facts"]["faults"]["value"].items():
            if n >= 5 and (ttf is None or ttf < 7 * 24 * 60):
                spec = analytics.FAULT_FIX.get(fault)
                if spec:
                    e = need.setdefault(fault, {"fault": fault, "fix": spec["fix"], "machines": 0, "unit_inr": spec["parts_inr"]})
                    e["machines"] += 1
    items = []
    for e in need.values():
        solo = e["machines"] * e["unit_inr"]
        items.append({**e, "solo_inr": solo, "pooled_inr": round(solo * (1 - discount)) if e["machines"] > 1 else solo,
                      "saving_inr": round(solo * discount) if e["machines"] > 1 else 0})
    return {"items": items, "discount": discount, "note": "Bulk discount is illustrative; machines are counted anonymously across units."}


# ---------------------------------------------------------------- #69 grid stress
def grid_signal() -> dict:
    url = os.environ.get("CANDOR_GRID_FEED")
    if url:
        try:
            return {**httpx.get(url, timeout=6).json(), "source": "live"}
        except Exception:
            pass
    h = time.localtime().tm_hour + time.localtime().tm_min / 60
    stress = round(max(0.15, min(0.95, 0.25 + 0.7 * max(0, 1 - abs(h - 19.5) / 3.5))), 2)  # evening peak
    return {"stress": stress, "source": "simulated (evening-peak profile)", "window": "17:00–22:00"}


def dr_capacity(summaries: list[dict]) -> dict:
    """kW this factory can shed without stopping production: idling machines + deferrable heavy loads."""
    idle_kw = sum(s["config"]["idle_kw"] for s in summaries if not s.get("empty") and s["facts"]["state_now"]["value"] == "idle")
    defer_kw = sum(s["config"]["rated_kw"] * 0.3 for s in summaries if not s.get("empty") and s["facts"]["state_now"]["value"] == "run")
    return {"sheddable_kw": round(idle_kw + defer_kw, 1), "idle_kw": round(idle_kw, 1), "deferrable_kw": round(defer_kw, 1)}


def commit_dr(ledger, factory_id: str, kw: float, window: str, by: str) -> dict:
    with ledger.lock, ledger.db:
        ledger.db.execute("INSERT INTO dr_commitments(factory_id,kw,window,ts,by) VALUES(?,?,?,?,?)", (factory_id, kw, window, time.time(), by))
    return {"committed_kw": kw, "window": window}


# ---------------------------------------------------------------- #70 ONDC trust badge
def badge(factory: dict, summaries: list[dict], chains_ok: bool, sign) -> dict:
    live = [s for s in summaries if not s.get("empty")]
    run = sum(s.get("run_share", 0) for s in live) / len(live) if live else 0
    doc = {"type": "candor.trust-badge.v1", "factory": factory["name"], "city": factory["city"], "issued": int(time.time()),
           "machines_on_record": len(live), "records": sum(s.get("records", 0) for s in live),
           "verified_uptime": round(run, 3), "ledger_intact": chains_ok,
           "use": "Attach to ONDC B2B / Udyam listings as proof of real, verified capacity."}
    payload = json.dumps(doc, sort_keys=True, separators=(",", ":"))
    return {"doc": doc, "payload": payload, "sig": sign(hashlib.sha256(payload.encode()).digest())}


def badge_svg(b: dict) -> str:
    d = b["doc"]
    ok = d["ledger_intact"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="260" height="28" role="img" aria-label="Candor verified">
<rect width="260" height="28" rx="5" fill="#121314"/><rect x="92" width="168" height="28" rx="5" fill="{'#1d7a4f' if ok else '#b3261e'}"/>
<rect x="92" width="8" height="28" fill="{'#1d7a4f' if ok else '#b3261e'}"/>
<text x="12" y="18.5" fill="#f4f3ef" font-family="Georgia,serif" font-size="14">Candor<tspan fill="#e0895a">.</tspan></text>
<text x="104" y="18" fill="#fff" font-family="Helvetica,Arial,sans-serif" font-size="11.5">{'verified' if ok else 'NOT verified'} · {d['machines_on_record']} machines · {round(d['verified_uptime'] * 100)}% up</text></svg>"""


# ---------------------------------------------------------------- #71 federated learning
FEATS = ("health", "score", "rms")


def local_update(records: list[dict]) -> dict:
    """Runs where the data lives (edge box with --fl). Only per-class feature sums and counts leave the factory."""
    agg = {}
    for r in records:
        m = json.loads(r["body"])["m"]
        if m.get("state") != "run":
            continue
        c = m.get("fault", "none")
        a = agg.setdefault(c, {"n": 0, "sum": [0.0] * len(FEATS)})
        a["n"] += 1
        for i, k in enumerate(FEATS):
            a["sum"][i] += float(m.get(k, 0) or 0)
    return agg


def fed_avg(updates: list[dict]) -> dict:
    tot = {}
    for u in updates:
        for c, a in u.items():
            t = tot.setdefault(c, {"n": 0, "sum": [0.0] * len(FEATS)})
            t["n"] += a["n"]
            t["sum"] = [x + y for x, y in zip(t["sum"], a["sum"])]
    model = {c: {"n": t["n"], "centroid": dict(zip(FEATS, [round(x / t["n"], 4) for x in t["sum"]]))} for c, t in tot.items() if t["n"]}
    return {"features": FEATS, "classes": model, "participants": len(updates)}


def classify(model: dict, m: dict) -> str:
    best, bd = "none", 1e18
    for c, v in model["classes"].items():
        d = sum(((m.get(k, 0) or 0) - v["centroid"][k]) ** 2 / (1 if k != "health" else 100) for k in FEATS)
        if d < bd:
            best, bd = c, d
    return best
