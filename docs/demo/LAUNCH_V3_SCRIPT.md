# Launch film v3: the narration script (4:48)

Two AI narrators (Kokoro open-weights TTS) read this script. The edit is voice-first: each shot is stretched to fit what is said over it. Every frame is the running app or a title card from `docs/demo/titles.html`. Built by `docs/demo/build_launch2.py` from clips recorded by `docs/demo/record_wave7.js` and the earlier recorders.

File: `docs/media/Candor_launch_v3.mp4` (1920×1080, 30 fps, about −15 LUFS). A `|` in a line is a short dramatic pause.


## I. The hook

**0:00** `cold` (title)
- Voice A (warm, af_heart): “Every machine. | On the record.”
**0:03** `problem` (title)
- Voice A (warm, af_heart): “Picture a machine shop in Indore. Forty people, making flanges for Europe. | And one morning, the buyer asks a single question.”
- Voice B (deeper, am_fenrir): “Prove it.”
**0:12** `gap` (title)
- Voice A (warm, af_heart): “But the proof is scattered. | Machine logs. Electricity bills. Invoices. Spreadsheets.”
- Voice B (deeper, am_fenrir): “Unsigned. | Unprovable.”
**0:20** `meet` (title)
- Voice A (warm, af_heart): “So we built Candor. | The factory evidence layer.”

## II. One shift, on the record

**0:23** `twin` (title)
- Voice B (deeper, am_fenrir): “To show you, we built a factory. | Real NASA machine signals. Real steel-plant energy. One full shift.”
**0:30** `camA` (cam) · caption: *THE FACTORY TWIN · 07:30 → 16:05: Every reading signed as it happens*
- Voice A (warm, af_heart): “Seven-thirty. The shift begins.”
- Voice B (deeper, am_fenrir): “Every vibration reading, every meter tick, every operator scan is signed the instant it happens, and chained to the one before.”
**0:40** `sp1` (cam)
- Voice B (deeper, am_fenrir): “Real spindle vibration from NASA's milling experiments. | Candor learns each machine's own healthy baseline.”
**0:47** `alert` (title)
- Voice A (warm, af_heart): “Ten fifty-three. | The machine knew.”
**0:50** `sp2` (cam)
- Voice B (deeper, am_fenrir): “The score crosses its threshold, twice in a row.”
- Voice A (warm, af_heart): “And the operator… defers the tool change.”
**0:55** `dt2` (cam)
- Voice B (deeper, am_fenrir): “Every lot scanned. Every meter reading signed. Every part counted.”
**1:00** `camC2` (cam) · caption: *14:00 → 16:05: Shift ends: 559 good, 41 scrap, all on the record*
- Voice A (warm, af_heart): “By four-oh-five: five hundred fifty-nine good parts. | Every one of them, on the record.”
**1:06** `insight` (title)
- Voice A (warm, af_heart): “Now, here's what nobody else can show you.”
- Voice B (deeper, am_fenrir): “Fifty-seven percent more energy per good part. | Same machine. Deferred maintenance.”

## III. Let's cheat

**1:13** `f12b` (feat) · caption: *THE BUYER'S BROWSER: All 35 records re-verified: signatures and chain, no trust in our server*
- Voice A (warm, af_heart): “Every batch gets a passport. | And the buyer re-checks every signature in their own browser.”
**1:18** `cheat` (title)
- Voice A (warm, af_heart): “Now. | Let's cheat.”
**1:21** `f14a` (feat) · caption: *THE DISHONEST OPERATOR: Edits B-0250's scrap from 18 to 5, directly in the database*
- Voice B (deeper, am_fenrir): “A dishonest operator edits the scrap count, straight in the database.”
**1:25** `f14b` (feat) · caption: *PASSPORT · B-0250: Quarantined. The carbon claim is withheld, not rewritten.*
- Voice A (warm, af_heart): “Candor quarantines the batch, withholds the claim, and names the record that was altered.”
**1:31** `caught` (title)
- Voice A (warm, af_heart): “Caught.”
- Voice A (warm, af_heart): “Quarantined.”
- Voice A (warm, af_heart): “Claim withheld.”
- Voice B (deeper, am_fenrir): “Seven ways to cheat. Seven automated checks.”

## IV. For the owner: the Machine Doctor

**1:37** `owner` (title)
- Voice A (warm, af_heart): “But catching cheats is only half the story. | What does the owner get?”
**1:41** `d1` (cam) · caption: *MACHINE DOCTOR: Every component: how worn, and how many working days are left*
- Voice B (deeper, am_fenrir): “The Machine Doctor. Every component, how worn it is, and how many working days it has left.”
- Voice A (warm, af_heart): “The cutting insert is past its wear limit. Measured, not guessed.”
**1:51** `d2` (cam) · caption: *FAULT HISTORY · 22 MONTHS: This spindle bearing fails nearly 3× as often as the cluster's*
- Voice B (deeper, am_fenrir): “Twenty-two months of signed faults. | This spindle bearing fails nearly three times as often as the cluster's.”
**1:58** `d3` (cam) · caption: *FIX NOW OR RUN TO FAILURE: Planned in the Sunday window vs a breakdown mid-order*
- Voice A (warm, af_heart): “Fix a worn part this Sunday for thousands of rupees. | Or let it break mid-order, and lose lakhs.”
**2:04** `d4` (cam) · caption: *FROM THE MARKET: Equivalent parts for nearly half the price · upgrades that pay back*
- Voice B (deeper, am_fenrir): “From the market: equivalent parts for nearly half the price.”
- Voice A (warm, af_heart): “And upgrades that pay for themselves. Auto-standby pays back in about six weeks.”
**2:12** `d5` (cam) · caption: *CANDOR MINI: Our small model, trained by us · answers only from signed records*
- Voice A (warm, af_heart): “And you can just ask.”
- Voice B (deeper, am_fenrir): “In English, Hindi or Hinglish. Candor Mini is a small model we trained ourselves, and it answers only from signed records.”

## V. For the buyer: the Supplier Room

**2:23** `buyer` (title)
- Voice A (warm, af_heart): “Now the buyer's side.”
**2:25** `r1` (cam) · caption: *SUPPLIER ROOM: A live credibility score from seven signed parts of the record*
- Voice B (deeper, am_fenrir): “The Supplier Room. A live credibility score, built from seven parts of the signed record. | Grade B. Seventy out of a hundred.”
**2:33** `r2` (cam)
- Voice A (warm, af_heart): “Every open order, with its real chance of shipping on time.”
**2:37** `r3` (cam) · caption: *COMMITMENT LEDGER: Promises from buyer meetings, checked against what happened*
- Voice B (deeper, am_fenrir): “Every promise a manager made in a meeting, checked automatically against what really happened.”
**2:42** `r4` (cam) · caption: *FINANCIAL HEALTH: Operational proxy, measured vs declared, with a stress test*
- Voice A (warm, af_heart): “And the supplier's financial health, with a stress test. | Could they survive a breakdown?”
**2:47** `cheatlive` (title)
- Voice A (warm, af_heart): “Cheat once. | Everyone sees it.”
**2:50** `r5` (cam) · caption: *LIVE: One record edited in the factory database*
- Voice B (deeper, am_fenrir): “Someone edits one record in the factory's database.”
- Voice A (warm, af_heart): “Seventy… drops to fifty-nine. Live, in front of the buyer. | And the tampered parts stop counting towards the order.”
**3:01** `r6` (cam) · caption: *WHAT IF IT BREAKS?: Restart cost · order impact · credibility, before it happens*
- Voice B (deeper, am_fenrir): “And what if the spindle bearing fails in two days? | The restart cost, the order delay, the hit to credibility. Before it happens.”

## VI. Real life

**3:08** `reallife` (title)
- Voice A (warm, af_heart): “In a real factory, there's no animation.”
- Voice B (deeper, am_fenrir): “Just a phone on every machine.”
**3:13** `c1` (cam) · caption: *CAMERA WITNESS: Motion, cycles and a signed fingerprint of every frame · demo feed shown*
- Voice B (deeper, am_fenrir): “Point any phone at the machine. It measures motion, counts cycles, and signs a fingerprint of every frame. | The key never leaves the phone.”
**3:24** `c2` (cam)
- Voice A (warm, af_heart): “And the buyer sees it live. | The animated twin, or the real camera.”
**3:31** `bothmodes` (title)
- Voice B (deeper, am_fenrir): “Dark for the night shift. Light for the boardroom.”
**3:34** `m1` (cam)
- *(no narration; music and the screen)*
**3:37** `m2` (cam)
- *(no narration; music and the screen)*
**3:40** `m3` (cam)
- *(no narration; music and the screen)*
**3:43** `m4` (cam)
- *(no narration; music and the screen)*

## VII. Who benefits

**3:46** `everyone` (title)
- Voice A (warm, af_heart): “So who benefits?”
**3:48** `imp` (cam)
- Voice A (warm, af_heart): “The owner fixes the right part at the right time.”
- Voice B (deeper, am_fenrir): “Operators get alerts in their own language.”
- Voice A (warm, af_heart): “The buyer trusts the batch.”
- Voice B (deeper, am_fenrir): “Banks lend on evidence.”
- Voice A (warm, af_heart): “Verifiers sign faster.”
- Voice B (deeper, am_fenrir): “Parts makers see real demand.”
- Voice A (warm, af_heart): “The cluster plans together.”
- Voice B (deeper, am_fenrir): “And the planet gets honest carbon numbers.”

## VIII. Implementable, the ask, the honest part

**4:10** `deploy` (title)
- Voice A (warm, af_heart): “And it's implementable today.”
- Voice B (deeper, am_fenrir): “A five-thousand-rupee phone per machine. | A clamp-on meter per plant.”
**4:16** `cost` (title)
- Voice A (warm, af_heart): “About forty thousand rupees for a five-machine unit. | Live in about a day.”
**4:21** `ask` (title)
- Voice A (warm, af_heart): “Here's our ask. | Three lakh rupees, for a ninety-day pilot.”
- Voice B (deeper, am_fenrir): “Three factories. Fifteen machines. | Real batches, real passports, in real buyers' hands.”
**4:31** `honest` (title)
- Voice A (warm, af_heart): “And what Candor is not: | not a C-BAM certificate, and not an accredited verifier.”
- Voice B (deeper, am_fenrir): “A signature proves who said it. | Not that it's true.”
- Voice A (warm, af_heart): “That's why Candor audits.”
**4:41** `end` (title)
- Voice A (warm, af_heart): “Candor.”
- Both voices: “Every machine, on the record.”
