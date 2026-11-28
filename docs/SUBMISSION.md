# Submission kit: BUILD 2036 (Hack2skill)

## The Hack2skill form, field by field (closes 30 Nov 2026, 11:59 PM IST)

**Challenges:** Manufacturing Renaissance

**Prototype Brief** (1017/1024 characters)
```
Candor is a factory evidence layer for Indian MSME exporters. Every machine reading, energy-meter reading and operator action is signed (Ed25519) and hash-chained the moment it happens, and tied to a production batch. Candor flags abnormal machine condition against each machine's own baseline, attributes energy and emissions to each batch, and runs an adversarial auditor (10 checks) that catches edited, replayed, deleted or backdated records, missing material, expired calibration and energy that doesn't reconcile. Buyers open a batch passport and re-verify every record in their own browser; a tampered batch is quarantined and its claim withheld. Try the public Factory Twin (no sign-in): one shift replaying real NASA milling signals and real steel-plant energy. A deferred tool change raises energy per good part by 57%; seven attack buttons show each manipulation caught. Deployable on existing machines: a ₹5k phone per machine, a clamp meter per plant. Not a CBAM certificate: it makes claims inspectable.
```

**What is the tech stack being used in your solution?** (888/1024 characters)
```
Backend: Python 3, FastAPI, Uvicorn, SQLite (WAL). Integrity: Ed25519 signatures (cryptography), SHA-256 hash chains, Merkle anchoring, OpenTimestamps, W3C Verifiable Credentials (eddsa-jcs-2022), Groth16 zero-knowledge proofs (circom + snarkjs). Analytics: NumPy signal features (RMS, kurtosis) with per-machine baseline z-scores, evaluated against measured tool wear (median Spearman rho 0.89, 14 cases). Data: NASA Milling dataset (vibration, acoustic emission, spindle current), UCI Steel Industry Energy Consumption. Frontend: vanilla JavaScript, isometric SVG factory, Canvas telemetry, WebCrypto in-browser verification, installable PWA phone sensor (microphone + motion), smartwatch view. Agents: deterministic rule engine with optional Gemini rewriting, checked by a skeptic auditor. Tests: pytest (30 groups), Playwright end-to-end journey (96 checks). Deploy: Docker on Render.
```

**GitHub Public Repository Link**
```
https://github.com/yugesh1111/candor
```

**Demo Video Link:** your YouTube link (upload `Candor_launch_AI_voice.mp4` as *Unlisted* or *Public*, not *Private*)

**Deployed Link**
```
https://candor-build2036.onrender.com
```

**Upload your Solution Deck/PPT:** `docs/Candor_BUILD2036_Hack2skill.pdf` (13 slides, about 1.5 MB, under the 5 MB limit). It follows the order of Hack2skill's Prototype/MVP template: team & problem, brief, opportunities, features, process flow, wireframes, architecture, technologies, cost, MVP snapshots, future development, links, thank you. The editable version is `docs/Candor_BUILD2036_Hack2skill.pptx`; to add the YouTube link, rebuild with `YOUTUBE_URL=<link> node docs/deck/build_template_deck.js`. The pitch-style deck `docs/Candor_BUILD2036.pdf` is still available as a backup.

> Before you press Submit, open the deployed link once. The free host sleeps and takes about a minute to wake, and judges should land on a running app. Then press **Reset shift**.

---

## Links
| Field | Value |
|---|---|
| Track | **Manufacturing Renaissance** |
| Live prototype | https://candor-build2036.onrender.com (home page = Factory Twin, no sign-in) |
| Code repository | https://github.com/yugesh1111/candor |
| Presentation | `docs/Candor_BUILD2036.pptx` (PDF: `docs/Candor_BUILD2036.pdf`) |
| Demo video | *(upload the voiced launch cut; two-voice script and timecodes in `docs/demo/VOICEOVER.md`, plain walkthrough script in `docs/PITCH.md`)* |
| Backup video | silent screen recording with captions, timed to the script (sent in chat) |

## Copy-paste text
**Project name:** Candor

**Tagline (≤ 100 chars):** Verifiable industrial intelligence: one machine, one batch, one trustworthy record.

**Problem (≈ 60 words):**
Small manufacturers selling to global buyers keep their evidence in separate places: machine condition (untracked), electricity (monthly bills), materials (invoices), output and scrap (spreadsheets). When a buyer asks for product-level emissions, nothing ties the number back to what physically happened. Existing tools monitor machines or calculate emissions from bills; they don't connect the two.

**Solution (≈ 120 words):**
Candor is a tamper-evident production evidence layer. Every machine reading, meter reading and operator action is a signed, hash-chained event tied to a production batch. Candor detects abnormal machine behaviour against each machine's own baseline, attributes electricity and material emissions to individual batches with versioned factors, and runs an adversarial auditor that catches edited records, replayed readings, deleted records, backdated entries, missing material lineage, expired calibration and energy that doesn't reconcile. Buyers open a batch passport and re-verify every signed record in their own browser. Claims move from Calculated to Evidence checked to Independently verified, and are withheld when evidence fails. Candor doesn't replace an accredited verifier; it makes manufacturing claims independently inspectable.

**What's in the prototype (≈ 90 words):**
A public Factory Twin plays one full shift of a fictional Indore machining unit. Machine signals are replayed from the NASA Milling dataset (real measured vibration, acoustic emission, spindle current and tool wear) and the plant meter from a real steel plant's load (UCI). A deferred tool change raises energy per good unit by 57%. Seven attack buttons perform real manipulations, each caught by a named, automatically tested check. The anomaly score's median rank correlation with measured tool wear is 0.89 across 14 cases, with the weak cases shown.

**Tech stack:** Python (FastAPI), SQLite, Ed25519 (cryptography), SHA-256 hash chains + Merkle anchoring, WebCrypto in-browser verification, vanilla JS + SVG/Canvas UI, circom/snarkjs (Groth16, optional ZK bounds), Playwright + pytest, Docker on Render.

**Honest limits (say if asked):** The factory, orders, lots and output are synthetic; machine and meter data are replayed public datasets. Signatures prove integrity after signing, not physical truth. Not a CBAM certificate. No real-factory savings claimed. The Twin is shared by everyone viewing it, so press Reset before demoing.

## Final checklist
- [ ] Live URL opens and shows the Factory Twin (wake it a minute early)
- [ ] Reset shift → play → 10:53 alert → B-0248 passport re-verifies → dishonest-operator attack → B-0250 claim withheld → Reset shift
- [ ] Video recorded (one clean take + the backup)
- [ ] Deck reviewed (10 slides)
- [ ] Submitted on Hack2skill: repo, live link, deck, video, under Manufacturing Renaissance
- [ ] Screenshot or save the submission confirmation
