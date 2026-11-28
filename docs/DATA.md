# Factory Twin data sources

| Used as | Dataset | Licence / terms | How we got it | Integrity |
|---|---|---|---|---|
| Machine signals (CNC-01, CNC-02) | **NASA Milling dataset**, Agogino & Goebel, BEST Lab, UC Berkeley; NASA Prognostics Center of Excellence Data Repository. 16 cases, 167 runs; spindle vibration, table vibration, acoustic emission (spindle, table), spindle-motor current AC/DC at 250 Hz, 9,000 samples per run; measured flank wear VB. | NASA open data (public) | Mirror `huggingface.co/datasets/jonasmaltebecker/nasa_milling` (`data.parquet`), because the NASA portal was not reachable from the build environment | sha256 recorded in `server/fixtures/twin.json → sources` |
| Plant aggregate meter | **UCI Steel Industry Energy Consumption** (UCI ML Repository id 851), DAEWOO Steel, Gwangyang, South Korea, 2018, 15-min resolution, 35,040 rows | CC BY 4.0 | GitHub LFS mirror; verified against the LFS pointer's sha256 | `9b1cee6f9cb9cd9df2b95814ca90a9a2ff15b7f5f1fba0fae3c643e82072eacc` |

**Rebuild the fixtures:** `python3 tools/build_twin_fixtures.py mill.parquet Steel_industry_data.csv`.
This writes `server/fixtures/twin.json`: per-run and per-6-second-window features plus a 300-point vibration preview, and ten weekday 08:00–16:00 meter shifts. Raw files are not committed.

**What is synthetic:** the factory (Indore Components), work orders, material lots and their supplier factor, output and scrap counts, calibration certificates, and the machine power model's constants (11 kW rated, 0.85 utilisation). All are fixtures, labelled in the UI.

**Evaluation (reproducible, `server/twin.py → evaluation()`):** abnormal-condition score vs measured flank wear VB, per case, with each machine's baseline taken from its first 3 runs' steady-cutting windows. Median Spearman ρ = 0.89 across 14 cases (142 runs). Two cases are weak (case 2: −0.26, case 12: 0.03), and the app shows them. This is a rank correlation with wear, not a failure-prediction accuracy.
