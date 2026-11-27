# Candor: pitch, impact case and 3-minute demo script

## One line
**Candor keeps Indore's small exporters selling to Europe.** A ₹5,000 phone on each old machine predicts breakdowns and produces carbon certificates the EU buyer can verify for themselves.

## The problem (the customer's words, not ours)
*"My buyer in Germany wants emissions per part. I have a 1994 lathe and an electricity bill."*

1. **Breakdowns without warning.** Unplanned stops cost a mid-size unit thousands of rupees an hour. Sensor kits from global vendors are priced for big plants, so MSMEs run blind.
2. **The EU's carbon border tax (CBAM) is in its definitive phase from 2026.** Importers of covered goods such as iron, steel and aluminium pay for the emissions embedded in what they buy. If the supplier can't provide *verified* data, the importer falls back to default values set deliberately high. Suppliers who can prove their numbers become cheaper to buy from. Those who can't risk losing the order.
3. **Nobody trusts self-reported data,** and they shouldn't. A spreadsheet can say anything.

## The insight
Don't ask anyone to trust the factory, or us. **Make the machine the witness.** Sign every reading where it is measured, chain the readings, seal them publicly, and prove claims about them with zero-knowledge proofs, so the buyer learns that a claim is true and nothing else.

## What Candor does
**Sense** (no new hardware):
- an old phone clamped to the machine (sound + vibration)
- a 20-second baseline learned per machine
- fault class and time to failure
- idle burn in rupees
- a ₹600 CT clamp on a Linux box when metered energy is needed

**Prove:**
- Ed25519 on the device, a hash chain, and Merkle anchoring with a Bitcoin timestamp
- Groth16 proofs for carbon intensity and uptime
- W3C Verifiable Credentials
- an offline certificate
- neighbouring machines co-signing what they heard

**Decide:**
- agents for maintenance, CBAM, root cause and spare parts
- a skeptic auditor that re-derives every number an agent states from the signed records
- every action needs a person's sign-off, and those sign-offs are hash-chained too

**Reach:**
- Hindi, Marathi and Malwi voice; watch haptics; SMS for feature phones; WhatsApp night alerts
- green-loan, insurance and warranty files built from evidence

## Impact case (demo factory: Pithampur Forge Works, 5 machines)
All figures come from the app's own computations on the demo's signed data. Assumptions are listed in the app and can be changed per factory.

| | Per year | Basis |
|---|---|---|
| Electricity lost to idling, found | **₹1.35 lakh** | observed idle share × tariff × 2 shifts × 300 days |
| Moving peak-hour load into solar hours | **₹2.25 lakh** | illustrative MP time-of-day tariff shape |
| One bearing failure caught early (CNC Lathe 07) | **₹61,000 net** | ₹20,000 planned fix vs ₹81,000 breakdown |
| Buyer's CBAM bill: verified data vs EU defaults | **₹35.7 lakh lower for the buyer** | €75/t, ₹90/€, illustrative default 0.45 t/t. This is the supplier's edge in winning and keeping orders |
| Green-loan readiness | **75–91 / 100** | eligible for sustainability-linked rates (illustrative offers) |

**For the cluster:** Pithampur and the Indore–Dewas belt have hundreds of engineering MSMEs. A shared, anonymised carbon map gives the industrial authority and the pollution board aggregate data without forcing any unit to disclose its secrets.

## Business model
- **Factory:** ₹999 per machine per month, which is less than one hour of downtime.
- **Exporters:** per verified certificate.
- **Banks, insurers, OEMs:** pay per verified dossier (green loans, breakdown cover, warranty claims).
- **Network effect:** every machine on Candor improves the federated fault model and the cluster benchmark for everyone.

## Why now
CBAM's definitive phase started in 2026, and Indian exporters need verified embedded-emissions data now. Old Android phones are everywhere. WebCrypto Ed25519 and browser-side ZK verification now run on a ₹5,000 phone.

## Why us / why it wins
Most entries will be a copilot on a chat window. Candor:
- has physical sensing working live on stage
- uses cryptography that turns data into evidence
- targets a real regulation with a deadline
- is built around a specific customer in Indore

## 3-minute demo script
| Time | On screen | Say |
|---|---|---|
| 0:00 | Phone on a running fan / motor, `/sensor` | "This is a ₹5,000 phone. It just learned this machine's healthy sound in 20 seconds." |
| 0:20 | Tap the fan housing: health drops, watch buzzes | "Something's wrong. The operator's watch tells them, in Hindi." Play the spoken briefing. |
| 0:45 | Dashboard, CNC Lathe 07, Agents tab | "Agents turn it into money: replace the bearing now for ₹20,000, or lose ₹81,000. Every number here is *Verified*: the auditor re-computed it from signed records." |
| 1:20 | Carbon & buyers → Issue → scan QR on a second phone | "The German buyer scans this. Four checks run in *their* browser: our signature, the machine's signature, the public log, and a zero-knowledge proof that emissions per part are under the limit. They never see our energy bill." |
| 2:00 | Integrity → "Edit one reading, as a dishonest insider would" | "Now I cheat." Everything turns red, and the agents' claims flip to *Mismatch*. "You can't fake this, not even the owner, not even us." Restore. |
| 2:30 | Money tab, Cluster page | "Cheaper loans, insurance, warranty claims, and a carbon map for all of Pithampur, built from evidence." |
| 2:50 | 2036 capsule → Seal | "We sealed today's record into the 2036 capsule. In 2036 it will still verify." |
