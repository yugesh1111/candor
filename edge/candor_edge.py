#!/usr/bin/env python3
"""Candor edge daemon for Linux (Raspberry Pi / any old laptop) — feature #6 and #7.

  * Holds the machine's Ed25519 key on the box (~/.candor/<device>.key). The server never sees it.
  * Reads energy from a CT-clamp meter on a serial port (one line of watts per reading, e.g. from
    a ₹600 PZEM-004T + USB-TTL), or simulates a machine with --simulate.
  * Signs every reading, chains it to the previous one, and queues it on disk. If the network is
    down for hours, the queue keeps growing with the chain intact and is flushed when it returns.

  python3 edge/candor_edge.py --server http://localhost:8000 --device pi-press-02 \
      --machine "Hydraulic Press 02" --serial /dev/ttyUSB0
  python3 edge/candor_edge.py --server http://localhost:8000 --device sim-01 --simulate degrading
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import random
import time
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

GENESIS = "0" * 64


class Signer:
    """Builds and signs chained records exactly as server/ledger.py expects."""

    def __init__(self, device: str, key: Ed25519PrivateKey | None = None, seq: int = 0, prev: str = GENESIS):
        self.device, self.key, self.seq, self.prev = device, key or Ed25519PrivateKey.generate(), seq, prev

    @classmethod
    def load(cls, device: str, home: Path) -> "Signer":
        home.mkdir(parents=True, exist_ok=True)
        p = home / f"{device}.key"
        if p.exists():
            key = Ed25519PrivateKey.from_private_bytes(p.read_bytes())
        else:
            key = Ed25519PrivateKey.generate()
            p.write_bytes(key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()))
            p.chmod(0o600)
        return cls(device, key)

    @property
    def pubkey(self) -> str:
        raw = self.key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        return base64.b64encode(raw).decode()

    def sign(self, m: dict, ts: float | None = None) -> dict:
        self.seq += 1
        body = json.dumps({"v": 1, "device": self.device, "seq": self.seq, "prev": self.prev,
                           "ts": round(ts if ts is not None else time.time(), 3), "m": m}, separators=(",", ":"))
        h = hashlib.sha256(body.encode()).hexdigest()
        self.prev = h
        return {"body": body, "sig": base64.b64encode(self.key.sign(bytes.fromhex(h))).decode()}


# ---------------------------------------------------------------- machine simulator
PROFILES = {
    #             idle prob, fault,        degrade start (fraction of run), efficiency
    "healthy":   (0.10, None, None, 0.92),
    "degrading": (0.15, "bearing", 0.70, 1.00),
    "idle_heavy": (0.45, None, None, 1.05),
    "imbalance": (0.18, "imbalance", 0.30, 1.00),
    "average":   (0.22, "looseness", 0.85, 1.00),
}


class MachineSim:
    def __init__(self, profile: str, rated_kw: float, idle_kw: float, total_ticks: int, seed: int = 0):
        self.idle_p, self.fault, self.deg_start, self.eff = PROFILES[profile]
        self.rated_kw, self.idle_kw, self.total, self.t = rated_kw, idle_kw, total_ticks, 0
        self.rng = random.Random(seed)
        self.state, self.cycle_s = "run", 0.0

    def step(self, dt: float) -> dict:
        self.t += 1
        frac = self.t / max(1, self.total)
        r = self.rng
        if r.random() < 0.08:  # state changes
            self.state = "idle" if (self.state == "run" and r.random() < self.idle_p * 2) else "run"
        if 0.48 < frac < 0.52:
            self.state = "off"  # lunch break
        elif self.state == "off":
            self.state = "run"
        health = 91 + r.gauss(0, 1.8)
        fault = "none"
        if self.fault and self.deg_start is not None and frac > self.deg_start:
            k = (frac - self.deg_start) / (1 - self.deg_start)
            health -= (52 if self.fault == "bearing" else 22) * k ** 1.4
            if health < 78:
                fault = self.fault
        health = max(5.0, min(100.0, health))
        kw = {"run": self.rated_kw * r.uniform(0.82, 0.98) * self.eff, "idle": self.idle_kw * r.uniform(0.9, 1.1), "off": 0.05}[self.state]
        parts = 0
        if self.state == "run":
            self.cycle_s += dt
            if self.cycle_s >= 75:
                parts, self.cycle_s = int(self.cycle_s // 75), self.cycle_s % 75
        rms = {"run": 0.32, "idle": 0.08, "off": 0.005}[self.state] * (1 + (100 - health) / 60) * r.uniform(0.9, 1.1)
        return {"health": round(health, 1), "score": round((100 - health) / 10, 2), "state": self.state, "fault": fault,
                "rms": round(rms, 4), "kw": round(kw, 3), "kwh": round(kw * dt / 3600, 6), "parts": parts}


# ---------------------------------------------------------------- serial CT clamp
def read_watts(port: str) -> float | None:
    try:
        with open(port, "r", errors="ignore") as f:
            line = f.readline().strip()
        return float(line.split(",")[0])
    except Exception:
        return None


def state_from_kw(kw: float, rated: float) -> str:
    return "off" if kw < 0.05 * rated else "idle" if kw < 0.45 * rated else "run"


# ---------------------------------------------------------------- daemon loop
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://localhost:8000")
    ap.add_argument("--device", required=True)
    ap.add_argument("--machine", default="Edge machine")
    ap.add_argument("--serial", help="serial device streaming watts per line (CT clamp meter)")
    ap.add_argument("--simulate", choices=list(PROFILES), help="simulate a machine instead of reading a meter")
    ap.add_argument("--rated-kw", type=float, default=7.5)
    ap.add_argument("--idle-kw", type=float, default=2.2)
    ap.add_argument("--interval", type=float, default=5.0)
    ap.add_argument("--invite", help="factory invite code (from the owner's Factory page)")
    ap.add_argument("--home", default=str(Path.home() / ".candor"))
    a = ap.parse_args()

    import httpx

    home = Path(a.home)
    signer = Signer.load(a.device, home)
    queue = home / f"{a.device}.queue.jsonl"
    meta = {"rated_kw": a.rated_kw, "idle_kw": a.idle_kw}
    client = httpx.Client(base_url=a.server, timeout=10)

    def sync_head():
        client.post("/api/devices", json={"device_id": a.device, "pubkey": signer.pubkey, "machine": a.machine, "kind": "edge", "meta": meta, "invite": a.invite}).raise_for_status()
        if not queue.exists() or not queue.read_text().strip():
            h = client.get(f"/api/devices/{a.device}/head").json()
            signer.seq, signer.prev = h["seq"], h["hash"]

    online = False
    try:
        sync_head(); online = True
    except Exception as e:
        print("offline at start, queueing locally:", e)
        state = home / f"{a.device}.state.json"
        if state.exists():
            s = json.loads(state.read_text()); signer.seq, signer.prev = s["seq"], s["prev"]

    sim = MachineSim(a.simulate, a.rated_kw, a.idle_kw, total_ticks=720, seed=7) if a.simulate else None
    print(f"candor-edge {a.device} pubkey={signer.pubkey[:16]}… mode={'sim:' + a.simulate if sim else a.serial}")
    while True:
        if sim:
            m = sim.step(a.interval); m["src"] = "simulated"
        else:
            w = read_watts(a.serial) if a.serial else None
            if w is None:
                time.sleep(a.interval); continue
            kw = w / 1000
            m = {"kw": round(kw, 3), "kwh": round(kw * a.interval / 3600, 6), "state": state_from_kw(kw, a.rated_kw),
                 "health": 100, "score": 0, "fault": "none", "rms": 0, "parts": 0, "src": "metered"}
        rec = signer.sign(m)
        with queue.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        (home / f"{a.device}.state.json").write_text(json.dumps({"seq": signer.seq, "prev": signer.prev}))
        try:
            if not online:
                sync_head(); online = True
            items = [json.loads(l) for l in queue.read_text().splitlines() if l.strip()]
            for i in range(0, len(items), 200):
                client.post("/api/records", json=items[i:i + 200]).raise_for_status()
            queue.write_text("")
            print(f"seq {signer.seq} {m['state']:4} {m['kw']:.2f} kW  synced {len(items)}")
        except Exception as e:
            online = False
            print(f"seq {signer.seq} queued offline ({e.__class__.__name__})")
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
