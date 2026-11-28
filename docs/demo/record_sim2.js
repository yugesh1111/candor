// Two more simulation takes of the Factory Twin for the launch video (presentation only: the page is rearranged in the
// recording browser; every number on screen is the app's own).
//   split : the floor on the left, the measured NASA signal, condition score and signed stream large on the right.
//   detail: a slower shift with close-ups on the material rack, the plant meter, quality, the operator terminal and
//           the bins, then two attacks (deleted records, a hand-declared energy figure) landing on the floor's evidence stream.
//   CANDOR_URL=https://candor-build2036.onrender.com node docs/demo/record_sim2.js <outdir> split|detail
const { chromium } = require("playwright");
const B = process.env.CANDOR_URL || "http://localhost:8011";
const PROXY = /localhost|127\.0\.0\.1/.test(B) || !process.env.HTTPS_PROXY ? undefined : { server: process.env.HTTPS_PROXY };
const OUT = process.argv[2] || ".", MODE = process.argv[3] || "split";
const W = 1920, H = 1080;

const BASE_CSS = `
  header.top, .hero, .prov, .timeline, #attackPanel, #batches, #evaluation { display: none !important; }
  .quad > .panel:not(:first-child) { visibility: hidden; position: absolute; left: -9999px; }
  .quad > .panel:first-child { position: fixed; inset: 0; z-index: 10; border: 0; border-radius: 0; padding: 0; margin: 0;
    background: radial-gradient(ellipse at 45% 55%, #1d1f23 0%, #0c0d0e 75%); }
  .quad > .panel:first-child .ptitle { display: none; }
  #floor svg { width: 100%; height: 100%; transform-origin: 0 0; will-change: transform; }
  .hlab { font-size: 10.5px; letter-spacing: .14em; text-transform: uppercase; color: #9a9ea6; margin: 10px 0 5px; }
  .brand2 { font-family: "Instrument Serif", serif; font-size: 26px; line-height: 1; color: #eceae5; } .brand2 i { color: #e0895a; font-style: normal; }
  #clock { font-family: "Geist Mono", monospace; color: #fff; text-align: left; min-width: 0; letter-spacing: -.02em; }
  #highlights { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; margin-top: 8px; }
`;
const SPLIT_CSS = `
  #floor { position: fixed; left: 20px; top: 70px; width: 1150px; height: 900px; }
  #rt { position: fixed; z-index: 20; left: 1205px; top: 54px; width: 352px; transform: scale(1.95); transform-origin: 0 0; color: #eceae5; font-family: Geist, sans-serif; }
  #rt #clock { font-size: 40px; line-height: 1; margin-top: 8px; }
  #rt .card { background: rgba(18,19,21,.9); border: 1px solid #2a2d31; border-radius: 10px; padding: 8px 10px; margin-top: 8px; }
  #rt canvas { width: 100% !important; height: 92px !important; display: block; }
  #rt .ev { border: 0; padding: 4px 0; font-size: 10.5px; } #rt .ev + .ev { border-top: 1px solid #24272b; }
  #highlights .pill { font-size: 9.5px; }
  #cap { position: fixed; z-index: 21; left: 40px; top: 30px; color: #9a9ea6; font: 500 15px Geist, sans-serif; letter-spacing: .14em; text-transform: uppercase; }
`;
const DETAIL_CSS = `
  #floor { position: fixed; left: 470px; top: 40px; width: 1420px; height: 1000px; }
  #vig { position: fixed; z-index: 15; left: 0; top: 0; bottom: 0; width: 640px; pointer-events: none; background: linear-gradient(90deg, #0c0d0e 0, #0c0d0e 470px, rgba(12,13,14,0) 640px); }
  #hl { position: fixed; z-index: 20; left: 44px; top: 40px; width: 400px; color: #eceae5; font-family: Geist, sans-serif; }
  #hl .brand2 { font-size: 40px; } #hl #clock { font-size: 76px; line-height: 1; margin-top: 18px; }
  #hl .sub { color: #9a9ea6; font-size: 15px; margin-top: 8px; line-height: 1.4; }
  #highlights .pill { font-size: 13px; }
  #hb { position: fixed; z-index: 20; left: 44px; width: 400px; bottom: 40px; background: rgba(18,19,21,.86); border: 1px solid #2a2d31; border-radius: 14px; padding: 14px 18px; color: #eceae5; font-family: Geist, sans-serif; backdrop-filter: blur(10px); }
  #hb .ev { border: 0; padding: 6px 0; font-size: 14px; } #hb .ev + .ev { border-top: 1px solid #24272b; }
`;

(async () => {
  const br = await chromium.launch({ proxy: PROXY });
  const ctx = await br.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: MODE === "split" ? 2 : 1, colorScheme: "dark", recordVideo: { dir: OUT, size: { width: W, height: H } } });
  const p = await ctx.newPage();
  const marks = [], t0 = Date.now(), now = () => +((Date.now() - t0) / 1000).toFixed(1);
  await ctx.request.post(B + "/api/twin/reset");
  await p.goto(B + "/"); await p.waitForLoadState("networkidle").catch(() => {});
  await p.addStyleTag({ content: BASE_CSS + (MODE === "split" ? SPLIT_CSS : DETAIL_CSS) });
  await p.evaluate((mode) => {
    const $ = (id) => document.getElementById(id), lab = (t) => { const d = document.createElement("div"); d.className = "hlab"; d.textContent = t; return d; };
    const card = (...kids) => { const d = document.createElement("div"); d.className = "card"; d.append(...kids); return d; };
    const ticker = (n) => { const d = document.createElement("div"); const upd = () => { d.innerHTML = [...document.querySelectorAll("#stream .ev")].slice(0, n).map((e) => e.outerHTML).join(""); };
      new MutationObserver(upd).observe($("stream"), { childList: true, subtree: true }); return d; };
    if (mode === "split") {
      const R = document.createElement("div"); R.id = "rt";
      const top = document.createElement("div"); top.innerHTML = `<div class="brand2">Candor<i>.</i></div>`; top.append($("clock"), $("highlights"));
      R.append(top, card(lab("Telemetry source"), $("telSrc"), lab("Spindle vibration · measured (NASA)"), $("trace"), lab("Abnormal-condition score vs its own baseline"), $("scores")),
        card(lab("Signed evidence stream"), ticker(2)));
      const c = document.createElement("div"); c.id = "cap"; c.textContent = "Factory Twin · real NASA milling signals, replayed";
      document.body.append(R, c);
    } else {
      const V = document.createElement("div"); V.id = "vig";
      const L = document.createElement("div"); L.id = "hl";
      L.innerHTML = `<div class="brand2">Candor<i>.</i></div><div class="sub">Factory Twin · a fictional Indore machine shop<br>replaying real NASA milling &amp; UCI steel-plant data</div>`;
      L.append($("clock"), $("highlights"));
      const Bt = document.createElement("div"); Bt.id = "hb"; Bt.append(lab("Signed evidence stream"), ticker(3));
      document.body.append(V, L, Bt);
    }
    const svg = document.querySelector("#floor svg"), box = $("floor");
    const toLocal = (sx, sy) => { const r = box.getBoundingClientRect(); return [sx - r.left, sy - r.top]; };
    const ctm = svg.getScreenCTM();
    const P = (x, y, z = 0) => [300 + (x - y) * 21 * 0.866, 70 + (x + y) * 21 * 0.5 - z * 21];
    const at = (x, y) => { const pt = svg.createSVGPoint(); [pt.x, pt.y] = P(x, y); const q = pt.matrixTransform(ctm); return toLocal(q.x, q.y); };
    const centreOf = (sel) => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect(); return toLocal(r.left + r.width / 2, r.top + r.height / 2); };
    const T = { cnc1: centreOf("#m-CNC-01"), cnc2: centreOf("#m-CNC-02"), qc: at(12.4, 4.1), bins: at(16.3, 4.4), meter: centreOf("#needle"), lots: at(2.1, 2.5), op: at(11.9, 9.2) };   // the raw-material rack and the operator terminal
    window.cam = (name, s = 1, dur = 2.5, dx = 0, dy = 0) => {
      const r = box.getBoundingClientRect(), c = [r.width / 2 + dx, r.height / 2 + dy];
      svg.style.transition = `transform ${dur}s cubic-bezier(.65,0,.25,1)`;
      if (!T[name]) { svg.style.transform = "none"; return; }
      const [ex, ey] = T[name]; svg.style.transform = `translate(${c[0] - s * ex}px, ${c[1] - s * ey}px) scale(${s})`;
    };
    window.speed = (v) => { const s = $("speed"); s.value = String(v); s.dispatchEvent(new Event("change")); };
  }, MODE);
  const cam = (n, s, d, dx, dy) => p.evaluate(([n, s, d, dx, dy]) => window.cam(n, s, d, dx, dy), [n, s, d, dx || 0, dy || 0]);
  const speed = (v) => p.evaluate((v) => window.speed(v), v);
  const clock = (hhmm, label) => p.waitForFunction((t) => document.getElementById("clock").textContent >= t, hhmm, { timeout: 240000, polling: 100 }).then(() => marks.push([now(), label || hhmm]));
  await p.waitForTimeout(2000); marks.push([now(), "ready"]);

  if (MODE === "split") {
    await speed(10); await p.evaluate(() => document.getElementById("play").click()); marks.push([now(), "play"]);
    await clock("08:30", "08:30 B-0248"); await clock("10:53", "10:53 alert"); await clock("11:24", "11:24 alert 2");
    await clock("14:00", "14:00 B-0250"); await clock("16:05", "16:05 end"); await p.waitForTimeout(2500); marks.push([now(), "END"]);
  } else {
    await cam("lots", 2.2, 0.01, -120, 140); await speed(4); await p.evaluate(() => document.getElementById("play").click()); marks.push([now(), "play (rack)"]);
    await clock("08:31", "08:31 lot scanned, batch starts"); await cam("meter", 2.3, 2.5, -80, 160);
    await clock("08:58", "08:58 meter reading"); await cam("qc", 2.2, 2.5, 40, 60);
    await clock("09:40", "09:40 parts at quality"); await speed(10); await cam("wide", 1, 2.5);
    await clock("11:12", "11:12 to the operator"); await speed(4); await cam("op", 2.0, 2.5, -40, 80);
    await clock("11:30", "11:30 acknowledged"); await speed(10); await cam("cnc1", 1.7, 3, -150, 150);
    await clock("13:38", "13:38 B-0249 closes"); await speed(4); await cam("bins", 2.3, 2.5, 60, 40);
    await clock("13:52", "13:52 bins"); await speed(10); await cam("wide", 1, 3);
    await clock("16:05", "16:05 end"); await p.waitForTimeout(1200);
    await p.evaluate(() => {   // bring the evidence stream forward so the incidents are readable
      for (const [id, sc, org] of [["hl", 1.35, "0 0"], ["hb", 1.75, "0 100%"]]) { const e = document.getElementById(id); e.style.transition = "transform 1.2s cubic-bezier(.65,0,.25,1)"; e.style.transformOrigin = org; e.style.transform = `scale(${sc})`; }
      document.getElementById("vig").style.transition = "width 1.2s"; document.getElementById("vig").style.width = "1100px";
    });
    await cam("wide", 0.85, 1.5, 260, 40); await p.waitForTimeout(1300); marks.push([now(), "attack"]);
    await p.evaluate(() => document.querySelector("[data-a=sequence_gap]").click());      // deleted records: rejected at ingest, incident appended
    await p.waitForFunction(() => document.querySelectorAll("#highlights .pill.bad").length >= 1, null, { timeout: 60000, polling: 100 }); marks.push([now(), "incident pinned"]);
    await p.waitForTimeout(1800);
    await p.evaluate(() => document.querySelector("[data-a=energy_mismatch]").click());   // a hand-declared energy figure, pinned for review
    await p.waitForFunction(() => document.querySelectorAll("#highlights .pill.bad").length >= 2, null, { timeout: 60000, polling: 100 }); marks.push([now(), "energy pinned"]);
    await p.waitForTimeout(3000); await cam("wide", 1, 2.5); await p.waitForTimeout(3000); marks.push([now(), "END"]);
  }
  await ctx.request.post(B + "/api/twin/reset");
  const vid = await p.video().path(); await ctx.close(); await br.close();
  console.log(JSON.stringify({ marks, video: vid }));
})().catch((e) => { console.error("SIM2 FAILED:", e.message); process.exit(1); });
