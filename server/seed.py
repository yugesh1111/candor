"""Seed a demo cluster: five machines in a Pithampur (Indore) forging unit, ~3 hours of signed history.
Every record is genuinely signed with a per-machine key, exactly like the edge daemon does."""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "edge"))
from candor_edge import MachineSim, Signer  # noqa: E402

CLUSTER = [
    # device id,        machine name,            profile,     rated, idle, kind,  extra meta
    ("cnc-07",          "CNC Lathe 07",          "degrading",  7.5, 2.2, "phone", {}),
    ("press-02",        "Hydraulic Press 02",    "average",   15.0, 4.5, "edge",  {"product": "Forged steel flange"}),
    ("vmc-03",          "VMC 03",                "healthy",   11.0, 2.8, "phone", {}),
    ("lathe-11",        "Lathe 11 (1994)",       "idle_heavy", 5.5, 2.0, "phone", {}),
    ("grinder-05",      "Surface Grinder 05",    "imbalance",  4.0, 1.2, "phone", {}),
]


def seed(ledger, hours: float = 3.0, dt: float = 15.0):
    ticks = int(hours * 3600 / dt)
    start = time.time() - hours * 3600
    for i, (dev, name, prof, rated, idle, kind, extra) in enumerate(CLUSTER):
        signer = Signer(dev)
        ledger.register(dev, signer.pubkey, name, kind, {"rated_kw": rated, "idle_kw": idle, "profile": prof, "factory": "pfw", **extra})
        sim = MachineSim(prof, rated, idle, ticks, seed=100 + i)
        batch = []
        for t in range(ticks):
            m = sim.step(dt)
            m["src"] = "metered" if kind == "edge" else "estimated"
            if kind == "edge":  # CT-clamp meters also report power factor (feature #59)
                m["pf"] = round(0.84 + 0.03 * ((t * 7919) % 100) / 100, 3)
                m["temp_c"] = round(41 + 14 * (t / ticks) ** 2 + ((t * 31) % 10) / 10, 1)  # bearing housing warming (#12)
            batch.append(signer.sign(m, ts=start + t * dt))
        for rec in batch:
            ledger.append(rec["body"], rec["sig"])
        # anchor in hourly blocks so the anchor log looks like production
    ledger.anchor()
