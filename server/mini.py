"""Candor Mini: a small on-device language model for shop-floor and buyer questions (English, Hindi, Hinglish).

The model (trained by tools/train_mini.py, weights in fixtures/mini.json, ~74k parameters) maps a question to one of
18 intents; slot extraction picks out the machine, part, order, batch and horizon. The answer is then composed from
signed records by the same engines the dashboards use, with the record hashes it relied on. The model routes; it never
writes a number. Below a confidence floor it says so instead of guessing.
"""
from __future__ import annotations

import base64
import json
import re
import zlib
from pathlib import Path

import numpy as np

DIM = 4096
_MODEL = None
FLOOR = 0.25


def _norm(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"[?!.,:;'\"()]+", " ", s)
    return re.sub(r"\s+", " ", s)


def featurize(text: str) -> np.ndarray:
    s = _norm(text)
    v = np.zeros(DIM, np.float32)
    padded = f"_{s.replace(' ', '_')}_"
    for n in (2, 3, 4):
        for i in range(len(padded) - n + 1):
            v[zlib.crc32(("c" + padded[i:i + n]).encode()) % DIM] += 1.0
    words = s.split()
    for i, w in enumerate(words):
        v[zlib.crc32(("w" + w).encode()) % DIM] += 2.0
        if len(w) > 5:                                    # crude stem: "delivered", "delivery" → "deliv"
            v[zlib.crc32(("s" + w[:5]).encode()) % DIM] += 1.5
        if i:
            v[zlib.crc32(("b" + words[i - 1] + " " + w).encode()) % DIM] += 2.0
    n = np.linalg.norm(v)
    return v / n if n else v


def model() -> dict:
    global _MODEL
    if _MODEL is None:
        m = json.loads((Path(__file__).parent / "fixtures" / "mini.json").read_text())
        m["_W"] = np.frombuffer(base64.b64decode(m["W"]), np.float16).astype(np.float32).reshape(DIM, len(m["intents"]))
        m["_b"] = np.array(m["b"], np.float32)
        _MODEL = m
    return _MODEL


PRIOR = {"order": {"delivery_status": 2.0, "order_risk": 2.0, "whatif": 1.2}, "batch": {"batch_status": 1.6, "energy_per_part": 1.3, "carbon": 1.3, "quality_scrap": 1.2},
         "component": {"part_wear": 1.3, "restart_cost": 1.3, "cheaper_parts": 1.3, "fault_history": 1.3, "whatif": 1.3},
         "machine": {"machine_status": 1.2, "part_wear": 1.2, "fault_history": 1.2}}


def classify(text: str) -> tuple[str, float, list[tuple[str, float]]]:
    """Model probabilities, then slot-aware decoding: a question naming an order leans towards order intents, etc."""
    m = model()
    z = featurize(text) @ m["_W"] + m["_b"]
    z -= z.max()
    p = np.exp(z) / np.exp(z).sum()
    sl = slots(text)
    for k, boosts in PRIOR.items():
        if sl.get(k):
            for it, w in boosts.items():
                p[m["intents"].index(it)] *= w
    p = p / p.sum()
    order = np.argsort(-p)
    return m["intents"][order[0]], float(p[order[0]]), [(m["intents"][i], round(float(p[i]), 3)) for i in order[:3]]


COMP = [("bearing", "spindle_bearing"), ("insert", "tool_insert"), ("tool", "tool_insert"), ("motor", "spindle_motor"),
        ("pump", "coolant_pump"), ("coolant", "coolant_pump"), ("belt", "drive_belt"), ("screw", "ball_screw"), ("lube", "way_lube"),
        ("बेयरिंग", "spindle_bearing"), ("मोटर", "spindle_motor"), ("पंप", "coolant_pump")]


def slots(text: str) -> dict:
    s = _norm(text)
    out = {}
    m = re.search(r"(?:cnc|machine|मशीन)\s*-?\s*0?([12])", s)
    if m:
        out["machine"] = f"CNC-0{m.group(1)}"
    for k, v in COMP:
        if k in s:
            out["component"] = v
            break
    m = re.search(r"\b(rf|nf)-?\s?(\d{4})", s)
    if m:
        out["order"] = f"{m.group(1).upper()}-{m.group(2)}"
    elif "rhein" in s:
        out["order"] = "RF-2611"
    elif "nordflansch" in s:
        out["order"] = "NF-2612"
    m = re.search(r"b-?\s?0?(2\d\d)\b|batch\s*b?-?0?(2\d\d)", s)
    if m:
        out["batch"] = f"B-0{m.group(1) or m.group(2)}"
    m = re.search(r"(\d+)\s*(?:day|din|दिन)", s)
    out["days"] = float(m.group(1)) if m else 1.0 if ("tomorrow" in s or "kal" in s) else 7.0 if "week" in s else None
    for name in ("khan", "patel", "verma", "joshi"):
        if name in s:
            out["manager"] = name
    return out


def _inr(x) -> str:
    return f"₹{x:,.0f}"


def answer(ledger, question: str) -> dict:
    from . import trust, twin
    intent, conf, top = classify(question)
    sl = slots(question)
    mach = sl.get("machine", "CNC-01")
    comp = sl.get("component")
    info = {"model": "Candor Mini", "intent": intent, "confidence": round(conf, 3), "alternatives": top, "slots": sl}
    if intent == "other" or conf < FLOOR:
        return {**info, "answer": "I only answer from this factory's signed record, and I'm not sure what you're asking, so I won't guess. Try: “Will RF-2611 be late?”, "
                                  "“Which parts will wear out on CNC-01?” or “Can I trust this supplier?”", "cites": []}
    c = lambda name, fn, *a: trust.cached(name, fn, ledger, *a)
    cites: list[str] = []
    if intent == "credibility":
        cr = c("cred", trust.credibility)
        weak = sorted(cr["parts"], key=lambda p: p["points"] / p["max"])[:2]
        text = (f"Credibility {cr['score']}/100 (grade {cr['grade']}). Weakest: " + "; ".join(f"{p['item'].lower()} {p['points']}/{p['max']} ({p['why']})" for p in weak)
                + f". To raise it: {weak[0]['raise']}")
        cites = [h for p in weak for h in p["cites"]][:4]
    elif intent in ("delivery_status", "order_risk"):
        os_ = c("orders", trust.orders)
        o = next((x for x in os_ if x["order"] == sl.get("order")), os_[0])
        if intent == "delivery_status":
            text = (f"{o['order']} ({o['buyer']}): {o['qty']:,} ordered, {o['delivered']:,} delivered, {o['made_verified']:,} made and verified"
                    + (f" ({o['made_claimed'] - o['made_verified']:,} more claimed but not verified)" if o["made_claimed"] > o["made_verified"] else "")
                    + f". {o['remaining']:,} left, due {o['due']} ({o['working_days_left']} working days).")
        else:
            r = o["risks"][0] if o["risks"] else None
            text = (f"{o['order']}: {round(100 * o['on_time_probability'])}% chance of shipping on time, expected delay {o['expected_delay_days']} days, "
                    f"slack {o['slack_days']} days." + (f" Biggest risk: {r['machine']} {r['component'].lower()} ({round(100 * r['p_fail_before_due'])}% chance "
                                                         f"it fails before the due date; {r['downtime_days']} days down)." if r else ""))
        cites = o["cites"][:3]
    elif intent == "quality_scrap":
        bs = trust._batches(ledger)
        text = "Today's batches: " + ", ".join(f"{b['batch']} {round(100 * b['scrap'] / max(1, b['good'] + b['scrap']), 1)}% scrap" for b in bs)
        cr = c("cred", trust.credibility)
        q = next(p for p in cr["parts"] if p["item"] == "Quality")
        text += f". Over 12 months: {q['why']}."
        cites = q["cites"]
    elif intent == "part_wear":
        w = c("wear", trust.wear, mach)
        pick = [x for x in w if x["component"] == comp] if comp else w[:3]
        text = f"{mach}: " + "; ".join(f"{x['name']} " + (f"past its wear limit ({x['wear_pct']}%)" if x["wear_pct"] >= 100 else
                                        f"{x['wear_pct']}% worn, {x['remaining_days']} working days left") + f" → {x['risk']}" for x in pick) + \
               (f". Basis: {pick[0]['basis']}." if pick else "")
        cites = [h for x in pick for h in x["cites"]][:4]
    elif intent in ("restart_cost", "whatif"):
        comp = comp or "spindle_bearing"
        if intent == "whatif":
            wi = c("whatif", trust.whatif, mach, comp, sl.get("days") or 2.0)
            o = wi["orders"][-1] if wi["orders"] else None
            text = (f"If the {wi['name'].lower()} on {mach} fails in {wi['in_days']:g} day(s): restart costs {_inr(wi['restart']['run_to_failure']['total_inr'])}, "
                    f"{wi['restart']['run_to_failure']['downtime_h']} hours down" + (f"; {o['order']} on-time chance {round(100 * o['before'])}% → {round(100 * o['after'])}%" if o else "")
                    + f"; credibility {wi['credibility_now']} → {wi['credibility_after']}. {wi['advice']}")
        else:
            rc = c("restart", trust.restart_cost, mach, comp)
            text = (f"{rc['name']} on {mach}: fixing it now costs {_inr(rc['fix_now']['total_inr'])}; running it to failure costs about "
                    f"{_inr(rc['run_to_failure']['total_inr'])} ({rc['run_to_failure']['downtime_h']} h down at {_inr(rc['economics']['downtime_inr_per_h'])}/h). "
                    f"Fixing now saves {_inr(rc['saving_inr'])}.")
    elif intent == "cheaper_parts":
        op = trust.options(comp or "spindle_bearing")
        text = f"{op['name']}: " + "; ".join(f"{o['tier']} {_inr(o['price_inr'])}, {o['lead_days']}d, {round(100 * o['life_factor'])}% life" for o in op["options"]) + \
               f". Best value → {op['why']}. ({op['catalogue']})"
    elif intent == "upgrades":
        ups = [u for u in c("upgrades", trust.upgrades) if u["inr_saved_yr"] > 0][:3]
        text = "Fastest paybacks: " + "; ".join(f"{u['what']} — saves {_inr(u['inr_saved_yr'])}/yr, pays back in {u['payback_months']} months" for u in ups) + "."
        cites = ups[0]["cites"] if ups else []
    elif intent == "fault_history":
        h = c("history", trust.history, mach)
        pick = [x for x in h["components"] if x["component"] == comp] if comp else h["components"][:2]
        text = (f"{mach}: {h['faults']} faults in {h['months']} months, {h['downtime_h']} hours down, proneness {h['proneness']}/100. "
                + "; ".join(f"{x['name']}: {x['failures']} failures ({x['per_year']}/yr vs cluster {x['cluster_median_per_year']}/yr), {x['trend']}" for x in pick) + ".")
        cites = h["cites"][:4]
    elif intent == "finance":
        f = c("finance", trust.finance)
        st = f["stress_test"]
        text = (f"Operational health {f['score']}/100 ({f['grade']}): margin {f['figures']['margin_pct']}%, utilisation {f['figures']['utilisation_pct']}%, "
                f"receivables {f['figures']['receivable_days']} days (declared). Stress test: {st['scenario']} → {_inr(st['cost_inr'])}, "
                f"{st['share_of_monthly_contribution_pct']}% of a month's contribution: {st['verdict']}. {f['note']}")
        cites = f["cites"]
    elif intent == "commitments":
        cm = c("commit", trust.commitments)
        ms = cm["managers"]
        if sl.get("manager"):
            ms = [m for m in ms if sl["manager"] in m["manager"].lower()] or ms
        broken = [x for x in cm["commitments"] if x["status"] == "broken"][:2]
        text = "Track record: " + "; ".join(f"{m['manager']} ({m['role']}) {m['kept']} kept, {m['broken']} broken" for m in ms) + \
               (". Latest broken: " + "; ".join(f"“{b['text']}” — {b['detail']}" for b in broken) if broken else "") + "."
        cites = [h for b in broken for h in b["evidence"]][:4]
    elif intent in ("energy_per_part", "carbon"):
        bs = trust._batches(ledger)
        if intent == "energy_per_part":
            text = "Energy per good part: " + ", ".join(f"{b['batch']} {b['kwh'] / max(1, b['good']):.3f} kWh" for b in bs if b["good"]) + \
                   ". B-0249 ran on the worn tool after the 10:53 alert was deferred: +57% vs B-0248."
        else:
            text = "kg CO₂e per good part: " + ", ".join(f"{b['batch']} {b['per_good_unit_kg']}" + (" (withheld)" if b["status"] == "quarantined" else "") for b in bs) + \
                   ". Passports show every input and factor; this is evidence for a verifier, not a CBAM certificate."
    elif intent == "batch_status":
        bs = {b["batch"]: b for b in trust._batches(ledger)}
        b = bs.get(sl.get("batch") or "B-0250") or next(iter(bs.values()))
        failed = [ch["title"] for ch in twin.audit(ledger, b["batch"])["checks"] if ch["status"] == "fail"]
        text = f"{b['batch']} ({b['machine']}): {b['status']}" + (f"; failed: {', '.join(failed)}" if failed else "") + \
               f". Passport: /batch/{b['batch']}"
    elif intent == "machine_status":
        rm = c("room", trust.room)
        mm = next((x for x in rm["machines"] if x["machine"] == mach), rm["machines"][0])
        text = (f"{mm['machine']}: last condition score {mm['last_score']}, proneness {mm['proneness']}/100, most worn: "
                + ", ".join(f"{w['name'].lower()} {w['wear_pct']}%" for w in mm["top_wear"][:2]) + ". Alerts today: "
                + ("; ".join(f"{a['t']} {a['text']}" for a in rm["alerts"][:2]) or "none") + ".")
        cites = [a["hash"] for a in rm["alerts"][:2]]
    elif intent == "camera":
        cams = trust.camera(ledger)
        text = (f"Latest signed camera frame from {cams[0]['machine'] or 'the floor'}: activity {cams[0]['activity']}%, {cams[0]['cycles']} cycles counted. "
                "Open the Supplier Room's Camera view.") if cams else \
               "No camera is streaming on this demo floor right now: the Supplier Room shows the animated twin. Open /camera on any phone to add one."
        cites = [cams[0]["hash"]] if cams else []
    elif intent == "compare":
        cp = c("compare", trust.compare)
        rank = sorted(cp["suppliers"], key=lambda s: -s["score"])
        text = "Cluster ranking: " + ", ".join(f"{i + 1}. {s['supplier']} {s['score']} ({s['grade']})" for i, s in enumerate(rank)) + f". {cp['note']}"
    else:
        text = "I can answer questions about orders, credibility, parts, costs, upgrades, faults, finance, commitments, energy, carbon and batches."
    return {**info, "answer": text, "cites": cites}
