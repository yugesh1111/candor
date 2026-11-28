// Builds docs/Candor_BUILD2036.pptx (v2: evidence-layer story).   PPTX_SKILL=<skill dir> node docs/deck/build_deck.js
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
const H = { ink: "121314", ink2: "3B3E43", paper: "F4F3EF", panel: "FBFAF7", line: "E2E0DA", muted: "7A7E85", copper: "B0522A", copperL: "E0895A", ok: "1D7A4F", okSoft: "E4F1EA", bad: "B3261E", badSoft: "F8E4E2", warn: "A36500" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Candor — BUILD 2036"; pres.author = "Amritha S";
pres.defineSlideMaster({ title: "DARK", background: { color: H.ink }, objects: [] });
pres.defineSlideMaster({ title: "CONTENT", background: { color: H.paper },
  objects: [{ text: { text: "Candor · BUILD 2036 · Manufacturing Renaissance", options: { x: 0.6, y: 7.0, w: 6, h: 0.3, fontSize: 10, color: H.muted, margin: 0 } } }],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: H.muted, align: "right" } });

const T = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, fontFace: "Calibri", color: H.ink2, fontSize: 15, valign: "top", ...o });
const panel = (s, x, y, w, h, fill = "FFFFFF", line = H.line) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: line, width: 0.75 } });
const shot = (s, f, x, y, w, h) => { s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x - 0.04, y: y - 0.04, w: w + 0.08, h: h + 0.08, rectRadius: 0.06, fill: { color: "FFFFFF" }, line: { color: H.line, width: 0.75 },
  shadow: { type: "outer", color: "000000", opacity: 0.12, blur: 12, offset: 3, angle: 90 } }); s.addImage({ path: IMG(f), x, y, w, h, altText: f.replace(".png", "") }); };
const content = (title, section) => { const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { isTextBox: true, objectName: "Title", x: 0.6, y: 0.5, w: 12.1, h: 0.95, margin: 0, fontFace: "Cambria", fontSize: 32, color: H.ink, valign: "top", fit: "shrink" }); return s; };

// 1 — title
pres.addSection({ title: "Opening" });
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Opening" });
T(s, "BUILD 2036  ·  MANUFACTURING RENAISSANCE", { x: 0.7, y: 0.8, w: 6, h: 0.3, fontSize: 12, bold: true, color: H.copperL, charSpacing: 3 });
T(s, "Candor", { x: 0.7, y: 1.5, w: 5.8, h: 1.3, fontFace: "Cambria", fontSize: 76, color: "FFFFFF" });
T(s, "Verifiable industrial intelligence", { x: 0.7, y: 2.85, w: 5.8, h: 0.6, fontFace: "Cambria", fontSize: 26, italic: true, color: H.paper });
T(s, "One machine. One production batch. One trustworthy record of what happened, from the factory floor to the buyer.", { x: 0.7, y: 3.75, w: 5.5, h: 1.2, fontSize: 18, color: "C4C2BD" });
T(s, "Amritha S  ·  Live demo: candor-build2036.onrender.com", { x: 0.7, y: 6.5, w: 6.5, h: 0.35, fontSize: 13, color: H.muted });
s.addImage({ path: IMG("twin.png"), x: 6.75, y: 1.35, w: 6.1, h: 3.81, altText: "Candor Factory Twin" });
s.addNotes("Existing factory systems monitor machines. Carbon platforms calculate emissions. Candor connects the two through a tamper-evident production evidence layer.");

// 2 — problem
pres.addSection({ title: "Problem" });
s = content("A small exporter's evidence lives in five places, and none of it connects", "Problem");
[["Machine health", "Untracked. Breakdowns arrive unannounced."], ["Electricity", "Monthly bills in a folder, not per batch."], ["Materials", "Invoices in accounting software."],
 ["Output & scrap", "Excel, typed in after the shift."], ["The buyer's question", "\"Emissions for this order?\" Months later."]].forEach(([h, d], i) => {
  const x = 0.6 + i * 2.46; panel(s, x, 1.75, 2.28, 2.3);
  T(s, h, { x: x + 0.22, y: 1.98, w: 1.9, h: 0.65, fontSize: 16, bold: true, color: H.ink });
  T(s, d, { x: x + 0.22, y: 2.7, w: 1.9, h: 1.2, fontSize: 14 }); });
panel(s, 0.6, 4.4, 12.1, 2.15, "FBFAF7");
T(s, "Why now", { x: 0.9, y: 4.6, w: 3, h: 0.4, fontSize: 13, bold: true, color: H.copper, charSpacing: 2 });
T(s, "Since the EU CBAM definitive period began in 2026, an importer of covered goods either uses default values or reports actual emissions that an accredited verifier must verify. Either way, they need suppliers who can show where each number came from. Condition-monitoring tools watch machines; carbon calculators work from bills after the fact. Nothing ties a product claim back to what physically happened.", { x: 0.9, y: 5.0, w: 11.5, h: 1.45, fontSize: 15 });

// 3 — what's different
s = content("The novelty is the connection, not the components", "Problem");
[["Condition monitoring", "watches machines", "Every reading is tied to a production batch and becomes evidence"],
 ["Carbon calculators", "work from bills after the fact", "Emissions attributed per batch from signed machine, meter and material events"],
 ["Spreadsheets & PDFs", "can be edited quietly", "Signed, chained events and an adversarial auditor that hunts for manipulation"],
 ["Buyer reports", "ask the buyer to trust", "A passport the buyer re-verifies in their own browser; failed claims are withheld"]].forEach(([a, b, c], i) => {
  const y = 1.75 + i * 1.22; panel(s, 0.6, y, 12.1, 1.05);
  T(s, a, { x: 0.9, y: y + 0.18, w: 2.8, h: 0.4, fontSize: 16, bold: true, color: H.ink });
  T(s, b, { x: 0.9, y: y + 0.58, w: 2.8, h: 0.4, fontSize: 13, color: H.muted });
  T(s, "→", { x: 3.85, y: y + 0.28, w: 0.5, h: 0.5, fontSize: 22, color: H.copper });
  T(s, c, { x: 4.5, y: y + 0.28, w: 8.0, h: 0.6, fontSize: 17, color: H.ink }); });

// 4 — the twin
pres.addSection({ title: "Demo" });
s = content("The Factory Twin: one shift, replayed from real measurements", "Demo");
shot(s, "twin.png", 0.6, 1.55, 8.1, 5.06);
[["Real", "Machine signals: NASA Milling experiments (vibration, acoustic emission, spindle current, measured tool wear)", H.ok],
 ["Real", "Plant meter: a steel plant's 15-minute load (UCI dataset), as the aggregate meter", H.ok],
 ["Synthetic", "Factory, orders, material lots, output, calibration certificates, labelled on screen", H.muted],
 ["Real", "Ed25519 signatures, hash chains and Merkle anchoring on every event", H.copper]].forEach(([k, d, c], i) => {
  const y = 1.6 + i * 1.27; T(s, k.toUpperCase(), { x: 9.05, y, w: 3.6, h: 0.3, fontSize: 11, bold: true, color: c, charSpacing: 2 });
  T(s, d, { x: 9.05, y: y + 0.32, w: 3.65, h: 0.9, fontSize: 13.5 }); });

// 5 — the finding
s = content("One deferred tool change: 57% more energy per good unit", "Demo");
[["10:53", "abnormal operating condition flagged on CNC-01 against its own baseline", H.warn], ["0.134 → 0.211", "kWh per good unit, B-0248 → B-0249 (worn tool)", H.ink],
 ["4 → 19", "scrapped parts", H.ink], ["+9%", "kg CO₂e per good unit", H.copper]].forEach(([n, k, c], i) => {
  const x = 0.6 + i * 3.08; panel(s, x, 1.75, 2.88, 2.2);
  T(s, n, { x: x + 0.25, y: 1.98, w: 2.5, h: 0.8, fontFace: "Cambria", fontSize: i === 1 ? 30 : 38, color: c });
  T(s, k, { x: x + 0.25, y: 2.85, w: 2.45, h: 1.0, fontSize: 13.5 }); });
shot(s, "twin-batches.png", 0.6, 4.25, 8.6, 1.89);
T(s, "Measured in the replayed NASA data: a worn tool draws more spindle current. Maintenance, energy and carbon end up in one record, per batch.", { x: 9.5, y: 4.3, w: 3.2, h: 1.9, fontSize: 14 });

// 6 — attacks
s = content("Try to fool it: seven real attacks, each caught and tested", "Demo");
[["Edit a signed scrap count", "Integrity → batch quarantined"], ["Replay an old healthy reading", "Replay → reading excluded"], ["Delete records on the device", "Rejected at ingest → incident logged"],
 ["Backdate a note", "Clock → flagged"], ["Run a batch with no material", "Material lineage → incomplete"], ["Declare a fake energy figure", "Reconciliation → investigate"],
 ["Withdraw a calibration", "Calibration → loses 'measured'"]].forEach(([a, r], i) => {
  const y = 1.7 + i * 0.66; T(s, a, { x: 0.6, y, w: 3.9, h: 0.55, fontSize: 15, bold: true, color: H.ink, valign: "middle" });
  T(s, r, { x: 4.5, y, w: 3.4, h: 0.55, fontSize: 14, color: H.ok, valign: "middle" }); });
shot(s, "twin-attack.png", 8.15, 1.75, 4.55, 1.64);
T(s, "Every attack trips exactly its own check, never affects other batches, and never rewrites history: the original records stay and the finding is attached.", { x: 8.15, y: 3.65, w: 4.55, h: 1.5, fontSize: 14 });
T(s, "tests/test_twin.py: one automated test per scenario", { x: 8.15, y: 5.3, w: 4.55, h: 0.4, fontSize: 12, color: H.muted, fontFace: "Courier New" });

// 7 — buyer passport
s = content("The buyer checks the evidence in their own browser", "Demo");
T(s, "B-0248: evidence checked", { x: 0.6, y: 1.55, w: 6, h: 0.35, fontSize: 13, bold: true, color: H.ok });
shot(s, "pass-head-ok.png", 0.6, 1.95, 5.9, 1.21); shot(s, "pass-verify-ok.png", 0.6, 3.35, 5.9, 1.77);
T(s, "B-0250 after tampering: claim withheld", { x: 6.8, y: 1.55, w: 6, h: 0.35, fontSize: 13, bold: true, color: H.bad });
shot(s, "pass-head-bad.png", 6.8, 1.95, 5.9, 1.21); shot(s, "pass-verify-bad.png", 6.8, 3.35, 5.9, 1.77);
T(s, "Calculated  →  Evidence checked  →  Independently verified. A verifier's signature voids itself if the evidence changes afterwards.", { x: 0.6, y: 5.5, w: 12.1, h: 0.8, fontSize: 16, fontFace: "Cambria", color: H.ink });

// 8 — evaluation
pres.addSection({ title: "Evidence" });
s = content("Is the anomaly score any good? We measured it", "Evidence");
const ev = [[1, 0.555], [2, -0.264], [3, 0.873], [4, 0.893], [5, 1.0], [7, 0.643], [8, 0.8], [9, 0.883], [10, 0.976], [11, 0.935], [12, 0.028], [13, 0.995], [14, 0.964], [15, 1.0]];
s.addChart(pres.charts.BAR, [{ name: "Spearman ρ vs measured flank wear", labels: ev.map((e) => "case " + e[0]), values: ev.map((e) => e[1]) }], {
  x: 0.6, y: 1.6, w: 8.2, h: 4.9, barDir: "col", chartColors: ["B0522A"], showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 10, dataLabelColor: "3B3E43",
  dataLabelFormatCode: "0.00", valAxisMinVal: -0.4, valAxisMaxVal: 1.1, valAxisLabelFontSize: 10, catAxisLabelFontSize: 10, valAxisLabelColor: "7A7E85", catAxisLabelColor: "7A7E85",
  valGridLine: { color: "E2E0DA", size: 0.5 }, catGridLine: { style: "none" }, showLegend: false, showTitle: true, title: "Rank correlation with measured tool wear, per NASA milling case",
  titleFontSize: 12, titleColor: "3B3E43", valAxisLabelFontFace: "+mn-lt", catAxisLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt" });
T(s, "0.89", { x: 9.2, y: 1.7, w: 3.5, h: 1.0, fontFace: "Cambria", fontSize: 54, color: H.ink });
T(s, "median Spearman ρ, 14 cases, 142 runs", { x: 9.2, y: 2.75, w: 3.5, h: 0.5, fontSize: 14 });
T(s, "Each machine's baseline comes from its own first three runs, so no fleet training data is needed. Two cases are weak (2 and 12), and we show them.", { x: 9.2, y: 3.45, w: 3.5, h: 1.8, fontSize: 14 });
T(s, "A rank correlation with wear, not a failure-prediction accuracy claim.", { x: 9.2, y: 5.4, w: 3.5, h: 0.9, fontSize: 13, italic: true, color: H.muted });

// 9 — honesty
s = content("What Candor proves, and what it doesn't claim", "Evidence");
panel(s, 0.6, 1.7, 5.95, 3.9, "FFFFFF"); panel(s, 6.75, 1.7, 5.95, 3.9, "FFFFFF");
T(s, "PROVES", { x: 0.9, y: 1.95, w: 5, h: 0.35, fontSize: 12, bold: true, color: H.ok, charSpacing: 2 });
T(s, [["A record hasn't changed since the device signed it", { breakLine: true }], ["Exactly which record was altered, and which batches it touches", { breakLine: true }],
  ["Readings weren't replayed, backdated or silently dropped", { breakLine: true }], ["How every kg CO₂e was calculated, with versioned factors", { breakLine: true }],
  ["The anomaly score tracks measured wear (ρ 0.89, 14 cases)", {}]].map(([t, o]) => ({ text: t, options: { ...o, bullet: true } })),
  { x: 0.9, y: 2.4, w: 5.4, h: 3.9, fontSize: 15, paraSpaceAfter: 10 });
T(s, "DOES NOT CLAIM", { x: 7.05, y: 1.95, w: 5, h: 0.35, fontSize: 12, bold: true, color: H.bad, charSpacing: 2 });
T(s, [["That a signature makes a reading physically true; calibration and cross-checks do that work", { breakLine: true }],
  ["That a ZK proof makes the input numbers correct", { breakLine: true }], ["That a passport is a CBAM certificate; actual emissions need an accredited verifier", { breakLine: true }],
  ["That a real factory was monitored or real savings achieved: the Twin is a validation environment", {}]].map(([t, o]) => ({ text: t, options: { ...o, bullet: true } })),
  { x: 7.05, y: 2.4, w: 5.4, h: 3.9, fontSize: 15, paraSpaceAfter: 10 });

// 10 — implementable today + the ask
pres.addSection({ title: "Plan" });
s = content("Implementable today, and what ₹3 lakh builds", "Plan");
panel(s, 0.6, 1.6, 6.05, 4.95, "FFFFFF");
T(s, "DEPLOYS ON EXISTING MACHINES", { x: 0.9, y: 1.82, w: 5.5, h: 0.35, fontSize: 12, bold: true, color: H.copper, charSpacing: 2 });
[["Per machine", "A ₹5,000 Android phone as a signed sensor: a web app, no install"], ["Per plant", "Clamp-on energy meter + small Linux edge box (≈ ₹15,000)"],
 ["Server", "Open source: a small cloud VM (≈ ₹1,500/month) or the factory's own PC"], ["Time to live", "About a day for a five-machine unit"]].forEach(([k, d], i) => {
  const y = 2.3 + i * 0.66; T(s, k, { x: 0.9, y, w: 1.7, h: 0.55, fontSize: 14, bold: true, color: H.ink });
  T(s, d, { x: 2.6, y, w: 3.85, h: 0.6, fontSize: 13.5 }); });
T(s, "≈ ₹40,000", { x: 0.9, y: 5.0, w: 3.2, h: 0.8, fontFace: "Cambria", fontSize: 40, color: H.copper });
T(s, "one-time, for a five-machine unit (estimate at Indian retail prices)", { x: 4.0, y: 5.12, w: 2.45, h: 0.9, fontSize: 12, color: H.muted });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.85, y: 1.6, w: 5.85, h: 4.95, rectRadius: 0.08, fill: { color: H.ink }, line: { color: H.ink, width: 0.75 } });
T(s, "OUR ASK", { x: 7.15, y: 1.82, w: 5, h: 0.35, fontSize: 12, bold: true, color: H.copperL, charSpacing: 2 });
T(s, "₹3 lakh → a 90-day pilot", { x: 7.15, y: 2.2, w: 5.4, h: 0.7, fontFace: "Cambria", fontSize: 30, color: "FFFFFF" });
T(s, "3 factories · 15 machines · Indore–Pithampur cluster", { x: 7.15, y: 2.9, w: 5.4, h: 0.4, fontSize: 14, color: "C4C2BD" });
[["Hardware for 15 machines", 1.2], ["Field installs & support", 1.0], ["Accredited-verifier method review", 0.6], ["Cloud, anchoring, domain", 0.2]].forEach(([k, v], i) => {
  const y = 3.5 + i * 0.52; T(s, k, { x: 7.15, y, w: 2.9, h: 0.4, fontSize: 13, color: "E8E6E1" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 10.1, y: y + 0.12, w: 1.55, h: 0.16, rectRadius: 0.05, fill: { color: "2A2D31" }, line: { color: "2A2D31", width: 0.5 } });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 10.1, y: y + 0.12, w: Math.max(0.08, 1.55 * v / 1.2), h: 0.16, rectRadius: 0.05, fill: { color: H.copperL }, line: { color: H.copperL, width: 0.5 } });
  T(s, `₹${v.toFixed(1)} L`, { x: 11.75, y, w: 0.8, h: 0.4, fontSize: 13, color: "FFFFFF", align: "right", fontFace: "Courier New" }); });
T(s, "Outcome: real batches and passports in real buyers' hands, energy per good part measured before and after, and a verifier-reviewed method.", { x: 7.15, y: 5.65, w: 5.35, h: 0.8, fontSize: 13, color: "C4C2BD" });
s.addNotes("Hardware and cloud figures are estimates at Indian retail prices; the pilot budget is a plan.");

// 11 — close
pres.addSection({ title: "Close" });
s = pres.addSlide({ masterName: "DARK", sectionTitle: "Close" });
T(s, "Built, tested, live", { x: 0.8, y: 0.85, w: 11, h: 1.0, fontFace: "Cambria", fontSize: 44, color: "FFFFFF" });
[["7", "attack scenarios, each with an automated test"], ["30", "end-to-end test groups"], ["2", "real public datasets replayed"], ["3", "statuses, never blurred"]].forEach(([n, k], i) => {
  const x = 0.8 + i * 3.0; T(s, n, { x, y: 2.2, w: 2.8, h: 1.2, fontFace: "Cambria", fontSize: 64, color: i === 0 ? H.copperL : "FFFFFF" });
  T(s, k, { x, y: 3.45, w: 2.6, h: 0.8, fontSize: 15, color: "C4C2BD" }); });
T(s, "Next: a 90-day pilot with three Indore–Pithampur units (15 machines: phone sensors, a clamp-on plant meter, batch QR at the operator terminal) and a methodology review with an accredited verifier.", { x: 0.8, y: 4.6, w: 11.5, h: 0.9, fontSize: 16, color: H.paper });
T(s, "Amritha S  ·  candor-build2036.onrender.com  ·  github.com/yugesh1111/candor", { x: 0.8, y: 6.5, w: 8, h: 0.4, fontSize: 13, color: H.muted });
T(s, "Every machine, on the record.", { x: 7.3, y: 6.5, w: 5.2, h: 0.4, fontFace: "Cambria", italic: true, fontSize: 16, color: H.copperL, align: "right" });

(async () => { await pres.writeFile({ fileName: OUT }); await applyTheme(OUT, THEME); console.log("wrote", OUT); })();
