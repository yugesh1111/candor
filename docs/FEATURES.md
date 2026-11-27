# Candor — 21 things nobody else in the room will have

Track: **Manufacturing Renaissance** (predictive maintenance · smart factory · supply chain),
with Applied AI, Digital Infrastructure, Climate and Indore/MP built in.

Status key: ⬜ not started · 🟨 in progress · ✅ working end to end (API + UI + test)

## Sense — the machine
| # | Feature | Why nobody else has it | Status |
|---|---|---|---|
| 1 | **Phone-as-sensor, zero hardware** — any ₹5k Android clamped to a machine, opened as a web app (no install) | Others need IoT kits; ours works on a 1990s lathe in 60 s | ✅ |
| 2 | **20-second "healthy fingerprint"** — each machine learns its own normal on the device, no training data | Generic models fail on old, one-off Indian machines | ✅ |
| 3 | **Sound + vibration fusion fault classifier** — imbalance / bearing wear / looseness from spectral bands | Most demos use one signal or a CSV | ✅ |
| 4 | **Time-to-failure with a confidence band** — trend extrapolation, "stop within ~40 min" | Turns an alert into a decision | ✅ |
| 5 | **Idle-burn detector** — off / idle / cutting states → rupees wasted while the machine idles | MSMEs feel this money every month | ✅ |
| 6 | **Linux edge daemon** — Raspberry Pi / old laptop reads a CT-clamp energy meter, runs fully offline | Metered, not estimated, energy | ✅ |
| 7 | **Offline store-and-forward with chain intact** — no internet for hours, still a valid record | Indian shop floors have patchy networks | ✅ |

## Prove — the trust layer
| # | Feature | Why nobody else has it | Status |
|---|---|---|---|
| 8 | **Every reading signed at the edge (Ed25519)** — data becomes evidence, not a claim | Nobody signs sensor data in a hackathon | ✅ |
| 9 | **Hash-chained ledger** — change one number anywhere and the chain breaks | Live tamper demo on stage | ✅ |
| 10 | **Merkle anchoring to a public transparency log** — hourly root, anyone can check inclusion | Same idea as Certificate Transparency, applied to factories | ✅ |
| 11 | **Zero-knowledge carbon certificate** — proves kg CO₂ per part is below a limit without revealing volumes or energy bills | Protects the factory's trade secrets | ✅ |
| 12 | **Buyer QR verify page that trusts no server, not even ours** — signatures and Merkle proofs checked in the buyer's browser | Verification you don't have to take on faith | ✅ |
| 13 | **Machine Passport** — the lifetime signed health record travels with the machine and raises its resale value | India has a huge used-machinery market with zero trust | ✅ |

## Decide — the agents
| # | Feature | Why nobody else has it | Status |
|---|---|---|---|
| 14 | **Maintenance agent that thinks in rupees** — ranks fixes by downtime cost avoided | Copilots usually stop at "anomaly detected" | ✅ |
| 15 | **CBAM agent** — drafts the EU carbon-border embedded-emissions report for the batch | A real 2026 regulation exporters are scrambling over | ✅ |
| 16 | **Skeptic auditor agent** — every claim an agent makes must cite ledger hashes, or it's marked unverified | Hallucination control built on cryptography | ✅ |
| 17 | **Carbon per part, not per factory** — kg CO₂e for each unit shipped | What a buyer actually needs | ✅ |
| 18 | **Green-loan readiness score** — share a consented, verifiable credential with a bank | Turns data into cheaper credit for MSMEs | ✅ |

## Reach — the people
| # | Feature | Why nobody else has it | Status |
|---|---|---|---|
| 19 | **Smartwatch haptic alerts** — vibration pattern encodes severity, hands stay on the machine | Built for a shop floor, not a desk | ✅ |
| 20 | **Hindi voice briefing for operators** — the shift summary spoken in Hindi | Operators in Pithampur don't read English dashboards | ✅ |
| 21 | **Cluster benchmark** — compare your machines with anonymised peers in Pithampur | Turns individual data into a cluster-wide network effect | ✅ |
