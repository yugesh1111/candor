// Builds docs/Candor_BUILD2036_Hack2skill.pptx: the submission deck laid out in the order of Hack2skill's
// Prototype/MVP submission template (team & problem → idea → opportunities → features → process flow → wireframes →
// architecture → technologies → cost → MVP snapshots → future → links → thank you).
//   PPTX_SKILL=<pptx skill dir> YOUTUBE_URL=<link> node docs/deck/build_template_deck.js
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");
const IMG = (f) => path.join(__dirname, "..", "img", f);
const OUT = path.join(__dirname, "..", "Candor_BUILD2036_Hack2skill.pptx");
const YT = process.env.YOUTUBE_URL || "(add the YouTube link here after upload)";

const THEME = { name: "Candor", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "121314", lt1: "FFFFFF", dk2: "3B3E43", lt2: "F4F3EF", accent1: "B0522A", accent2: "1D7A4F", accent3: "B3261E",
    accent4: "7A7E85", accent5: "E2E0DA", accent6: "E0895A", hlink: "B0522A", folHlink: "8C3F1F" } };
const H = { ink: "121314", ink2: "3B3E43", paper: "F4F3EF", line: "E2E0DA", muted: "7A7E85", copper: "B0522A", copperL: "E0895A", ok: "1D7A4F", okSoft: "E4F1EA", bad: "B3261E", badSoft: "F8E4E2", warn: "A36500", warnSoft: "FBF0DC" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; pres.title = "Candor — BUILD 2036 prototype submission"; pres.author = "Amritha S";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.defineSlideMaster({ title: "DARK", background: { color: H.ink }, objects: [] });
pres.defineSlideMaster({ title: "CONTENT", background: { color: H.paper },
  objects: [{ text: { text: "Candor · BUILD 2036 · Manufacturing Renaissance", options: { x: 0.6, y: 7.0, w: 6, h: 0.3, fontSize: 10, color: H.muted, margin: 0 } } }],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: H.muted, align: "right" } });

const T = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, fontFace: "Calibri", color: H.ink2, fontSize: 15, valign: "top", ...o });
const box = (s, x, y, w, h, fill = "FFFFFF", line = H.line, r = 0.08) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: r, fill: { color: fill }, line: { color: line, width: 0.75 } });
const arrow = (s, x1, y1, x2, y2, color = H.copper) => s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001, h: Math.abs(y2 - y1) || 0.001,
  flipH: x2 < x1, flipV: y2 < y1, line: { color, width: 1.75, endArrowType: "triangle" } });
const shot = (s, f, x, y, w, h) => { s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x - 0.04, y: y - 0.04, w: w + 0.08, h: h + 0.08, rectRadius: 0.05, fill: { color: "FFFFFF" }, line: { color: H.line, width: 0.75 },
  shadow: { type: "outer", color: "000000", opacity: 0.12, blur: 10, offset: 3, angle: 90 } }); s.addImage({ path: IMG(f), x, y, w, h, altText: f }); };
const content = (title, kicker) => { const s = pres.addSlide({ masterName: "CONTENT" });
  if (kicker) T(s, kicker.toUpperCase(), { x: 0.6, y: 0.38, w: 12, h: 0.3, fontSize: 11, bold: true, color: H.copper, charSpacing: 2 });
  s.addText(title, { isTextBox: true, x: 0.6, y: 0.68, w: 12.1, h: 0.85, margin: 0, fontFace: "Cambria", fontSize: 30, color: H.ink, valign: "top", fit: "shrink" }); return s; };
const bullets = (items, o = {}) => items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, ...o } }));

// 1 — team & problem statement
let s = pres.addSlide({ masterName: "DARK" });
T(s, "BUILD 2036  ·  PROTOTYPE / MVP SUBMISSION", { x: 0.7, y: 0.7, w: 7, h: 0.3, fontSize: 12, bold: true, color: H.copperL, charSpacing: 3 });
T(s, "Candor", { x: 0.7, y: 1.25, w: 6, h: 1.2, fontFace: "Cambria", fontSize: 70, color: "FFFFFF" });
T(s, "Every machine, on the record.", { x: 0.7, y: 2.45, w: 6, h: 0.6, fontFace: "Cambria", italic: true, fontSize: 24, color: H.copperL });
[["Team name", "Candor (solo)"], ["Team leader", "Amritha S"], ["Track", "Manufacturing Renaissance"],
 ["Problem statement", "Small Indian manufacturers can't prove to global buyers what happened on their factory floor. Machine condition, energy, materials and output live in separate, unsigned records, so batch-level emissions and quality claims can't be checked."]].forEach(([k, v], i) => {
  const y = 3.35 + i * 0.62; T(s, k, { x: 0.7, y, w: 2.2, h: 0.5, fontSize: 13, bold: true, color: "A9ACB2" });
  T(s, v, { x: 2.9, y, w: 4.1, h: i === 3 ? 1.6 : 0.5, fontSize: i === 3 ? 13.5 : 15, color: "F4F3EF" }); });
s.addImage({ path: IMG("floor-wide.jpg"), x: 7.25, y: 1.2, w: 5.6, h: 3.15, altText: "Factory Twin floor" });
T(s, "Live: candor-build2036.onrender.com  ·  github.com/yugesh1111/candor", { x: 7.25, y: 4.5, w: 5.6, h: 0.4, fontSize: 12, color: H.muted });
s.addText("▶ Demo video: " + YT, { isTextBox: true, x: 7.25, y: 4.9, w: 5.6, h: 0.4, margin: 0, fontSize: 13, color: H.copperL, fontFace: "Calibri", hyperlink: { url: YT } });

// 2 — brief about the idea
s = content("A tamper-evident evidence layer, from factory floor to buyer", "Brief about the idea");
T(s, "Existing tools either monitor machines or calculate emissions from bills after the fact. Candor connects the two. Every machine reading, energy-meter reading and operator action is signed on the device and hash-chained the moment it happens, tied to a production batch, and audited, so a buyer can verify a batch's evidence themselves.", { x: 0.6, y: 1.65, w: 6.3, h: 1.9, fontSize: 16 });
T(s, bullets(["Detects abnormal machine condition against each machine's own baseline",
  "Attributes energy and emissions to each production batch, with versioned factors",
  "An adversarial auditor runs 10 checks that hunt for edited, replayed, deleted or backdated records",
  "A batch passport the buyer re-verifies in their own browser; failed claims are withheld",
  "Who it's for: owners of 20–200 person export units (forging, casting, machining) and their EU buyers"]), { x: 0.6, y: 3.6, w: 6.3, h: 3.1, fontSize: 14.5, paraSpaceAfter: 6 });
shot(s, "floor-alert.jpg", 7.2, 1.7, 5.5, 3.09);
T(s, "CNC-01 was flagged abnormal at 10:53 against its own baseline. The tool change was deferred, so B-0249 runs on the worn tool (amber ring). Signals are replayed from NASA's milling experiments.", { x: 7.2, y: 4.95, w: 5.5, h: 0.9, fontSize: 12.5, color: H.muted });

// 3 — opportunities
s = content("Opportunities", "Opportunities");
[["How is it different from existing ideas?", ["Condition-monitoring tools watch machines; carbon calculators work from bills. Candor ties every reading to a batch and makes it evidence.",
   "Records are signed and chained, not editable spreadsheets, and an auditor actively hunts for manipulation.", "The buyer verifies in their own browser instead of trusting the supplier's server."]],
 ["How will it solve the problem?", ["Captures machine, meter and operator events where they happen (a phone per machine, a clamp meter per plant).",
   "Computes energy and emissions per batch from those signed events.", "Gives each batch an honest status (Calculated, Evidence checked, Independently verified, or Quarantined) and a shareable passport."]],
 ["USP of the proposed solution", ["Seven real attacks, each caught by a named check with an automated test.", "Machine condition linked to batch energy: a deferred tool change → +57% energy per good part.",
   "Honest by design: claims are withheld when evidence fails; it never rewrites history. Runs on a ₹5,000 phone."]]].forEach(([h, items], i) => {
  const x = 0.6 + i * 4.1; box(s, x, 1.7, 3.9, 4.95);
  T(s, h, { x: x + 0.25, y: 1.92, w: 3.45, h: 0.75, fontSize: 16, bold: true, color: H.ink });
  T(s, bullets(items), { x: x + 0.25, y: 2.7, w: 3.45, h: 3.8, fontSize: 13.5, paraSpaceAfter: 8 }); });

// 4 — list of features
s = content("Features offered by the solution: all working in the live prototype", "List of features");
[["Factory Twin", "One full shift replaying real NASA milling signals and a real steel plant's energy load"],
 ["Signed evidence ledger", "Ed25519 signatures, SHA-256 hash chain, sequence checks, Merkle anchoring"],
 ["Abnormal-condition score", "Per-machine baseline; ρ 0.89 with measured tool wear across 14 cases"],
 ["Batch attribution", "Energy and kg CO₂e per good part, with provenance for every input"],
 ["Adversarial auditor", "10 checks; quarantines a batch and withholds its claim on failure"],
 ["Attack console", "7 live manipulations, each flagged, each with an automated test"],
 ["Batch passport", "Re-verifies every record in the buyer's browser (WebCrypto)"],
 ["Independent verifier", "Signature bound to the evidence digest; voids if evidence changes"],
 ["Owner dashboard", "Health, money lost to idling, CO₂e per part; ask the machine"],
 ["Zero-knowledge certificate", "Groth16 proof of a carbon bound, W3C Verifiable Credential"],
 ["Phone as sensor", "Any Android phone learns a machine's sound in 20 s and signs readings"],
 ["Cluster & bank views", "Benchmark without sharing secrets; green-loan readiness for lenders"]].forEach(([h, d], i) => {
  const col = i % 3, row = Math.floor(i / 3), x = 0.6 + col * 4.1, y = 1.65 + row * 1.28;
  box(s, x, y, 3.9, 1.12); s.addShape(pres.shapes.OVAL, { x: x + 0.22, y: y + 0.27, w: 0.16, h: 0.16, fill: { color: H.ok }, line: { color: H.ok, width: 0.5 } });
  T(s, h, { x: x + 0.5, y: y + 0.16, w: 3.25, h: 0.38, fontSize: 14.5, bold: true, color: H.ink });
  T(s, d, { x: x + 0.5, y: y + 0.52, w: 3.25, h: 0.55, fontSize: 11.5 }); });

// 5 — process flow
s = content("Process flow: from a machine reading to a buyer's verified passport", "Process flow diagram");
const steps = [["1  Capture", "Machine vibration & current, plant meter, operator scans (lot, batch, QC)"], ["2  Sign", "Each device signs its record (Ed25519) before it leaves the floor"],
  ["3  Chain", "Ledger checks signature, sequence and chain link; Merkle-anchors the day"], ["4  Analyse", "Baseline score per machine; energy & emissions attributed per batch"],
  ["5  Audit", "10 adversarial checks: integrity, replay, gaps, clock, material, calibration, energy…"], ["6  Status", "Calculated → Evidence checked → Independently verified, or Quarantined"],
  ["7  Passport", "Buyer opens the batch and re-verifies every record in the browser"], ["8  Act", "Owner alerts, verifier signs, ZK certificate for the buyer"]];
steps.forEach(([h, d], i) => {
  const row = Math.floor(i / 4), col = row ? 3 - (i % 4) : i % 4, x = 0.6 + col * 3.15, y = 1.8 + row * 2.5;
  const dark = i === 4 || i === 5; box(s, x, y, 2.75, 1.75, dark ? H.ink : "FFFFFF", dark ? H.ink : H.line);
  T(s, h, { x: x + 0.22, y: y + 0.18, w: 2.35, h: 0.4, fontSize: 16, bold: true, color: dark ? H.copperL : H.copper });
  T(s, d, { x: x + 0.22, y: y + 0.62, w: 2.35, h: 1.05, fontSize: 12.5, color: dark ? "E8E6E1" : H.ink2 });
  if (i < 3) arrow(s, x + 2.78, y + 0.87, x + 3.12, y + 0.87);
  if (i === 3) arrow(s, x + 1.375, y + 1.78, x + 1.375, y + 2.47);
  if (i > 3 && i < 7) arrow(s, x - 0.03, y + 0.87, x - 0.37, y + 0.87); });
T(s, "If any check fails, the batch is quarantined: the original records stay, the finding is attached, and the claim is withheld.", { x: 0.6, y: 6.45, w: 12.1, h: 0.4, fontSize: 13, italic: true, color: H.bad });

// 6 — wireframes / mock screens
s = content("Screens of the working prototype", "Wireframes / mock diagrams");
[["floor-split.jpg", "Factory Twin: live signal and health score", 0.6, 1.6, 6.0, 3.38], ["pass-head-ok.png", "Batch passport: status ladder", 6.85, 1.6, 5.85, 1.2],
 ["pass-verify-ok.png", "Buyer's browser re-verifies every record", 6.85, 3.15, 5.85, 1.75], ["sensor.png", "Phone sensor", 0.6, 5.45, 0.53, 1.15],
 ["dashboard.png", "Owner dashboard", 1.45, 5.45, 1.84, 1.15], ["verify.png", "ZK certificate", 3.55, 5.45, 1.05, 1.15], ["cluster.png", "Cluster view", 4.85, 5.45, 1.84, 1.15],
 ["twin-attack.png", "Attack console", 6.95, 5.45, 3.19, 1.15]].forEach(([f, cap, x, y, w, h]) => { shot(s, f, x, y, w, h);
  T(s, cap, { x, y: y + h + 0.06, w: Math.max(w, 1.6), h: 0.3, fontSize: 10.5, color: H.muted }); });

// 7 — architecture
s = content("Architecture", "Architecture diagram");
box(s, 0.6, 1.65, 2.9, 4.95, "FFFFFF"); T(s, "ON THE FACTORY FLOOR", { x: 0.8, y: 1.82, w: 2.6, h: 0.3, fontSize: 11, bold: true, color: H.copper, charSpacing: 1 });
["Phone sensor (PWA): mic + motion, keys on device", "Clamp-on plant meter + Linux edge box", "Operator terminal: lot, batch & QC scans (QR)", "Twin replay: NASA Milling + UCI steel-plant data"].forEach((t, i) => {
  box(s, 0.8, 2.25 + i * 1.07, 2.5, 0.9, H.paper); T(s, t, { x: 0.95, y: 2.35 + i * 1.07, w: 2.25, h: 0.75, fontSize: 12.5, color: H.ink }); });
box(s, 4.0, 1.65, 5.3, 4.95, H.ink, H.ink); T(s, "CANDOR SERVER  ·  FastAPI · Docker", { x: 4.2, y: 1.82, w: 5, h: 0.3, fontSize: 11, bold: true, color: H.copperL, charSpacing: 1 });
[["Ingest", "verify signature, sequence, chain link"], ["Ledger", "SQLite (WAL), Merkle anchor, OpenTimestamps"], ["Analytics", "baseline z-score, per-batch attribution"],
 ["Auditor", "10 adversarial checks, incidents, quarantine"], ["Agents", "rule engine (+ optional LLM), skeptic re-derives numbers"], ["Proofs", "Groth16 ZK bounds, W3C Verifiable Credentials"]].forEach(([h, d], i) => {
  const x = 4.2 + (i % 2) * 2.5, y = 2.25 + Math.floor(i / 2) * 1.42; box(s, x, y, 2.35, 1.25, "1E2023", "2E3135");
  T(s, h, { x: x + 0.15, y: y + 0.12, w: 2.1, h: 0.35, fontSize: 14, bold: true, color: "FFFFFF" }); T(s, d, { x: x + 0.15, y: y + 0.5, w: 2.1, h: 0.7, fontSize: 11.5, color: "C4C2BD" }); });
box(s, 9.8, 1.65, 2.9, 4.95, "FFFFFF"); T(s, "WHO SEES IT", { x: 10.0, y: 1.82, w: 2.6, h: 0.3, fontSize: 11, bold: true, color: H.copper, charSpacing: 1 });
["Owner & operator: dashboard, alerts, decisions", "Buyer: batch passport, in-browser verification (WebCrypto)", "Verifier: signs the evidence digest", "Bank & cluster: scores and aggregates only"].forEach((t, i) => {
  box(s, 10.0, 2.25 + i * 1.07, 2.5, 0.9, H.paper); T(s, t, { x: 10.15, y: 2.35 + i * 1.07, w: 2.25, h: 0.75, fontSize: 12.5, color: H.ink }); });
arrow(s, 3.52, 4.1, 3.98, 4.1); arrow(s, 9.32, 4.1, 9.78, 4.1);

// 8 — technologies
s = content("Technologies used in the solution", "Technologies");
[["Backend", "Python 3 · FastAPI · Uvicorn · SQLite (WAL) · Docker on Render"], ["Integrity & crypto", "Ed25519 (cryptography) · SHA-256 hash chains · Merkle trees · OpenTimestamps · W3C VC (eddsa-jcs-2022)"],
 ["Zero knowledge", "circom · snarkjs · Groth16 on BN254 (carbon bound, uptime)"], ["Analytics", "NumPy signal features (RMS, kurtosis) · per-machine baseline z-scores · Spearman evaluation"],
 ["Data", "NASA Milling dataset (vibration, acoustic emission, spindle current, tool wear) · UCI Steel Industry Energy Consumption"],
 ["Frontend", "Vanilla JavaScript · isometric SVG · Canvas · WebCrypto · installable PWA phone sensor · watch view"],
 ["Agents", "Deterministic rule engine with optional Gemini rewriting, checked by a skeptic auditor"], ["Quality", "pytest (30 groups) · Playwright end-to-end journey (96 checks) · one test per attack"]].forEach(([k, v], i) => {
  const y = 1.65 + i * 0.64; box(s, 0.6, y, 12.1, 0.55); T(s, k, { x: 0.85, y: y + 0.13, w: 2.4, h: 0.32, fontSize: 14, bold: true, color: H.copper });
  T(s, v, { x: 3.3, y: y + 0.13, w: 9.2, h: 0.32, fontSize: 13.5, color: H.ink }); });

// 9 — estimated implementation cost
s = content("Estimated implementation cost", "Estimated implementation cost");
box(s, 0.6, 1.65, 6.05, 4.95, "FFFFFF");
T(s, "ONE FIVE-MACHINE UNIT", { x: 0.9, y: 1.85, w: 5.5, h: 0.3, fontSize: 12, bold: true, color: H.copper, charSpacing: 2 });
[["5 Android phones (sensors)", "₹25,000"], ["Clamp-on meter + Linux edge box", "₹15,000"], ["Server (open source)", "₹0"], ["Cloud VM, anchoring", "≈ ₹1,500 / month"], ["Setup time", "about a day"]].forEach(([k, v], i) => {
  const y = 2.35 + i * 0.62; T(s, k, { x: 0.9, y, w: 3.6, h: 0.45, fontSize: 15, color: H.ink }); T(s, v, { x: 4.4, y, w: 2.0, h: 0.45, fontSize: 15, bold: true, color: H.ink, align: "right" }); });
T(s, "≈ ₹40,000 one-time", { x: 0.9, y: 5.55, w: 5.5, h: 0.6, fontFace: "Cambria", fontSize: 28, color: H.copper });
T(s, "Estimates at Indian retail prices.", { x: 0.9, y: 6.15, w: 5.5, h: 0.3, fontSize: 11.5, color: H.muted });
box(s, 6.85, 1.65, 5.85, 4.95, H.ink, H.ink);
T(s, "OUR ASK: ₹3 LAKH → 90-DAY PILOT", { x: 7.15, y: 1.85, w: 5.4, h: 0.3, fontSize: 12, bold: true, color: H.copperL, charSpacing: 2 });
T(s, "3 factories · 15 machines · Indore–Pithampur", { x: 7.15, y: 2.25, w: 5.4, h: 0.45, fontSize: 17, color: "FFFFFF" });
[["Hardware for 15 machines", 1.2], ["Field installs & support", 1.0], ["Accredited-verifier method review", 0.6], ["Cloud, anchoring, domain", 0.2]].forEach(([k, v], i) => {
  const y = 2.95 + i * 0.6; T(s, k, { x: 7.15, y, w: 2.9, h: 0.4, fontSize: 13.5, color: "E8E6E1" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 10.1, y: y + 0.12, w: 1.55, h: 0.16, rectRadius: 0.05, fill: { color: "2A2D31" }, line: { color: "2A2D31", width: 0.5 } });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 10.1, y: y + 0.12, w: Math.max(0.08, 1.55 * v / 1.2), h: 0.16, rectRadius: 0.05, fill: { color: H.copperL }, line: { color: H.copperL, width: 0.5 } });
  T(s, `₹${v.toFixed(1)} L`, { x: 11.7, y, w: 0.8, h: 0.4, fontSize: 13, color: "FFFFFF", align: "right", fontFace: "Courier New" }); });
T(s, "Outcome: real batches and passports in real buyers' hands, energy per good part measured before and after, and a verifier-reviewed method. Business model: per-machine subscription; buyers and banks consume passports and scores.", { x: 7.15, y: 5.4, w: 5.35, h: 1.1, fontSize: 12.5, color: "C4C2BD" });

// 10 — snapshots of the MVP (three slides of the working implementation)
const grid = (s, items, cols, x0, y0, cw, ch, gap = 0.22) => items.forEach(([f, cap, ar], i) => {
  const cx = x0 + (i % cols) * (cw + gap), cy = y0 + Math.floor(i / cols) * (ch + 0.55);
  let w = cw, h = cw / (ar || 16 / 9); if (h > ch) { h = ch; w = ch * (ar || 16 / 9); }
  const x = cx + (cw - w) / 2; shot(s, f, x, cy, w, h);
  T(s, cap, { x: cx, y: cy + h + 0.07, w: cw, h: 0.4, fontSize: 11, color: H.ink2, align: "center" }); });
s = content("The Factory Twin running a full shift on real data", "Snapshots of the MVP (1/3)");
grid(s, [["floor-wide.jpg", "07:30–16:05 shift: machines, material, meter, quality, bins"], ["floor-alert.jpg", "Amber ring: CNC-01 flagged at 10:53, tool change deferred"],
  ["floor-split.jpg", "Real NASA spindle vibration and the health score crossing its threshold"], ["floor-meter.jpg", "Plant meter: signed reading every 15 minutes (real UCI load)"],
  ["floor-bins.jpg", "Quality & dispatch: good and scrap counted per batch"], ["floor-incident.jpg", "Attacks land on the floor: incident and hand-declared energy pinned"]], 3, 0.6, 1.6, 3.9, 2.19);
s = content("Evidence, attacks and the buyer's passport", "Snapshots of the MVP (2/3)");
T(s, "B-0248: evidence checked, all 35 records re-verified in the browser", { x: 0.6, y: 1.55, w: 6, h: 0.3, fontSize: 12.5, bold: true, color: H.ok });
shot(s, "pass-head-ok.png", 0.6, 1.92, 5.95, 1.22); shot(s, "pass-verify-ok.png", 0.6, 3.3, 5.95, 1.78);
T(s, "B-0250 after tampering: quarantined, claim withheld, altered record named", { x: 6.75, y: 1.55, w: 6, h: 0.3, fontSize: 12.5, bold: true, color: H.bad });
shot(s, "pass-head-bad.png", 6.75, 1.92, 5.95, 1.22); shot(s, "pass-verify-bad.png", 6.75, 3.3, 5.95, 1.78);
shot(s, "twin-attack.png", 0.6, 5.35, 3.85, 1.39); T(s, "Attack console: 7 live manipulations", { x: 0.6, y: 6.78, w: 4.1, h: 0.25, fontSize: 10.5, color: H.muted });
shot(s, "twin-batches.png", 4.95, 5.35, 4.8, 1.05); T(s, "Batch table: B-0249 +57% energy per good part", { x: 4.95, y: 6.45, w: 4.8, h: 0.3, fontSize: 10.5, color: H.muted });
shot(s, "twin-eval.png", 10.0, 5.35, 2.2, 1.38); T(s, "ρ 0.89 vs tool wear", { x: 10.0, y: 6.78, w: 2.7, h: 0.25, fontSize: 10.5, color: H.muted });
s = content("The platform around it", "Snapshots of the MVP (3/3)");
grid(s, [["owner-cert.jpg", "Owner dashboard: carbon & buyers, ZK certificate issued"], ["zk-dark.jpg", "Buyer verifies the zero-knowledge certificate in the browser"],
  ["cluster-dark.jpg", "Cluster benchmark without sharing anyone's secrets"], ["bank.jpg", "Green-loan desk: scores from signed, anchored records"],
  ["agents.png", "Agents write the words; a skeptic re-derives every number", 1764 / 1570], ["phone-dark.jpg", "Any phone as a signed sensor", 390 / 844]], 3, 0.6, 1.6, 3.9, 2.19);

// 11 — additional details / future development
s = content("Additional details & future development", "Future development");
[["Next 90 days", ["Pilot in 3 Indore–Pithampur units (15 machines)", "Methodology review with an accredited verifier", "Measure energy per good part before / after"]],
 ["Next 12 months", ["CT-clamp + PLC connectors (Modbus/OPC UA)", "Supplier roll-up: Scope 3 from suppliers' passports", "Hindi / regional-language operator flows, WhatsApp alerts live"]],
 ["Honest limits today", ["The Twin's factory, orders and lots are synthetic; signals are replayed public data", "A signature proves who said it, not that it's true; calibration and cross-checks do that work", "Not a CBAM certificate; not an accredited verifier"]]].forEach(([h, items], i) => {
  const x = 0.6 + i * 4.1; box(s, x, 1.7, 3.9, 4.6, i === 2 ? H.badSoft : "FFFFFF", i === 2 ? "EBC7C3" : H.line);
  T(s, h, { x: x + 0.25, y: 1.92, w: 3.45, h: 0.45, fontSize: 17, bold: true, color: i === 2 ? H.bad : H.ink });
  T(s, bullets(items), { x: x + 0.25, y: 2.5, w: 3.45, h: 3.7, fontSize: 13.5, paraSpaceAfter: 10 }); });

// 12 — links
s = content("Links", "Links");
[["GitHub public repository", "https://github.com/yugesh1111/candor"], ["Demo video", YT], ["MVP / working prototype (no sign-in)", "https://candor-build2036.onrender.com"],
 ["Demo sign-in (on the login page)", "Owner · Operator · Verifier · Bank: one click each"]].forEach(([k, v], i) => {
  const y = 1.8 + i * 1.12; box(s, 0.6, y, 12.1, 0.92);
  T(s, k, { x: 0.9, y: y + 0.14, w: 5, h: 0.3, fontSize: 12, bold: true, color: H.copper, charSpacing: 1 });
  s.addText(v, { isTextBox: true, x: 0.9, y: y + 0.44, w: 11.5, h: 0.4, margin: 0, fontSize: 17, color: H.ink, fontFace: "Calibri",
    ...(v.startsWith("http") ? { hyperlink: { url: v } } : {}) }); });

// 13 — thank you
s = pres.addSlide({ masterName: "DARK" });
T(s, "Thank you", { x: 0.8, y: 2.2, w: 11.5, h: 1.2, fontFace: "Cambria", fontSize: 60, color: "FFFFFF" });
T(s, "Candor: every machine, on the record.", { x: 0.8, y: 3.45, w: 11.5, h: 0.6, fontFace: "Cambria", italic: true, fontSize: 24, color: H.copperL });
T(s, "Amritha S  ·  candor-build2036.onrender.com  ·  github.com/yugesh1111/candor", { x: 0.8, y: 4.4, w: 11.5, h: 0.4, fontSize: 15, color: "C4C2BD" });
s.addText("▶ Demo video: " + YT, { isTextBox: true, x: 0.8, y: 4.9, w: 11.5, h: 0.4, margin: 0, fontSize: 15, color: H.copperL, fontFace: "Calibri", hyperlink: { url: YT } });

(async () => { await pres.writeFile({ fileName: OUT }); await applyTheme(OUT, THEME); console.log("wrote", OUT); })();
