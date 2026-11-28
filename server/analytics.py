"""Turn signed records into factory facts. Every fact carries the record hashes it rests on,
so agents can cite them and the auditor can check them (feature #16).

Record body schema (v1):
  {"v":1,"device":str,"seq":int,"prev":hex,"ts":unix_s,
   "m":{"health":0-100,"score":float,"state":"off|idle|run","fault":"none|imbalance|bearing|looseness",
        "rms":float,"kw":float,"kwh":float,"parts":int,"src":"estimated|metered"}}
"""
from __future__ import annotations

import json
import math
from statistics import mean, pstdev

# Defaults; every one is overridable per machine in device meta.
DEFAULTS = {
    "rated_kw": 7.5,          # running power, kW
    "idle_kw": 2.2,           # spindle/hydraulics on, not cutting
    "tariff_inr_kwh": 7.6,    # MP industrial LT tariff ballpark, ₹/kWh
    "downtime_inr_hr": 4500,  # lost contribution per hour of unplanned stop
    "grid_ef_kg_kwh": 0.716,  # CEA CO2 Baseline Database, weighted avg (configurable)
    "kg_per_part": 1.8,       # finished steel mass per part (for CBAM tCO2e/t)
    "product": "Forged steel flange",
    "cn_code": "7307 91",     # CBAM-covered: iron/steel tube fittings
    "health_alarm": 40,
}

FAULT_FIX = {
    "bearing": {"fix": "Replace spindle bearing set", "parts_inr": 6500, "hours": 3, "risk_hrs_if_ignored": 18},
    "imbalance": {"fix": "Re-balance chuck / check tooling mass", "parts_inr": 800, "hours": 1, "risk_hrs_if_ignored": 6},
    "looseness": {"fix": "Torque mounting bolts, check belt tension", "parts_inr": 300, "hours": 0.5, "risk_hrs_if_ignored": 4},
}


def cfg(meta: dict) -> dict:
    return {**DEFAULTS, **{k: v for k, v in (meta or {}).items() if k in DEFAULTS}}


def parse(records: list[dict]) -> list[dict]:
    out = []
    for r in records:
        d = json.loads(r["body"])
        if "health" not in d.get("m", {}):
            continue  # not a machine-health record (e.g. Factory Twin evidence events)
        d["_hash"] = r["hash"]
        out.append(d)
    return out


def _cite(rows: list[dict], k: int = 3) -> list[str]:
    """Pick a few representative hashes (first, middle, last) as citations."""
    if not rows:
        return []
    idx = sorted({0, len(rows) // 2, len(rows) - 1})[:k]
    return [rows[i]["_hash"] for i in idx]


def time_to_failure(rows: list[dict], alarm: float) -> dict | None:
    """Least-squares trend on health over time; extrapolate to the alarm line with a ±1σ band."""
    pts = [(r["ts"], r["m"]["health"]) for r in rows[-120:] if r["m"].get("state") != "off"]
    if len(pts) < 8:
        return None
    t0 = pts[0][0]
    xs = [(t - t0) / 60 for t, _ in pts]
    ys = [h for _, h in pts]
    mx, my = mean(xs), mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return None
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx  # health points / minute
    resid = pstdev([y - (my + slope * (x - mx)) for x, y in zip(xs, ys)]) or 1.0
    now_h = my + slope * (xs[-1] - mx)
    if slope >= -0.05 or now_h <= alarm:
        return {"slope_per_min": round(slope, 3), "minutes": 0 if now_h <= alarm else None, "health_now": round(now_h, 1)}
    mins = (now_h - alarm) / -slope
    lo = max(0.0, (now_h - resid - alarm) / -slope)
    hi = (now_h + resid - alarm) / -slope
    return {"slope_per_min": round(slope, 3), "minutes": round(mins, 1), "band": [round(lo, 1), round(hi, 1)],
            "health_now": round(now_h, 1)}


def summarize(device: dict, records: list[dict]) -> dict:
    c = cfg(device.get("meta", {}))
    rows = parse(records)
    if not rows:
        return {"device": device["device_id"], "machine": device["machine"], "empty": True, "config": c}
    m = [r["m"] for r in rows]
    kwh = sum(x.get("kwh", 0) for x in m)
    idle_rows = [r for r in rows if r["m"].get("state") == "idle"]
    run_rows = [r for r in rows if r["m"].get("state") == "run"]
    idle_kwh = sum(r["m"].get("kwh", 0) for r in idle_rows)
    parts = sum(x.get("parts", 0) for x in m)
    co2 = kwh * c["grid_ef_kg_kwh"]
    faults: dict[str, list[dict]] = {}
    for r in rows:
        f = r["m"].get("fault", "none")
        if f != "none":
            faults.setdefault(f, []).append(r)
    span_s = max(1.0, rows[-1]["ts"] - rows[0]["ts"])
    last = rows[-1]
    ttf = time_to_failure(rows, c["health_alarm"])
    metered = any(x.get("src") == "metered" for x in m)

    facts = {
        "health_now": {"value": round(last["m"]["health"], 1), "unit": "/100", "cites": [last["_hash"]]},
        "state_now": {"value": last["m"].get("state"), "cites": [last["_hash"]]},
        "energy_kwh": {"value": round(kwh, 4), "unit": "kWh", "cites": _cite(rows),
                       "basis": "metered (CT clamp)" if metered else "estimated from machine state × rated kW"},
        "idle_kwh": {"value": round(idle_kwh, 4), "unit": "kWh", "cites": _cite(idle_rows)},
        "idle_inr": {"value": round(idle_kwh * c["tariff_inr_kwh"], 2), "unit": "₹", "cites": _cite(idle_rows)},
        "idle_share": {"value": round(len(idle_rows) / len(rows), 3), "unit": "fraction of time", "cites": _cite(idle_rows)},
        "parts": {"value": parts, "unit": "parts", "cites": _cite([r for r in rows if r["m"].get("parts")])},
        "co2_kg": {"value": round(co2, 4), "unit": "kg CO2e", "cites": _cite(rows)},
        "co2_per_part_kg": {"value": round(co2 / parts, 4) if parts else None, "unit": "kg CO2e/part", "cites": _cite(rows)},
        "faults": {"value": {k: len(v) for k, v in faults.items()}, "cites": [v[-1]["_hash"] for v in faults.values()]},
        "ttf": {"value": ttf, "cites": _cite(rows[-120:])},
    }
    # Annualised idle burn: scale observed idle ₹ by the observed span to a 2-shift, 300-day year.
    year_s = 16 * 3600 * 300
    facts["idle_inr_year"] = {"value": round(facts["idle_inr"]["value"] * year_s / span_s), "unit": "₹/yr",
                              "cites": facts["idle_inr"]["cites"], "basis": "observed idle rate × 2 shifts × 300 days"}
    return {
        "device": device["device_id"], "machine": device["machine"], "kind": device["kind"], "config": c,
        "records": len(rows), "span_s": round(span_s, 1), "first_ts": rows[0]["ts"], "last_ts": last["ts"],
        "run_share": round(len(run_rows) / len(rows), 3), "facts": facts,
        "series": [{"ts": r["ts"], "health": r["m"]["health"], "state": r["m"].get("state"),
                    "fault": r["m"].get("fault"), "kw": r["m"].get("kw", 0), "hash": r["_hash"]} for r in rows[-300:]],
    }


def green_loan_score(summary: dict, chain_ok: bool, anchored_share: float) -> dict:
    """0–100 readiness for a sustainability-linked loan (feature #18). Transparent, additive."""
    if summary.get("empty"):
        return {"score": 0, "parts": []}
    f = summary["facts"]
    parts = [
        ("Data integrity (signed chain verifies)", 30 if chain_ok else 0, 30),
        ("Publicly anchored share of records", round(25 * anchored_share), 25),
        ("Metered energy (not estimated)", 15 if "metered" in f["energy_kwh"]["basis"] else 5, 15),
        ("Idle share under 20%", 15 if f["idle_share"]["value"] < 0.2 else round(15 * max(0, 1 - f["idle_share"]["value"]) / 0.8 * 0.5), 15),
        ("Machine health above alarm", 15 if f["health_now"]["value"] >= summary["config"]["health_alarm"] else 0, 15),
    ]
    return {"score": sum(p[1] for p in parts), "parts": [{"item": a, "points": b, "max": c} for a, b, c in parts]}


def benchmark(summaries: list[dict], me: str) -> dict:
    """Anonymised cluster comparison (feature #21): my rank vs peers on idle share and CO2/part."""
    pool = [s for s in summaries if not s.get("empty")]
    mine = next((s for s in pool if s["device"] == me), None)
    if not mine:
        return {"peers": 0}

    def pct(key, lower_is_better=True):
        vals = [s["facts"][key]["value"] for s in pool if s["facts"][key]["value"] is not None]
        v = mine["facts"][key]["value"]
        if v is None or not vals:
            return None
        better = sum(1 for x in vals if (x > v if lower_is_better else x < v))
        return round(100 * better / max(1, len(vals) - 1)) if len(vals) > 1 else 100

    return {
        "peers": len(pool) - 1,
        "idle_share_percentile": pct("idle_share"),
        "co2_per_part_percentile": pct("co2_per_part_kg"),
        "health_percentile": pct("health_now", lower_is_better=False),
        "note": "Percentile = share of anonymised peers in the cluster you beat. Peer identities are never shown.",
    }


def passport(device: dict, summary: dict, chain: dict, anchors: int) -> dict:
    """Machine Passport (feature #13): the lifetime record a buyer of the used machine can verify."""
    f = summary.get("facts", {})
    return {
        "machine": device["machine"],
        "device": device["device_id"],
        "public_key": device["pubkey"],
        "since": device["created"],
        "records": summary.get("records", 0),
        "chain": chain,
        "anchors": anchors,
        "health_now": f.get("health_now", {}).get("value"),
        "fault_history": f.get("faults", {}).get("value", {}),
        "energy_kwh": f.get("energy_kwh", {}).get("value"),
        "statement": "Every number here is recomputed from Ed25519-signed, hash-chained records. "
                     "Any buyer can re-verify them without trusting the seller or Candor.",
    }


def fix_plan(summary: dict) -> list[dict]:
    """Rank fixes by rupees of downtime avoided minus cost of the fix (feature #14)."""
    if summary.get("empty"):
        return []
    c = summary["config"]
    plans = []
    for fault, n in summary["facts"]["faults"]["value"].items():
        spec = FAULT_FIX.get(fault)
        if not spec:
            continue
        cost = spec["parts_inr"] + spec["hours"] * c["downtime_inr_hr"]
        avoided = spec["risk_hrs_if_ignored"] * c["downtime_inr_hr"] * min(1.0, n / 10)
        plans.append({"fault": fault, "observations": n, "fix": spec["fix"], "cost_inr": round(cost),
                      "downtime_avoided_inr": round(avoided), "net_inr": round(avoided - cost),
                      "cites": [h for h in summary["facts"]["faults"]["cites"]]})
    if summary["facts"]["idle_share"]["value"] > 0.2:
        plans.append({"fault": "idle", "observations": None, "fix": "Auto-shutdown hydraulics after 3 min idle",
                      "cost_inr": 2500, "downtime_avoided_inr": summary["facts"]["idle_inr_year"]["value"],
                      "net_inr": summary["facts"]["idle_inr_year"]["value"] - 2500, "per": "year",
                      "cites": summary["facts"]["idle_inr"]["cites"]})
    return sorted(plans, key=lambda p: -p["net_inr"])


def cbam(summary: dict) -> dict:
    """CBAM embedded-emissions data for a batch (features #15, #17). Indirect (electricity) emissions
    from Candor's data; direct emissions are declared separately by the operator."""
    if summary.get("empty"):
        return {}
    c, f = summary["config"], summary["facts"]
    parts = f["parts"]["value"]
    mass_t = parts * c["kg_per_part"] / 1000 if parts else 0
    return {
        "product": c["product"], "cn_code": c["cn_code"], "installation": summary["machine"],
        "period": [summary["first_ts"], summary["last_ts"]],
        "electricity_kwh": f["energy_kwh"]["value"], "electricity_basis": f["energy_kwh"]["basis"],
        "emission_factor_kg_kwh": c["grid_ef_kg_kwh"], "emission_factor_source": "CEA CO2 Baseline Database (India grid)",
        "indirect_emissions_kg": f["co2_kg"]["value"], "units": parts, "mass_t": round(mass_t, 4),
        "indirect_see_t_per_t": round(f["co2_kg"]["value"] / 1000 / mass_t, 4) if mass_t else None,
        "per_part_kg": f["co2_per_part_kg"]["value"],
        "cites": f["energy_kwh"]["cites"] + f["parts"]["cites"],
    }
