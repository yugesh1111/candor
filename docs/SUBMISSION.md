# Submission kit: BUILD 2036 (Hack2skill)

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
