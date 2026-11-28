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

## Judges: start here: the Factory Twin

<p align="center"><img src="docs/img/twin-floor.gif" width="49%" alt="The Factory Twin floor running a shift: CNC-01 machining batch B-0248, parts flowing to quality, the live evidence stream on the left"> <img src="docs/img/twin-alert.gif" width="49%" alt="10:53: CNC-01 flags an abnormal condition, shown with an amber ring around the machine"></p>

**▶ Demo video (4:10): https://youtu.be/OQysD1klWu4** · file: [`docs/media/Candor_launch_AI_voice.mp4`](docs/media/Candor_launch_AI_voice.mp4) · script and claims table: [`docs/demo/AI_VOICE_CUT.md`](docs/demo/AI_VOICE_CUT.md)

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

## Everything else that's built (supporting and roadmap)

All 21 core features ([docs/FEATURES.md](docs/FEATURES.md)) and all 52 extended ideas ([docs/IDEAS.md](docs/IDEAS.md)) are implemented end to end, each with an API test. Highlights:

* **Sense:** phone sensor (no install, phone-grade and experimental), a 20 s per-machine baseline, rule-based fault-class hypotheses, wear trend, idle burn, Linux edge daemon (CT clamp, power factor, voltage, temperature), offline store-and-forward, room-noise reference, camera tachometer, oil level, magnetometer.
* **Prove:** signed hash chain, Merkle anchoring, Bitcoin timestamps, ZK carbon-intensity and uptime proofs, W3C Verifiable Credential export, offline verification HTML, key rotation and revocation, witness co-signing, WebAuthn hardware binding, tamper heatmap, machine passport, 2036 capsule.
* **Decide:** maintenance, CBAM, root-cause and spare-parts agents, the skeptic auditor, agent disagreements, human sign-off (hash-chained), drift guard, counterfactuals, "ask your machine".
* **Money:** EU border bill vs default values, India CCTS, tariff-aware scheduling, solar attribution, warranty claims, insurance dossier, verified-hour leasing, green-loan offers, invoice-linked passports, supplier roll-up.
* **People & cluster:** Google sign-in with owner, operator and bank roles; invites; consent ledger; scoped disclosure links; Hindi, Marathi and Malwi voice; watch haptics and safety voice; SMS for feature phones; WhatsApp night guardian; fitter jobs; operator skill passports; cluster carbon map; pooled spares; grid demand response; ONDC trust badge; federated fault model.

### What's real and what's illustrative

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
