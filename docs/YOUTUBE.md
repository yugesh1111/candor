# YouTube upload kit (launch film v3, 4:48)

**Current upload (v2, 4:10):** https://youtu.be/OQysD1klWu4. Upload v3 as a new video, then put its link into the Hack2skill form, the README and the deck (see the end of this page).

Files to upload, from `docs/media/`:

- **Video:** `Candor_launch_v3.mp4` (1920×1080, 30 fps, 4:48, loudness about −15 LUFS)
- **Thumbnail:** `Candor_YouTube_thumbnail_v3.jpg` (1280×720). Custom thumbnails only work on a phone-verified YouTube account.

## Title (under 100 characters)
```
Candor: Every Machine, On the Record | Cheat Once, Everyone Sees It | BUILD 2036
```
Shorter alternative: `Candor: the factory evidence layer | BUILD 2036 · Manufacturing Renaissance`

## Summary (first two lines; this is what shows above "…more")
```
A buyer in Europe asks an Indian machine shop one question: prove it. Candor signs every machine reading, meter tick, camera frame and meeting promise where it happens, then shows the owner which part fails next and shows the buyer a live credibility score that drops the moment anyone cheats.
```

## Description
```
A buyer in Europe asks an Indian machine shop one question: prove it. Candor signs every machine reading, meter tick, camera frame and meeting promise where it happens, then shows the owner which part fails next and shows the buyer a live credibility score that drops the moment anyone cheats.

▶ Live prototype (no sign-in): https://candor-build2036.onrender.com
   Supplier Room: https://candor-build2036.onrender.com/buyer
   Machine Doctor: https://candor-build2036.onrender.com/doctor
💻 Open source: https://github.com/yugesh1111/candor

Built by Amritha S and Yogesh for BUILD 2036 (TiE Global Summit 2026, Indore) · Manufacturing Renaissance track.

CHAPTERS
0:00 Prove it
0:20 Meet Candor and the Factory Twin
0:30 One shift, every reading signed
0:47 10:53: the machine knew (+57% energy per good part)
1:13 A dishonest edit, caught
1:37 For the owner: the Machine Doctor
2:12 Candor Mini, our own small language model
2:23 For the buyer: the Supplier Room
2:47 Cheat once, everyone sees it (70 → 59), and what if a machine breaks
3:08 Real life: a phone camera on every machine
3:31 Dark mode and light mode
3:46 Who benefits
4:10 Implementable today, and our ask
4:31 What Candor is not

FOR THE OWNER: MACHINE DOCTOR
• Wear map of every component, with measured tool wear from NASA's milling experiments
• 22 months of signed faults: this spindle bearing fails about 3× as often as the cluster's
• Fix it in the Sunday window or run it to failure: the cost of each, in rupees
• Cheaper equivalent parts from the market, and upgrades that pay back (auto-standby pays back in about 6 weeks)

FOR THE BUYER: SUPPLIER ROOM
• A live credibility score from seven signed parts of the record (Grade B, 70/100)
• Open orders that count only verified production, with each order's chance of shipping on time
• A commitment ledger: promises made by named managers in buyer meetings, checked automatically against what happened
• Financial health from operational data, with measured and declared figures labelled, plus a breakdown stress test
• What-if: if a part fails in N days, the restart cost, order delay and credibility hit, before it happens
• Edit one record in the factory database and the score drops from 70 to 59, live

REAL LIFE AND AI
• Camera witness: point any phone at a machine. It measures motion, counts cycles and signs a fingerprint (SHA-256) of each frame. The key never leaves the phone.
• The buyer switches between the real camera and the animated twin.
• Candor Mini: a 77,843-parameter model we trained ourselves. Ask in English, Hindi or Hinglish ("sasta bearing milega kya?"). It answers only from signed records, cites them, and refuses to guess. 77% on phrasings it never saw in training.

THE EVIDENCE CORE
Ed25519 signatures, SHA-256 hash chains, Merkle anchoring, an adversarial auditor with 10 checks, seven live attacks (each caught), batch passports the buyer verifies in their own browser, an independent verifier and zero-knowledge carbon certificates. The health score's rank correlation with measured tool wear is 0.89 across 14 NASA cases. That's a correlation, not an accuracy score.

IMPLEMENTABLE TODAY
A ₹5,000 Android phone per machine and a clamp-on meter per plant: about ₹40,000 for a five-machine unit, live in about a day (estimates at Indian retail prices). Our ask: ₹3 lakh for a 90-day pilot with 3 factories and 15 machines.

HONEST LIMITS
The factory, its orders, meetings, history and finances are synthetic and labelled; the machine and meter signals are replayed public datasets (NASA Milling, UCI Steel Industry Energy). A signature proves who said something, not that it's true, which is why Candor audits. Candor is not a CBAM certificate, not an accredited verifier and not a credit rating.

The narration uses AI voices (Kokoro open-weights TTS). Every screen in the film is the real, running app.

#BUILD2036 #Manufacturing #MakeInIndia
```

## Tags
```
Candor, BUILD 2036, Hack2skill, TiE Global Summit, Manufacturing Renaissance, MSME, export, CBAM, Industry 4.0, predictive maintenance, digital twin, supplier credibility, supply chain transparency, small language model, Hinglish, Ed25519, hash chain, zero-knowledge proof, NASA milling dataset, Indore, Make in India, hackathon
```

## Settings
- **Visibility:** Public or Unlisted. Not Private, because judges can't open private videos.
- **Audience:** No, it's not made for kids.
- **Category:** Science & Technology
- **Chapters:** turn on "Allow automatic chapters" or leave as is; the timestamps in the description create them.

## After uploading
Send the new link and it goes into: the README (top and video section), `docs/SUBMISSION.md`, and the deck (`YOUTUBE_URL=<link> python3 docs/deck/build_h2s_deck.py`, then re-export the PDF). On Hack2skill, paste it into **Demo Video Link**.
