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
# Two more (anonymised) units in the cluster, so cluster maps, pooled orders and federated learning have peers.
PEERS = [
    ("u2-furnace-01", "Induction Furnace 01", "healthy",   45.0, 9.0, "edge",  {"factory": "u2", "product": "Grey-iron casting"}),
    ("u2-shot-02",    "Shot Blaster 02",      "bearing_p",  7.5, 2.5, "phone", {"factory": "u2"}),
    ("u3-press-01",   "Power Press 01",       "idle_heavy", 11.0, 3.5, "phone", {"factory": "u3"}),
    ("u3-cnc-04",     "CNC Turning 04",       "average",    9.0, 2.5, "phone", {"factory": "u3"}),
]
OPS = ("operator@demo.candor", "sunita@demo.candor")


def seed(ledger, hours: float = 3.0, dt: float = 15.0):
    ticks = int(hours * 3600 / dt)
    start = time.time() - hours * 3600
    signers = {}
    for i, (dev, name, prof, rated, idle, kind, extra) in enumerate(CLUSTER + PEERS):
        signer = Signer(dev)
        signers[dev] = signer
        ledger.register(dev, signer.pubkey, name, kind, {"rated_kw": rated, "idle_kw": idle, "profile": prof, "factory": "pfw", **extra})
        sim = MachineSim("degrading" if prof == "bearing_p" else prof, rated, idle, ticks, seed=100 + i)
        batch = []
        for t in range(ticks):
            m = sim.step(dt)
            m["src"] = "metered" if kind == "edge" else "estimated"
            if kind == "edge":  # CT-clamp meters also report power factor (feature #59)
                m["pf"] = round(0.84 + 0.03 * ((t * 7919) % 100) / 100, 3)
                m["temp_c"] = round(41 + 14 * (t / ticks) ** 2 + ((t * 31) % 10) / 10, 1)  # bearing housing warming (#12)
                sag = any(abs(t - k * ticks // 5) < 3 for k in (2, 3, 4))                     # three supply sags (#28)
                m["v"] = round((362 if sag else 412) + ((t * 13) % 9), 1)
            ts = start + t * dt
            m["op"] = OPS[0] if (t * 2) // ticks == 0 else OPS[1]   # shift A then shift B (#62)
            if dev == "cnc-07" and t == int(ticks * 0.78):
                m["note"] = "स्पिंडल से घरघराहट की आवाज़ आ रही है, बेयरिंग देखें"  # operator voice note (#61)
            batch.append(signer.sign(m, ts=ts))
        for rec in batch:
            ledger.append(rec["body"], rec["sig"])
    # Neighbouring machines in the forge co-sign every 8th record they heard (witness co-signing, #32).
    import base64, json as _json
    pfw = [c[0] for c in CLUSTER]
    for i, dev in enumerate(pfw):
        w = pfw[(i + 1) % len(pfw)]
        rows = ledger.records(dev, limit=5000)
        with ledger.lock, ledger.db:
            for r in rows[::8]:
                msg = __import__("hashlib").sha256(b"candor-witness:" + bytes.fromhex(r["hash"])).digest()
                ledger.db.execute("INSERT OR IGNORE INTO witnesses(target_hash,target_device,witness_device,sig,evidence,ts) VALUES(?,?,?,?,?,?)",
                                  (r["hash"], dev, w, base64.b64encode(signers[w].key.sign(msg)).decode(), _json.dumps({"audio_db": -40}), r["ts"]))
    ledger.anchor()
