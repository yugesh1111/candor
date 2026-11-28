"""Build the Factory Twin fixtures from two public datasets (raw files are NOT committed; see docs/DATA.md).

  NASA Milling (Agogino & Goebel, BEST Lab UC Berkeley; NASA PCoE Data Repository)
     mirror: huggingface.co/datasets/jonasmaltebecker/nasa_milling  data.parquet
  UCI Steel Industry Energy Consumption (id 851, CC BY 4.0) - DAEWOO Steel, Gwangyang, South Korea, 2018
     file: Steel_industry_data.csv   sha256 9b1cee6f9cb9cd9df2b95814ca90a9a2ff15b7f5f1fba0fae3c643e82072eacc

  python3 tools/build_twin_fixtures.py <mill.parquet> <Steel_industry_data.csv>  ->  server/fixtures/twin.json
"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

FS = 250.0  # NASA milling sampling rate, Hz
SIGNALS = ("vib_spindle", "vib_table", "AE_spindle", "smcAC")


def features(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=float)
    d = x - x.mean()
    rms = float(np.sqrt((d ** 2).mean()))
    peak = float(np.abs(d).max())
    kurt = float(((d ** 4).mean()) / (rms ** 4 + 1e-12))
    spec = np.abs(np.fft.rfft(d * np.hanning(len(d))))
    freqs = np.fft.rfftfreq(len(d), 1 / FS)
    k = int(np.argmax(spec[1:]) + 1)
    return {"rms": round(rms, 6), "peak": round(peak, 6), "crest": round(peak / (rms + 1e-12), 4),
            "kurtosis": round(kurt, 4), "f_peak_hz": round(float(freqs[k]), 3)}


def main(mill_path, steel_path):
    mill = pd.read_parquet(mill_path)
    raw_sha = {"mill.parquet": hashlib.sha256(Path(mill_path).read_bytes()).hexdigest(),
               "Steel_industry_data.csv": hashlib.sha256(Path(steel_path).read_bytes()).hexdigest()}
    runs = []
    for _, r in mill.sort_values(["case", "run"]).iterrows():
        f = {s: features(r[s]) for s in SIGNALS}
        # six consecutive 6-second windows per run: each simulated reading is a distinct real measurement
        wins = [{s: features(np.asarray(r[s], dtype=float)[k * 1500:(k + 1) * 1500]) for s in SIGNALS} for k in range(6)]
        v = np.asarray(r["vib_spindle"], dtype=float)
        trace = v[: 9000: 30].round(4).tolist()  # 300-point preview of the measured spindle vibration
        runs.append({"case": int(r["case"]), "run": int(r["run"]), "VB": None if pd.isna(r["VB"]) else float(r["VB"]),
                     "time_min": int(r["time"]), "DOC": float(r["DOC"]), "feed": float(r["feed"]), "material": int(r["material"]),
                     "features": f, "windows": wins, "trace_vib_spindle": trace})
    steel = pd.read_csv(steel_path, sep=None, engine="python")
    steel.columns = [c.strip().lstrip("﻿") for c in steel.columns]
    steel["date"] = pd.to_datetime(steel["date"], format="%d/%m/%Y %H:%M", errors="coerce").fillna(
        pd.to_datetime(steel["date"], format="%d.%m.%Y %H:%M", errors="coerce"))
    out = {"sources": raw_sha, "milling_runs": runs,
           "steel_rows": len(steel), "steel_days": {}}
    # keep a handful of weekday shifts (08:00-16:00, 15-min resolution) for the plant meter replay
    steel["day"] = steel["date"].dt.date
    for day, g in steel.groupby("day"):
        g = g[(g["date"].dt.hour >= 8) & (g["date"].dt.hour < 16)]
        if len(g) == 32 and g["WeekStatus"].iloc[0] == "Weekday":
            out["steel_days"][str(day)] = [{"t": t.strftime("%H:%M"), "kwh": float(k), "pf": float(p), "load": str(l)}
                                          for t, k, p, l in zip(g["date"], g["Usage_kWh"], g["Lagging_Current_Power_Factor"], g["Load_Type"])]
        if len(out["steel_days"]) >= 10:
            break
    dst = Path(__file__).resolve().parent.parent / "server" / "fixtures" / "twin.json"
    dst.parent.mkdir(exist_ok=True)
    dst.write_text(json.dumps(out, separators=(",", ":")))
    print("wrote", dst, round(dst.stat().st_size / 1e6, 2), "MB", len(runs), "runs", len(out["steel_days"]), "shifts")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
