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

## The demo: final narration (3:00, rehearsed)
**Launch-video version:** the edited two-voice keynote cut and its script are in [`demo/VOICEOVER.md`](demo/VOICEOVER.md). The table below is the plain, single-voice walkthrough.

Rehearsed end to end by `docs/demo/record_demo.js`, which drives the app and checks every on-screen claim. Measured beat starts: 0:00 · 0:24 · 0:55 · 1:19 · 1:49 · 2:24, end 2:58.

| Time | On screen | Say (exact) |
|---|---|---|
| 0:00–0:25 · **The problem** | Home page (Factory Twin) at rest; provenance chips | "Small manufacturers produce goods for global buyers, but the evidence behind those products is scattered across machine records, energy bills, material invoices and spreadsheets. Existing systems monitor machines or calculate emissions. Candor connects these two worlds." |
| 0:25–0:55 · **The Factory Twin** | Point at the two machines and telemetry; at ~0:31 press **Play shift** at **10 min/s** | "This is our virtual manufacturing unit in Indore. The production environment is simulated, but the underlying CNC machine signals come from real experimental measurements, and the aggregate electricity profile comes from an actual industrial dataset." |
| 0:55–1:20 · **The manufacturing insight** | Pause at ~11:24 on the two pinned alerts; **Skip to end**; batch table | "Watch what happens when an abnormal operating condition is acknowledged but maintenance is deferred. The subsequent batch shows a 57% increase in energy per good unit. Candor connects the machine condition to production efficiency and batch-level environmental evidence." |
| 1:20–1:50 · **The evidence passport** | **Passport →** on B-0248; show the calculation; press **Re-verify every record** | "Every production batch has its own evidence lineage. A buyer can inspect the inputs, calculation methodology, signatures and verification status independently." |
| 1:50–2:25 · **The attack** | Home → **The dishonest operator**; then open the **B-0250** passport → **Re-verify** | "But what happens when someone tries to change the factory's records? … Candor identifies the altered historical record, quarantines the batch and withholds its carbon claim. It doesn't silently rewrite the history." |
| 2:25–3:00 · **The engineering contribution** | Home → evaluation panel (ρ 0.893, all 14 cases) | "We evaluated our abnormal-condition scoring against real measured tool-wear observations across 14 experimental cases. The median rank correlation was 0.89. We report the limitations as well as the results. Candor does not claim to replace an accredited verifier. It creates the evidence infrastructure that makes manufacturing claims independently inspectable." |

### Say these three things precisely
1. **+57%** is **energy per good unit**, comparing **B-0249 with B-0248** (0.134 → 0.211 kWh per good unit). It is not total factory electricity.
2. **0.89** is the **median rank correlation** with measured tool wear across 14 experimental cases. It is **not 89% accuracy**. Two cases are weak, and they're shown on screen.
3. **The buyer verifies the signed records independently**, in their own browser. A signature proves a record wasn't changed after signing. It does **not** prove the physical reading was true.

### Before you press record
- Open the live app a minute early (the free host sleeps), then press **Reset shift**.
- Make sure nobody else is clicking attacks: the Twin is shared by everyone viewing it.
- Set the browser to 100% zoom, full screen, and close other tabs.
- After recording, press **Reset shift** again so judges find it clean.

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
