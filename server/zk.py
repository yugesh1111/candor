"""Zero-knowledge carbon-intensity proof (feature #11), Groth16 over BN254 via circom + snarkjs.

Private: energy (Wh), parts produced, salt.  Public: grid factor (mg/Wh), threshold (mg/part),
and a Poseidon commitment to the private values. The buyer learns only "intensity <= threshold".
If the circuit cannot run (no Node), the certificate still ships signed, marked zk: unavailable.
"""
from __future__ import annotations

import json
import secrets
import shutil
import subprocess
from pathlib import Path

ZK = Path(__file__).resolve().parent.parent / "zk"


def backend() -> str:
    return "groth16-bn254" if shutil.which("node") and (ZK / "node_modules" / "snarkjs").exists() else "unavailable"


def prove_intensity(kwh: float, parts: int, ef_kg_kwh: float, threshold_kg_per_part: float) -> dict:
    energy_wh = int(round(kwh * 1000))
    ef_mg_per_wh = int(round(ef_kg_kwh * 1000))          # 0.716 kg/kWh == 716 mg/Wh
    thr_mg = int(round(threshold_kg_per_part * 1_000_000))
    public = {"ef_mg_per_wh": ef_mg_per_wh, "threshold_mg_per_part": thr_mg}
    meets = energy_wh * ef_mg_per_wh <= thr_mg * parts
    if not meets:
        return {"backend": backend(), "status": "not_met", "public": public,
                "note": "Intensity is above the threshold, so no proof exists. Candor refuses to issue a false claim."}
    if backend() == "unavailable":
        return {"backend": "unavailable", "status": "skipped", "public": public}
    inp = {"energy_wh": energy_wh, "parts": int(parts), "salt": str(secrets.randbits(248)), **public}
    try:
        out = subprocess.run(["node", str(ZK / "prove.js"), json.dumps(inp)], capture_output=True, text=True, timeout=60, check=True)
        res = json.loads(out.stdout)
    except Exception as e:
        return {"backend": backend(), "status": "error", "public": public, "error": str(e)[:300]}
    # publicSignals order: [commitment (output), ef_mg_per_wh, threshold_mg_per_part]
    return {"backend": "groth16-bn254", "status": "proved", "public": public, "commitment": res["publicSignals"][0],
            "proof": res["proof"], "publicSignals": res["publicSignals"], "self_check": res["selfCheck"],
            "verification_key": "/static/zk/verification_key.json"}


def prove_uptime(run_intervals: int, total_intervals: int, threshold_pct: float) -> dict:
    """#37: prove uptime >= threshold without revealing interval counts (Groth16, circuit zk/uptime.circom)."""
    bp = int(round(threshold_pct * 100))
    public = {"threshold_bp": bp}
    if total_intervals < 1 or run_intervals * 10000 < bp * total_intervals:
        return {"status": "not_met", "public": public, "note": "Uptime is below the threshold, so no proof exists."}
    if backend() == "unavailable":
        return {"backend": "unavailable", "status": "skipped", "public": public}
    inp = {"run_intervals": int(run_intervals), "total_intervals": int(total_intervals), "salt": str(secrets.randbits(248)), **public}
    try:
        out = subprocess.run(["node", str(ZK / "prove.js"), "uptime", json.dumps(inp)], capture_output=True, text=True, timeout=60, check=True)
        res = json.loads(out.stdout)
    except Exception as e:
        return {"backend": backend(), "status": "error", "public": public, "error": str(e)[:300]}
    return {"backend": "groth16-bn254", "status": "proved", "public": public, "commitment": res["publicSignals"][0],
            "proof": res["proof"], "publicSignals": res["publicSignals"], "self_check": res["selfCheck"],
            "verification_key": "/static/zk/uptime_vk.json"}
