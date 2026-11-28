# Submission kit: BUILD 2036 (Hack2skill)

## The Hack2skill form, field by field (closes 30 Nov 2026, 11:59 PM IST)

**Challenges:** Manufacturing Renaissance

**Prototype Brief** (965/1024 characters)
```
Candor is a factory evidence layer for Indian MSME exporters. A ₹5k phone per machine, a clamp meter per plant and operator scans sign (Ed25519) and hash-chain every reading, camera frame and meeting promise where it happens. For the buyer, the Supplier Room shows a live credibility score from seven signed parts, orders counting only verified output, promises checked against what happened, financial health with a stress test, a what-if for breakdowns, and batch passports verified in the browser. For the owner, the Machine Doctor shows which part wears out next, its fault history vs the cluster, fix-now vs breakdown cost, cheaper market parts and upgrades that pay back. Candor Mini, a 77,843-parameter model we trained, answers in English, Hindi or Hinglish from signed records only. An auditor (10 checks) catches tampering: edit one record and the buyer's score drops 70 to 59, live. Demo data is synthetic or replayed (NASA, UCI). Not a CBAM certificate.
```

**What is the tech stack being used in your solution?** (946/1024 characters)
```
Backend: Python 3, FastAPI, Uvicorn, SQLite (WAL), Docker on Render. Integrity: Ed25519 (cryptography), SHA-256 hash chains, Merkle anchoring, OpenTimestamps, W3C Verifiable Credentials, Groth16 zero-knowledge proofs (circom, snarkjs). Trust engines in NumPy: per-machine baselines (Spearman rho 0.89 vs measured tool wear, 14 cases), wear and MTBF from signed faults, restart cost, order risk, credibility, finance stress test. Candor Mini: our own hashed n-gram softmax model trained in NumPy (77,843 params, 204 KB, 19 intents, 77% on unseen phrasings) with slot extraction; answers cite records. Data: NASA Milling, UCI Steel Industry Energy, signed synthetic 22-month history. Frontend: vanilla JS modules, SVG/Canvas, WebCrypto in-browser verification, getUserMedia camera witness, PWA phone sensor, light and dark themes. Agents: rule engine with optional Gemini rewording and a skeptic. Tests: pytest (42), Playwright journey (96 checks).
```

**GitHub Public Repository Link**
```
https://github.com/yugesh1111/candor
```

**Demo Video Link**
```
https://youtu.be/OQysD1klWu4
```
(This is the v2 film. Upload the v3 film, `docs/media/Candor_launch_v3.mp4`, using the title and description in `docs/YOUTUBE.md`, then paste its new link here.)

**Deployed Link**
```
https://candor-build2036.onrender.com
```

**Upload your Solution Deck/PPT:** `docs/Candor_BUILD2036_Hack2skill.pdf` (17 slides, about 2.0 MB, under the 5 MB limit). It is built on Hack2skill's official BUILD 2036 Prototype Submission template (`docs/deck/BUILD2036_template.pptx`) and keeps its look: the same backgrounds, header band, headings in the template's own boxes, Poppins grey body text and dark-red bullets on white, in the same slide order, with the snapshots slide repeated three times (buyer, owner, evidence core). The editable version is `docs/Candor_BUILD2036_Hack2skill.pptx`. To change the video link, run `YOUTUBE_URL=<link> python3 docs/deck/build_h2s_deck.py` and re-export the PDF. The pitch-style deck `docs/Candor_BUILD2036.pdf` is still there as a backup.

> Before you press Submit, open the deployed link once. The free host sleeps and takes about a minute to wake, and judges should land on a running app. Then press **Reset shift**.

---

## Links
| Field | Value |
|---|---|
| Track | **Manufacturing Renaissance** |
| Live prototype | https://candor-build2036.onrender.com (home page = Factory Twin, no sign-in) · Supplier Room `/buyer` · Machine Doctor `/doctor` · Camera `/camera` · Who benefits `/impact` |
| Code repository | https://github.com/yugesh1111/candor |
| Presentation | `docs/Candor_BUILD2036_Hack2skill.pdf` (official template; editable `.pptx` beside it) |
| Demo video | https://youtu.be/OQysD1klWu4 |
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
- [ ] Deck reviewed (17 slides, official template)
- [ ] Supplier Room loads (`/buyer`), score 70 → Reset after any attack demo
- [ ] v3 film uploaded with the title, description and thumbnail from `docs/YOUTUBE.md`
- [ ] Submitted on Hack2skill: repo, live link, deck, video, under Manufacturing Renaissance
- [ ] Screenshot or save the submission confirmation
