# Candor
### Every machine, on the record.

**BUILD 2036 · Manufacturing Renaissance** · with Applied AI, Digital Infrastructure, Climate and Indore/MP built in.

Candor keeps Indore's small exporters selling to Europe. A ₹5,000 phone clamped to each old machine predicts breakdowns, and every reading it takes is signed on the spot. Those signed records become carbon certificates that an EU buyer can verify for themselves, without the factory revealing its energy bill or its volumes.

---

## Judges: start here

| | |
|---|---|
| **Try it** | Deploy (below), open `/login` and click **Owner**. The demo factory has 5 machines and 3 hours of signed history, inside a 3-factory Pithampur cluster. |
| **The 90-second story** | 1. **Floor:** CNC Lathe 07 is failing. Health is 37, a bearing fault was heard, and the agents price the fix in rupees. <br>2. **Carbon & buyers → Issue:** a zero-knowledge certificate with a QR code. Open it as the EU buyer: four checks turn green, all computed in *your* browser. <br>3. **Integrity → Edit one reading:** the chain breaks, the heatmap turns red, and every agent claim built on that data is flagged *Mismatch*. Click **Restore**. |
| **On a phone** | Open `/sensor`, press *Create key & start sensors*, and hold the phone on anything that vibrates. It learns that machine's healthy sound in 20 s, then signs a record every 5 s. |
| **Tests** | `python3 -m pytest -q tests`: 12 end-to-end groups covering every API. `node tests/smoke.js`: every page, role and tab in a real browser. |

## Who it's for

| | Uses | Why they care |
|---|---|---|
| **Owner** of a 20–200 person export unit (forging, casting, machining) | Floor dashboard, certificates, decisions | Unplanned stops cost ₹4,500/hour. Since 2026, EU buyers pay a carbon tax at the border (CBAM) and need *verified* data, or they fall back to costly default values and switch suppliers. |
| **Operator / fitter** | Phone sensor, watch alerts, Hindi/Marathi/Malwi briefings, voice notes | Hands stay on the machine, and the information arrives in their own language. |
| **EU buyer** | QR → `/verify/…`, no account | Checks the claim with maths, not with trust. |
| **Bank / insurer / OEM** | Green-loan desk, scoped disclosure links | Lends and insures against evidence, not paperwork. |

## How the trust works

```mermaid
flowchart LR
  P[Phone / Linux edge box<br/>Ed25519 key never leaves it] -- signed, hash-chained records --> S[(Ledger)]
  S -- every minute --> M[Merkle root<br/>public anchor log] -- OpenTimestamps --> B[Bitcoin]
  S --> A[Agents<br/>maintenance · CBAM · root cause · parts] --> K{Skeptic auditor<br/>re-derives every number}
  S --> Z[ZK proof<br/>Groth16: kg CO₂/part ≤ limit] --> C[Certificate + QR]
  C --> V[Buyer's browser verifies:<br/>issuer sig · Merkle path · machine sig · ZK proof]
```

* **Signed at the source.** `hash = sha256(body)` and `sig = Ed25519(hash)`. The record body is stored verbatim, and every body names the previous hash.
* **Agents can't make numbers up.** Each claim cites ledger hashes. The auditor recomputes it from signed records and marks it *Verified*, *Mismatch* or *Uncited*. An LLM, when configured, only rewrites wording, and any number it adds is caught.
* **Private by default.** The carbon and uptime proofs are Groth16 circuits (`zk/*.circom`): the buyer learns the claim is true, and nothing more.

## Everything that's built

All 21 core features ([docs/FEATURES.md](docs/FEATURES.md)) and all 52 extended ideas ([docs/IDEAS.md](docs/IDEAS.md)) are implemented end to end, each with an API test. Highlights:

* **Sense:** phone sensor (no install), a 20 s per-machine baseline, sound and vibration fault classes, time to failure, idle burn, Linux edge daemon (CT clamp, power factor, voltage, temperature), offline store-and-forward, room-noise reference, camera tachometer, oil level, magnetometer.
* **Prove:** signed hash chain, Merkle anchoring, Bitcoin timestamps, ZK carbon and ZK uptime certificates, W3C Verifiable Credential export, offline certificate HTML, key rotation and revocation, witness co-signing, WebAuthn hardware binding, tamper heatmap, machine passport, 2036 capsule.
* **Decide:** maintenance, CBAM, root-cause and spare-parts agents, the skeptic auditor, agent disagreements, human sign-off (hash-chained), drift guard, counterfactuals, "ask your machine".
* **Money:** EU border bill vs default values, India CCTS, tariff-aware scheduling, solar attribution, warranty claims, insurance dossier, verified-hour leasing, green-loan offers, invoice-linked certificates, supplier roll-up.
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
