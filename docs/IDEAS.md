# Candor — 52 more ideas nobody else will think of

Effort: **S** = under 1 hour (build now) · **M** = half a day · **L** = roadmap / pitch only.
Ideas tagged S are being folded into the prototype; the rest feed the pitch's "where this goes" slide.

## A. Sensing a machine with what's already in the room
| # | Idea | Effort |
|---|---|---|
| 22 | **Shop-floor noise immunity**: a second phone records the room, and Candor subtracts it so the neighbour's press doesn't trigger alarms | M ✅ |
| 23 | **Magnetometer current sensing**: the phone's compass picks up the motor's 50 Hz magnetic field, giving load with no CT clamp | M ✅ |
| 24 | **Camera tachometer**: point the camera at a chalk mark on a pulley to get RPM from the frame flicker | M ✅ |
| 25 | **Thermal proxy**: the phone's own battery temperature, while clamped to the casing, trends with bearing heat | S ✅ |
| 26 | **Coolant / oil-level check with the camera**: snap a photo of the sight glass and read the level | M ✅ |
| 27 | **Tool-wear clock**: count cutting seconds per tool insert and warn before the insert dulls | S ✅ |
| 28 | **Power-quality sentry**: voltage-sag events from the CT clamp, the #1 hidden killer of motors in MP industrial areas | M ✅ |
| 29 | **"Listen like a fitter" mode**: plays the machine's anomaly band out loud, shifted to the audible range, so a fitter can hear what the model hears | S ✅ |
| 30 | **Retrofit QR tag**: each machine gets a printed QR; scanning it opens its live health and passport | S ✅ |

## B. Trust and cryptography
| # | Idea | Effort |
|---|---|---|
| 31 | **Bitcoin timestamping via OpenTimestamps**: anchor roots in Bitcoin for free, with no token and no gas | S ✅ |
| 32 | **Witness co-signing**: a neighbouring machine's phone co-signs "I heard machine 7 running at 10:02", which makes faking production much harder | M ✅ |
| 33 | **Device attestation**: Android Key Attestation proves the key lives in the phone's secure hardware | M ✅ |
| 34 | **Key rotation and revocation**: a lost phone can be revoked without breaking the history | S ✅ |
| 35 | **Selective disclosure**: share only the week's maintenance records with an insurer, without the energy data | M ✅ |
| 36 | **W3C Verifiable Credential export**: the carbon certificate as a standard VC, for any wallet or the EU registry | S ✅ |
| 37 | **ZK proof of uptime**: "this machine ran more than 90% of shifts" for a lender, without revealing the order book | M ✅ |
| 38 | **Consent ledger**: every share of data is itself a signed record the factory can audit | S ✅ |
| 39 | **Tamper heatmap**: a timeline showing exactly which minutes of history have been touched | S ✅ |
| 40 | **Offline verification**: the certificate as a self-contained PDF + QR that verifies with no internet | M ✅ |

## C. Agents and decisions
| # | Idea | Effort |
|---|---|---|
| 41 | **Spare-parts agent**: matches the predicted bearing to suppliers in Indore and Pithampur, with lead time | M ✅ |
| 42 | **Shift scheduler agent**: moves energy-heavy jobs to off-peak MP tariff hours (time-of-day tariff savings) | M ✅ |
| 43 | **Root-cause agent**: correlates faults with operator, shift, material batch and power-quality events | M ✅ |
| 44 | **"Ask your machine" chat**: "Why were you idle on Tuesday?", answered only from signed records with citations | S ✅ |
| 45 | **Warranty-claim agent**: drafts a claim to the OEM, attaching signed proof the machine was run within spec | M ✅ |
| 46 | **Insurance agent**: verified maintenance means lower premiums, so it produces a breakdown-insurance dossier | L ✅ |
| 47 | **Counterfactual agent**: "if you had fixed this on Monday, you'd have saved ₹X", which builds trust in the system | S ✅ |
| 48 | **Model-drift guard**: when the machine changes (new tooling), the agent asks to re-learn the baseline instead of raising false alarms | S ✅ |
| 49 | **Agent disagreement log**: the maintenance agent wants to run, the CBAM agent wants to stop idling; the conflict is shown and the owner decides | S ✅ |
| 50 | **Human sign-off**: every action an agent proposes needs a supervisor's signed approval, which is also recorded | S ✅ |

## D. Carbon, money and markets
| # | Idea | Effort |
|---|---|---|
| 51 | **Carbon price ticker**: the EU ETS price applied to this batch, "your carbon bill at the EU border is ₹X" | S ✅ |
| 52 | **Default-value comparison**: what the exporter pays using CBAM default values vs Candor's verified actuals, the core sales pitch | S ✅ |
| 53 | **India CCTS readiness**: also formats data for India's own Carbon Credit Trading Scheme | M ✅ |
| 54 | **Rooftop-solar attribution**: hours powered by on-site solar get a lower emission factor, provably | M ✅ |
| 55 | **Invoice-linked certificates**: each GST e-invoice carries a certificate QR | M ✅ |
| 56 | **Supplier-chain roll-up**: a forging unit's certificate feeds into its customer's certificate (scope 3) | L ✅ |
| 57 | **Pay-per-verified-hour leasing**: machine lenders bill on signed run-hours | L ✅ |
| 58 | **Green-loan marketplace**: SIDBI or bank green-loan offers matched to the readiness score | L ✅ |
| 59 | **Power-factor penalty finder**: MP DISCOMs penalise low power factor; Candor spots it from the CT data | S ✅ |

## E. People on the floor
| # | Idea | Effort |
|---|---|---|
| 60 | **Malwi and Marathi briefings**: dialects as well as Hindi, for Pithampur's migrant workforce | M ✅ |
| 61 | **Voice log**: the operator says "changed the insert" in Hindi, and it becomes a signed maintenance record | M ✅ |
| 62 | **Operator skill passport**: signed records of which machines a worker ran well, a portable CV for skilled labour | M ✅ |
| 63 | **Safety interlock advice**: a severe fault plus an operator nearby triggers a loud spoken warning | S ✅ |
| 64 | **Feature-phone access**: health via a missed call or SMS for owners without smartphones | L ✅ |
| 65 | **Fitter marketplace**: verified fault + location → nearest certified fitter, with signed proof the job was completed | L ✅ |
| 66 | **Night-shift guardian**: overnight anomaly → WhatsApp voice note to the owner (in Hindi) | M ✅ |

## F. Cluster and public systems
| # | Idea | Effort |
|---|---|---|
| 67 | **Cluster carbon map**: Pithampur's aggregated, anonymised emissions map for MPIDC and the state pollution board | M ✅ |
| 68 | **Shared spare-parts pool**: the cluster sees how many machines will need the same bearing next month, so they can buy together | M ✅ |
| 69 | **Grid-stress signal**: the cluster shifts load when the MP grid is stressed, as a demand-response aggregator | L ✅ |
| 70 | **Udyam/ONDC link**: verified capacity and uptime as a trust badge on ONDC B2B listings | L ✅ |
| 71 | **Federated learning**: the fault model improves across all machines without any factory's raw data leaving its premises | L ✅ |
| 72 | **Open data standard**: publish the record schema as an open spec so any vendor can produce Candor-verifiable data | S ✅ |
| 73 | **2036 capsule entry**: a sealed Merkle root of today's Pithampur cluster, to be re-verified in 2036 at TiE Global Summit | S ✅ |

## What gets built now (S items worth demo time)
31 OpenTimestamps · 52 default-value comparison · 51 carbon price · 44 ask-your-machine · 47 counterfactual · 50 human sign-off · 39 tamper heatmap · 29 listen-like-a-fitter · 30 QR tags · 73 2036 capsule · 72 open spec · 59 power-factor finder
