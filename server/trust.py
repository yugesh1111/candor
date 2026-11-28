"""Candor Trust & Machine Doctor (wave 7).

Fifteen features that turn the signed record into decisions, for the owner and for the buyer:

  owner  (Machine Doctor)  1 part wear map · 2 fault history & proneness · 3 restart / repair cost · 4 market replacements
                           5 upgrade ROI · 15 breakdown what-if
  buyer  (Supplier Room)   6 credibility score · 7 commitment ledger (meetings & managers) · 8 operational financial health
                           9 order delivery risk · 10 the live room · 11 camera witness · 14 supplier comparison
  both                     12 Candor Mini (server/mini.py) · 13 who-benefits map (web/impact.html)

Everything is computed from signed records. The Factory Twin's supplier ("Indore Components", fictional) gets a signed
22-month operations history (orders, deliveries, meetings and commitments, faults, repairs, monthly figures), seeded
deterministically and labelled synthetic. Prices, lead times and upgrade catalogues are illustrative and labelled so.
Figures a factory declares (invoices, receivables, cash buffer) are labelled *declared*; everything else is measured or
computed from measured records, and each number carries the record hashes it came from.
"""
from __future__ import annotations

import json
import math
import random
from datetime import datetime, timedelta

from . import twin

FACTORY = twin.FACTORY
HIST = "twin-history"
TODAY = twin.SHIFT_DATE                      # the replayed shift day (Mon 23 Nov 2026, IST)
IST = twin.IST
SUPPLIER = {"name": "Indore Components", "city": "Sanwer Road, Indore", "fictional": True,
            "product": "Machined cast-iron flanges (CN 7307 11)", "machines": ["CNC-01", "CNC-02"]}
MANAGERS = {"rp": ("R. Patel", "Plant manager"), "sv": ("S. Verma", "Quality head"),
            "ak": ("A. Khan", "Maintenance lead"), "mj": ("M. Joshi", "Sales & delivery")}
BUYERS = ["Rhein Fittings GmbH (fictional)", "Nordflansch AB (fictional)", "Lyon Hydraulique SA (fictional)"]

# ---------------------------------------------------------------- reference data (illustrative, labelled)
COMPONENTS = {  # life in run-hours (typical for small CNC turning/milling centres; illustrative)
    "tool_insert":     {"name": "Cutting tool insert", "life_h": None, "critical": True, "repair_h": 0.5},
    "spindle_bearing": {"name": "Spindle bearing set", "life_h": 7000, "critical": True, "repair_h": 10},
    "spindle_motor":   {"name": "Spindle motor", "life_h": 30000, "critical": True, "repair_h": 14},
    "ball_screw":      {"name": "X-axis ball screw", "life_h": 20000, "critical": False, "repair_h": 8},
    "coolant_pump":    {"name": "Coolant pump", "life_h": 8000, "critical": False, "repair_h": 3},
    "way_lube":        {"name": "Way lubrication unit", "life_h": 6000, "critical": False, "repair_h": 2},
    "drive_belt":      {"name": "Spindle drive belt", "life_h": 4000, "critical": False, "repair_h": 1.5},
}
VB_LIMIT_MM = 0.6           # ISO 3685 tool-life criterion VB_Bmax = 0.6 mm (the NASA data measures flank wear VB)
FITTER_INR_H = 450          # illustrative Indore fitter rate
CAP_SHARE = 0.30            # share of the two CNCs booked for these open orders (the rest is other customers' work)
WORK_H_PER_DAY = 16         # two shifts
CLUSTER_MEDIAN_FAILS_YR = {"spindle_bearing": 0.6, "spindle_motor": 0.1, "ball_screw": 0.15, "coolant_pump": 0.5,
                           "way_lube": 0.4, "drive_belt": 0.7, "tool_insert": 0.0}   # illustrative cluster benchmark

MARKET = {  # tier, description, price ₹, lead days, warranty months, expected life relative to OEM
    "spindle_bearing": [("OEM", "OEM spindle bearing kit (matched pair)", 18500, 6, 12, 1.0),
                        ("Equivalent", "P4-class angular-contact matched pair, equivalent spec", 9800, 1, 12, 0.95),
                        ("Reconditioned", "Reground & re-certified bearing pair", 6200, 2, 6, 0.6)],
    "tool_insert":     [("OEM", "OEM carbide insert, coated (box of 10)", 4200, 0, 0, 1.0),
                        ("Equivalent", "ISO-equivalent coated carbide insert (box of 10)", 2600, 0, 0, 0.92),
                        ("Reground", "Reground inserts, in-house (10)", 900, 1, 0, 0.55)],
    "spindle_motor":   [("OEM", "OEM spindle motor, 7.5 kW", 145000, 14, 18, 1.0),
                        ("Equivalent", "IE3 premium-efficiency 7.5 kW motor, same frame", 78000, 4, 18, 1.0),
                        ("Rewound", "Rewinding of existing motor", 21000, 3, 6, 0.7)],
    "ball_screw":      [("OEM", "OEM ground ball screw assembly", 62000, 15, 12, 1.0),
                        ("Equivalent", "C5 ground ball screw, equivalent lead", 34000, 5, 12, 0.9),
                        ("Reconditioned", "Re-balled & reground existing screw", 14000, 4, 6, 0.6)],
    "coolant_pump":    [("OEM", "OEM coolant pump 0.37 kW", 9800, 5, 12, 1.0),
                        ("Equivalent", "Vertical immersion pump 0.37 kW", 5200, 1, 12, 0.9),
                        ("Rebuilt", "Seal & impeller rebuild", 1800, 1, 3, 0.8)],
    "way_lube":        [("OEM", "OEM centralised lube unit", 16000, 7, 12, 1.0),
                        ("Equivalent", "Programmable 2 L auto-lube unit", 7400, 2, 12, 0.95),
                        ("Repair", "Pump cartridge + metering valves", 2400, 1, 3, 0.8)],
    "drive_belt":      [("OEM", "OEM poly-V belt", 2400, 3, 6, 1.0),
                        ("Equivalent", "Poly-V belt, same profile", 1100, 0, 6, 0.95),
                        ("Repair", "Re-tension only", 0, 0, 0, 0.3)],
}
UPGRADES = [  # id, what, capex ₹, effect; savings are computed from metered energy
    ("vfd_coolant", "Variable-frequency drive on the coolant pumps", 28000, "pump energy −30%"),
    ("ie3_motor", "IE3 premium-efficiency spindle motors (at next motor event)", 78000, "spindle energy −4%"),
    ("apfc", "Automatic power-factor correction panel", 65000, "power factor 0.80 → 0.97, avoids the PF penalty"),
    ("autolube", "Programmable auto-lube on both CNCs", 14800, "way & ball-screw wear −30%"),
    ("idle_cut", "Auto-standby of spindle & coolant when idle > 3 min", 6000, "idle energy −60%"),
]
TARIFF = 8.4               # ₹/kWh (illustrative MP industrial energy charge)
GRID_EF = 0.716            # kg CO2e/kWh, same factor the passports use (EF-GRID-IN@2024.1)


def _key_pub():
    return twin._pub(twin._key(HIST))


def _ts(d: datetime) -> float:
    return d.timestamp()


def _day(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d").replace(hour=10, tzinfo=IST)


def _months():
    out, d = [], datetime(2025, 1, 1, tzinfo=IST)
    while d < datetime(2026, 11, 1, tzinfo=IST):
        out.append(d)
        d = (d + timedelta(days=32)).replace(day=1)
    return out


# ---------------------------------------------------------------- the signed operations history (synthetic, labelled)
def seed_history(ledger) -> int:
    """22 months of orders, deliveries, meetings, commitments, faults, repairs and monthly figures for the Twin's
    supplier, signed by the factory's operations log key. Deterministic: same seed, same history, same hashes."""
    ledger.register(HIST, _key_pub(), "Operations log (orders, meetings, repairs)", "gateway",
                    {"factory": FACTORY, "role": "history", "twin": True, "synthetic": True})
    W = twin.Writer(ledger, HIST)
    R = random.Random(2036)
    ev: list[tuple[float, dict]] = []
    add = lambda d, m: ev.append((_ts(d), {"synthetic": True, **m}))

    # assets: component run-hours at the start of the history (from the maintenance register)
    for mach, hours in (("CNC-01", {"spindle_bearing": 2100, "spindle_motor": 10200, "ball_screw": 8100, "coolant_pump": 4100,
                                    "way_lube": 3900, "drive_belt": 1300}),
                        ("CNC-02", {"spindle_bearing": 1500, "spindle_motor": 7400, "ball_screw": 5600, "coolant_pump": 2500,
                                    "way_lube": 1700, "drive_belt": 900})):
        add(datetime(2025, 1, 1, 8, tzinfo=IST), {"type": "asset", "machine": mach, "model": "2-axis CNC turning centre",
                                                 "commissioned": "2019-06" if mach == "CNC-01" else "2021-02", "component_hours": hours})

    # faults and repairs: CNC-01's spindle bearing is the chronic weak point; the rest are ordinary events
    FAULTS = [("2025-03-18", "CNC-01", "spindle_bearing", "spindle noise, vibration alarm", 22, "Equivalent"),
              ("2025-06-04", "CNC-02", "drive_belt", "belt slip under load", 3, "Equivalent"),
              ("2025-08-21", "CNC-01", "coolant_pump", "coolant flow low", 6, "Rebuilt"),
              ("2025-10-09", "CNC-01", "drive_belt", "belt squeal, slip", 2, "Equivalent"),
              ("2025-12-15", "CNC-01", "spindle_bearing", "bearing overheating, chatter marks", 30, "Reconditioned"),
              ("2026-02-11", "CNC-02", "coolant_pump", "pump seal leak", 5, "Rebuilt"),
              ("2026-04-27", "CNC-01", "way_lube", "lube pressure alarm", 4, "Repair"),
              ("2026-06-30", "CNC-01", "spindle_bearing", "spindle vibration, surface finish out of spec", 36, "Reconditioned"),
              ("2026-09-14", "CNC-01", "drive_belt", "belt wear", 2, "Equivalent"),
              ("2026-10-22", "CNC-02", "way_lube", "metering valve blocked", 3, "Repair")]
    PLANNED = [("2025-11-08", "CNC-02", "spindle_bearing", "OEM"), ("2026-05-16", "CNC-02", "drive_belt", "Equivalent")]
    for d, mach, comp, tier in PLANNED:   # planned replacements in the Sunday window (no fault, no lost production)
        opt = next(o for o in MARKET[comp] if o[0] == tier)
        add(_day(d), {"type": "repair", "machine": mach, "component": comp, "action": "replaced", "planned": True, "option": tier, "part": opt[1],
                      "parts_inr": opt[2], "labour_inr": round(COMPONENTS[comp]["repair_h"] * FITTER_INR_H), "by": "A. Khan (maintenance)"})
    for d, mach, comp, sym, down_h, tier in FAULTS:
        opt = next(o for o in MARKET[comp] if o[0] == tier)
        add(_day(d), {"type": "fault", "machine": mach, "component": comp, "symptom": sym, "downtime_h": down_h,
                      "severity": "major" if down_h >= 20 else "minor"})
        add(_day(d) + timedelta(hours=down_h), {"type": "repair", "machine": mach, "component": comp, "action": "replaced" if opt[2] else "adjusted",
                                                "option": tier, "part": opt[1], "parts_inr": opt[2],
                                                "labour_inr": round(COMPONENTS[comp]["repair_h"] * FITTER_INR_H), "by": "A. Khan (maintenance)"})

    # orders and deliveries
    oid = 0
    orders = []
    for m in [mo for mo in _months() if mo < datetime(2026, 10, 1, tzinfo=IST)]:
        for k in range(1 if R.random() < 0.55 else 2):
            oid += 1
            buyer = BUYERS[(oid + k) % 3]
            qty = R.choice([600, 800, 1000, 1200, 1500, 2000])
            placed = m + timedelta(days=R.randint(1, 20))
            due = placed + timedelta(days=R.choice([30, 35, 42]))
            code = {"Rhein": "RF", "Nordf": "NF", "Lyon ": "LH"}[buyer[:5]] + f"-{placed:%y%m}{k}"
            price = R.choice([395, 410, 425, 440])
            orders.append((code, buyer, qty, placed, due, price))
            add(placed, {"type": "order", "order": code, "buyer": buyer, "qty": qty, "unit_inr": price, "due": f"{due:%Y-%m-%d}",
                         "product": "Machined cast-iron flange"})
    bearing_out = {(_day(d)).strftime("%Y-%m") for d, mach, comp, *_ in FAULTS if comp == "spindle_bearing"}
    for code, buyer, qty, placed, due, price in orders:
        if due >= TODAY:
            continue
        late_p = 0.45 if due.strftime("%Y-%m") in bearing_out or (due - timedelta(days=20)).strftime("%Y-%m") in bearing_out else 0.08
        late = R.random() < late_p
        when = due + timedelta(days=R.randint(2, 9)) if late else due - timedelta(days=R.randint(0, 6))
        delivered = qty if R.random() > 0.12 else int(qty * R.uniform(0.93, 0.99))
        scrap = round(R.uniform(1.6, 3.4) + (1.6 if late else 0), 2)
        add(when, {"type": "delivery", "order": code, "buyer": buyer, "qty": delivered, "scrap_pct": scrap,
                   "complaint": R.random() < (0.25 if late else 0.04)})

    # the open orders, and the part already delivered before the replayed shift
    add(_day("2026-11-02"), {"type": "order", "order": "RF-2611", "buyer": BUYERS[0], "qty": 1200, "unit_inr": 425, "due": "2026-12-12",
                             "product": "Machined cast-iron flange", "work_orders": ["WO-1101", "WO-1102", "WO-1103"]})
    add(_day("2026-11-16"), {"type": "delivery", "order": "RF-2611", "buyer": BUYERS[0], "qty": 400, "scrap_pct": 2.1, "complaint": False, "partial": True})
    add(_day("2026-11-12"), {"type": "order", "order": "NF-2612", "buyer": BUYERS[1], "qty": 1600, "unit_inr": 410, "due": "2026-12-01",
                             "product": "Machined cast-iron flange"})

    # meetings with buyers, and the commitments managers made in them (checked automatically against later evidence)
    first = lambda buyer, after: next((o for o in orders if o[1] == buyer and o[3] >= after), orders[0])
    MEET = [("2025-03-05", BUYERS[0], "rp", [("rp", "reporting", {"from": "2025-03", "to": "2026-10"}, "Share signed monthly energy and output figures every month"),
                                              ("mj", "delivery", {"order": first(BUYERS[0], _day("2025-03-05"))[0]}, "Deliver the next Rhein order in full, on time"),
                                              ("sv", "scrap", {"max_pct": 3.0, "from": "2025-03-05", "to": "2025-06-30"}, "Keep scrap below 3% through June")]),
            ("2025-07-10", BUYERS[1], "rp", [("ak", "maintenance", {"machine": "CNC-01", "component": "spindle_bearing", "by": "2025-09-30"},
                                              "Replace CNC-01 spindle bearing before the September peak"),
                                             ("mj", "delivery", {"order": first(BUYERS[1], _day("2025-07-10"))[0]}, "Deliver the next Nordflansch order on time")]),
            ("2025-11-18", BUYERS[2], "sv", [("sv", "scrap", {"max_pct": 3.0, "from": "2025-11-18", "to": "2026-02-28"}, "Scrap under 3% this winter"),
                                             ("mj", "delivery", {"order": first(BUYERS[2], _day("2025-11-18"))[0]}, "Deliver the next Lyon order on time")]),
            ("2026-03-12", BUYERS[0], "rp", [("ak", "maintenance", {"machine": "CNC-01", "component": "way_lube", "by": "2026-05-31"},
                                              "Service the CNC-01 lube system before summer"),
                                             ("sv", "scrap", {"max_pct": 3.2, "from": "2026-03-12", "to": "2026-06-30"}, "Scrap under 3.2% for Q2")]),
            ("2026-07-08", BUYERS[1], "mj", [("mj", "delivery", {"order": first(BUYERS[1], _day("2026-07-08"))[0]}, "Deliver the next Nordflansch order on time"),
                                             ("ak", "maintenance", {"machine": "CNC-01", "component": "spindle_bearing", "by": "2026-08-31"},
                                              "Fit a new (not reconditioned) spindle bearing on CNC-01 by August")]),
            ("2026-11-10", BUYERS[0], "rp", [("ak", "inspection", {"machine": "CNC-01"},
                                              "Inspect the CNC-01 tool after any abnormal-condition alert, before the next batch starts"),
                                             ("rp", "energy", {"max_kwh_per_good": 0.15}, "Keep machining energy below 0.15 kWh per good flange"),
                                             ("sv", "calibration", {"sensor": "ACC-02", "by": "2026-12-31"}, "Keep the CNC-02 accelerometer calibration valid to year-end"),
                                             ("mj", "delivery", {"order": "RF-2611"}, "Deliver PO RF-2611 (1,200 flanges) in full by 12 Dec")])]
    cid = 0
    for d, buyer, chair, items in MEET:
        cs = []
        for who, kind, params, text in items:
            cid += 1
            cs.append({"id": f"C-{cid:02d}", "manager": who, "kind": kind, "text": text, **params})
        add(_day(d), {"type": "meeting", "buyer": buyer, "chair": chair, "attendees": [MANAGERS[chair][0], buyer.split(" (")[0] + " sourcing team"],
                      "commitments": cs})

    # monthly figures: machine run-hours (signed counters), factory energy (meter), invoices & receivables (declared)
    for m in _months():
        for mach, base in (("CNC-01", 318), ("CNC-02", 284)):
            out = sum(f[4] for f in FAULTS if f[1] == mach and f[0][:7] == f"{m:%Y-%m}")
            add(m + timedelta(days=27), {"type": "month", "scope": "machine", "machine": mach, "month": f"{m:%Y-%m}",
                                         "run_h": round(base + R.uniform(-22, 24) - out, 1), "available_h": 416})
        kwh = round(R.uniform(16800, 19600))
        add(m + timedelta(days=28), {"type": "month", "scope": "factory", "month": f"{m:%Y-%m}", "energy_kwh": kwh, "energy_inr": round(kwh * TARIFF),
                                     "invoiced_inr": round(R.uniform(3.6e6, 4.4e6) * (1 + 0.012 * _months().index(m))),
                                     "receivable_days": R.randint(48, 66), "cash_buffer_months": round(R.uniform(1.8, 2.6), 1),
                                     "declared": ["invoiced_inr", "receivable_days", "cash_buffer_months"]})
    ev.sort(key=lambda x: x[0])
    for ts, m in ev:
        W.emit(ts, m)
    return len(ev)


# ---------------------------------------------------------------- reading the record
def _hist(ledger) -> list[dict]:
    out = []
    for r in ledger.records(HIST, limit=10000):
        out.append({"ts": r["ts"], "hash": r["hash"], "m": json.loads(r["body"])["m"]})
    return out


def _of(rows, t, **kw):
    return [r for r in rows if r["m"]["type"] == t and all(r["m"].get(k) == v for k, v in kw.items())]


def _date(ts: float) -> str:
    return datetime.fromtimestamp(ts, IST).strftime("%Y-%m-%d")


def _twin(ledger):
    return twin._all(ledger)


def _batches(ledger):
    """Batch statuses re-verify every signature, so compute them once per ledger state."""
    return cached("batches", twin.batches, ledger)


def _samples(ev, machine):
    return [e for e in ev if e["m"]["type"] == "machine.sample" and e["m"]["machine"] == machine]


def _run_h_today(ev, machine) -> float:
    s = _samples(ev, machine)
    return len(s) * 6 / 3600 * 25          # each sample summarises one steady-cutting window (≈150 s of cutting)


def _run_rate(rows, machine) -> float:
    ms = [r["m"]["run_h"] for r in _of(rows, "month", scope="machine", machine=machine)][-3:]
    return (sum(ms) / len(ms) / 26) if ms else 12.0     # run-hours per working day


# ---------------------------------------------------------------- 1. part wear map
def wear(ledger, machine: str, rows=None, ev=None) -> list[dict]:
    rows = rows if rows is not None else _hist(ledger)
    ev = ev if ev is not None else _twin(ledger)
    asset = _of(rows, "asset", machine=machine)[0]
    months = _of(rows, "month", scope="machine", machine=machine)
    s = _samples(ev, machine)
    base = s[:8] or s
    last = s[-8:] or s
    mean = lambda xs, k: sum(x["m"]["f"][k] for x in xs) / max(1, len(xs))
    kurt_ratio = (mean(last, "kurt") / mean(base, "kurt")) if s else 1.0
    cur_ratio = (mean(last, "cur_rms") / mean(base, "cur_rms")) if s else 1.0
    rate = _run_rate(rows, machine)
    out = []
    for comp, spec in COMPONENTS.items():
        cites, basis_extra = [], ""
        if comp == "tool_insert":
            vb = max((x["m"].get("vb_truth") or 0) for x in s) if s else 0
            vbs = [x["m"].get("vb_truth") or 0 for x in s]
            per_h = max(1e-4, (vbs[-1] - vbs[0]) / max(0.1, _run_h_today(ev, machine))) if len(vbs) > 1 else 0.05
            pct = 100 * vb / VB_LIMIT_MM
            rem_h = max(0.0, (VB_LIMIT_MM - vb) / per_h)
            basis = f"measured flank wear VB {vb:.2f} mm vs {VB_LIMIT_MM} mm limit (NASA milling data)"
            cites = [s[-1]["hash"]] if s else []
        else:
            reps = [r for r in _of(rows, "repair", machine=machine, component=comp) if r["m"]["parts_inr"]]
            if reps:
                since = reps[-1]["ts"]
                h = sum(mo["m"]["run_h"] for mo in months if mo["ts"] > since)
                life_factor = next(o[5] for o in MARKET[comp] if o[0] == reps[-1]["m"]["option"])
                cites.append(reps[-1]["hash"])
            else:
                h = asset["m"]["component_hours"][comp] + sum(mo["m"]["run_h"] for mo in months)
                life_factor = 1.0
                cites.append(asset["hash"])
            h += _run_h_today(ev, machine)
            stress = 1.0
            if comp == "spindle_bearing":
                stress += 0.8 * max(0.0, kurt_ratio - 1)
            if comp == "spindle_motor":
                stress += 0.15 * max(0.0, cur_ratio - 1)
            life = spec["life_h"] * life_factor
            fails = [f for f in _of(rows, "fault", machine=machine, component=comp)]
            if len(fails) >= 2:   # this machine's own history beats the catalogue: use its observed life between failures
                obs = sum(mo["m"]["run_h"] for mo in months if fails[0]["ts"] < mo["ts"] <= fails[-1]["ts"]) / (len(fails) - 1)
                if obs < life:
                    life = obs
                    basis_extra = f"; this machine's observed life between {COMPONENTS[comp]['name'].lower()} failures ≈ {obs:,.0f} h"
            pct = 100 * h * stress / life
            rem_h = max(0.0, life / stress - h)
            basis = f"{h:,.0f} run-hours since {'last replacement' if reps else 'commissioning'}" + \
                    (f" ({reps[-1]['m']['option'].lower()} part, life ×{life_factor})" if reps else "") + \
                    (f"; vibration kurtosis ×{kurt_ratio:.2f} vs this shift's start" if comp == "spindle_bearing" else "") + \
                    (f"; spindle current ×{cur_ratio:.2f}" if comp == "spindle_motor" else "") + basis_extra
            if s and comp in ("spindle_bearing", "spindle_motor"):
                cites.append(s[-1]["hash"])
        pct = round(min(pct, 130), 1)
        days = round(rem_h / rate, 1) if comp != "tool_insert" else round(rem_h / WORK_H_PER_DAY, 2)
        out.append({"component": comp, "name": spec["name"], "wear_pct": pct, "remaining_h": round(rem_h, 1), "remaining_days": days,
                    "critical": spec["critical"], "risk": "replace now" if pct >= 90 else "plan replacement" if pct >= 70 else "healthy",
                    "basis": basis, "cites": cites})
    return sorted(out, key=lambda c: -c["wear_pct"])


# ---------------------------------------------------------------- 2. fault history & proneness
def history(ledger, machine: str, rows=None, ev=None) -> dict:
    rows = rows if rows is not None else _hist(ledger)
    ev = ev if ev is not None else _twin(ledger)
    faults = _of(rows, "fault", machine=machine)
    run_h = sum(mo["m"]["run_h"] for mo in _of(rows, "month", scope="machine", machine=machine))
    months = sorted({mo["m"]["month"] for mo in _of(rows, "month", scope="machine", machine=machine)})
    span_y = max(1e-6, len(months) / 12)
    recent_cut = _ts(TODAY - timedelta(days=183))
    comps = []
    for comp in COMPONENTS:
        f = [x for x in faults if x["m"]["component"] == comp]
        rate = len(f) / span_y
        recent = sum(1 for x in f if x["ts"] >= recent_cut)
        older = len(f) - recent
        trend = "worsening" if recent * 2 > older + 0.5 and recent >= 1 and len(f) >= 2 else "steady" if f else "none"
        med = CLUSTER_MEDIAN_FAILS_YR[comp]
        prone = min(100, round(35 * rate / max(med, 0.15) + (20 if trend == "worsening" else 0) + 4 * sum(x["m"]["downtime_h"] for x in f) / 24))
        comps.append({"component": comp, "name": COMPONENTS[comp]["name"], "failures": len(f), "per_year": round(rate, 2),
                      "cluster_median_per_year": med, "downtime_h": sum(x["m"]["downtime_h"] for x in f),
                      "mtbf_h": round(run_h / len(f)) if f else None, "trend": trend, "proneness": prone,
                      "events": [{"date": _date(x["ts"]), "symptom": x["m"]["symptom"], "downtime_h": x["m"]["downtime_h"], "hash": x["hash"]} for x in f]})
    alerts = [e for e in ev if e["m"]["type"] == "maintenance.ack" and e["m"].get("machine") == machine]
    timeline = [{"month": mo, "faults": [{"component": x["m"]["component"], "downtime_h": x["m"]["downtime_h"]}
                                          for x in faults if _date(x["ts"])[:7] == mo]} for mo in months]
    total_down = sum(x["m"]["downtime_h"] for x in faults)
    machine_prone = min(100, round(sum(c["proneness"] * (2 if COMPONENTS[c["component"]]["critical"] else 1) for c in comps) /
                                   sum(2 if COMPONENTS[c] ["critical"] else 1 for c in COMPONENTS)) * 2)
    return {"machine": machine, "months": len(months), "faults": len(faults), "downtime_h": total_down, "run_h": round(run_h),
            "abnormal_alerts_today": len(alerts), "proneness": machine_prone, "components": sorted(comps, key=lambda c: -c["proneness"]),
            "timeline": timeline, "basis": "signed fault & repair records (synthetic 22-month history) + today's signed alerts",
            "cites": [x["hash"] for x in faults][-6:] + [a["hash"] for a in alerts]}


# ---------------------------------------------------------------- 3 & 4. restart cost and market options
def _economics(ledger, ev=None) -> dict:
    ev = ev if ev is not None else _twin(ledger)
    good = sum(e["m"]["good"] for e in ev if e["m"]["type"] == "batch.output")
    hours = 0.0
    for b in twin.BATCHES:
        hours += (twin._ts(b[4]) - twin._ts(b[3])) / 3600
    per_h = good / max(hours, 1e-6)
    unit = 425                                     # RF-2611 unit price (signed order)
    material = 2.4 * 95                            # ~2.4 kg grey-iron blank × ₹95/kg (illustrative)
    energy = 0.17 * TARIFF
    contrib = unit - material - energy - 60        # 60 ₹/part direct labour & consumables (illustrative)
    return {"good_per_h": round(per_h, 1), "unit_inr": unit, "contribution_per_part_inr": round(contrib),
            "downtime_inr_per_h": round(per_h * contrib), "basis": "signed batch output rate × signed order price; costs illustrative"}


def options(comp: str, urgent: bool = False) -> dict:
    opts = [{"tier": t, "part": p, "price_inr": price, "lead_days": lead, "warranty_months": w, "life_factor": lf,
             "cost_per_life_inr": round(price / max(lf, 0.05))} for t, p, price, lead, w, lf in MARKET[comp]]
    oem = opts[0]
    feasible = [o for o in opts if not urgent or o["lead_days"] <= 2] or opts
    best = min(feasible, key=lambda o: (o["cost_per_life_inr"], o["lead_days"]))
    for o in opts:
        o["saves_vs_oem_inr"] = oem["price_inr"] - o["price_inr"]
        o["recommended"] = o is best
    why = (f"{best['tier']}: ₹{best['price_inr']:,} vs ₹{oem['price_inr']:,} OEM ({round(100 * (1 - best['price_inr'] / max(oem['price_inr'], 1)))}% cheaper) "
           f"for {round(best['life_factor'] * 100)}% of OEM life, in {best['lead_days']} day(s)") if best is not oem else "OEM is the best value here"
    return {"component": comp, "name": COMPONENTS[comp]["name"], "options": opts, "recommended": best["tier"], "why": why,
            "catalogue": "illustrative Indore–Pithampur catalogue (swap via a live supplier feed)"}


def restart_cost(ledger, machine: str, comp: str, ev=None) -> dict:
    eco = _economics(ledger, ev)
    spec = COMPONENTS[comp]
    planned = options(comp)
    pb = next(o for o in planned["options"] if o["recommended"])
    urgent = options(comp, urgent=True)
    ub = next(o for o in urgent["options"] if o["recommended"])
    labour = spec["repair_h"] * FITTER_INR_H
    collateral = {"spindle_bearing": (0.3, 60000, "seized bearing scores the spindle shaft"),
                  "spindle_motor": (0.2, 25000, "burnt winding damages the drive"),
                  "ball_screw": (0.2, 18000, "crash damages the nut housing")}.get(comp, (0.0, 0, ""))
    fail_down_h = spec["repair_h"] + ub["lead_days"] * WORK_H_PER_DAY + 4 + collateral[0] * 48   # diagnosis, waiting for the part, likely collateral repair
    run_to_fail = {"parts_inr": round(ub["price_inr"] * 1.2), "labour_inr": round(labour * 1.5),
                   "downtime_h": round(fail_down_h, 1), "downtime_inr": round(fail_down_h * eco["downtime_inr_per_h"]),
                   "collateral_expected_inr": round(collateral[0] * collateral[1]), "part": f"{ub['tier']}: {ub['part']}"}
    run_to_fail["total_inr"] = sum(v for k, v in run_to_fail.items() if k.endswith("_inr"))
    fix_now = {"parts_inr": pb["price_inr"], "labour_inr": round(labour), "downtime_h": spec["repair_h"],
               "downtime_inr": round(spec["repair_h"] * eco["downtime_inr_per_h"] * 0.15),     # planned into the Sunday window
               "collateral_expected_inr": 0, "part": f"{pb['tier']}: {pb['part']}"}
    fix_now["total_inr"] = sum(v for k, v in fix_now.items() if k.endswith("_inr"))
    return {"machine": machine, "component": comp, "name": spec["name"], "fix_now": fix_now, "run_to_failure": run_to_fail,
            "saving_inr": run_to_fail["total_inr"] - fix_now["total_inr"], "economics": eco,
            "collateral_note": collateral[2], "basis": "signed production rate & order price; illustrative parts, labour and collateral figures"}


# ---------------------------------------------------------------- 5. upgrade ROI
def upgrades(ledger, rows=None, ev=None) -> list[dict]:
    rows = rows if rows is not None else _hist(ledger)
    ev = ev if ev is not None else _twin(ledger)
    fac = _of(rows, "month", scope="factory")[-12:]
    kwh_yr = sum(m["m"]["energy_kwh"] for m in fac)
    pf = [e["m"]["pf"] for e in ev if e["m"]["type"] == "meter.reading" and e["m"].get("pf")]
    pf_now = (sum(pf) / len(pf) / 100) if pf else 0.85
    meter_cites = [e["hash"] for e in ev if e["m"]["type"] == "meter.reading"][:2]
    good_yr = _economics(ledger, ev)["good_per_h"] * 2 * 300 * 14
    out = []
    for uid, what, capex, effect in UPGRADES:
        if uid == "vfd_coolant":
            kwh = 2 * 0.37 * 0.7 * 4800 * 0.30
        elif uid == "ie3_motor":
            kwh = 0.04 * 0.55 * kwh_yr
        elif uid == "apfc":
            kwh = 0
        elif uid == "autolube":
            kwh = 0
        else:
            kwh = 0.6 * 0.14 * kwh_yr * 0.35
        inr = kwh * TARIFF
        if uid == "apfc":
            inr = (0.9 - pf_now) * 100 * 0.01 * kwh_yr * TARIFF if pf_now < 0.9 else 0    # 1% surcharge per 0.01 below 0.90 (illustrative)
        if uid == "autolube":
            inr = 0.3 * (34000 / 20000 + 7400 / 6000) * 4200                             # avoided wear on screws & guides
        co2 = kwh * GRID_EF
        verdict = "not needed" if inr <= 0 else "do it now" if capex / inr * 12 <= 6 else "plan" if capex / inr * 12 <= 30 else "at next overhaul"
        if uid == "apfc" and inr <= 0:
            effect = f"not needed: measured power factor {pf_now:.2f} is already above 0.90"
        out.append({"id": uid, "what": what, "capex_inr": capex, "effect": effect, "verdict": verdict, "kwh_saved_yr": round(kwh), "inr_saved_yr": round(inr),
                    "payback_months": round(capex / inr * 12, 1) if inr > 0 else None, "co2_saved_kg_yr": round(co2),
                    "co2_per_good_part_g": round(1000 * co2 / good_yr, 1) if good_yr else 0,
                    "basis": (f"plant power factor {pf_now:.2f} from the signed meter (real UCI data)" if uid == "apfc"
                              else f"{kwh_yr:,} kWh/yr metered; savings factors illustrative"), "cites": meter_cites})
    return sorted(out, key=lambda u: (u["payback_months"] is None, u["payback_months"] or 0))


# ---------------------------------------------------------------- 6–9. buyer-side judgements
def commitments(ledger, rows=None, ev=None) -> dict:
    rows = rows if rows is not None else _hist(ledger)
    ev = ev if ev is not None else _twin(ledger)
    out = []
    deliveries = _of(rows, "delivery")
    orders = {o["m"]["order"]: o for o in _of(rows, "order")}
    batches = {b["batch"]: b for b in _batches(ledger)}
    for meet in _of(rows, "meeting"):
        for c in meet["m"]["commitments"]:
            status, evid, detail = "pending", [], ""
            if c["kind"] == "delivery":
                o = orders.get(c["order"])
                due = _day(o["m"]["due"]) if o else TODAY
                d = [x for x in deliveries if x["m"]["order"] == c["order"]]
                got = sum(x["m"]["qty"] for x in d)
                if o and d and due < TODAY:
                    ok = got >= o["m"]["qty"] * 0.98 and max(x["ts"] for x in d) <= _ts(due + timedelta(hours=14))
                    status = "kept" if ok else "broken"
                    detail = f"{got:,}/{o['m']['qty']:,} delivered, last on {_date(max(x['ts'] for x in d))}, due {o['m']['due']}"
                else:
                    detail = f"due {o['m']['due'] if o else '?'}; {got:,} delivered so far"
                evid = [x["hash"] for x in d][-2:] + ([o["hash"]] if o else [])
            elif c["kind"] == "scrap":
                w = [x for x in deliveries if c["from"] <= _date(x["ts"]) <= c["to"]]
                if _day(c["to"]) < TODAY and w:
                    avg = sum(x["m"]["scrap_pct"] for x in w) / len(w)
                    status = "kept" if avg <= c["max_pct"] else "broken"
                    detail = f"average scrap {avg:.1f}% over {len(w)} deliveries (target ≤ {c['max_pct']}%)"
                    evid = [x["hash"] for x in w][-3:]
            elif c["kind"] == "maintenance":
                reps = [r for r in _of(rows, "repair", machine=c["machine"], component=c["component"])
                        if meet["ts"] <= r["ts"] <= _ts(_day(c["by"]) + timedelta(days=1))]
                if c["component"] == "spindle_bearing" and "new" in c["text"]:
                    reps = [r for r in reps if r["m"]["option"] in ("OEM", "Equivalent")]
                if reps:
                    status, detail, evid = "kept", f"{reps[-1]['m']['option']} part fitted on {_date(reps[-1]['ts'])}", [reps[-1]["hash"]]
                elif _day(c["by"]) < TODAY:
                    later = [r for r in _of(rows, "repair", machine=c["machine"], component=c["component"]) if r["ts"] > meet["ts"]]
                    status = "broken"
                    detail = f"not done by {c['by']}" + (f"; {later[0]['m']['option'].lower()} part fitted on {_date(later[0]['ts'])}" if later else "")
                    evid = [r["hash"] for r in later][:1]
            elif c["kind"] == "inspection":
                acks = [e for e in ev if e["m"]["type"] == "maintenance.ack" and e["m"].get("machine") == c["machine"] and e["ts"] > meet["ts"]]
                broken = []
                for a in acks:
                    nxt = [e for e in ev if e["m"]["type"] == "batch.open" and e["m"].get("machine") == c["machine"] and e["ts"] > a["ts"]]
                    insp = [e for e in ev if e["m"]["type"] in ("tool.change", "inspection") and a["ts"] < e["ts"] < (nxt[0]["ts"] if nxt else 9e12)]
                    if nxt and not insp:
                        broken.append((a, nxt[0]))
                if broken:
                    a, n = broken[0]
                    status, evid = "broken", [a["hash"], n["hash"]]
                    detail = f"alert acknowledged at {twin._hhmm(a['ts'])}, inspection deferred, {n['m']['batch']} started at {twin._hhmm(n['ts'])}"
                elif acks:
                    status, detail = "kept", "every alert was followed by an inspection"
                else:
                    detail = "no alerts yet"
            elif c["kind"] == "reporting":
                ms = _of(rows, "month", scope="factory")
                have = {x["m"]["month"] for x in ms if c["from"] <= x["m"]["month"] <= c["to"]}
                want = {f"{d:%Y-%m}" for d in _months() if c["from"] <= f"{d:%Y-%m}" <= c["to"]}
                status = "kept" if want <= have else "broken"
                detail, evid = f"{len(have)}/{len(want)} monthly reports signed", [x["hash"] for x in ms][-2:]
            elif c["kind"] == "energy":
                over = [b for b in batches.values() if b["good"] and b["kwh"] / b["good"] > c["max_kwh_per_good"] and b["status"] != "quarantined"]
                if batches:
                    status = "broken" if over else "kept"
                    detail = ", ".join(f"{b['batch']}: {b['kwh'] / b['good']:.3f} kWh/good" for b in batches.values())
            elif c["kind"] == "calibration":
                cals = [e for e in ev if e["m"]["type"] == "calibration" and e["m"]["sensor"] == c["sensor"]]
                wd = [e for e in ev if e["m"]["type"] == "calibration.withdrawn" and e["m"].get("sensor") == c["sensor"]]
                if wd:
                    status, detail, evid = "broken", f"calibration withdrawn ({twin._hhmm(wd[-1]['ts'])})", [wd[-1]["hash"]]
                elif cals:
                    status = "on track" if cals[-1]["m"]["valid_until"] >= c["by"] else "broken"
                    detail, evid = f"valid until {cals[-1]['m']['valid_until']}", [cals[-1]["hash"]]
            name, role = MANAGERS[c["manager"]]
            out.append({**{k: c[k] for k in ("id", "kind", "text")}, "manager": name, "role": role, "meeting": _date(meet["ts"]),
                        "buyer": meet["m"]["buyer"], "status": status, "detail": detail, "evidence": evid, "meeting_hash": meet["hash"]})
    mgr = {}
    for c in out:
        m = mgr.setdefault(c["manager"], {"manager": c["manager"], "role": c["role"], "kept": 0, "broken": 0, "open": 0})
        m["kept" if c["status"] == "kept" else "broken" if c["status"] == "broken" else "open"] += 1
    for m in mgr.values():
        n = m["kept"] + m["broken"]
        m["reliability"] = round(100 * m["kept"] / n) if n else None
    return {"commitments": sorted(out, key=lambda c: c["meeting"], reverse=True),
            "managers": sorted(mgr.values(), key=lambda m: -(m["reliability"] or 0)),
            "basis": "commitments are signed in the meeting record and checked automatically against later signed evidence"}


def finance(ledger, rows=None, ev=None) -> dict:
    rows = rows if rows is not None else _hist(ledger)
    ev = ev if ev is not None else _twin(ledger)
    fac = _of(rows, "month", scope="factory")
    last12, prev = fac[-12:], fac[-18:-12] or fac[:6]
    rev = sum(m["m"]["invoiced_inr"] for m in last12)
    rev_trend = (sum(m["m"]["invoiced_inr"] for m in fac[-6:]) / 6) / max(1, sum(m["m"]["invoiced_inr"] for m in prev) / max(1, len(prev))) - 1
    energy = sum(m["m"]["energy_inr"] for m in last12)
    cut = _ts(TODAY - timedelta(days=365))
    maint = sum(r["m"]["parts_inr"] + r["m"]["labour_inr"] for r in _of(rows, "repair") if r["ts"] >= cut)
    dels = [d for d in _of(rows, "delivery") if d["ts"] >= cut]
    scrap_inr = sum(d["m"]["qty"] * d["m"]["scrap_pct"] / 100 * 100 for d in dels)           # ~₹100 material per scrapped part
    run = [m for m in _of(rows, "month", scope="machine") if m["ts"] >= cut]
    util = sum(m["m"]["run_h"] for m in run) / max(1, sum(m["m"]["available_h"] for m in run))
    material, labour, overheads = rev * 0.42, rev * 0.18, rev * 0.12     # illustrative cost structure of a machining unit
    contrib = rev - material - labour - overheads - energy - scrap_inr - maint
    margin = contrib / max(rev, 1)
    recv = last12[-1]["m"]["receivable_days"]
    buf = last12[-1]["m"]["cash_buffer_months"]
    parts = [("Revenue trend", 15, max(0, min(15, 7.5 + rev_trend * 100))), ("Contribution margin", 25, max(0, min(25, (margin - 0.1) * 100))),
             ("Machine utilisation", 20, max(0, min(20, (util - 0.4) * 50))), ("Maintenance spend share", 10, max(0, 10 - 400 * maint / max(rev, 1))),
             ("Receivable days (declared)", 15, max(0, min(15, (90 - recv) / 3))), ("Cash buffer (declared)", 15, max(0, min(15, buf * 5)))]
    score = round(sum(p[2] for p in parts))
    likely = []
    for m in SUPPLIER["machines"]:   # the most likely breakdown: the most worn critical part on each machine
        c = min((x for x in wear(ledger, m, rows, ev) if x["critical"] and x["component"] != "tool_insert"), key=lambda x: x["remaining_days"])
        likely.append(restart_cost(ledger, m, c["component"], ev))
    worst = max(likely, key=lambda r: r["run_to_failure"]["total_inr"])
    monthly_contrib = contrib / 12
    hit = worst["run_to_failure"]["total_inr"] / max(monthly_contrib, 1)
    return {"score": score, "grade": _grade(score),
            "parts": [{"item": a, "max": b, "points": round(c, 1)} for a, b, c in parts],
            "figures": {"revenue_12m_inr": rev, "revenue_trend_pct": round(100 * rev_trend, 1), "energy_inr": energy, "maintenance_inr": maint,
                        "scrap_inr": round(scrap_inr), "contribution_inr": round(contrib), "margin_pct": round(100 * margin, 1),
                        "utilisation_pct": round(100 * util, 1), "receivable_days": recv, "cash_buffer_months": buf},
            "stress_test": {"scenario": f"{worst['machine']} {worst['name'].lower()} fails in the middle of an order",
                            "cost_inr": worst["run_to_failure"]["total_inr"], "share_of_monthly_contribution_pct": round(100 * hit, 1),
                            "verdict": "absorbs it" if hit < 0.25 else "strained" if hit < 0.6 else "at risk"},
            "measured": ["energy (meter)", "maintenance (signed repairs)", "utilisation (signed run-hours)", "scrap (signed deliveries)"],
            "declared": ["invoices", "receivable days", "cash buffer"],
            "note": "An operational-health proxy from the factory's own record, not a credit rating.",
            "cites": [m["hash"] for m in last12[-2:]]}


def _working_days(a: datetime, b: datetime) -> int:
    n, d = 0, a
    while d < b:
        d += timedelta(days=1)
        if d.weekday() != 6:
            n += 1
    return n


def orders(ledger, rows=None, ev=None, fail: tuple[str, str, float] | None = None) -> list[dict]:
    """Open orders with progress and an on-time probability from capacity, slack and machine wear."""
    rows = rows if rows is not None else _hist(ledger)
    ev = ev if ev is not None else _twin(ledger)
    bmap = {b["batch"]: b for b in _batches(ledger)}
    wo_of = {e["m"]["batch"]: e["m"]["work_order"] for e in ev if e["m"]["type"] == "batch.open"}
    eco = _economics(ledger, ev)
    cap_day = eco["good_per_h"] * WORK_H_PER_DAY * 0.8 * CAP_SHARE   # two shifts, 80% availability, this buyer's share of the book
    wear_by = {m: {c["component"]: c for c in wear(ledger, m, rows, ev)} for m in SUPPLIER["machines"]}
    out, booked = [], 0.0
    for o in _of(rows, "order"):
        due = _day(o["m"]["due"])
        if due < TODAY:
            continue
        dl = [d for d in _of(rows, "delivery") if d["m"]["order"] == o["m"]["order"]]
        delivered = sum(d["m"]["qty"] for d in dl)
        made_ok = made_claimed = 0
        for b, wo in wo_of.items():
            if wo in (o["m"].get("work_orders") or []) and b in bmap:
                made_claimed += bmap[b]["good"]
                if bmap[b]["status"] != "quarantined":
                    made_ok += bmap[b]["good"]
        done = delivered + made_ok
        remaining = max(0, o["m"]["qty"] - done)
        days_left = _working_days(TODAY, due)
        need = remaining / cap_day + booked
        booked = need
        slack = days_left - need
        risks, p_ok, exp_delay = [], 1.0, 0.0
        for m in SUPPLIER["machines"]:
            for comp in ("spindle_bearing", "spindle_motor", "tool_insert"):
                w = wear_by[m][comp]
                if comp == "tool_insert":
                    continue                       # inserts are swapped in minutes; no delivery risk
                rc = restart_cost(ledger, m, comp, ev)
                down_d = rc["run_to_failure"]["downtime_h"] / WORK_H_PER_DAY
                if fail and fail[0] == m and fail[1] == comp:
                    p = 1.0 if fail[2] <= days_left else 0.0
                else:
                    p = 1 - math.exp(-days_left / max(0.5, w["remaining_days"])) if w["remaining_days"] > 0 else 0.95
                lost = max(0.0, down_d - max(0.0, slack))
                if p > 0.02:
                    risks.append({"machine": m, "component": w["name"], "p_fail_before_due": round(p, 2), "downtime_days": round(down_d, 1),
                                  "delay_if_fails_days": round(lost, 1)})
                if lost > 0:
                    p_ok *= (1 - p)
                    exp_delay += p * lost
        if slack < 0:
            p_ok *= 0.1
            exp_delay += -slack
        out.append({"order": o["m"]["order"], "buyer": o["m"]["buyer"], "qty": o["m"]["qty"], "due": o["m"]["due"], "delivered": delivered,
                    "made_verified": made_ok, "made_claimed": made_claimed, "remaining": remaining, "working_days_left": days_left,
                    "capacity_per_day": round(cap_day), "slack_days": round(slack, 1), "on_time_probability": round(p_ok, 2),
                    "expected_delay_days": round(exp_delay, 1), "risks": sorted(risks, key=lambda r: -r["p_fail_before_due"])[:3],
                    "cites": [o["hash"]] + [d["hash"] for d in dl]})
    return out


def _grade(s: float) -> str:
    return "A" if s >= 85 else "B" if s >= 70 else "C" if s >= 55 else "D" if s >= 40 else "E"


def credibility(ledger, rows=None, ev=None) -> dict:
    rows = rows if rows is not None else _hist(ledger)
    ev = ev if ev is not None else _twin(ledger)
    bs = _batches(ledger)
    chains = [ledger.verify_chain(d).ok for d in list(twin.DEVICES) + [HIST]]
    quarantined = [b for b in bs if b["status"] == "quarantined"]
    warned = [b for b in bs if b["status"] not in ("quarantined", "evidence checked", "independently verified")]
    incidents = [e for e in ev if e["m"]["type"] == "incident"]
    integ = 20 * (sum(chains) / len(chains)) - 9 * len(quarantined) - 3 * len(warned) - 1.5 * len(incidents)
    cut = _ts(TODAY - timedelta(days=365))
    orders_by = {o["m"]["order"]: o for o in _of(rows, "order")}
    dls = [d for d in _of(rows, "delivery") if d["ts"] >= cut and d["m"]["order"] in orders_by and not d["m"].get("partial")]
    otif = [d["ts"] <= _ts(_day(orders_by[d["m"]["order"]]["m"]["due"]) + timedelta(hours=14)) and
            d["m"]["qty"] >= 0.98 * orders_by[d["m"]["order"]]["m"]["qty"] for d in dls]
    otif_rate = sum(otif) / max(1, len(otif))
    scraps = [d["m"]["scrap_pct"] for d in dls] + [100 * b["scrap"] / max(1, b["good"] + b["scrap"]) for b in bs]
    scrap_avg = sum(scraps) / max(1, len(scraps))
    complaints = sum(1 for d in dls if d["m"]["complaint"])
    cm = commitments(ledger, rows, ev)
    kept = sum(1 for c in cm["commitments"] if c["status"] == "kept")
    broken = sum(1 for c in cm["commitments"] if c["status"] == "broken")
    deferrals = [e for e in ev if e["m"]["type"] == "maintenance.ack"]
    prone = max(history(ledger, m, rows, ev)["proneness"] for m in SUPPLIER["machines"])
    overdue = sum(1 for m in SUPPLIER["machines"] for c in wear(ledger, m, rows, ev) if c["wear_pct"] >= 90 and c["component"] != "tool_insert")
    fin = finance(ledger, rows, ev)
    cals = [e for e in ev if e["m"]["type"] == "calibration"]
    withdrawn = [e for e in ev if e["m"]["type"] == "calibration.withdrawn"]
    declared = [e for e in ev if e["m"]["type"] == "energy.declared"]
    certified = [b for b in bs if b["status"] == "independently verified"]
    parts = [
        ("Evidence integrity", 20, integ, f"{sum(chains)}/{len(chains)} signed chains intact · {len(quarantined)} quarantined batch(es) · {len(incidents)} ingest incident(s)",
         "No tampering: every chain intact and no quarantined batch.", [b["batch"] for b in quarantined]),
        ("Delivery reliability", 20, 20 * otif_rate, f"{sum(otif)}/{len(otif)} orders on time in full over 12 months",
         "Ship the open orders on time.", [d["hash"] for d in dls][-3:]),
        ("Quality", 15, 15 - max(0, scrap_avg - 2.5) * 3 - complaints * 1.0, f"average scrap {scrap_avg:.1f}% · {complaints} complaint(s)",
         "Bring scrap under 2% and close complaints.", [d["hash"] for d in dls if d["m"]["complaint"]][:3]),
        ("Commitments kept", 15, 15 * kept / max(1, kept + broken), f"{kept} kept · {broken} broken · named managers",
         "Keep what is promised in buyer meetings; the record checks automatically.", [c["meeting_hash"] for c in cm["commitments"] if c["status"] == "broken"][:3]),
        ("Maintenance discipline", 10, 10 - 2.0 * len(deferrals) - 0.05 * max(0, prone - 40) - 2 * overdue,
         f"{len(deferrals)} deferred alert(s) today · machine proneness {prone}/100 · {overdue} overdue part(s)",
         "Act on alerts before the next batch; replace overdue parts.", [e["hash"] for e in deferrals][:2]),
        ("Financial health", 10, fin["score"] / 10, f"operational health {fin['score']}/100 ({fin['grade']}) · stress test: {fin['stress_test']['verdict']}",
         "Improve margin and receivables.", fin["cites"]),
        ("Transparency", 10, 4 + 2 * (len(cals) > 0) - 3 * len(withdrawn) - 2 * len(declared) + 2 * (len(certified) > 0) + 2,
         f"{len(cals)} calibration certificate(s) · {len(withdrawn)} withdrawn · {len(declared)} hand-declared figure(s) · {len(certified)} batch(es) independently verified",
         "Keep calibrations valid and let an independent verifier sign batches.", [e["hash"] for e in withdrawn + declared][:3]),
    ]
    rows_out = [{"item": a, "max": b, "points": round(max(0.0, min(b, c)), 1), "why": d, "raise": e, "cites": f} for a, b, c, d, e, f in parts]
    score = round(sum(r["points"] for r in rows_out))
    return {"supplier": SUPPLIER, "score": score, "grade": _grade(score), "parts": rows_out,
            "managers": cm["managers"], "summary": _cred_line(score, rows_out),
            "basis": "every component is computed from signed records; history before the replayed shift is synthetic and labelled"}


def _cred_line(score, parts) -> str:
    weakest = min(parts, key=lambda p: p["points"] / p["max"])
    strongest = max(parts, key=lambda p: p["points"] / p["max"])
    return f"{score}/100. Strongest: {strongest['item'].lower()}. Weakest: {weakest['item'].lower()} ({weakest['why']})."


def compare(ledger, rows=None, ev=None) -> dict:
    me = cached("cred", credibility, ledger)
    peers = [("Supplier P (anonymised)", [17, 18, 12, 13, 9, 7, 8]), ("Supplier Q (anonymised)", [19, 13, 9, 9, 6, 6, 6]),
             ("Supplier R (anonymised)", [14, 16, 13, 7, 7, 8, 5])]
    rows_ = [{"supplier": me["supplier"]["name"], "you": True, "score": me["score"], "grade": me["grade"],
              "parts": [p["points"] for p in me["parts"]]}]
    for name, pts in peers:
        s = sum(pts)
        rows_.append({"supplier": name, "you": False, "score": s, "grade": _grade(s), "parts": pts})
    return {"items": [p["item"] for p in me["parts"]], "max": [p["max"] for p in me["parts"]], "suppliers": rows_,
            "note": "Peers are anonymised cluster members (synthetic in this demo); only scores are shared, never records."}


def whatif(ledger, machine: str, component: str, in_days: float, rows=None, ev=None) -> dict:
    rows = rows if rows is not None else _hist(ledger)
    ev = ev if ev is not None else _twin(ledger)
    base = orders(ledger, rows, ev)
    hit = orders(ledger, rows, ev, fail=(machine, component, in_days))
    rc = restart_cost(ledger, machine, component, ev)
    cred = credibility(ledger, rows, ev)
    late = [h for h in hit if h["on_time_probability"] < 0.5]
    deliv = next(p for p in cred["parts"] if p["item"] == "Delivery reliability")
    drop = round(min(deliv["points"], 20 / 12 * len(late)), 1)
    return {"machine": machine, "component": component, "name": COMPONENTS[component]["name"], "in_days": in_days,
            "restart": rc, "orders": [{"order": h["order"], "before": b["on_time_probability"], "after": h["on_time_probability"],
                                       "delay_days": h["expected_delay_days"]} for b, h in zip(base, hit)],
            "credibility_now": cred["score"], "credibility_after": round(cred["score"] - drop),
            "advice": (f"Fix {COMPONENTS[component]['name'].lower()} now in the Sunday window: saves ₹{rc['saving_inr']:,} "
                       f"and keeps {len(late) or 'all'} order{'s' if len(late) != 1 else ''} on time.") if rc["saving_inr"] > 0 else "Run to the next planned stop."}


def doctor(ledger, machine: str) -> dict:
    rows, ev = _hist(ledger), _twin(ledger)
    w = wear(ledger, machine, rows, ev)
    h = history(ledger, machine, rows, ev)
    top = [c for c in w if c["component"] != "tool_insert"][:3]
    return {"machine": machine, "supplier": SUPPLIER, "wear": w, "history": h,
            "restart": [restart_cost(ledger, machine, c["component"], ev) for c in top],
            "market": [options(c["component"], urgent=c["wear_pct"] >= 90) for c in w if c["wear_pct"] >= 50 or c["component"] == "tool_insert"][:4],
            "upgrades": upgrades(ledger, rows, ev), "economics": _economics(ledger, ev),
            "labels": {"history": "synthetic 22-month operations history (signed)", "prices": "illustrative catalogue",
                       "signals": "real NASA milling measurements, replayed"}}


def camera(ledger, limit: int = 6) -> list[dict]:
    out = []
    for d in ledger.devices():
        if d["device_id"].startswith("twin-cam-"):
            for r in ledger.records(d["device_id"], limit=200)[-limit:]:
                m = json.loads(r["body"])["m"]
                if m.get("type") == "camera.witness":
                    out.append({"device": d["device_id"], "ts": r["ts"], "hash": r["hash"], "activity": m.get("activity"),
                                "cycles": m.get("cycles"), "frame_sha256": m.get("frame_sha256"), "thumb": m.get("thumb"),
                                "machine": m.get("machine")})
    return sorted(out, key=lambda x: -x["ts"])[:limit]


_CACHE: dict = {}


def _state(ledger) -> tuple:
    heads = tuple(ledger.head(d)[0] for d in list(twin.DEVICES) + [HIST])
    cams = tuple((d["device_id"], ledger.head(d["device_id"])[0]) for d in ledger.devices() if d["device_id"].startswith("twin-cam-"))
    return (twin.VERSION,) + heads + cams


def cached(name: str, fn, ledger, *args):
    key = (name, args, _state(ledger))
    if key not in _CACHE:
        if len(_CACHE) > 64:
            _CACHE.clear()
        _CACHE[key] = fn(ledger, *args)
    return _CACHE[key]


def room(ledger) -> dict:
    """Everything the buyer's Supplier Room shows, in one call."""
    rows, ev = _hist(ledger), _twin(ledger)
    alerts = [{"t": twin._hhmm(e["ts"]), "type": e["m"]["type"], "machine": e["m"].get("machine"), "batch": e["m"].get("batch"),
               "text": e["m"].get("note") or e["m"].get("detail") or e["m"].get("reason") or e["m"]["type"], "hash": e["hash"]}
              for e in ev if e["m"]["type"] in ("maintenance.ack", "incident", "calibration.withdrawn", "energy.declared")]
    machines = []
    for m in SUPPLIER["machines"]:
        w = wear(ledger, m, rows, ev)
        s = _samples(ev, m)
        machines.append({"machine": m, "top_wear": w[:3], "samples": len(s), "last_score": s[-1]["m"]["score"] if s else None,
                         "proneness": history(ledger, m, rows, ev)["proneness"]})
    return {"supplier": SUPPLIER, "as_of": _date(_ts(TODAY)), "credibility": cached("cred", credibility, ledger), "orders": orders(ledger, rows, ev),
            "commitments": commitments(ledger, rows, ev), "finance": finance(ledger, rows, ev), "batches": _batches(ledger),
            "alerts": alerts, "machines": machines, "camera": camera(ledger), "compare": compare(ledger, rows, ev)}
