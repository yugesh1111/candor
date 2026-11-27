// Builds docs/Candor_BUILD2036.pptx.   node docs/deck/build_deck.js
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");
const IMG = (f) => path.join(__dirname, "..", "img", f);
const OUT = path.join(__dirname, "..", "Candor_BUILD2036.pptx");

const THEME = {
  name: "Candor", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "121314", lt1: "FFFFFF", dk2: "3B3E43", lt2: "F4F3EF", accent1: "B0522A", accent2: "1D7A4F", accent3: "B3261E",
    accent4: "7A7E85", accent5: "E2E0DA", accent6: "E0895A", hlink: "B0522A", folHlink: "8C3F1F" },
};
const H = { ink: "121314", ink2: "3B3E43", paper: "F4F3EF", panel: "FBFAF7", line: "E2E0DA", muted: "7A7E85", copper: "B0522A", copperL: "E0895A", ok: "1D7A4F", bad: "B3261E" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";            // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Candor — BUILD 2036"; pres.author = "Amritha S";
const C = pres.SchemeColor;

pres.defineSlideMaster({ title: "DARK", background: { color: H.ink }, objects: [],
  placeholders: [] });
pres.defineSlideMaster({ title: "CONTENT", background: { color: H.paper },
  objects: [{ text: { text: "Candor · BUILD 2036", options: { x: 0.6, y: 7.0, w: 4, h: 0.3, fontSize: 10, color: H.muted, margin: 0 } } }],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: H.muted, align: "right" },
  placeholders: [] });

const T = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, fontFace: "Calibri", color: H.ink2, fontSize: 15, valign: "top", ...o });
const label = (s, text, o) => T(s, text.toUpperCase(), { fontSize: 11, color: H.muted, charSpacing: 2, bold: true, h: 0.3, ...o });
const panel = (s, x, y, w, h, fill = H.panel) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: H.line, width: 0.75 } });
const shot = (s, f, x, y, w, h) => { s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x - 0.04, y: y - 0.04, w: w + 0.08, h: h + 0.08, rectRadius: 0.06, fill: { color: "FFFFFF" }, line: { color: H.line, width: 0.75 },
  shadow: { type: "outer", color: "000000", opacity: 0.12, blur: 12, offset: 3, angle: 90 } }); s.addImage({ path: IMG(f), x, y, w, h, altText: f.replace(".png", "") + " screen" }); };
const content = (title, section) => { const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { isTextBox: true, objectName: "Title", x: 0.6, y: 0.5, w: 12.1, h: 0.95, margin: 0, fontFace: "Cambria", fontSize: 34, color: "121314", valign: "top", fit: "shrink" }); return s; };

// 1 — title
pres.addSection({ title: "Opening" });
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Opening" });
T(s, "BUILD 2036  ·  MANUFACTURING RENAISSANCE", { x: 0.8, y: 0.9, w: 8, h: 0.3, fontSize: 12, bold: true, color: H.copperL, charSpacing: 3 });
T(s, "Candor", { x: 0.8, y: 1.7, w: 8, h: 1.4, fontFace: "Cambria", fontSize: 80, color: "FFFFFF" });
T(s, "Every machine, on the record.", { x: 0.8, y: 3.15, w: 8, h: 0.7, fontFace: "Cambria", fontSize: 30, italic: true, color: H.paper });
T(s, "Keeping Indore's small exporters selling to Europe, with a ₹5,000 phone on every machine.", { x: 0.8, y: 4.2, w: 7.2, h: 0.9, fontSize: 18, color: "C4C2BD" });
T(s, "Amritha S  ·  Pithampur, Indore", { x: 0.8, y: 6.5, w: 6, h: 0.35, fontSize: 13, color: H.muted });
s.addImage({ path: IMG("sensor.png"), x: 9.4, y: 0.55, w: 2.95, h: 6.39, altText: "Candor phone sensor" });
s.addNotes("Candor turns the old machines in India's export MSMEs into trusted witnesses. A cheap phone predicts breakdowns, and every reading is signed, so it can become a carbon certificate an EU buyer verifies themselves.");

// 2 — problem
pres.addSection({ title: "Problem" });
s = content("Two bills are landing on India's old machines", "Problem");
[["₹4,500", "per hour of unplanned stop", "Breakdowns come without warning. Sensor kits are priced for big plants, so small units run blind."],
 ["2026", "EU carbon border tax goes live", "CBAM's definitive phase: EU buyers pay for the carbon in what they import. Without verified data they use costly default values."],
 ["0", "trust in a spreadsheet", "Self-reported numbers can say anything. Buyers, banks and insurers discount them, or switch suppliers."]].forEach(([n, k, d], i) => {
  const x = 0.6 + i * 4.1; panel(s, x, 1.75, 3.85, 4.6);
  T(s, n, { x: x + 0.35, y: 2.05, w: 3.2, h: 1.0, fontFace: "Cambria", fontSize: 54, color: H.copper });
  T(s, k, { x: x + 0.35, y: 3.15, w: 3.2, h: 0.7, fontSize: 17, bold: true, color: H.ink });
  T(s, d, { x: x + 0.35, y: 3.95, w: 3.2, h: 2.1, fontSize: 15 }); });
s.addNotes("The owner's own words: my buyer in Germany wants emissions per part; I have a 1994 lathe and an electricity bill.");

// 3 — customer
s = content("Built around one customer: the export unit owner in Pithampur", "Problem");
T(s, "20–200 people. Forging, casting, machining. 10–50 machines, most of them decades old. Selling steel and aluminium parts to Europe.", { x: 0.6, y: 1.75, w: 4.6, h: 2.2, fontSize: 20, color: H.ink, fontFace: "Cambria" });
T(s, "Candor is designed around what this person pays for: fewer stops, and keeping the European order.", { x: 0.6, y: 4.2, w: 4.4, h: 1.2, fontSize: 15 });
[["Owner", "Sees every machine, the money at stake, and issues buyer certificates"], ["Operator", "Phone on the machine, watch alerts, Hindi · Marathi · Malwi voice"],
 ["EU buyer", "Scans a QR and verifies the claim. No account, no trust needed"], ["Bank · insurer · OEM", "Lend, insure and honour warranties on evidence, with consent"]].forEach(([r, d], i) => {
  const y = 1.75 + i * 1.18; panel(s, 5.7, y, 7.0, 1.0, "FFFFFF");
  s.addShape(pres.shapes.OVAL, { x: 5.95, y: y + 0.28, w: 0.44, h: 0.44, fill: { color: H.copper }, line: { color: H.copper } });
  T(s, String(i + 1), { x: 5.95, y: y + 0.28, w: 0.44, h: 0.44, fontSize: 14, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
  T(s, r, { x: 6.6, y: y + 0.18, w: 2.2, h: 0.65, fontSize: 16, bold: true, color: H.ink, valign: "middle" });
  T(s, d, { x: 8.8, y: y + 0.12, w: 3.75, h: 0.78, fontSize: 14, valign: "middle" }); });

// 4 — solution
pres.addSection({ title: "Solution" });
s = content("Make the machine the witness", "Solution");
[["Sense", "An old phone learns each machine's healthy sound in 20 s: faults, time to failure, idle burn. A Linux box meters energy."],
 ["Prove", "Every reading is signed on the device and chained. Sealed publicly, timestamped in Bitcoin, proven with zero-knowledge."],
 ["Decide", "Agents price fixes in rupees and draft CBAM reports. A skeptic auditor re-derives every number they state."],
 ["Reach", "Watch haptics, regional-language voice, SMS for feature phones, WhatsApp at night, and dossiers for banks and buyers."]].forEach(([h, d], i) => {
  const x = 0.6 + i * 3.08; panel(s, x, 1.75, 2.88, 3.35, "FFFFFF");
  T(s, "0" + (i + 1), { x: x + 0.3, y: 2.0, w: 1.5, h: 0.5, fontSize: 14, bold: true, color: H.copper, fontFace: "Courier New" });
  T(s, h, { x: x + 0.3, y: 2.45, w: 2.3, h: 0.7, fontFace: "Cambria", fontSize: 28, color: H.ink });
  T(s, d, { x: x + 0.3, y: 3.25, w: 2.35, h: 1.75, fontSize: 14 }); });
T(s, "A cheap phone, plus cryptography that turns data into evidence.", { x: 0.6, y: 5.5, w: 12, h: 0.4, fontSize: 18, italic: true, color: H.ink2, fontFace: "Cambria" });

// 5 — product
s = content("The owner's floor: every number is signed, cited and audited", "Solution");
shot(s, "dashboard.png", 0.6, 1.55, 8.4, 5.25);
[["37 / 100", "CNC Lathe 07: bearing wear heard by a phone, alarm line reached"], ["₹61,000", "net saved by fixing now instead of after the breakdown"], ["720", "signed records on this machine, chain intact"]].forEach(([n, d], i) => {
  const y = 1.6 + i * 1.75; T(s, n, { x: 9.45, y, w: 3.3, h: 0.7, fontFace: "Cambria", fontSize: 34, color: i === 0 ? H.bad : H.ink });
  T(s, d, { x: 9.45, y: y + 0.72, w: 3.3, h: 0.9, fontSize: 14 }); });

// 6 — buyer verification
pres.addSection({ title: "Trust" });
s = content("The EU buyer checks the claim in their own browser", "Trust");
shot(s, "verify.png", 0.6, 1.55, 4.75, 5.21);
[["Auditor signature", "Ed25519 over the exact certificate bytes"], ["Public anchor log", "Merkle path from the machine's latest record to a sealed root"],
 ["The machine itself", "Its own key signed that record"], ["Zero-knowledge proof", "Groth16: kg CO₂e per part ≤ the limit. Energy bill and volumes stay private"]].forEach(([h, d], i) => {
  const y = 1.7 + i * 1.22;
  s.addShape(pres.shapes.OVAL, { x: 5.95, y: y + 0.05, w: 0.42, h: 0.42, fill: { color: H.ok }, line: { color: H.ok } });
  T(s, "✓", { x: 5.95, y: y + 0.05, w: 0.42, h: 0.42, fontSize: 14, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
  T(s, h, { x: 6.6, y, w: 6.0, h: 0.45, fontSize: 18, bold: true, color: H.ink });
  T(s, d, { x: 6.6, y: y + 0.45, w: 6.0, h: 0.6, fontSize: 14 }); });
T(s, "A false claim is refused: no proof exists for it.", { x: 6.6, y: 6.6, w: 6, h: 0.35, fontSize: 14, italic: true, color: H.muted });

// 7 — tamper
s = content("Cheat once, and everything turns red", "Trust");
shot(s, "tamper.png", 0.6, 1.6, 12.1, 3.18);
panel(s, 0.6, 5.2, 5.9, 1.55, "FFFFFF"); panel(s, 6.8, 5.2, 5.9, 1.55, "FFFFFF");
T(s, "An insider halves one energy reading. The signature no longer matches, so the chain breaks at exactly that record. Not even the owner, or Candor, can rewrite history quietly.", { x: 0.85, y: 5.4, w: 5.4, h: 1.2, fontSize: 14 });
T(s, "Agents can't invent numbers either. Every claim cites ledger hashes. The skeptic auditor recomputes it and flips it to Mismatch the moment the data underneath is touched.", { x: 7.05, y: 5.4, w: 5.4, h: 1.2, fontSize: 14 });

// 8 — impact
pres.addSection({ title: "Impact" });
s = content("What it's worth to one 5-machine forge, per year", "Impact");
[["₹35.7 L", "lower CBAM bill for the buyer", "verified data vs EU default values: the reason they keep ordering"], ["₹2.25 L", "tariff savings", "peak-hour load moved into solar hours"],
 ["₹1.35 L", "idle electricity found", "machines running with no work"], ["₹61 K", "one breakdown avoided", "bearing replaced on plan, not in a crisis"]].forEach(([n, k, d], i) => {
  const x = 0.6 + i * 3.08; panel(s, x, 1.85, 2.88, 3.05, "FFFFFF");
  T(s, n, { x: x + 0.28, y: 2.15, w: 2.4, h: 0.95, fontFace: "Cambria", fontSize: 40, color: i === 0 ? H.copper : H.ink });
  T(s, k, { x: x + 0.28, y: 3.2, w: 2.4, h: 0.7, fontSize: 15, bold: true, color: H.ink });
  T(s, d, { x: x + 0.28, y: 3.95, w: 2.4, h: 1.3, fontSize: 14 }); });
T(s, "Computed by the app from the demo's signed records. Assumptions, labelled illustrative and editable per factory: €75/t CO₂, ₹90/€, CBAM default 0.45 t/t, MP time-of-day tariff shape, ₹4,500/h downtime. Green-loan readiness 75–91/100.", { x: 0.6, y: 5.25, w: 12.1, h: 0.9, fontSize: 12, color: H.muted });

// 9 — business
s = content("A business, and a cluster that gets smarter together", "Impact");
[["₹999", "per machine per month, less than one hour of downtime"], ["Per certificate", "exporters pay for each verified buyer certificate"], ["Per dossier", "banks, insurers and OEMs pay for evidence-grade files"]].forEach(([n, d], i) => {
  const y = 1.75 + i * 1.4; T(s, n, { x: 0.6, y, w: 5.2, h: 0.6, fontFace: "Cambria", fontSize: 28, color: H.ink });
  T(s, d, { x: 0.6, y: y + 0.62, w: 5.0, h: 0.6, fontSize: 14 }); });
T(s, "Why now: CBAM's definitive phase began in 2026; old Android phones are everywhere; browsers can now verify Ed25519 and zero-knowledge proofs on a ₹5,000 phone.", { x: 0.6, y: 5.95, w: 5.4, h: 0.9, fontSize: 13, italic: true, color: H.muted });
shot(s, "cluster.png", 6.4, 1.7, 6.3, 3.94);
T(s, "Cluster carbon map, pooled spare parts, grid demand response and a federated fault model, with no unit revealing its secrets.", { x: 6.4, y: 5.85, w: 6.3, h: 0.8, fontSize: 14 });

// 10 — close
pres.addSection({ title: "Close" });
s = pres.addSlide({ masterName: "DARK", sectionTitle: "Close" });
T(s, "Built, tested, ready to demo", { x: 0.8, y: 0.9, w: 11, h: 1.0, fontFace: "Cambria", fontSize: 44, color: "FFFFFF" });
[["21", "core features"], ["52", "extended features"], ["12", "end-to-end test suites"], ["2", "zero-knowledge circuits"]].forEach(([n, k], i) => {
  const x = 0.8 + i * 3.0; T(s, n, { x, y: 2.3, w: 2.8, h: 1.2, fontFace: "Cambria", fontSize: 64, color: i === 0 ? H.copperL : "FFFFFF" });
  T(s, k, { x, y: 3.55, w: 2.8, h: 0.5, fontSize: 16, color: "C4C2BD" }); });
T(s, "Phone sensor · Linux edge box · watch · web app · ZK certificates · W3C credentials · Bitcoin timestamps · Google sign-in · SMS · WhatsApp", { x: 0.8, y: 4.5, w: 11.5, h: 0.6, fontSize: 15, color: "C4C2BD" });
T(s, "Next: pilot with three Pithampur units in December · accredited CBAM verifier partnership · bank green-loan pilot", { x: 0.8, y: 5.35, w: 11.5, h: 0.5, fontSize: 15, color: H.paper });
T(s, "Amritha S  ·  github.com/yugesh1111/candor", { x: 0.8, y: 6.5, w: 8, h: 0.4, fontSize: 13, color: H.muted });
T(s, "Every machine, on the record.", { x: 7.3, y: 6.5, w: 5.2, h: 0.4, fontFace: "Cambria", italic: true, fontSize: 16, color: H.copperL, align: "right" });

(async () => { await pres.writeFile({ fileName: OUT }); await applyTheme(OUT, THEME); console.log("wrote", OUT); })();
