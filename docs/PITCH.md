# Candor: pitch, demo script and judge Q&A (v2)

## One line
**Existing factory systems monitor machines. Carbon platforms calculate emissions. Candor connects the two through a tamper-evident production evidence layer**, so a small manufacturer can show a buyer exactly where a product-level claim came from, and the buyer can check it.

## The problem
A small machining or casting unit in Indore selling to Europe has:
- machine health nobody tracks, and breakdowns that arrive unannounced
- electricity bills in a folder, material invoices in accounting software, output and scrap in Excel
- an exporter who must assemble product-level emissions evidence months later for an EU buyer

Since CBAM's definitive period began in 2026, an EU importer of covered goods either uses default values or reports actual emissions, which an accredited verifier must verify. Either way, the importer needs a supplier who can show where the numbers came from.

## What's different
| Others | Candor |
|---|---|
| Condition monitoring (IIT-M WCTE, CMTI IIoT) watches machines | Every machine reading is tied to a **production batch** and becomes evidence |
| Carbon calculators (CarbonPass, Sustano) work from bills after the fact | Emissions are attributed **per batch** from signed machine, meter and material events at the source |
| Records can be edited quietly | Every event is signed and chained. An **adversarial auditor** looks for tampering, replay, gaps, backdating, missing lineage, stale calibration and energy that doesn't reconcile |
| Buyers get a PDF | Buyers get a **passport** they re-verify in their own browser, with provenance, completeness and verifier status, and claims **withheld** when evidence fails |

## The demo (3 minutes, all on the home page, no sign-in)
| Time | Do | Say |
|---|---|---|
| 0:00 | Home page, provenance chips | "A virtual machining unit in Indore. The machine signals are real (NASA milling experiments) and so is the plant meter (a real steel plant's load). The factory itself is synthetic, and every number says which is which." |
| 0:20 | Press **Play shift** (1 h/s) | "Every machine reading, meter reading and operator action becomes a signed event." Point to the evidence stream. |
| 0:45 | Pause near 10:53 | "Candor flags an abnormal operating condition on CNC-01, against that machine's own baseline. The operator defers the tool change." |
| 1:05 | Skip to end → Batch table | "The next batch ran on a worn tool: **57% more energy per good unit, scrap from 4 to 19**. Maintenance, energy and carbon in one record." |
| 1:25 | Open **B-0248 passport** → *Re-verify every record* | "The buyer's browser re-checks every hash and signature. It doesn't trust us. Calculated, evidence checked, then a verifier can sign." |
| 1:55 | Back → **The dishonest operator** | "Now I cheat: I change the signed scrap count from 18 to 5." The integrity check fails and B-0250 is quarantined. |
| 2:15 | Open **B-0250 passport** → re-verify | "The claim is withheld. The buyer's browser finds exactly which record was altered. The other batches are untouched, and history is never rewritten." |
| 2:35 | Click **The replayed machine** and **The suspicious bill** | "Replay rejected. Energy discrepancy flagged for investigation, not called fraud." |
| 2:50 | Evaluation panel | "Our anomaly score tracks measured tool wear with a median ρ of 0.89 across 14 cases, and we show the two weak cases too." |

## Judge Q&A
| Question | Answer |
|---|---|
| How do you know sensor data is real? | In the Twin, it's real measured data from public experiments, replayed. In a factory, the key lives on the sensor node, with monotonic counters, firmware identity, calibration records and cross-checks (machine energy vs plant meter). A signature alone never proves physical truth. |
| What if the owner edits the data? | Edits break the signature and the chain. The batch is quarantined, its claim withheld, and the buyer's browser shows the exact record. |
| Does the ZK proof make the number correct? | No. It proves a computation over committed inputs while hiding them. Physical correctness comes from the checks above and independent verification. |
| Is this a CBAM certificate? | No. It's an evidence and calculation package for the importer's CBAM process. Actual emissions must be verified by an accredited verifier, which is the third status in our ladder. |
| Why not an existing carbon tool? | They start from bills. Candor starts from machine and batch events, so the number can be traced back to what physically happened. |
| Why would an MSME pay? | Per-batch energy and scrap visibility (here, +57% energy per unit from one deferred tool change) and less effort to answer buyers. Pricing and pilot are next steps, not claims. |
| What's real here? | Signatures, chains, Merkle anchoring, the auditor, the attribution maths, the NASA and UCI data replay, and the wear evaluation. Synthetic: the factory, orders, lots, output and calibration certificates. |

## Next steps (roadmap, not claims)
1. A pilot with one Indore unit on one machine: sensor node (vibration, temperature, current) + energy meter + batch QR at the operator terminal.
2. Partner with an accredited verifier for the verification step.
3. Bill and invoice extraction to auto-link material lots.
