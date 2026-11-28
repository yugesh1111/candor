// Records the clean (caption-free) 16:9 screen take for the voice-over edit, with the FULL shift simulation.
// It logs the exact time of every story moment so docs/demo/VOICEOVER.md can be timed to the footage.
//   CANDOR_URL=https://candor-build2036.onrender.com node docs/demo/record_voiceover.js <outdir>
const { chromium } = require("playwright");
const B = process.env.CANDOR_URL || "http://localhost:8011";
const PROXY = /localhost|127\.0\.0\.1/.test(B) || !process.env.HTTPS_PROXY ? undefined : { server: process.env.HTTPS_PROXY };
const OUT = process.argv[2] || ".";
const W = 1600, H = 900;

(async () => {
  const br = await chromium.launch({ proxy: PROXY });
  const ctx = await br.newContext({ viewport: { width: W, height: H }, recordVideo: { dir: OUT, size: { width: W, height: H } } });
  const p = await ctx.newPage();
  const errs = [], marks = [];
  p.on("pageerror", (e) => errs.push(e.message));
  p.on("response", (r) => r.status() >= 500 && errs.push(`${r.status()} ${r.url()}`));
  const t0 = Date.now(), now = () => (Date.now() - t0) / 1000;
  const mark = (label) => { marks.push({ t: +now().toFixed(1), label }); };
  const until = async (sec) => { const w = sec - now(); if (w > 0) await p.waitForTimeout(w * 1000); };
  const scrollTo = (sel, block = "start", off = 0) => p.evaluate(([s, b, o]) => { const e = document.querySelector(s); if (!e) return;
    const y = e.getBoundingClientRect().top + window.scrollY - o; window.scrollTo({ top: b === "start" ? y : y - window.innerHeight / 2 + e.offsetHeight / 2, behavior: "smooth" }); }, [sel, block, off]);
  const glow = (sel, on = true) => p.evaluate(([s, o]) => { const e = document.querySelector(s); if (e) { e.style.outline = o ? "3px solid #e0895a" : ""; e.style.outlineOffset = "4px"; } }, [sel, on]);
  const go = async (u) => { await p.goto(B + u); await p.waitForLoadState("networkidle").catch(() => {}); };

  await ctx.request.post(B + "/api/twin/reset");
  // ---------------------------------------------------------------- 1. the problem (hero)
  await go("/"); mark("1 · Problem: home page"); await until(10);
  await scrollTo(".quad", "start", 70); await until(17);
  // ---------------------------------------------------------------- 2. the full shift, uninterrupted
  mark("2 · Factory Twin: press Play (full shift 07:30 → 16:05)");
  await p.selectOption("#speed", "10"); await p.click("#play");
  const watchFor = async (pred, label) => { await p.waitForFunction(pred, null, { timeout: 120000, polling: 100 }); mark(label); };
  await watchFor(() => document.getElementById("clock").textContent >= "08:30", "   08:30 · B-0248 starts on CNC-01 (machine lights up, parts flow)");
  await watchFor(() => document.querySelectorAll("#highlights .pill.warn").length >= 1, "   10:53 · ALERT 1: abnormal condition on CNC-01 (amber light + ring)");
  await watchFor(() => document.getElementById("clock").textContent >= "11:15", "   11:15 · B-0249 starts on the worn tool");
  await watchFor(() => document.querySelectorAll("#highlights .pill.warn").length >= 2, "   11:24 · ALERT 2 on B-0249 (operator defers the tool change)");
  await watchFor(() => document.getElementById("clock").textContent >= "14:00", "   14:00 · B-0250 starts on CNC-02");
  await watchFor(() => document.getElementById("clock").textContent >= "16:05", "   16:05 · shift ends, bins hold 559 good / 41 scrap");
  // ---------------------------------------------------------------- 3. the insight
  await until(now() + 1.5);
  mark("3 · Insight: evidence stream highlights → batch table (+57% energy per good unit)");
  await scrollTo("#highlights", "center"); await glow("#highlights"); await until(now() + 5); await glow("#highlights", false);
  await scrollTo("#batches", "center"); await glow("#batches"); await until(now() + 9); await glow("#batches", false);
  // ---------------------------------------------------------------- 4. the passport
  mark("4 · Passport B-0248: calculation → re-verify in the browser");
  await go("/batch/B-0248"); await until(now() + 5);
  await scrollTo("#calc", "center"); await glow("#calc"); await until(now() + 7); await glow("#calc", false);
  await scrollTo("#vbtn", "center"); await p.click("#vbtn"); await glow("#vout");
  await p.waitForFunction(() => /verified|altered/.test(document.getElementById("vout").textContent), null, { timeout: 60000 });
  mark("   B-0248: all records verified (4 devices intact)"); await until(now() + 7); await glow("#vout", false);
  // ---------------------------------------------------------------- 5. the attack
  mark("5 · Attack: 'The dishonest operator' edits B-0250's scrap 18 → 5");
  await go("/"); await scrollTo("#attackPanel", "start", 20); await glow("#attackPanel"); await until(now() + 5);
  await p.click("[data-a=tamper_scrap]");
  await p.waitForFunction(() => { const r = document.querySelector("#attackResult .result"); return r && !/Running/.test(r.textContent); }, null, { timeout: 60000 });
  mark("   attack result: integrity failed, B-0250 quarantined");
  await scrollTo("#attackResult", "center"); await until(now() + 7); await glow("#attackPanel", false);
  await go("/batch/B-0250"); mark("   B-0250 passport: claim WITHHELD"); await until(now() + 5);
  await scrollTo("#vbtn", "center"); await p.click("#vbtn"); await glow("#vout");
  await p.waitForFunction(() => /verified|altered/.test(document.getElementById("vout").textContent), null, { timeout: 60000 });
  mark("   buyer's browser names the altered record"); await until(now() + 6); await glow("#vout", false);
  // ---------------------------------------------------------------- 6. the evaluation
  mark("6 · Evaluation: ρ 0.89 across 14 cases, weak cases shown; limits");
  await go("/"); await scrollTo("#evaluation", "start", 20); await glow("#evaluation .panel"); await until(now() + 16);
  await glow("#evaluation .panel", false); await glow("#evaluation .panel:last-child"); await until(now() + 12);
  mark("END");
  await ctx.request.post(B + "/api/twin/reset");
  const vid = await p.video().path(); await ctx.close(); await br.close();
  console.log(JSON.stringify({ marks, errs, video: vid }, null, 1));
})().catch((e) => { console.error("RECORDING FAILED:", e.message); process.exit(1); });
