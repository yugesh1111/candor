# Candor launch film: the AI-voiced cut

> **Superseded by the v3 film** (https://youtu.be/OeZDZ35YCwk, 4:48, with the Supplier Room, Machine Doctor, Candor Mini, camera witness and light/dark mode): `docs/media/Candor_launch_v3.mp4`, script in [`LAUNCH_V3_SCRIPT.md`](LAUNCH_V3_SCRIPT.md). This page describes the v2 cut that is on YouTube at https://youtu.be/OQysD1klWu4.

**File (v2):** `Candor_launch_AI_voice.mp4` (4:09.6, 1080p, stereo, about −14 LUFS for YouTube), kept in git history.

Two AI narrators voice this cut, so nobody has to record anything. The voices come from [Kokoro-82M](https://github.com/thewh1teagle/kokoro-onnx), an open-weights text-to-speech model that runs locally:
- **A, the Host:** voice `af_heart`, warm and keynote-paced.
- **B, the Builder:** voice `am_fenrir`, deeper and faster, and carries the proof.

The editor is voice-first. Every shot is stretched or re-timed to fit what is said over it. Cuts are xfade transitions with RGB-glitch hits, and the sound bed of whooshes, impacts and a heartbeat pulse under the alert and the attack drops about 9 dB whenever someone speaks.

To rebuild it, run `python3 docs/demo/build_launch.py --takes <scratch dir> --out <dir>`. The takes come from `record_camera.js`, `record_sim2.js` (split and detail), `record_features.js` and `record_titles.js`.

The two-person script in `VOICEOVER.md` is still there if you'd rather record your own voices over the earlier cut.

## What is said, and when

| Time | Voice | Line | Shot |
|---|---|---|---|
| 0:00.9 | A | Every machine. On the record. | `cold` |
| 0:03.5 | A | A machine shop in Indore ships to Europe. And now, the buyer asks one question. | `problem` |
| 0:08.7 | B | Prove it. | `problem` |
| 0:09.7 | A | The evidence? Scattered across logs, bills and spreadsheets. | `gap` |
| 0:13.9 | B | Unsigned. Unprovable. | `gap` |
| 0:16.2 | A | So we built Candor. The factory evidence layer. | `meet` |
| 0:19.6 | B | So we built a factory. Real NASA machine signals. Real steel-plant energy. One full shift. | `twin` |
| 0:25.9 | A | Seven-thirty. The shift begins. | `camA` |
| 0:28.8 | B | Batch B zero two four eight starts. Every reading, every scan, signed the instant it happens, and chained to the one before. | `camA` |
| 0:36.8 | B | Real spindle vibration from NASA's milling experiments, replayed live. Candor learns each machine's own healthy baseline. | `sp1` |
| 0:44.4 | A | Ten fifty-three. The machine knew. | `alert` |
| 0:47.2 | B | The score crosses its threshold, twice in a row. Abnormal condition. | `sp2` |
| 0:51.6 | B | The operator acknowledges it, and defers the tool change. | `camB` |
| 0:55.2 | A | So batch B zero two four nine runs on a worn tool. | `camB` |
| 0:59.0 | B | Every material lot, scanned. | `dt1` |
| 1:00.9 | B | Every fifteen minutes, the plant meter, signed. | `dt2` |
| 1:03.4 | B | Every part, inspected. Good, or scrap. | `dt3` |
| 1:06.6 | A | By four-oh-five: five hundred fifty-nine good parts, forty-one scrap. Every one of them, on the record. | `camC2` |
| 1:13.1 | A | Now, here's what nobody else can show you. | `insight` |
| 1:15.8 | B | Fifty-seven percent more energy per good part. Same machine. Deferred maintenance. | `insight` |
| 1:20.7 | A | Machine condition, linked to batch energy and emissions evidence. | `f13` |
| 1:24.8 | B | Every event, signed. Every record, chained. Merkle-anchored. | `sign` |
| 1:28.8 | A | Every batch gets a passport. | `f12a` |
| 1:30.8 | B | Inputs, emission factors, provenance. Where every number comes from. | `f12a` |
| 1:34.5 | A | The buyer clicks once, and their own browser re-checks all thirty-five records. No trust required. | `f12b` |
| 1:41.0 | A | Now. Let's cheat. | `cheat` |
| 1:43.4 | B | A dishonest operator changes batch B zero two five zero's scrap from eighteen to five, straight in the database. | `f14a` |
| 1:51.3 | A | Candor quarantines the batch. The carbon claim is withheld, never rewritten. | `f14b` |
| 1:56.3 | B | And the buyer's browser names the exact record that was altered. | `f14c` |
| 2:00.1 | A | Caught. | `caught` |
| 2:00.9 | A | Quarantined. | `caught` |
| 2:02.0 | A | Claim withheld. | `caught` |
| 2:03.6 | B | Seven ways to fool the record. | `seven` |
| 2:06.2 | B | Delete records on a machine? Rejected at the door. | `dt6` |
| 2:09.3 | A | Declare energy by hand? Pinned for review, right on the floor. | `dt6` |
| 2:13.4 | B | Tampered scrap. Replayed readings. Deleted records. Backdated notes. Missing material. A suspicious bill. An expired calibration. | `f04` |
| 2:21.8 | A | Three honest statuses. | `ladder` |
| 2:23.4 | A | Calculated. | `ladder` |
| 2:24.6 | A | Evidence checked. | `ladder` |
| 2:25.8 | A | Independently verified. | `ladder` |
| 2:27.6 | B | Or, quarantined. | `ladder` |
| 2:28.8 | B | An independent verifier signs the evidence digest. Change one byte, and that signature voids itself. | `f03` |
| 2:35.2 | A | And the machine-health score? | `rho` |
| 2:36.9 | B | A rank correlation of zero point eight nine with measured tool wear, across fourteen NASA test cases. | `rho` |
| 2:43.5 | A | A correlation, not an accuracy score. Weak cases shown. We show our work. | `f15` |
| 2:48.7 | A | Oh. One more thing. | `onemore` |
| 2:51.0 | B | Candor isn't just a demo. It's a whole factory, on the record. | `platform` |
| 2:54.9 | A | An owner dashboard: machine health, and the money lost to idling. | `o1` |
| 2:59.1 | B | Ask the machine anything. Answers come only from signed records. | `o2` |
| 3:03.1 | A | Zero-knowledge certificates prove the carbon claim, without revealing the energy bill. | `o4` |
| 3:08.2 | B | Any phone becomes a signed sensor. It learns a machine's healthy sound in twenty seconds. | `ph2` |
| 3:13.2 | A | A cluster benchmark that keeps every factory's secrets. | `cl` |
| 3:16.8 | B | And a green-loan desk, for banks. | `bk` |
| 3:18.7 | A | And it's implementable today. | `deploy` |
| 3:20.7 | B | A five-thousand-rupee phone per machine. A clamp-on meter and a small Linux box per plant. | `deploy` |
| 3:26.3 | A | A five-machine unit goes on the record for about forty thousand rupees. Live in about a day. | `cost` |
| 3:32.5 | B | And the timing is now. From 2026, Europe prices carbon at its border. Evidence gets you the better number. | `market` |
| 3:39.7 | A | Here's our ask. Three lakh rupees, for a ninety-day pilot. | `ask` |
| 3:44.0 | B | Three factories. Fifteen machines. Real installs, and an accredited verifier's review. | `ask` |
| 3:49.3 | A | Real batches. Real passports. In real buyers' hands. | `ask` |
| 3:53.2 | A | And what Candor is not: not a C-BAM certificate, and not an accredited verifier. | `honest` |
| 3:59.1 | B | A signature proves who said it. Not that it's true. | `honest` |
| 4:02.1 | A | That's why Candor audits. | `honest` |
| 4:04.0 | A | Candor. | `end` |
| 4:05.4 | AB | Every machine, on the record. | `end` |

## Claims in this cut, and where they come from

| Claim | Status |
|---|---|
| Real NASA milling signals and real steel-plant energy | Real datasets, replayed. The factory itself is fictional and labelled on screen. |
| 10:53 alert, then B-0249 uses 57% more energy per good part | Measured in the replayed data: 26.3 kWh ÷ 196 good parts vs 38.2 kWh ÷ 181. |
| 0.89 rank correlation with measured tool wear, 14 cases | A correlation, said as one, with the weak cases shown. |
| 7 attacks, each flagged | Each attack is a live button in the app with an automated test. |
| ≈ ₹5,000 phone per machine, ≈ ₹15,000 meter and edge box per plant, ≈ ₹40,000 for 5 machines, ≈ ₹1,500/month cloud | **Estimates** at Indian retail prices, labelled as such on the card. |
| ₹3 lakh, 90-day pilot (3 factories, 15 machines) | **A plan and budget**, not a result. |
| "From 2026, Europe prices carbon at its border" | The EU CBAM definitive period, which started 1 Jan 2026 for covered goods (iron, steel, aluminium and others). |
| Not a CBAM certificate, not an accredited verifier | Said explicitly at the end. |
