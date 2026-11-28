# Candor — code audit against the "factory evidence layer" direction

> **Decision update (28 Nov, after this audit):** the hardware plan below was **superseded**. With the real deadline (~2.5 days) and no sensor kit, the physical-sensor P0 became the **Factory Twin**. It replays real measured signals (NASA Milling) and real plant load (UCI steel plant) through the evidence layer, with batch attribution, the adversarial auditor (7 tested attacks) and the buyer passport. A real sensor node is the post-hackathon pilot. Correction noted from review: the ESP32-S3's digital-signature peripheral accelerates RSA, not Ed25519, so an ESP32 node would sign in software or with a secure element. The verdict tables remain an accurate record of the codebase at the time.

*28 Nov 2026 (10:30 IST). Prototype submission closes in ~2 days 13 h. Repo: github.com/yugesh1111/candor*

**New positioning.** Existing factory systems monitor machines. Carbon platforms calculate emissions. Candor connects the two through a tamper-evident production evidence layer: one machine, one production batch, one trustworthy record of what happened.

## What the review gets right (and the code currently gets wrong)
| Issue in today's code | Where | Fix |
|---|---|---|
| Fault labels ("bearing wear") asserted with no ground truth | `web/sensor.html` scoring, `edge/candor_edge.py` sim | Report an **abnormal operating condition** against the machine's own baseline. Name a fault class only as a hypothesis. |
| Phone microphone treated as instrumentation | `web/sensor.html` | Phone becomes the **gateway and operator UI**. Real readings come from an ESP32 + MEMS accelerometer + temperature probe + energy meter that sign at the source. |
| "Carbon certificate" for a buyer | `app.certificate`, `verify.html`, deck | Rename to **Batch evidence passport**. Never call it a CBAM certificate. Verifier status shows *not independently verified* until an accredited verifier signs. |
| Carbon = machine kWh × grid factor, per part | `analytics.cbam` | **Batch attribution engine**: material lots (+ precursor factors), metered electricity in the batch window, fuel, output, scrap/yield, versioned factors and methodology, CN-code applicability check. |
| ZK proof implied to prove the carbon number is true | pitch, verify copy | State exactly what it proves: a computation over committed inputs. Physical truth comes from sensor identity, calibration and cross-checks. |
| Signatures implied to prove physical truth | README, deck | Spell out the trust model: integrity and origin under the device's trust assumptions, plus calibration and cross-checks. |
| Auditor only checks "number matches ledger" | `agents.audit` | **Adversarial evidence engine**: replay, clock rollback, sequence gaps, impossible energy/output ratios, expired calibration, unknown firmware, unlinked batch, missing data. Each check has a real test. |
| Breadth without depth (73 features shown equally) | UI tabs, deck | Demo shows 8 things. Everything else moves to a **Roadmap / Labs** area. |
| CBAM facts stated loosely | `docs/PITCH.md`, deck | Scope by CN code; actual values need accredited verification; importer threshold ≠ supplier exemption. No hard-coded regulatory dates in the product. |

## Keep, rebuild or demote
| Existing piece | Verdict | Why |
|---|---|---|
| Ed25519 signed, hash-chained ledger, Merkle anchoring, key rotation | **Keep (core)** | This is the evidence substrate. Extend the record schema with batch ID, sensor ID, firmware and calibration references. |
| Edge daemon (Linux, offline queue) | **Keep, extend** | Becomes the gateway for ESP32 nodes, with offline-first signed sync. |
| Skeptic auditor (claims cite hashes) | **Rebuild → adversarial engine** | The most memorable part. Becomes the live "try to fool it" demo. |
| Buyer verify page (in-browser checks) | **Rebuild → batch passport** | Adds lineage, provenance classes (measured / calculated / estimated / verified), methodology, completeness and verifier status. |
| ZK carbon/uptime proofs | **Keep, reframe** | Selective disclosure of the intensity bound. Honest copy about what it proves. |
| Tamper heatmap + tamper demo | **Keep → fold into attack console** | |
| Phone sensor (mic + accelerometer) | **Demote to fallback** | The phone becomes gateway + operator UI. Hardware node is primary. |
| Maintenance agent | **Rebuild → efficiency engine** | Energy per unit vs baseline; intervention logged; *measured* before/after, never claimed savings. |
| Auth, roles, invites, consent, disclosure links | **Keep** | Needed for verifier and buyer access. |
| Money tab (loans, insurance, leasing, tariffs), cluster, grid, federated learning, ONDC badge, pooled spares, fitter marketplace | **Demote → Roadmap** | Distracts from the core. |
| Hindi voice, watch, SMS, WhatsApp | **Keep, supporting** | Shows accessibility for low-IT factories. Not in the core demo. |

## P0 build plan for the full upgrade (what I build vs what needs your hands)
| # | P0 item | Software (Claude) | Physical (you) |
|---|---|---|---|
| 1 | Physical sensor capture | ESP32 firmware: MPU6050 / ADXL345 + DS18B20 + PZEM-004T, signs each reading with Ed25519 (software; ESP32 signing hardware is RSA-only), monotonic counter, firmware hash, sensor ID | Wire the ~₹1,500 kit to a small motor or fan; flash the firmware |
| 2 | Anomaly detection | Features RMS, peak, crest, kurtosis, FFT peaks, temperature trend, energy vs state; per-machine baseline; "abnormal condition" score | Run normal vs loaded or unbalanced (tape a coin on the fan blade) |
| 3 | Production batch linking | Work orders / batch IDs via QR; start/stop on phone; output, scrap, material lot | Run one real batch |
| 4 | Energy intelligence | kWh per batch from meter records; energy per good unit; baseline deviation | Cross-check meter against a plug-in power meter |
| 5 | Carbon attribution | Versioned factors, methodology record, material precursor + electricity + fuel, yield allocation, CN-code applicability | — |
| 6 | Signed evidence engine | Extended schema, sync, anchoring (exists) | — |
| 7 | Adversarial auditor | Replay, rollback, gaps, ratio bounds, calibration, firmware, unlinked batch; quarantine states; interactive attack console | — |
| 8 | Buyer passport | QR batch passport, lineage, provenance classes, verifier status, selective disclosure | — |
| — | Proof | Pilot evidence doc template | Photos and video of the rig; a letter from one local manufacturer if possible |

---

## All 73 features: honest verdict
**Legend.** Verdict: **CORE** = in the 8-part demo · **KEEP** = supporting, works · **REFRAME** = works, but copy or claims must change · **REBUILD** = needed, but the current version is too thin · **DEMOTE** = move to roadmap / hide.
Quality: ● real logic on real data · ◐ real logic on simulated or illustrative data · ○ untested on real hardware, or thin.

### Core features (FEATURES.md)
| # | Feature | Quality | Verdict | Note |
|---|---|---|---|---|
| 1 | Phone as sensor | ○ | REFRAME | Phone = gateway + operator UI. Mic/accelerometer only as a labelled fallback. |
| 2 | 20 s healthy baseline | ◐ | KEEP → port to ESP32 | Per-machine baseline is the right idea; feed it real sensor features. |
| 3 | Sound + vibration fault classes | ○ | REFRAME | Replace with an "abnormal operating condition" score. Fault class becomes a hypothesis only. |
| 4 | Time to failure | ◐ | REFRAME | Present as a trend, not a prediction (no failure ground truth). |
| 5 | Idle-burn detector | ◐ | KEEP | Becomes energy vs operating state in the efficiency engine. |
| 6 | Linux edge daemon | ◐ | KEEP | Gateway for ESP32 nodes. |
| 7 | Offline store-and-forward | ● | KEEP | Offline-first is a stated P1 need. Already works. |
| 8 | Ed25519 at the edge | ● | CORE | Extend with sensor ID, firmware hash, calibration reference. |
| 9 | Hash chain + tamper demo | ● | CORE | Fold into the attack console. |
| 10 | Merkle anchoring | ● | CORE | |
| 11 | ZK carbon proof | ● | REFRAME | Proves a computation over committed inputs, not physical truth. Say so. |
| 12 | Buyer verify page | ● | REBUILD → batch passport | Add lineage, provenance classes, methodology, verifier status. |
| 13 | Machine passport | ● | KEEP | |
| 14 | Maintenance agent (₹) | ◐ | REBUILD → efficiency engine | Energy per unit vs baseline; measured before/after only. |
| 15 | CBAM agent | ◐ | REBUILD → batch attribution | Material + electricity + fuel + yield, versioned factors, CN-code check. |
| 16 | Skeptic auditor | ● | REBUILD → adversarial engine | Replay, rollback, gaps, ratios, calibration, firmware, unlinked batch. |
| 17 | Carbon per part | ◐ | REBUILD | Per batch, per good unit, with allocation. |
| 18 | Green-loan score | ◐ | DEMOTE | |
| 19 | Watch haptics | ○ | KEEP (supporting) | |
| 20 | Hindi voice | ● | KEEP (supporting) | |
| 21 | Cluster benchmark | ◐ | DEMOTE | |

### Extended ideas (IDEAS.md)
| # | Idea | Quality | Verdict |
|---|---|---|---|
| 22 | Room-noise reference | ○ | DEMOTE |
| 23 | Magnetometer | ○ | DEMOTE |
| 24 | Camera tachometer | ○ | DEMOTE |
| 25 | Thermal proxy | ◐ | REBUILD → real DS18B20 / ESP32 temperature |
| 26 | Oil level camera | ○ | DEMOTE |
| 27 | Tool-wear clock | ● | KEEP (supporting) |
| 28 | Power-quality sentry | ◐ | KEEP if the meter reports volts; else DEMOTE |
| 29 | Listen like a fitter | ○ | DEMOTE |
| 30 | QR tags | ● | CORE: becomes machine + work-order QR |
| 31 | OpenTimestamps | ● | KEEP |
| 32 | Witness co-signing | ● | KEEP (cross-check for the auditor) |
| 33 | WebAuthn hardware binding | ○ | REFRAME: hardware identity lives on the ESP32 key (+ eFuse/secure boot as roadmap) |
| 34 | Key rotation/revocation | ● | KEEP |
| 35 | Selective disclosure | ● | CORE (passport) |
| 36 | W3C VC export | ● | KEEP |
| 37 | ZK uptime | ● | DEMOTE (keep code) |
| 38 | Consent ledger | ● | KEEP |
| 39 | Tamper heatmap | ● | CORE (attack console) |
| 40 | Offline verification | ● | KEEP |
| 41 | Spare-parts agent | ◐ | DEMOTE |
| 42 | Tariff scheduler | ◐ | DEMOTE |
| 43 | Root cause | ◐ | DEMOTE |
| 44 | Ask your machine | ● | KEEP (supporting) |
| 45 | Warranty claim | ◐ | DEMOTE |
| 46 | Insurance dossier | ◐ | DEMOTE |
| 47 | Counterfactual | ◐ | REFRAME into the efficiency engine (measured, not hypothetical) |
| 48 | Drift guard | ◐ | KEEP (auditor input) |
| 49 | Agent disagreements | ◐ | DEMOTE |
| 50 | Human sign-off | ● | CORE: interventions must be logged before measuring their effect |
| 51 | Carbon price | ◐ | DEMOTE |
| 52 | Default vs actual | ◐ | REFRAME: show only with CN-code scope + "requires accredited verification" |
| 53 | India CCTS | ◐ | DEMOTE |
| 54 | Solar attribution | ◐ | DEMOTE |
| 55 | Invoice-linked passport | ● | KEEP |
| 56 | Supplier roll-up | ◐ | KEEP as precursor-emissions input (material lot) |
| 57 | Leasing | ◐ | DEMOTE |
| 58 | Loan offers | ◐ | DEMOTE |
| 59 | Power factor | ◐ | DEMOTE |
| 60 | Marathi/Malwi | ○ | DEMOTE (Malwi unreviewed) |
| 61 | Voice log | ● | KEEP (operator notes on a batch) |
| 62 | Skill passport | ◐ | DEMOTE |
| 63 | Safety voice | ◐ | KEEP (supporting) |
| 64 | SMS | ◐ | KEEP (supporting) |
| 65 | Fitter jobs | ◐ | DEMOTE |
| 66 | Night guardian | ◐ | DEMOTE |
| 67 | Cluster carbon map | ◐ | DEMOTE |
| 68 | Pooled spares | ◐ | DEMOTE |
| 69 | Grid stress | ◐ | DEMOTE |
| 70 | ONDC badge | ◐ | DEMOTE |
| 71 | Federated learning | ○ | DEMOTE (untrained centroid averaging) |
| 72 | Open record spec | ● | KEEP (extend with batch/sensor fields) |
| 73 | 2036 capsule | ● | KEEP (theme tie-in, 10 s in demo) |

**Count:** 11 CORE · 26 KEEP · 7 REFRAME · 7 REBUILD · 33 DEMOTE (some rows map to two). About 25 features are genuinely solid today. The demo should show 8.

---

## Plan sized to the real deadline (~2.5 days)
Hardware on hand: **ESP32 + fan + motor**. No temperature probe yet. Same-day options in Chennai (Ritchie Street) or 1-day delivery: MPU6050 (~₹150), INA219 (~₹150), DS18B20 (~₹60).

| When | Software (Claude) | Hands-on (you) |
|---|---|---|
| **Day 1** (today) | ESP32 firmware: Ed25519 signing in software, monotonic counter, firmware hash, works with just the ESP32 (internal temperature + motor state) and auto-uses MPU6050 / INA219 / DS18B20 if present. Batch / work-order model + QR. Adversarial auditor checks + tests. | Flash ESP32; buy sensors if possible |
| **Day 2** | Batch attribution engine (versioned factors, yield, CN-code check). Batch passport with provenance classes and verifier status. Live attack console. Strip UI to the core 8; Roadmap tab for the rest. Rewrite claims (README, verify copy). | Build rig: fan with coin-imbalance; record normal vs abnormal runs; one real "batch" |
| **Day 3** (morning) | Efficiency view from real data; deck v2; pitch v2 with honest trust model and judge Q&A. | Record video; submit |

**If no sensors arrive:** the ESP32 alone still gives genuinely signed hardware readings (counter, internal temperature, motor on/off and duty via a GPIO). Vibration falls back to the phone accelerometer taped to the fan, labelled *phone-grade, non-industrial*.

## Questions to prepare (from the review)
| Judge asks | Honest answer Candor can give |
|---|---|
| How do you know sensor data is real? | Key lives on the sensor node; monotonic counter + firmware hash + calibration record; cross-checks (energy vs vibration vs state; witness nodes). Physical truth is never assumed from a signature alone. |
| What if the owner manipulates readings? | Edits break the chain; replays and clock rollbacks are rejected; impossible ratios are quarantined. Shown live. |
| Does the ZK proof make the number correct? | No. It proves a stated computation over committed inputs while hiding them. |
| Is this a CBAM certificate? | No. It's a traceable evidence and calculation package for the buyer's CBAM process. Actual values still need an accredited verifier. |
| Why not CarbonPass / Sustano? | They calculate from bills after the fact. Candor captures machine- and batch-level events at the source and links them to the calculation. |
| Why would an MSME pay? | Measured energy per unit, scrap and downtime improvements on its own machines; less reporting effort for buyers. |
