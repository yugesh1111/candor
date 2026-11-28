# Candor
### Verifiable industrial intelligence: one machine, one production batch, one trustworthy record of what happened.

**BUILD 2036 · Manufacturing Renaissance** · [▶ Demo video](https://youtu.be/OQysD1klWu4) · [Live prototype](https://candor-build2036.onrender.com) · [Deck (PDF)](docs/Candor_BUILD2036_Hack2skill.pdf)

Existing factory systems monitor machines. Carbon platforms calculate emissions from bills after the fact. **Candor connects the two through a tamper-evident production evidence layer.** It:
- captures what happened on the factory floor
- ties every measurement to its production batch
- detects abnormal machine behaviour
- attributes emissions to individual batches
- lets a buyer inspect the evidence themselves, without seeing the manufacturer's confidential data

---

## ▶ Watch it

[![Candor launch film (4:10), click to watch on YouTube](docs/media/Candor_YouTube_thumbnail.jpg)](https://youtu.be/OQysD1klWu4)

**Demo video (4:10):** https://youtu.be/OQysD1klWu4 · **Live prototype:** https://candor-build2036.onrender.com (no sign-in) · **Deck:** [PDF](docs/Candor_BUILD2036_Hack2skill.pdf)

## See it in motion

Every clip below is the running app. Nothing is mocked up.

| | |
|---|---|
| <img src="docs/img/twin-floor.gif" alt="The Factory Twin floor running a shift"><br>**The Factory Twin runs a full shift.** CNC-01 machines batch B-0248. Parts flow from the material rack to quality and into the good and scrap bins, and every event lands in the signed stream on the left. | <img src="docs/img/twin-alert.gif" alt="CNC-01 flagged with an amber ring"><br>**10:53: the machine knew.** CNC-01 drifts off its own baseline. Candor raises an abnormal condition, and the amber ring stays while B-0249 runs on the worn tool. |
| <img src="docs/img/sim-telemetry.gif" alt="Real NASA vibration signal and health score"><br>**Real signals, replayed live.** Spindle vibration from NASA's milling experiments, with the abnormal-condition score crossing its threshold twice in a row. | <img src="docs/img/sim-closeups.gif" alt="Material lot scan and plant meter close-ups"><br>**Everything on the record.** Material lot L-101 is scanned, and the plant meter (real UCI steel-plant load) signs a reading every 15 minutes. |
| <img src="docs/img/sim-shift-end.gif" alt="Good and scrap bins at shift end"><br>**Shift end: 559 good, 41 scrap.** Quality and dispatch count every part per batch. | <img src="docs/img/card-plus57.gif" alt="+57% energy per good part"><br>**The insight.** The deferred tool change costs 57% more energy per good part (26.3 kWh ÷ 196 → 38.2 kWh ÷ 181). |
| <img src="docs/img/feat-tamper-quarantine.gif" alt="Tampering caught, batch quarantined"><br>**Let's cheat.** A dishonest operator edits B-0250's scrap from 18 to 5 in the database. The batch is quarantined, its claim withheld, and the buyer's browser names the altered record. | <img src="docs/img/sim-floor-attacks.gif" alt="Attacks pinned on the factory floor"><br>**Attacks land on the floor.** Deleted records are rejected at ingest, and a hand-declared energy bill is pinned for review in the factory's own evidence stream. |
| <img src="docs/img/feat-attack-console.gif" alt="Seven attacks"><br>**Seven attacks, each flagged.** Tampered scrap, replayed readings, deleted records, backdated notes, missing material, a suspicious bill and an expired calibration. Each one has an automated test. | <img src="docs/img/feat-passport-verify.gif" alt="Buyer passport re-verified in the browser"><br>**The buyer's passport.** It shows inputs, factors and provenance, then re-verifies all 35 records (hash, Ed25519 signature, chain link) in the buyer's own browser. |
| <img src="docs/img/feat-verifier-signs.gif" alt="Independent verifier signs"><br>**Independently verified.** A verifier signs the evidence digest. If the evidence changes, the signature voids itself. | <img src="docs/img/feat-zk-certificate.gif" alt="Zero-knowledge certificate"><br>**A zero-knowledge certificate.** A Groth16 proof of a carbon bound, checked in the buyer's browser without revealing the energy bill. |
| <img src="docs/img/feat-owner-ask-agents.gif" alt="Owner dashboard: ask the machine, agents"><br>**The owner's view.** Ask the machine and get answers only from signed records. Agents draft the words while a skeptic re-derives every number. | <img src="docs/img/feat-phone-sensor.gif" width="45%" alt="Phone as a signed sensor"><br>**Any phone becomes a signed sensor.** It learns a machine's healthy sound in 20 seconds and signs every reading on the device. |

## How it works

1. **Capture.** A phone on each machine, a clamp-on meter per plant and the operator's scans (lot, batch, quality) create events where they happen.
2. **Sign.** Each device signs its own record (Ed25519) before it leaves the floor. The private key never leaves the device.
3. **Chain.** The ledger checks every signature, sequence number and chain link, then Merkle-anchors the history and timestamps it.
4. **Analyse.** Each machine is scored against its own healthy baseline, and energy and emissions are attributed to each production batch.
5. **Audit.** An adversarial auditor runs 10 checks: integrity, replay, gaps, clock, material, calibration, energy, plausibility, completeness and incidents.
6. **Status.** Every batch is *Calculated*, *Evidence checked* or *Independently verified*. If any check fails, it is *Quarantined*: the claim is withheld and history is never rewritten.
7. **Passport.** The buyer opens the batch, by QR or link, and re-verifies every record in their own browser.
8. **Act.** The owner gets alerts and decisions, a verifier signs, and the buyer gets a zero-knowledge certificate.

## Judges: start here: the Factory Twin



**Open the app's home page. No sign-in needed.** It's a virtual machining unit in Indore that plays a full 08:00–16:00 shift in about two minutes:

| | |
|---|---|
| **Real data** | CNC signals are replayed from the **NASA Milling dataset** (real measured spindle vibration, acoustic emission and spindle-motor current, with measured tool wear). The plant meter replays **real 15-minute load from a steel plant** (UCI dataset). Factory, orders, lots and output are synthetic and labelled as such. |
| **What you'll see** | At 10:53 Candor flags an abnormal operating condition on CNC-01. The operator defers the tool change, and the next batch runs on a worn tool: **energy per good unit +57%, scrap 4 → 19.** This is measured in the replayed data, not claimed. |
| **Try to fool it** | Seven buttons perform real manipulations: edit a signed scrap count, replay an old reading, delete records, backdate a note, run a batch with no material, declare a fake energy figure, withdraw a calibration. Each is caught by a named check, never spills into other batches, and **never rewrites history**. |
| **The buyer** | Open any batch passport (`/batch/B-0248`). It re-verifies every contributing record's hash, Ed25519 signature and chain link **in your browser**, and shows the calculation, provenance, evidence checks and verifier status. A tampered batch's claim is **withheld**. |
| **Proof it works** | `pytest`: 30 test groups, including every attack scenario (`tests/test_twin.py`). `node tests/smoke.js`: the full journey in a real browser. |

### Three statuses, never blurred
1. **Calculated**: Candor produced the figure.
2. **Evidence checked**: every adversarial check passed (integrity, replay, gaps, clock, material lineage, calibration, energy reconciliation, plausibility, completeness, ingest incidents).
3. **Independently verified**: an independent verifier signed the evidence digest. The signature **voids automatically** if the evidence changes afterwards.

### What Candor does *not* claim
- Signatures prove a record hasn't changed since the device signed it, **not** that the reading was physically true. That's why calibration, counters, clocks and energy reconciliation are checked separately.
- The zero-knowledge proofs prove a stated computation over committed inputs. They do **not** make the input numbers correct.
- A passport is an evidence and calculation package, **not a CBAM certificate.** CBAM applicability depends on the product's CN code, and actual emissions used under CBAM must be verified by an accredited verifier.
- The Twin is a reproducible validation environment. It doesn't show a real factory being monitored or real savings being achieved.

### How good is the anomaly score? (measured, not asserted)
- **Setup:** each machine's baseline comes from its own first runs. The score is tested against measured flank wear in the NASA data.
- **Result:** median Spearman **ρ = 0.89 across 14 cases (142 runs)**.
- **Weak cases:** two cases are weak (−0.26 and 0.03), and the app shows them. See [docs/DATA.md](docs/DATA.md).

---

## Who it's for

| | Uses | Why they care |
|---|---|---|
| **Owner** of a 20–200 person export unit (forging, casting, machining) | Factory Twin / floor dashboard, batch passports, decisions | Unplanned stops and wasted energy cost money they can't see per batch. Since 2026, EU importers of CBAM-covered goods either use default values or report actual emissions that an accredited verifier must verify, so suppliers who can show their evidence are easier to buy from. |
| **Operator / fitter** | Phone sensor, watch alerts, Hindi/Marathi/Malwi briefings, voice notes | Hands stay on the machine, and the information arrives in their own language. |
| **EU buyer** | QR → batch passport (`/batch/…`), no account | Re-checks the signed evidence in their own browser instead of taking it on trust. |
| **Bank / insurer / OEM** | Green-loan desk, scoped disclosure links | Lends and insures against evidence, not paperwork. |

## How the trust works

```mermaid
flowchart LR
  P[Phone / Linux edge box<br/>Ed25519 key never leaves it] -- signed, hash-chained records --> S[(Ledger)]
  S -- every minute --> M[Merkle root<br/>public anchor log] -- OpenTimestamps --> B[Bitcoin]
  S --> A[Agents<br/>maintenance · CBAM · root cause · parts] --> K{Skeptic auditor<br/>re-derives every number}
  S --> Z[Batch attribution<br/>+ adversarial auditor] --> C[Batch passport + QR]
  C --> V[Buyer's browser re-verifies:<br/>every record's hash · signature · chain link]
```

* **Signed at the source.** `hash = sha256(body)` and `sig = Ed25519(hash)`. The record body is stored verbatim, and every body names the previous hash.
* **Agents can't make numbers up.** Each claim cites ledger hashes. The auditor recomputes it from signed records and marks it *Verified*, *Mismatch* or *Uncited*. An LLM, when configured, only rewrites wording, and any number it adds is caught.
* **Private by default.** Optional Groth16 circuits (`zk/*.circom`) prove a carbon-intensity or uptime bound over committed inputs while hiding them. They prove the computation, not that the inputs were physically correct.

## The full feature list: 85 features, all running

Every feature below is implemented end to end (API + UI) and covered by an automated test. Click any section to expand it. The first table is what the demo shows; the rest is the platform around it, detailed in [docs/FEATURES.md](docs/FEATURES.md) and [docs/IDEAS.md](docs/IDEAS.md).

<details open><summary><b>The Factory Twin and evidence layer</b> (12)</summary>

| # | Feature | What it does |
|---|---|---|
| 1 | **Factory Twin, public and no sign-in** | A full shift of a fictional Indore machine shop, playable by anyone |
| 2 | **Real-data replay** | Machine signals from the NASA Milling dataset; plant meter from a real steel plant's 15-minute load (UCI) |
| 3 | **Live isometric factory floor** | Machines light up, spindle speed follows measured current, parts flow rack → CNC → quality → good/scrap bins, meter dial moves |
| 4 | **Abnormal-condition score** | Per-machine baseline z-score, alert on two consecutive readings; median ρ 0.89 against measured tool wear (14 cases) |
| 5 | **Batch attribution** | Energy and kg CO₂e per good part, every input tagged measured, calculated or declared |
| 6 | **Adversarial auditor** | 10 checks: integrity, replay, gaps, clock, material, calibration, energy, plausibility, completeness, incidents |
| 7 | **Attack console** | 7 one-click manipulations against the real ledger, each caught, each with an automated test |
| 8 | **Quarantine without rewriting history** | A failed batch's claim is withheld; original records stay and the finding is attached |
| 9 | **Batch passport** | Inputs, factors, provenance, checks and lineage on one page with a QR |
| 10 | **In-browser verification** | The buyer's browser re-checks every record's hash, Ed25519 signature and chain link (WebCrypto) |
| 11 | **Three honest statuses + independent verifier** | Calculated → Evidence checked → Independently verified; the verifier's signature voids if evidence changes |
| 12 | **Evaluation & honesty panels** | Weak cases shown; what's real, what's synthetic and what isn't claimed, on screen |

</details>

<details><summary><b>Sense: the machine</b> (16)</summary>

| # | Feature | What it does |
|---|---|---|
| 13 | **Phone-as-sensor, zero hardware** | Any ₹5k Android clamped to a machine, opened as a web app (no install) |
| 14 | **20-second "healthy fingerprint"** | Each machine learns its own normal on the device, no training data |
| 15 | **Sound + vibration fusion fault classifier** | Imbalance / bearing wear / looseness from spectral bands |
| 16 | **Time-to-failure with a confidence band** | Trend extrapolation, "stop within ~40 min" |
| 17 | **Idle-burn detector** | Off / idle / cutting states → rupees wasted while the machine idles |
| 18 | **Linux edge daemon** | Raspberry Pi / old laptop reads a CT-clamp energy meter, runs fully offline |
| 19 | **Offline store-and-forward with chain intact** | No internet for hours, still a valid record |
| 20 | **Shop-floor noise immunity** | A second phone records the room, and Candor subtracts it so the neighbour's press doesn't trigger alarms |
| 21 | **Magnetometer current sensing** | The phone's compass picks up the motor's 50 Hz magnetic field, giving load with no CT clamp |
| 22 | **Camera tachometer** | Point the camera at a chalk mark on a pulley to get RPM from the frame flicker |
| 23 | **Thermal proxy** | The phone's own battery temperature, while clamped to the casing, trends with bearing heat |
| 24 | **Coolant / oil-level check with the camera** | Snap a photo of the sight glass and read the level |
| 25 | **Tool-wear clock** | Count cutting seconds per tool insert and warn before the insert dulls |
| 26 | **Power-quality sentry** | Voltage-sag events from the CT clamp, the #1 hidden killer of motors in MP industrial areas |
| 27 | **"Listen like a fitter" mode** | Plays the machine's anomaly band out loud, shifted to the audible range, so a fitter can hear what the model hears |
| 28 | **Retrofit QR tag** | Each machine gets a printed QR; scanning it opens its live health and passport |

</details>

<details><summary><b>Prove: the trust layer</b> (16)</summary>

| # | Feature | What it does |
|---|---|---|
| 29 | **Every reading signed at the edge (Ed25519)** | Data becomes evidence, not a claim |
| 30 | **Hash-chained ledger** | Change one number anywhere and the chain breaks |
| 31 | **Merkle anchoring to a public transparency log** | Hourly root, anyone can check inclusion |
| 32 | **Zero-knowledge carbon certificate** | Proves kg CO₂ per part is below a limit without revealing volumes or energy bills |
| 33 | **Buyer QR verify page that trusts no server, not even ours** | Signatures and Merkle proofs checked in the buyer's browser |
| 34 | **Machine Passport** | The lifetime signed health record travels with the machine and raises its resale value |
| 35 | **Bitcoin timestamping via OpenTimestamps** | Anchor roots in Bitcoin for free, with no token and no gas |
| 36 | **Witness co-signing** | A neighbouring machine's phone co-signs "I heard machine 7 running at 10:02", which makes faking production much harder |
| 37 | **Device attestation** | Android Key Attestation proves the key lives in the phone's secure hardware |
| 38 | **Key rotation and revocation** | A lost phone can be revoked without breaking the history |
| 39 | **Selective disclosure** | Share only the week's maintenance records with an insurer, without the energy data |
| 40 | **W3C Verifiable Credential export** | The carbon certificate as a standard VC, for any wallet or the EU registry |
| 41 | **ZK proof of uptime** | "this machine ran more than 90% of shifts" for a lender, without revealing the order book |
| 42 | **Consent ledger** | Every share of data is itself a signed record the factory can audit |
| 43 | **Tamper heatmap** | A timeline showing exactly which minutes of history have been touched |
| 44 | **Offline verification** | The certificate as a self-contained PDF + QR that verifies with no internet |

</details>

<details><summary><b>Decide: agents that can't make numbers up</b> (15)</summary>

| # | Feature | What it does |
|---|---|---|
| 45 | **Maintenance agent that thinks in rupees** | Ranks fixes by downtime cost avoided |
| 46 | **CBAM agent** | Drafts the EU carbon-border embedded-emissions report for the batch |
| 47 | **Skeptic auditor agent** | Every claim an agent makes must cite ledger hashes, or it's marked unverified |
| 48 | **Carbon per part, not per factory** | Kg CO₂e for each unit shipped |
| 49 | **Green-loan readiness score** | Share a consented, verifiable credential with a bank |
| 50 | **Spare-parts agent** | Matches the predicted bearing to suppliers in Indore and Pithampur, with lead time |
| 51 | **Shift scheduler agent** | Moves energy-heavy jobs to off-peak MP tariff hours (time-of-day tariff savings) |
| 52 | **Root-cause agent** | Correlates faults with operator, shift, material batch and power-quality events |
| 53 | **"Ask your machine" chat** | "Why were you idle on Tuesday?", answered only from signed records with citations |
| 54 | **Warranty-claim agent** | Drafts a claim to the OEM, attaching signed proof the machine was run within spec |
| 55 | **Insurance agent** | Verified maintenance means lower premiums, so it produces a breakdown-insurance dossier |
| 56 | **Counterfactual agent** | "if you had fixed this on Monday, you'd have saved ₹X", which builds trust in the system |
| 57 | **Model-drift guard** | When the machine changes (new tooling), the agent asks to re-learn the baseline instead of raising false alarms |
| 58 | **Agent disagreement log** | The maintenance agent wants to run, the CBAM agent wants to stop idling; the conflict is shown and the owner decides |
| 59 | **Human sign-off** | Every action an agent proposes needs a supervisor's signed approval, which is also recorded |

</details>

<details><summary><b>Money: carbon, energy and finance</b> (9)</summary>

| # | Feature | What it does |
|---|---|---|
| 60 | **Carbon price ticker** | The EU ETS price applied to this batch, "your carbon bill at the EU border is ₹X" |
| 61 | **Default-value comparison** | What the exporter pays using CBAM default values vs Candor's verified actuals, the core sales pitch |
| 62 | **India CCTS readiness** | Also formats data for India's own Carbon Credit Trading Scheme |
| 63 | **Rooftop-solar attribution** | Hours powered by on-site solar get a lower emission factor, provably |
| 64 | **Invoice-linked certificates** | Each GST e-invoice carries a certificate QR |
| 65 | **Supplier-chain roll-up** | A forging unit's certificate feeds into its customer's certificate (scope 3) |
| 66 | **Pay-per-verified-hour leasing** | Machine lenders bill on signed run-hours |
| 67 | **Green-loan marketplace** | SIDBI or bank green-loan offers matched to the readiness score |
| 68 | **Power-factor penalty finder** | MP DISCOMs penalise low power factor; Candor spots it from the CT data |

</details>

<details><summary><b>People: the shop floor</b> (9)</summary>

| # | Feature | What it does |
|---|---|---|
| 69 | **Smartwatch haptic alerts** | Vibration pattern encodes severity, hands stay on the machine |
| 70 | **Hindi voice briefing for operators** | The shift summary spoken in Hindi |
| 71 | **Malwi and Marathi briefings** | Dialects as well as Hindi, for Pithampur's migrant workforce |
| 72 | **Voice log** | The operator says "changed the insert" in Hindi, and it becomes a signed maintenance record |
| 73 | **Operator skill passport** | Signed records of which machines a worker ran well, a portable CV for skilled labour |
| 74 | **Safety interlock advice** | A severe fault plus an operator nearby triggers a loud spoken warning |
| 75 | **Feature-phone access** | Health via a missed call or SMS for owners without smartphones |
| 76 | **Fitter marketplace** | Verified fault + location → nearest certified fitter, with signed proof the job was completed |
| 77 | **Night-shift guardian** | Overnight anomaly → WhatsApp voice note to the owner (in Hindi) |

</details>

<details><summary><b>Cluster and ecosystem</b> (8)</summary>

| # | Feature | What it does |
|---|---|---|
| 78 | **Cluster benchmark** | Compare your machines with anonymised peers in Pithampur |
| 79 | **Cluster carbon map** | Pithampur's aggregated, anonymised emissions map for MPIDC and the state pollution board |
| 80 | **Shared spare-parts pool** | The cluster sees how many machines will need the same bearing next month, so they can buy together |
| 81 | **Grid-stress signal** | The cluster shifts load when the MP grid is stressed, as a demand-response aggregator |
| 82 | **Udyam/ONDC link** | Verified capacity and uptime as a trust badge on ONDC B2B listings |
| 83 | **Federated learning** | The fault model improves across all machines without any factory's raw data leaving its premises |
| 84 | **Open data standard** | Publish the record schema as an open spec so any vendor can produce Candor-verifiable data |
| 85 | **2036 capsule entry** | A sealed Merkle root of today's Pithampur cluster, to be re-verified in 2036 at TiE Global Summit |

</details>

## Engineering at a glance

| | |
|---|---|
| **Code** | ~4,200 lines of Python (FastAPI server, ledger, analytics, agents, edge daemon) · ~4,800 lines of web app (vanilla JS, SVG, Canvas, no build step) · 2 Groth16 circuits |
| **Surface** | 109 API routes · 12 app pages (Factory Twin, owner floor, batch & machine passports, verify, phone sensor, watch, bank, cluster, tags, settings, login) |
| **Tests** | pytest: 30 test groups including one per attack · Playwright judge journey: 96 checks against the live site · browser smoke test over every page and role |
| **Crypto** | Ed25519 · SHA-256 hash chain · Merkle anchoring · OpenTimestamps · W3C Verifiable Credentials (eddsa-jcs-2022) · Groth16 (circom/snarkjs) |
| **Data** | NASA Milling dataset (vibration, acoustic emission, spindle current, tool wear) · UCI Steel Industry Energy Consumption |
| **Deploy** | Docker on Render · live at https://candor-build2036.onrender.com |
| **Film & deck** | The launch film and deck are generated from the running app by scripts in `docs/demo` and `docs/deck` |

## What's real and what's illustrative

* **Real:** all cryptography and ZK proofs, every computation from signed records, Google sign-in, the WebAuthn flow, OpenTimestamps submission, and the WhatsApp Cloud API call when keys are set.
* **Illustrative, clearly labelled in the UI, and swappable via env feeds:** supplier catalogue, tariff shape, lender offers, insurance pricing, the CBAM default value, and the EU carbon price.
* **Simulator when unset:** WhatsApp (messages go to an outbox), the grid signal, and the SMS gateway (any Twilio-style webhook works).
* **Phone-only sensors** (camera, magnetometer, WebAuthn) need a real phone. Their server paths are tested.
* **Demo data:** the seed simulates machines with the same signer the edge daemon uses.

## Run it

```bash
pip install -r requirements.txt
cd zk && npm ci --omit=dev && cd ..
uvicorn server.app:app --port 8000          # open http://localhost:8000/login
```

**Deploy:** Render → *New → Blueprint* → this repo (`render.yaml`, Docker). Set `GOOGLE_CLIENT_ID` to enable Google sign-in. `GEMINI_API_KEY`, `WHATSAPP_TOKEN` and `WHATSAPP_PHONE_ID` are optional.

**Edge box:**

```bash
python3 edge/candor_edge.py --server https://<app> --device press-02 --machine "Hydraulic Press 02" --serial /dev/ttyUSB0 --invite <CODE>
```

`--simulate degrading` runs it without hardware.

## Layout

`server/`: FastAPI. Core: `ledger.py` (chain, Merkle, keys), `analytics.py`, `agents.py`, `auth.py`, `zk.py`. Features: `extras.py` and `wave3.py`–`wave6.py`.
`web/`: the app (vanilla JS, no build step). `edge/`: Linux daemon. `zk/`: circuits and keys. `tests/`: pytest + browser smoke test. `docs/`: plan, features, ideas, record spec (`/api/spec`).

## Team

Built by **Amritha S** and **Yogesh** ([@yugesh1111](https://github.com/yugesh1111)) for BUILD 2036 · Manufacturing Renaissance.
