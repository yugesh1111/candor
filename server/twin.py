"""Candor Factory Twin — a deterministic, accelerated virtual production shift that feeds Candor's evidence layer.

What is real and what is not (shown in the UI next to every number):
  * Machine signals  — replayed from the NASA Milling dataset (real measured spindle vibration, acoustic emission,
                       spindle-motor current, with measured flank wear VB as ground truth). Public experimental data.
  * Plant meter      — replayed from the UCI Steel Industry Energy Consumption dataset (real 15-min plant load,
                       Mon 8 Jan 2018). Used as the AGGREGATE plant meter, never as a machine meter.
  * Factory, orders, material lots, output, scrap, calibration certificates — synthetic fixtures (fictional).
  * Signatures       — real Ed25519, made with deterministic simulation keys (same seed -> same hashes).
Nothing here claims a real factory was monitored, real savings were achieved, or a CBAM certificate was issued.
"""
from __future__ import annotations

import base64
import hashlib
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from .ledger import GENESIS, LedgerError, sha256_hex, verify_sig

FACTORY = "twin"
VERSION = 0                           # bumped on every reset and attack (cache key for derived views)
SEED = b"candor-factory-twin-v1"
IST = timezone(timedelta(hours=5, minutes=30))
SHIFT_DATE = datetime(2026, 11, 23, tzinfo=IST)            # a fixed Monday: the replay is reproducible
FIX = json.loads((Path(__file__).parent / "fixtures" / "twin.json").read_text())

# ---------------------------------------------------------------- versioned reference data (labelled honestly)
FACTORS = {
    "EF-GRID-IN@2024.1": {"kind": "grid electricity", "value": 0.716, "unit": "kg CO2e/kWh",
                          "source": "India grid average (CEA CO2 Baseline Database). Configured value; confirm the latest edition before real use.",
                          "provenance": "reference"},
    "EF-CASTIRON-SUPPLIER@2026-Q3": {"kind": "precursor: grey cast iron blanks", "value": 1.90, "unit": "kg CO2e/kg",
                                     "source": "Supplier declaration on the lot certificate (synthetic). Not independently verified.",
                                     "provenance": "declared"},
}
METHOD = {
    "id": "CANDOR-BATCH-ATTRIBUTION@0.3",
    "scope": "Cradle-to-gate for one production batch: purchased material (precursor) + electricity consumed by the machine. "
             "Direct fuel combustion: none on this line. Allocation of scrap: all material and energy of a batch is carried by its good units.",
    "electricity": "Machine energy per 5-min interval = rated kW × utilisation × (spindle-current RMS / machine baseline RMS) × Δt; "
                   "reconciled against the plant aggregate meter (machine share must not exceed the plant reading).",
    "material": "Consumed mass = (good + scrap) × blank mass; emissions = consumed mass × supplier precursor factor.",
    "cbam_note": "This is an evidence and calculation package. Whether CBAM applies depends on the product's CN code; "
                 "actual emissions used under CBAM require verification by an accredited verifier.",
}
BLANK_KG, PART_KG, RATED_KW, UTIL = 2.4, 1.8, 11.0, 0.85
ALERT_SCORE = 4.0   # abnormal operating condition: two consecutive readings at or above this score

MACHINES = {
    "CNC-01": {"device": "twin-cnc01", "case": 11, "sensor": "ACC-01", "fw": "candor-node 1.4.2 (sha 7f3c19a)"},
    "CNC-02": {"device": "twin-cnc02", "case": 10, "sensor": "ACC-02", "fw": "candor-node 1.4.2 (sha 7f3c19a)"},
}
DEVICES = {  # device id -> (display name, role)
    "twin-cnc01": ("CNC-01 sensor node", "machine"), "twin-cnc02": ("CNC-02 sensor node", "machine"),
    "twin-meter": ("Plant energy meter MTR-01", "meter"), "twin-gateway": ("Operator terminal (shop floor)", "gateway"),
    "twin-lab": ("Calibration lab (synthetic)", "lab"), "twin-auditor": ("Candor adversarial auditor", "auditor"),
}
BATCHES = [  # id, machine, work order, start, end, runs from the NASA case, good, scrap, lot
    ("B-0248", "CNC-01", "WO-1101", "08:30", "11:00", range(1, 9), 196, 4, "L-101"),
    ("B-0249", "CNC-01", "WO-1102", "11:15", "13:45", range(9, 24), 181, 19, "L-102"),
    ("B-0250", "CNC-02", "WO-1103", "14:00", "15:15", range(1, 5), 182, 18, "L-103"),
]
LOTS = {"L-101": 520.0, "L-102": 520.0, "L-103": 480.0, "L-104": 500.0}


def _key(name: str) -> Ed25519PrivateKey:
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(SEED + name.encode()).digest())


def _pub(k: Ed25519PrivateKey) -> str:
    return base64.b64encode(k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()


def _ts(hhmm: str, extra_s: float = 0) -> float:
    h, m = map(int, hhmm.split(":"))
    return (SHIFT_DATE + timedelta(hours=h, minutes=m)).timestamp() + extra_s


def _hhmm(ts: float) -> str:
    return datetime.fromtimestamp(ts, IST).strftime("%H:%M")


class Writer:
    """Signs records for one simulated device, chained exactly like the edge daemon."""

    def __init__(self, ledger, device: str):
        self.ledger, self.device, self.key = ledger, device, _key(device)
        self.seq, self.prev = ledger.head(device)

    def emit(self, ts: float, m: dict) -> dict:
        body = json.dumps({"v": 1, "device": self.device, "seq": self.seq + 1, "prev": self.prev, "ts": round(ts, 3), "m": m},
                          separators=(",", ":"))
        h = sha256_hex(body.encode())
        sig = base64.b64encode(self.key.sign(bytes.fromhex(h))).decode()
        self.ledger.append(body, sig)
        self.seq, self.prev = self.seq + 1, h
        return {"hash": h, "seq": self.seq, "body": body, "sig": sig}

    def after(self, want: float) -> float:
        """A timestamp no earlier than this device's latest record (attacks must not look like clock rollbacks by accident)."""
        r = self.ledger.db.execute("SELECT ts FROM records WHERE device_id=? ORDER BY seq DESC LIMIT 1", (self.device,)).fetchone()
        return max(want, (r["ts"] + 1) if r else want)

    def forge(self, ts: float, m: dict, seq: int | None = None, prev: str | None = None) -> dict:
        """Build a signed record WITHOUT appending (used by attack scenarios)."""
        body = json.dumps({"v": 1, "device": self.device, "seq": seq if seq is not None else self.seq + 1,
                           "prev": prev if prev is not None else self.prev, "ts": round(ts, 3), "m": m}, separators=(",", ":"))
        h = sha256_hex(body.encode())
        return {"body": body, "sig": base64.b64encode(self.key.sign(bytes.fromhex(h))).decode(), "hash": h}


# ---------------------------------------------------------------- baselines from the real data
def _runs(case: int) -> list[dict]:
    return sorted([r for r in FIX["milling_runs"] if r["case"] == case], key=lambda r: r["run"])


FEATS = (("vib_spindle", "rms"), ("vib_table", "rms"), ("AE_spindle", "rms"), ("smcAC", "rms"), ("vib_spindle", "kurtosis"))


CUT = (2, 3, 4, 5)   # steady-cutting windows of each 36 s run (windows 0-1 are the tool entering the cut)


def baseline(case: int) -> dict:
    """Per-machine healthy baseline: steady-cutting windows of the machine's first 3 runs."""
    rs = _runs(case)[:3]
    mu, sd = {}, {}
    for a, b in FEATS:
        vals = [r["windows"][w][a][b] for r in rs for w in CUT]
        m = sum(vals) / len(vals)
        s = (sum((v - m) ** 2 for v in vals) / len(vals)) ** .5
        mu[f"{a}.{b}"], sd[f"{a}.{b}"] = m, max(s, abs(m) * 0.05 + 1e-9)
    return {"mu": mu, "sd": sd, "runs": [r["run"] for r in rs]}


def score(run: dict, base: dict) -> float:
    z = [(run["features"][a][b] - base["mu"][f"{a}.{b}"]) / base["sd"][f"{a}.{b}"] for a, b in FEATS]
    return round((sum(v * v for v in z) / len(z)) ** .5, 3)


def evaluation() -> dict:
    """Honest evaluation of the abnormal-condition score against measured flank wear (NASA VB), per case."""
    import math

    def ranks(x):
        order = sorted(range(len(x)), key=lambda i: x[i])
        r = [0] * len(x)
        for k, i in enumerate(order):
            r[i] = k
        return r

    def spearman(a, b):
        ra, rb = ranks(a), ranks(b)
        n = len(a); ma, mb = sum(ra) / n, sum(rb) / n
        cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
        return cov / math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))

    out = []
    for case in sorted({r["case"] for r in FIX["milling_runs"]}):
        b = baseline(case)
        pts = [(sum(score({"features": r["windows"][w]}, b) for w in CUT) / len(CUT), r["VB"]) for r in _runs(case) if r["VB"] is not None]
        if len(pts) >= 4:
            out.append({"case": case, "n": len(pts), "spearman": round(spearman([p[0] for p in pts], [p[1] for p in pts]), 3)})
    rhos = sorted(o["spearman"] for o in out)
    return {"cases": out, "median_spearman": rhos[len(rhos) // 2], "runs": sum(o["n"] for o in out),
            "statement": "Abnormal-condition score (per-machine baseline from its first 3 runs) vs measured flank wear VB. "
                         "Rank correlation, not a failure-prediction accuracy claim."}


# ---------------------------------------------------------------- generate the shift
def reset(ledger, auth) -> dict:
    """Delete the twin factory's state and regenerate the shift deterministically."""
    global VERSION
    VERSION += 1
    with ledger.lock, ledger.db:
        devs = [d for (d,) in ledger.db.execute("SELECT device_id FROM devices WHERE device_id LIKE 'twin-%'")]
        for d in devs:
            ledger.db.execute("DELETE FROM records WHERE device_id=?", (d,))
            ledger.db.execute("DELETE FROM device_keys WHERE device_id=?", (d,))
            ledger.db.execute("DELETE FROM devices WHERE device_id=?", (d,))
        ledger.db.execute("DELETE FROM certificates WHERE id LIKE 'twin-%'")
    auth.create_factory("Indore Components (fictional)", "Sanwer Road, Indore", FACTORY)
    for dev, (name, role) in DEVICES.items():
        ledger.register(dev, _pub(_key(dev)), name, "edge" if role in ("machine", "meter") else "gateway",
                        {"factory": FACTORY, "role": role, "twin": True})
    W = {d: Writer(ledger, d) for d in DEVICES}

    # calibration certificates (synthetic lab)
    for sensor, until in (("ACC-01", "2027-03-31"), ("ACC-02", "2026-12-31"), ("MTR-01", "2027-06-30")):
        W["twin-lab"].emit(_ts("07:30"), {"type": "calibration", "sensor": sensor, "cal_id": f"CAL-{sensor}-2026",
                                          "valid_from": "2026-04-01", "valid_until": until, "lab": "Synthetic NABL-style lab (fictional)"})
    meter = FIX["steel_days"]["2018-01-08"]
    events = []
    # interleave meter readings, operator events and machine samples in time order
    plan = []
    for i, r in enumerate(meter):
        plan.append((_ts(r["t"]) + 900, "twin-meter", {"type": "meter.reading", "sensor": "MTR-01", "sid": 5000 + i, "cal": "CAL-MTR-01-2026",
                                                        "interval": f"{_hhmm(_ts(r['t']))}–{_hhmm(_ts(r['t']) + 900)}", "kwh": r["kwh"], "pf": r["pf"],
                                                        "src": "UCI Steel Industry Energy Consumption, 2018-01-08 " + r["t"]}))
    sid = {"ACC-01": 1000, "ACC-02": 2000}
    for bid, mach, wo, t0, t1, runs, good, scrap, lot in BATCHES:
        M = MACHINES[mach]
        plan.append((_ts(t0, -600), "twin-gateway", {"type": "work_order", "work_order": wo, "buyer": "EU importer (fictional)",
                                                     "product": "Machined cast-iron flange", "cn_code": "7307 11", "qty": good + scrap}))
        plan.append((_ts(t0, -300), "twin-gateway", {"type": "material.assign", "batch": bid, "lot": lot, "material": "grey cast iron blanks",
                                                     "lot_kg": LOTS[lot], "factor": "EF-CASTIRON-SUPPLIER@2026-Q3", "supplier": "Foundry A, Dewas (fictional)"}))
        plan.append((_ts(t0), "twin-gateway", {"type": "batch.open", "batch": bid, "work_order": wo, "machine": mach}))
        base = baseline(M["case"])
        rs = [r for r in _runs(M["case"]) if r["run"] in runs]
        n = int((_ts(t1) - _ts(t0)) / 300)
        cur0 = base["mu"]["smcAC.rms"]
        pairs = [(r, w) for r in rs for w in CUT]          # every reading is a distinct real 6-second window
        assert n <= len(pairs), f"{bid}: {n} readings but only {len(pairs)} distinct windows"
        for k in range(n):
            run, w = pairs[k * len(pairs) // n]
            run = {**run, "features": run["windows"][w]}
            sid[M["sensor"]] += 1
            ratio = run["features"]["smcAC"]["rms"] / cur0
            kwh = round(RATED_KW * UTIL * min(ratio, 2.5) * (300 / 3600), 4)
            plan.append((_ts(t0, k * 300 + 150), M["device"], {
                "type": "machine.sample", "machine": mach, "batch": bid, "sensor": M["sensor"], "sid": sid[M["sensor"]],
                "cal": f"CAL-{M['sensor']}-2026", "fw": M["fw"], "state": "run",
                "f": {"vib_rms": run["features"]["vib_spindle"]["rms"], "ae_rms": run["features"]["AE_spindle"]["rms"],
                      "cur_rms": run["features"]["smcAC"]["rms"], "kurt": run["features"]["vib_spindle"]["kurtosis"]},
                "score": score(run, base), "kwh": kwh,
                "src": f"NASA Milling case {M['case']} run {run['run']}", "vb_truth": run["VB"]}))
        plan.append((_ts(t1), "twin-gateway", {"type": "batch.output", "batch": bid, "good": good, "scrap": scrap}))
        plan.append((_ts(t1, 60), "twin-gateway", {"type": "batch.close", "batch": bid}))
    plan.sort(key=lambda p: (p[0], p[1]))
    alerted, streak = set(), {}
    for ts, dev, m in plan:
        events.append(W[dev].emit(ts, m))
        if m["type"] == "machine.sample":
            streak[m["batch"]] = streak.get(m["batch"], 0) + 1 if m["score"] >= ALERT_SCORE else 0
        if m["type"] == "machine.sample" and streak[m["batch"]] >= 2 and m["batch"] not in alerted:
            alerted.add(m["batch"])
            W["twin-gateway"].emit(ts + 60, {"type": "maintenance.ack", "machine": m["machine"], "batch": m["batch"],
                                             "note": "Abnormal operating condition acknowledged; tool inspection scheduled after batch.",
                                             "score": m["score"]})
    ledger.anchor()
    from . import trust                     # the supplier's signed 22-month operations history (synthetic, labelled)
    hist = trust.seed_history(ledger)
    return {"events": len(events) + len(alerted) + 3, "batches": [b[0] for b in BATCHES], "history_records": hist}


# ---------------------------------------------------------------- reading the evidence
def _all(ledger) -> list[dict]:
    out = []
    for d in DEVICES:
        for r in ledger.records(d, limit=10000):
            b = json.loads(r["body"])
            out.append({"device": d, "seq": r["seq"], "ts": r["ts"], "hash": r["hash"], "m": b["m"], "body": r["body"], "sig": r["sig"]})
    return sorted(out, key=lambda e: (e["ts"], e["device"], e["seq"]))


def stream(ledger) -> list[dict]:
    """Time-ordered evidence stream for the twin UI (no signatures; the passport verifies those)."""
    return [{"device": e["device"], "who": DEVICES[e["device"]][0], "seq": e["seq"], "ts": e["ts"], "t": _hhmm(e["ts"]),
             "hash": e["hash"], "m": e["m"]} for e in _all(ledger)]


def _integrity(ledger, device: str) -> list[dict]:
    """Per-record integrity for one device: hash, signature (key valid at that seq), chain link, clock order."""
    out, prev, prev_ts = [], GENESIS, None
    dev = ledger.device(device)
    for r in ledger.records(device, limit=10000):
        h = sha256_hex(r["body"].encode())
        doc = json.loads(r["body"])
        ok_hash = h == r["hash"]
        ok_sig = ok_hash and verify_sig(ledger.key_at(device, r["seq"]) or dev["pubkey"], h, r["sig"])
        ok_link = doc.get("prev") == prev
        ok_clock = prev_ts is None or doc["ts"] >= prev_ts
        out.append({"seq": r["seq"], "hash": r["hash"], "ok_hash": ok_hash, "ok_sig": ok_sig, "ok_link": ok_link, "ok_clock": ok_clock,
                    "ts": doc["ts"], "m": doc["m"]})
        prev, prev_ts = r["hash"], doc["ts"]
    return out


def audit(ledger, batch: str) -> dict:
    """The adversarial evidence engine. Every check returns pass/warn/fail with the records it rests on."""
    ev = _all(ledger)
    b_ev = [e for e in ev if e["m"].get("batch") == batch]
    opened = next((e for e in b_ev if e["m"]["type"] == "batch.open"), None)
    if not opened:
        return {"batch": batch, "exists": False}
    machine = opened["m"]["machine"]
    M = MACHINES[machine]
    closed = next((e for e in b_ev if e["m"]["type"] == "batch.close"), None)
    t0, t1 = opened["ts"], (closed["ts"] if closed else time.time())
    checks = []

    def add(cid, title, status, detail, refs=()):
        checks.append({"id": cid, "title": title, "status": status, "detail": detail, "refs": [r[:16] for r in refs][:6]})

    # 1. integrity of every device that contributes evidence to this batch
    bad = []
    for d in ("twin-gateway", M["device"], "twin-meter", "twin-lab"):
        for r in _integrity(ledger, d):
            if not (r["ok_hash"] and r["ok_sig"] and r["ok_link"]):
                touches = r["m"].get("batch") == batch or (d == "twin-meter" and t0 - 900 <= r["ts"] <= t1 + 900) or d == "twin-lab"
                if touches or not r["ok_link"]:
                    bad.append((d, r))
    add("integrity", "Signed history unchanged", "fail" if bad else "pass",
        f"{len(bad)} record(s) changed after signing: " + ", ".join(f"{DEVICES[d][0]} #{r['seq']} ({'contents' if not r['ok_hash'] else 'signature' if not r['ok_sig'] else 'chain'})" for d, r in bad[:3])
        if bad else "Every contributing record re-hashes and verifies against the key that signed it.", [r["hash"] for _, r in bad])

    # 2. sensor counters: replay (counter not increasing) and gaps (missing samples)
    samples = [e for e in b_ev if e["m"]["type"] == "machine.sample"]
    replays, gaps, seen, last = [], 0, {}, None
    for e in samples:
        s, fp = e["m"]["sid"], json.dumps(e["m"]["f"], sort_keys=True)
        if last is not None and s <= last:
            replays.append(e)
        elif last is not None and s > last + 1:
            gaps += s - last - 1
        if fp in seen and seen[fp] != s:
            if e not in replays:
                replays.append(e)
        seen.setdefault(fp, s)
        last = max(last or s, s)
    add("replay", "No replayed sensor readings", "fail" if replays else "pass",
        f"{len(replays)} reading(s) reuse an earlier sensor counter or identical measurement: rejected from the evidence."
        if replays else f"Sensor {M['sensor']} counter strictly increases across {len(samples)} readings.", [e["hash"] for e in replays])
    add("gaps", "No missing sensor data", "warn" if gaps else "pass",
        f"Sensor counter skips {gaps} reading(s): those intervals have no evidence." if gaps else "No gaps in the sensor counter.")

    # 3. clocks
    rollback = [r for d in ("twin-gateway", M["device"]) for r in _integrity(ledger, d) if not r["ok_clock"]
                and (r["m"].get("batch") == batch)]
    add("clock", "Timestamps move forward", "fail" if rollback else "pass",
        f"{len(rollback)} record(s) dated earlier than the record before them (clock rollback)." if rollback
        else "Every device's timestamps are monotonic.", [r["hash"] for r in rollback])

    # 4. material lineage
    mats = [e for e in b_ev if e["m"]["type"] == "material.assign"]
    add("material", "Material lot linked", "pass" if mats else "fail",
        f"Lot {', '.join(e['m']['lot'] for e in mats)} ({sum(e['m']['lot_kg'] for e in mats):.0f} kg) linked by the operator terminal."
        if mats else "No material lot is linked to this batch: precursor emissions cannot be evidenced.", [e["hash"] for e in mats])

    # 5. calibration covering the batch window
    cals = [e for e in ev if e["device"] == "twin-lab"]
    withdrawn = [e for e in cals if e["m"]["type"] == "calibration.withdrawn" and e["m"]["sensor"] in (M["sensor"], "MTR-01")
                 and e["m"]["effective_ts"] <= t1]
    have = {e["m"]["sensor"] for e in cals if e["m"]["type"] == "calibration"
            and datetime.fromisoformat(e["m"]["valid_until"]).replace(tzinfo=IST).timestamp() >= t1}
    missing = [s for s in (M["sensor"], "MTR-01") if s not in have]
    add("calibration", "Sensors calibrated for the whole batch", "fail" if (withdrawn or missing) else "pass",
        ("Calibration withdrawn for " + ", ".join(e["m"]["sensor"] for e in withdrawn) + ": readings after "
         + ", ".join(_hhmm(e["m"]["effective_ts"]) for e in withdrawn) + " lose 'measured' status.") if withdrawn
        else (f"No valid calibration for {', '.join(missing)}." if missing else f"{M['sensor']} and MTR-01 certificates valid through the batch."),
        [e["hash"] for e in withdrawn])

    # 6. energy reconciliation against the plant meter (+ any declared figure)
    calc = attribution(ledger, batch, ev=ev, _audit=False)
    meter_kwh = sum(e["m"]["kwh"] for e in ev if e["m"]["type"] == "meter.reading" and t0 <= e["ts"] <= t1 + 900)
    declared = [e for e in b_ev if e["m"]["type"] == "energy.declared"]
    over = calc["electricity_kwh"] > meter_kwh
    off = [e for e in declared if abs(e["m"]["kwh"] - calc["electricity_kwh"]) > 0.10 * calc["electricity_kwh"]]
    add("energy", "Energy reconciles with the plant meter", "warn" if (over or off) else "pass",
        (f"Declared {off[0]['m']['kwh']} kWh vs {calc['electricity_kwh']} kWh calculated from machine signals "
         f"({(off[0]['m']['kwh'] / calc['electricity_kwh'] - 1) * 100:+.0f}%). Discrepancy flagged for investigation, not judged as fraud.") if off
        else (f"Machine share {calc['electricity_kwh']} kWh exceeds plant meter {meter_kwh:.1f} kWh." if over
              else f"Machine energy {calc['electricity_kwh']} kWh is {calc['electricity_kwh'] / meter_kwh * 100:.1f}% of the plant meter ({meter_kwh:.0f} kWh) over the same window."),
        [e["hash"] for e in off])

    # 7. plausibility
    per = calc["kwh_per_good_unit"]
    add("plausibility", "Physically plausible", "warn" if (calc["scrap_rate"] > 0.3 or per > 1.5) else "pass",
        f"{per} kWh per good unit, scrap {calc['scrap_rate'] * 100:.1f}%." + (" Unusually high: investigate." if per > 1.5 else ""))

    # 8. completeness
    has_out = any(e["m"]["type"] == "batch.output" for e in b_ev)
    add("complete", "Evidence complete", "pass" if (has_out and closed and samples) else "fail",
        "Opened, sampled, output recorded and closed." if (has_out and closed and samples) else "Batch is missing output, samples or a close record.")

    # 9. incidents the auditor itself logged (e.g. records rejected at ingest never reach the chain)
    inc = [e for e in ev if e["device"] == "twin-auditor" and e["m"].get("batch") == batch]
    add("incidents", "No rejected submissions", "warn" if inc else "pass",
        "; ".join(e["m"]["detail"] for e in inc) if inc else "Nothing for this batch was rejected at ingest.", [e["hash"] for e in inc])

    fails = [c for c in checks if c["status"] == "fail"]
    warns = [c for c in checks if c["status"] == "warn"]
    integrity_fail = checks[0]["status"] == "fail"
    digest = _digest(checks, calc)
    verified = _verification(ledger, batch, checks)
    if verified:
        verified = {**verified, "valid": verified["evidence_digest"] == digest}
    ok_verified = bool(verified and verified["valid"])
    status = "quarantined" if integrity_fail else "calculated" if (fails or warns) else ("independently verified" if ok_verified else "evidence checked")
    return {"batch": batch, "exists": True, "machine": machine, "status": status, "checks": checks,
            "fails": len(fails), "warns": len(warns), "verifier": verified, "window": [t0, t1], "evidence_digest": digest}


def _digest(checks, calc) -> str:
    return hashlib.sha256(json.dumps({"c": [(c["id"], c["status"]) for c in checks], "a": calc["total_kg"]}, sort_keys=True).encode()).hexdigest()


def _verification(ledger, batch, checks):
    row = ledger.db.execute("SELECT doc FROM certificates WHERE id=?", (f"twin-verify-{batch}",)).fetchone()
    if not row:
        return None
    v = json.loads(row["doc"])
    return v


def attribution(ledger, batch: str, ev=None, _audit=True) -> dict:
    ev = ev if ev is not None else _all(ledger)
    b_ev = [e for e in ev if e["m"].get("batch") == batch]
    samples = [e for e in b_ev if e["m"]["type"] == "machine.sample"]
    # replayed readings are excluded from the evidence
    seen, used, last = set(), [], None
    for e in samples:
        fp = json.dumps(e["m"]["f"], sort_keys=True)
        if (last is not None and e["m"]["sid"] <= last) or fp in seen:
            continue
        seen.add(fp); used.append(e); last = e["m"]["sid"]
    out = next((e for e in b_ev if e["m"]["type"] == "batch.output"), None)
    good, scrap = (out["m"]["good"], out["m"]["scrap"]) if out else (0, 0)
    mats = [e for e in b_ev if e["m"]["type"] == "material.assign"]
    kwh = round(sum(e["m"]["kwh"] for e in used), 3)
    consumed = (good + scrap) * BLANK_KG
    ef_grid = FACTORS["EF-GRID-IN@2024.1"]["value"]
    ef_mat = FACTORS[mats[0]["m"]["factor"]]["value"] if mats else None
    elec_kg = kwh * ef_grid
    mat_kg = consumed * ef_mat if ef_mat is not None else None
    total = elec_kg + (mat_kg or 0)
    lines = [
        {"item": "Electricity (machine)", "qty": kwh, "unit": "kWh", "factor": "EF-GRID-IN@2024.1", "kg": round(elec_kg, 2),
         "provenance": "measured → calculated", "origin": "NASA Milling spindle current (public dataset) × documented power model",
         "records": len(used)},
        {"item": "Material: cast-iron blanks", "qty": round(consumed, 1), "unit": "kg", "factor": mats[0]["m"]["factor"] if mats else None,
         "kg": round(mat_kg, 2) if mat_kg is not None else None, "provenance": "declared" if mats else "missing",
         "origin": "Operator lot scan + supplier declaration (synthetic)", "records": len(mats)},
    ]
    return {"batch": batch, "good": good, "scrap": scrap, "scrap_rate": round(scrap / (good + scrap), 4) if good + scrap else 0,
            "electricity_kwh": kwh, "kwh_per_good_unit": round(kwh / good, 4) if good else None,
            "material_kg": round(consumed, 1), "yield": round(good * PART_KG / consumed, 3) if consumed else None,
            "lines": lines, "total_kg": round(total, 2), "per_good_unit_kg": round(total / good, 4) if good else None,
            "complete": mat_kg is not None and bool(out), "method": METHOD["id"], "factors": {k: FACTORS[k] for k in FACTORS}}


def verify_batch(ledger, batch: str, verifier: str, sign) -> dict:
    """An independent verifier (role 'verifier') signs the evidence digest. Only possible when every check passes."""
    a = audit(ledger, batch)
    if a["status"] != "evidence checked":
        raise LedgerError(f"cannot verify: batch is '{a['status']}'")
    doc = {"batch": batch, "verifier": verifier, "ts": time.time(), "evidence_digest": a["evidence_digest"]}
    payload = json.dumps(doc, sort_keys=True, separators=(",", ":"))
    doc["sig"] = sign(hashlib.sha256(payload.encode()).digest())
    ledger.save_certificate(f"twin-verify-{batch}", doc)
    return doc


# ---------------------------------------------------------------- attacks (each one is real and tested)
def attack(ledger, name: str) -> dict:
    global VERSION
    VERSION += 1                      # attacks may edit records in place; derived views must recompute
    gw, auditor = Writer(ledger, "twin-gateway"), Writer(ledger, "twin-auditor")
    now = _ts("15:50")

    def incident(check, batch, detail, refs=()):
        auditor.emit(auditor.after(now), {"type": "incident", "check": check, "batch": batch, "detail": detail, "refs": list(refs)})

    if name == "tamper_scrap":
        e = next(x for x in _all(ledger) if x["m"].get("batch") == "B-0250" and x["m"]["type"] == "batch.output")
        doc = json.loads(e["body"]); doc["m"]["scrap"] = 5; doc["m"]["good"] = 195
        with ledger.lock, ledger.db:
            ledger.db.execute("UPDATE records SET body=? WHERE hash=?", (json.dumps(doc, separators=(",", ":")), e["hash"]))
        return {"attack": name, "did": "Edited the signed output record of B-0250 directly in the database: scrap 18 → 5.",
                "expected": "Integrity check fails, batch quarantined.", "batch": "B-0250"}
    if name == "replay_sample":
        cnc = Writer(ledger, "twin-cnc02")
        old = next(x for x in _all(ledger) if x["device"] == "twin-cnc02" and x["m"]["type"] == "machine.sample")
        m = dict(old["m"])            # same sensor counter, same healthy measurement
        rec = cnc.forge(cnc.after(_ts("15:44")), m)
        ledger.append(rec["body"], rec["sig"])   # a compromised gateway re-sends an old healthy reading, freshly chained
        return {"attack": name, "did": f"Re-sent CNC-02's healthy reading (sensor counter {m['sid']}) as a new record at 15:44.",
                "expected": "Replay check fails; the reading is excluded from the evidence.", "batch": "B-0250"}
    if name == "sequence_gap":
        cnc = Writer(ledger, "twin-cnc02")
        rec = cnc.forge(_ts("15:46"), {"type": "machine.sample", "machine": "CNC-02", "batch": "B-0250", "sensor": "ACC-02", "sid": 1,
                                       "f": {}, "score": 0, "kwh": 0}, seq=cnc.seq + 3)
        try:
            ledger.append(rec["body"], rec["sig"])
            result = "accepted (unexpected)"
        except LedgerError as ex:
            result = f"rejected at ingest: {ex}"
            incident("sequence", "B-0250", f"CNC-02 node skipped two sequence numbers; record {result}.")
        return {"attack": name, "did": "CNC-02's node skipped two ledger sequence numbers (records deleted on the device).",
                "result": result, "expected": "Rejected at ingest; incident appended to the auditor's own signed log.", "batch": "B-0250"}
    if name == "clock_rollback":
        gw.emit(_ts("14:10"), {"type": "maintenance.ack", "machine": "CNC-02", "batch": "B-0250",
                               "note": "Backdated entry: 'machine inspected before batch' (actually written after close)."})
        return {"attack": name, "did": "The operator terminal appended a note backdated to 14:10, after newer records exist.",
                "expected": "Clock check fails for B-0250.", "batch": "B-0250"}
    if name == "missing_material":
        gw.emit(gw.after(_ts("15:52")), {"type": "work_order", "work_order": "WO-1104", "buyer": "EU importer (fictional)",
                               "product": "Machined cast-iron flange", "cn_code": "7307 11", "qty": 40})
        gw.emit(gw.after(_ts("15:53")), {"type": "batch.open", "batch": "B-0251", "work_order": "WO-1104", "machine": "CNC-02"})
        cnc = Writer(ledger, "twin-cnc02")
        last = max(x["m"]["sid"] for x in _all(ledger) if x["device"] == "twin-cnc02" and x["m"]["type"] == "machine.sample")
        run = _runs(10)[4]
        run = {**run, "features": run["windows"][2]}
        cnc.emit(cnc.after(_ts("15:55")), {"type": "machine.sample", "machine": "CNC-02", "batch": "B-0251", "sensor": "ACC-02", "sid": last + 1,
                                "cal": "CAL-ACC-02-2026", "fw": MACHINES["CNC-02"]["fw"], "state": "run",
                                "f": {"vib_rms": run["features"]["vib_spindle"]["rms"], "ae_rms": run["features"]["AE_spindle"]["rms"],
                                      "cur_rms": run["features"]["smcAC"]["rms"], "kurt": run["features"]["vib_spindle"]["kurtosis"]},
                                "score": score(run, baseline(10)), "kwh": 0.8, "src": "NASA Milling case 10 run 5"})
        gw.emit(gw.after(_ts("15:58")), {"type": "batch.output", "batch": "B-0251", "good": 39, "scrap": 1})
        gw.emit(gw.after(_ts("15:59")), {"type": "batch.close", "batch": "B-0251"})
        return {"attack": name, "did": "Ran batch B-0251 without scanning any material lot.",
                "expected": "Material check fails: the emissions claim can't be evidence-complete.", "batch": "B-0251"}
    if name == "energy_mismatch":
        gw.emit(gw.after(_ts("15:48")), {"type": "energy.declared", "batch": "B-0250", "kwh": 9.0, "note": "Manual entry from the electricity bill"})
        return {"attack": name, "did": "Declared 9.0 kWh for B-0250 by hand, far below what the machine signals show.",
                "expected": "Energy reconciliation flags a discrepancy for investigation.", "batch": "B-0250"}
    if name == "expired_calibration":
        lab = Writer(ledger, "twin-lab")
        lab.emit(lab.after(_ts("15:49")), {"type": "calibration.withdrawn", "sensor": "ACC-02", "cal_id": "CAL-ACC-02-2026",
                                                        "effective_ts": _ts("14:30"), "reason": "Reference accelerometer found out of tolerance at re-check"})
        return {"attack": name, "did": "The lab withdrew ACC-02's calibration, effective 14:30.",
                "expected": "Calibration check fails; CNC-02 readings after 14:30 lose 'measured' status.", "batch": "B-0250"}
    raise ValueError("unknown attack")


ATTACKS = ["tamper_scrap", "replay_sample", "sequence_gap", "clock_rollback", "missing_material", "energy_mismatch", "expired_calibration"]


def auditor_last_ts(ledger) -> float:
    r = ledger.db.execute("SELECT ts FROM records WHERE device_id='twin-auditor' ORDER BY seq DESC LIMIT 1").fetchone()
    return r["ts"] if r else 0.0


def batches(ledger) -> list[dict]:
    ev = _all(ledger)
    ids = sorted({e["m"]["batch"] for e in ev if e["m"].get("type") == "batch.open"})
    out = []
    for b in ids:
        a = audit(ledger, b)
        c = attribution(ledger, b, ev=ev)
        out.append({"batch": b, "machine": a["machine"], "status": a["status"], "fails": a["fails"], "warns": a["warns"],
                    "good": c["good"], "scrap": c["scrap"], "kwh": c["electricity_kwh"], "per_good_unit_kg": c["per_good_unit_kg"],
                    "window": [_hhmm(a["window"][0]), _hhmm(a["window"][1])]})
    return out
