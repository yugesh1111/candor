// Rehearses the 3-minute demo exactly as scripted in docs/PITCH.md and records a silent backup video with the
// narration as captions. Also checks every on-screen claim while it plays, and prints the timing of each beat.
//   CANDOR_URL=https://candor-build2036.onrender.com node docs/demo/record_demo.js <outdir>
const { chromium } = require("playwright");
// When testing a remote URL from behind an HTTPS proxy (e.g. a sandbox), route the browser through it.
const PROXY = /localhost|127\.0\.0\.1/.test(process.env.CANDOR_URL || "localhost") || !process.env.HTTPS_PROXY ? undefined : { server: process.env.HTTPS_PROXY };
const B = process.env.CANDOR_URL || "http://localhost:8011";
const OUT = process.argv[2] || ".";
const W = 1440, H = 900;

const BEATS = [
  { t: 0, title: "The problem", say: "Small manufacturers produce goods for global buyers, but the evidence behind those products is scattered across machine records, energy bills, material invoices and spreadsheets. Existing systems monitor machines or calculate emissions. Candor connects these two worlds." },
  { t: 25, title: "The Factory Twin", say: "This is our virtual manufacturing unit in Indore. The production environment is simulated, but the CNC machine signals come from real experimental measurements, and the aggregate electricity profile comes from an actual industrial dataset." },
  { t: 55, title: "The manufacturing insight", say: "An abnormal operating condition is acknowledged, but maintenance is deferred. The next batch, B-0249, uses 57% more energy per good unit than B-0248. Candor connects machine condition to production efficiency and batch-level environmental evidence." },
  { t: 80, title: "The evidence passport", say: "Every production batch has its own evidence lineage. A buyer can inspect the inputs, calculation methodology, signatures and verification status independently, re-checking every signed record in their own browser." },
  { t: 110, title: "The attack", say: "But what happens when someone tries to change the factory's records? Candor identifies the altered historical record, quarantines the batch and withholds its carbon claim. It doesn't silently rewrite history." },
  { t: 145, title: "The engineering contribution", say: "We evaluated our abnormal-condition score against real measured tool wear across 14 experimental cases: median rank correlation 0.89, a correlation with wear, not a prediction accuracy. Weak cases are shown. Candor doesn't replace an accredited verifier. It makes manufacturing claims independently inspectable." },
];

(async () => {
  const br = await chromium.launch({ proxy: PROXY });
  const ctx = await br.newContext({ viewport: { width: W, height: H }, recordVideo: { dir: OUT, size: { width: W, height: H } } });
  const p = await ctx.newPage();
  const errs = [], log = [], checks = [];
  p.on("pageerror", (e) => errs.push(e.message));
  p.on("response", (r) => r.status() >= 500 && errs.push(`${r.status()} ${r.url()}`));
  const t0 = Date.now(), now = () => (Date.now() - t0) / 1000;
  const check = (cond, msg) => checks.push(`${cond ? "PASS" : "FAIL"} ${msg}`);
  let beat = null;
  const caption = async () => {
    if (!beat) return;
    await p.evaluate((b) => {
      let el = document.getElementById("__cap");
      if (!el) {
        el = document.createElement("div"); el.id = "__cap";
        el.style.cssText = "position:fixed;left:24px;right:24px;bottom:20px;z-index:99999;background:rgba(18,19,20,.92);color:#f4f3ef;padding:14px 20px;border-radius:12px;font:15px/1.45 Geist,system-ui,sans-serif;box-shadow:0 8px 30px rgba(0,0,0,.25)";
        document.body.appendChild(el);
      }
      el.innerHTML = `<div style="font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:#e0895a;margin-bottom:4px">${b.title}</div>${b.say}`;
    }, beat);
  };
  const enter = async (i) => { beat = BEATS[i]; log.push(`${beat.title}: starts at ${now().toFixed(1)} s (script ${beat.t} s)`); await caption(); };
  const until = async (sec) => { const w = sec - now(); if (w > 0) await p.waitForTimeout(w * 1000); };
  const go = async (u) => { await p.goto(B + u); await p.waitForLoadState("networkidle").catch(() => {}); await caption(); };
  const glow = (sel) => p.evaluate((s) => { const e = document.querySelector(s); if (e) { e.style.outline = "3px solid #e0895a"; e.style.outlineOffset = "4px"; e.scrollIntoView({ block: "center", behavior: "smooth" }); } }, sel);
  const unglow = (sel) => p.evaluate((s) => { const e = document.querySelector(s); if (e) e.style.outline = ""; }, sel);

  await ctx.request.post(B + "/api/twin/reset");              // always start from a clean shift
  // 0:00 — problem
  await go("/"); await enter(0);
  await until(12); await glow("#prov"); await until(24); await unglow("#prov");
  // 0:25 — the twin plays
  await enter(1);
  await glow(".quad"); await until(31);                          // show machines + telemetry, then start the shift
  await p.selectOption("#speed", "10"); await p.click("#play");
  await until(42); await unglow(".quad");
  // 0:55 — the insight (alert at 10:53, then the batch table)
  await p.waitForFunction(() => document.getElementById("clock").textContent >= "11:24", null, { timeout: 60000 });
  await p.click("#play");                                       // pause on the alert
  await enter(2);
  check((await p.locator("#highlights .pill.warn").count()) === 2, "both abnormal-condition alerts pinned (10:53 B-0248, 11:24 B-0249)");
  await glow("#highlights"); await until(66); await unglow("#highlights");
  await p.click("#skip"); await glow("#batches"); await until(79); await unglow("#batches");
  const st = await (await ctx.request.get(B + "/api/twin/state")).json();
  const b48 = st.batches.find((b) => b.batch === "B-0248"), b49 = st.batches.find((b) => b.batch === "B-0249");
  const up = ((b49.kwh / b49.good) / (b48.kwh / b48.good) - 1) * 100;
  check(Math.round(up) === 57, `energy per good unit B-0249 vs B-0248: +${up.toFixed(1)}%`);
  // 1:20 — passport
  await enter(3); await go("/batch/B-0248"); await until(92);
  await glow("#calc"); await until(100); await unglow("#calc");
  await p.click("#vbtn"); await glow("#vout");
  await p.waitForFunction(() => /verified|altered/.test(document.getElementById("vout").textContent), null, { timeout: 30000 });
  check(/All \d+ records of this batch verified/.test(await p.textContent("#vout")), "B-0248 re-verified in the browser");
  await until(109); await unglow("#vout");
  // 1:50 — the attack
  await enter(4); await go("/"); await glow("#attackPanel"); await until(116);
  await p.click("[data-a=tamper_scrap]"); await p.waitForSelector("#attackResult .result", { timeout: 20000 });
  await p.evaluate(() => document.getElementById("attackResult").scrollIntoView({ block: "center", behavior: "smooth" }));
  await until(127); await unglow("#attackPanel");
  await go("/batch/B-0250");
  check((await p.textContent("#claim")).trim() === "Withheld", "B-0250 claim withheld");
  await until(134); await p.click("#vbtn"); await glow("#vout");
  await p.waitForFunction(() => /verified|altered/.test(document.getElementById("vout").textContent), null, { timeout: 30000 });
  check(/this batch/.test(await p.textContent("#vout")), "buyer's browser names the altered B-0250 record");
  await until(144); await unglow("#vout");
  // 2:25 — the evaluation
  await enter(5); await go("/"); await glow("#evaluation"); await until(178); await unglow("#evaluation");
  const st2 = await (await ctx.request.get(B + "/api/twin/state")).json();
  check(st2.batches.filter((b) => ["B-0248", "B-0249"].includes(b.batch)).every((b) => b.status === "evidence checked"), "B-0248 and B-0249 unaffected by the attack");
  log.push(`end at ${now().toFixed(1)} s`);
  await ctx.request.post(B + "/api/twin/reset");               // leave the shared twin clean
  const vid = await p.video().path(); await ctx.close(); await br.close();
  console.log(log.join("\n")); console.log(checks.join("\n"));
  console.log(errs.length ? "ERRORS:\n" + errs.join("\n") : "no page errors or 5xx");
  console.log("VIDEO " + vid);
})().catch((e) => { console.error("REHEARSAL FAILED:", e.message); process.exit(1); });
