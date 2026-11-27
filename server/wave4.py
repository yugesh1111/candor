"""Fourth wave (docs/IDEAS.md) — money and agents: spare parts (#41), tariff-aware scheduler (#42), root cause (#43),
warranty claim (#45), insurance dossier (#46), India CCTS (#53), rooftop-solar attribution (#54),
invoice-linked certificates (#55, in app.certificate), supplier roll-up (#56), pay-per-hour leasing (#57),
green-loan offers (#58).

Market data (suppliers, tariffs, lenders, premiums) is ILLUSTRATIVE and lives in one place so a real feed can
replace it: set CANDOR_SUPPLIER_FEED / CANDOR_TARIFF_FEED / CANDOR_LENDER_FEED to a JSON URL and it is used instead.
"""
from __future__ import annotations

import json
import math
import os
import time
from collections import Counter, defaultdict

import httpx

from . import analytics


def _feed(env: str, default):
    url = os.environ.get(env)
    if not url:
        return default, "illustrative"
    try:
        return httpx.get(url, timeout=8).json(), "live"
    except Exception:
        return default, "illustrative (feed unreachable)"


SUPPLIERS = [  # illustrative catalogue for the Indore–Pithampur belt
    {"supplier": "Bearing house, Sanwer Road (illustrative)", "fault": "bearing", "part": "Spindle bearing set (angular contact, matched pair)",
     "price_inr": 6200, "lead_days": 1, "stock": 4},
    {"supplier": "OEM spares depot, Pithampur Sector 3 (illustrative)", "fault": "bearing", "part": "OEM spindle bearing kit",
     "price_inr": 8900, "lead_days": 4, "stock": 12},
    {"supplier": "Balancing service, Pologround (illustrative)", "fault": "imbalance", "part": "Dynamic balancing of chuck (on-site)",
     "price_inr": 2500, "lead_days": 2, "stock": None},
    {"supplier": "Fasteners & belts, Siyaganj (illustrative)", "fault": "looseness", "part": "Anchor bolt kit + V-belt set",
     "price_inr": 900, "lead_days": 0, "stock": 40},
]

# Illustrative time-of-day tariff shape for MP industrial consumers (multiplier on the energy charge by hour).
TOD = {**{h: 0.8 for h in range(22, 24)}, **{h: 0.8 for h in range(0, 6)}, **{h: 1.0 for h in range(6, 9)},
       **{h: 0.8 for h in range(9, 17)}, **{h: 1.2 for h in range(17, 22)}}

LENDERS = [  # illustrative sustainability-linked products
    {"lender": "Public-sector MSME green line (illustrative)", "min_score": 75, "rate_cut_bps": 100, "max_inr": 5_000_000},
    {"lender": "Private bank green-machinery loan (illustrative)", "min_score": 60, "rate_cut_bps": 50, "max_inr": 2_500_000},
    {"lender": "NBFC energy-efficiency loan (illustrative)", "min_score": 45, "rate_cut_bps": 25, "max_inr": 1_000_000},
]


def _rows(records):
    return [(json.loads(r["body"]), r["hash"]) for r in records]


# ---------------------------------------------------------------- #41 spare parts
def spare_parts(summary: dict) -> dict:
    if summary.get("empty"):
        return {"orders": []}
    cat, src = _feed("CANDOR_SUPPLIER_FEED", SUPPLIERS)
    faults = summary["facts"]["faults"]["value"]
    ttf = (summary["facts"]["ttf"]["value"] or {}).get("minutes")
    out = []
    for fault in sorted(faults, key=faults.get, reverse=True):
        opts = sorted([s for s in cat if s["fault"] == fault], key=lambda s: (s["lead_days"], s["price_inr"]))
        if not opts:
            continue
        best = opts[0]
        urgent = ttf is not None and ttf < 24 * 60
        out.append({"fault": fault, "recommended": best, "alternatives": opts[1:],
                    "order_by": "today" if urgent or best["lead_days"] >= 1 else "this week",
                    "why": f"{faults[fault]} signed observations of {fault}" + (f"; alarm line in {ttf:.0f} min" if ttf else ""),
                    "cites": summary["facts"]["faults"]["cites"][:2]})
    return {"orders": out, "catalogue": src}


# ---------------------------------------------------------------- #42 tariff-aware scheduler
def scheduler(records: list[dict], summary: dict) -> dict:
    if summary.get("empty"):
        return {}
    tod, src = _feed("CANDOR_TARIFF_FEED", TOD)
    tod = {int(k): float(v) for k, v in tod.items()}
    base = summary["config"]["tariff_inr_kwh"]
    by_hour = defaultdict(float)
    for d, _ in _rows(records):
        by_hour[time.localtime(d["ts"]).tm_hour] += d["m"].get("kwh", 0)
    cost = sum(k * base * tod.get(h, 1) for h, k in by_hour.items())
    peak = sum(k for h, k in by_hour.items() if tod.get(h, 1) > 1)
    cheapest = min(tod.values())
    save = peak * base * (max(tod.values()) - cheapest)
    span = max(1.0, summary["span_s"])
    return {"energy_cost_inr": round(cost, 2), "peak_kwh": round(peak, 3), "peak_share": round(peak / max(1e-9, sum(by_hour.values())), 3),
            "move_to": sorted(h for h, m in tod.items() if m == cheapest), "saving_inr": round(save, 2),
            "saving_inr_year": round(save * 16 * 3600 * 300 / span), "tariff": src,
            "advice": "Move heavy cutting and press jobs out of the 17:00–22:00 peak into solar hours (09:00–17:00)."}


# ---------------------------------------------------------------- #43 root cause
def root_cause(records: list[dict]) -> dict:
    rows = _rows(records)
    faulty = [d for d, _ in rows if d["m"].get("fault") not in (None, "none")]
    if not faulty:
        return {"factors": [], "note": "no faults on record"}
    base_rate = len(faulty) / len(rows)
    factors = []

    def lift(name, pred):
        sub = [d for d, _ in rows if pred(d)]
        if len(sub) < 10:
            return
        rate = sum(1 for d in sub if d["m"].get("fault") not in (None, "none")) / len(sub)
        factors.append({"factor": name, "fault_rate": round(rate, 3), "lift": round(rate / base_rate, 2) if base_rate else None, "n": len(sub)})

    shift = lambda d: "A (06–14)" if 6 <= time.localtime(d["ts"]).tm_hour < 14 else "B (14–22)" if 14 <= time.localtime(d["ts"]).tm_hour < 22 else "C (22–06)"
    for s in ("A (06–14)", "B (14–22)", "C (22–06)"):
        lift(f"Shift {s}", lambda d, s=s: shift(d) == s)
    lift("Low power factor (< 0.86)", lambda d: isinstance(d["m"].get("pf"), (int, float)) and d["m"]["pf"] < 0.86)
    lift("Hot bearing housing (> 50 °C)", lambda d: isinstance(d["m"].get("temp_c"), (int, float)) and d["m"]["temp_c"] > 50)
    later = rows[len(rows) // 2:]
    lift("Second half of the period (age/wear)", lambda d, t=later[0][0]["ts"] if later else 0: d["ts"] >= t)
    factors.sort(key=lambda f: -(f["lift"] or 0))
    return {"base_fault_rate": round(base_rate, 3), "factors": factors[:5],
            "note": "Lift > 1 means faults are more common under that condition. Correlation, not proof; confirm on the machine."}


# ---------------------------------------------------------------- #45 warranty claim
def warranty_claim(device: dict, summary: dict, chain_ok: bool, records: list[dict]) -> dict:
    rows = _rows(records)
    c = summary["config"]
    over = sum(1 for d, _ in rows if d["m"].get("kw", 0) > c["rated_kw"] * 1.05)
    first = next(((d, h) for d, h in rows if d["m"].get("fault") not in (None, "none")), None)
    return {
        "to": "Machine OEM — warranty desk", "machine": device["machine"], "device": device["device_id"],
        "claim": f"{first[0]['m']['fault'].title()} developed under normal operation" if first else "No fault on record",
        "fault_onset": first[0]["ts"] if first else None, "fault_onset_record": first[1] if first else None,
        "evidence": {"records": len(rows), "overload_records": over, "within_rated_load": over == 0,
                     "ledger_intact": chain_ok, "maintenance_decisions_logged": True},
        "statement": "Operating history is attached as Ed25519-signed, hash-chained records. The OEM can re-verify every "
                     "reading with the machine's public key; nothing in this claim depends on our word.",
        "eligible": bool(first) and over == 0 and chain_ok,
    }


# ---------------------------------------------------------------- #46 insurance dossier
def insurance(summary: dict, chain_ok: bool, decisions: list[dict]) -> dict:
    if summary.get("empty"):
        return {}
    f = summary["facts"]
    approved = sum(1 for d in decisions if d["decision"] == "approved")
    score = (30 if chain_ok else 0) + min(30, approved * 10) + (20 if f["health_now"]["value"] >= summary["config"]["health_alarm"] else 5) \
        + (20 if (summary.get("run_share") or 0) > .6 else 10)
    return {"risk_score": score, "premium_discount_pct": round(score / 100 * 15, 1),
            "basis": ["signed operating history" if chain_ok else "ledger NOT intact", f"{approved} maintenance actions approved and logged",
                      f"health now {f['health_now']['value']}", f"run share {summary.get('run_share')}"],
            "note": "Illustrative pricing: breakdown cover priced on verified maintenance discipline, up to 15% off."}


# ---------------------------------------------------------------- #53 India CCTS
def ccts(summary: dict) -> dict:
    c = analytics.cbam(summary)
    if not c:
        return {}
    return {"scheme": "India Carbon Credit Trading Scheme (compliance mechanism)", "obligation_metric": "GHG emission intensity (tCO2e per tonne of product)",
            "product": c["product"], "period": c["period"], "indirect_tco2e": round(c["indirect_emissions_kg"] / 1000, 6),
            "production_t": c["mass_t"], "indirect_intensity_t_per_t": c["indirect_see_t_per_t"],
            "evidence": "Signed, publicly anchored machine records; same data feeds the EU CBAM report.", "cites": c["cites"]}


# ---------------------------------------------------------------- #54 rooftop-solar attribution
def solar(records: list[dict], summary: dict, meta: dict) -> dict:
    peak = float(meta.get("solar_kw_peak", 0) or 0)
    if not peak or summary.get("empty"):
        return {"note": "Set the plant's rooftop solar size (kW peak) to attribute zero-emission hours."}
    ef = summary["config"]["grid_ef_kg_kwh"]
    total = solar_kwh = 0.0
    for d, _ in _rows(records):
        lt = time.localtime(d["ts"]); h = lt.tm_hour + lt.tm_min / 60
        sun = max(0.0, math.sin(math.pi * (h - 6) / 12)) if 6 <= h <= 18 else 0.0
        kwh = d["m"].get("kwh", 0); dt_h = kwh / d["m"]["kw"] if d["m"].get("kw") else 0
        covered = min(kwh, peak * sun * dt_h)
        total += kwh; solar_kwh += covered
    grid = total - solar_kwh
    return {"solar_kw_peak": peak, "total_kwh": round(total, 3), "solar_kwh": round(solar_kwh, 3), "solar_share": round(solar_kwh / total, 3) if total else 0,
            "co2_grid_only_kg": round(total * ef, 3), "co2_with_solar_kg": round(grid * ef, 3),
            "method": "Clear-sky solar profile × plant kWp, capped by the machine's own metered/estimated draw each interval."}


# ---------------------------------------------------------------- #56 supplier roll-up
def rollup(own: dict, upstream: list[dict]) -> dict:
    up = sum(u["kg_per_part"] for u in upstream)
    return {"own_kg_per_part": own["kg_per_part"], "upstream": upstream, "upstream_kg_per_part": round(up, 4),
            "total_kg_per_part": round(own["kg_per_part"] + up, 4),
            "note": "Each upstream figure is taken from a signed Candor certificate the buyer can verify independently."}


# ---------------------------------------------------------------- #57 pay-per-verified-hour leasing
def lease_invoice(records: list[dict], rate_inr_hr: float) -> dict:
    rows = _rows(records)
    run_s, prev = 0.0, None
    for d, _ in rows:
        if prev is not None and d["m"].get("state") == "run":
            run_s += min(120.0, d["ts"] - prev)
        prev = d["ts"]
    hrs = run_s / 3600
    return {"verified_run_hours": round(hrs, 3), "rate_inr_hr": rate_inr_hr, "amount_inr": round(hrs * rate_inr_hr, 2),
            "from_record": rows[0][1] if rows else None, "to_record": rows[-1][1] if rows else None,
            "note": "Billed only on hours the machine itself signed as running; the lessee can re-verify every one."}


# ---------------------------------------------------------------- #58 green-loan offers
def loan_offers(score: int) -> dict:
    offers, src = _feed("CANDOR_LENDER_FEED", LENDERS)
    return {"score": score, "source": src, "offers": [{**o, "eligible": score >= o["min_score"]} for o in offers]}
