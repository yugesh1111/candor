// Cinematic take with a choreographed camera: the factory floor full-screen (dark), the FULL shift playing, with the app's own live clock,
// vibration trace, condition score and event ticker moved into a heads-up overlay. Presentation only: it rearranges
// the real page in the recording browser; every number shown is the app's own.
//   CANDOR_URL=https://candor-build2036.onrender.com node docs/demo/record_camera.js <outdir> [speed]
const { chromium } = require("playwright");
const B = process.env.CANDOR_URL || "http://localhost:8011";
const PROXY = /localhost|127\.0\.0\.1/.test(B) || !process.env.HTTPS_PROXY ? undefined : { server: process.env.HTTPS_PROXY };
const OUT = process.argv[2] || ".", SPEED = process.argv[3] || "10";
const W = 1920, H = 1080;

(async () => {
  const br = await chromium.launch({ proxy: PROXY });
  const ctx = await br.newContext({ viewport: { width: W, height: H }, colorScheme: "dark", recordVideo: { dir: OUT, size: { width: W, height: H } } });
  const p = await ctx.newPage();
  const marks = [], t0 = Date.now(), now = () => +((Date.now() - t0) / 1000).toFixed(1);
  await ctx.request.post(B + "/api/twin/reset");
  await p.goto(B + "/"); await p.waitForLoadState("networkidle").catch(() => {});
  await p.addStyleTag({ content: `
    header.top, .hero, .prov, .timeline, #attackPanel, #batches, #evaluation { display: none !important; }
    .quad > .panel:not(:first-child) { visibility: hidden; position: absolute; left: -9999px; }
    .quad > .panel:first-child { position: fixed; inset: 0; z-index: 10; border: 0; border-radius: 0; padding: 0; margin: 0;
      display: flex; align-items: center; justify-content: center; background: radial-gradient(ellipse at 50% 55%, #1d1f23 0%, #0c0d0e 75%); }
    .quad > .panel:first-child .ptitle { display: none; }
    #floor { position: fixed; left: 470px; top: 40px; width: 1420px; height: 1000px; } #floor svg { width: 100%; height: 100%; }
    #hud-t, #hud-b { backdrop-filter: blur(10px); }
    #vig { position: fixed; z-index: 15; left: 0; top: 0; bottom: 0; width: 640px; pointer-events: none; background: linear-gradient(90deg, #0c0d0e 0, #0c0d0e 470px, rgba(12,13,14,0) 640px); }
    #floor svg { transform-origin: 0 0; will-change: transform; }
    #hud-l, #hud-t, #hud-b { position: fixed; z-index: 20; color: #eceae5; font-family: Geist, sans-serif; left: 44px; width: 400px; }
    #hud-l { top: 40px; }
    #hud-t { top: 330px; background: rgba(18,19,21,.86); border: 1px solid #2a2d31; border-radius: 14px; padding: 16px 18px; }
    #hud-b { bottom: 40px; background: rgba(18,19,21,.86); border: 1px solid #2a2d31; border-radius: 14px; padding: 14px 18px; }
    #hud-l #clock { font-size: 76px; line-height: 1; text-align: left; min-width: 0; color: #fff; margin-top: 18px; font-family: "Geist Mono", monospace; letter-spacing: -.02em; }
    #hud-l .brand2 { font-family: "Instrument Serif", serif; font-size: 40px; line-height: 1; } #hud-l .brand2 i { color: #e0895a; font-style: normal; }
    #hud-l .sub { color: #9a9ea6; font-size: 15px; margin-top: 8px; line-height: 1.4; }
    #hud-t canvas { width: 100% !important; height: 92px !important; display: block; }
    .hlab { font-size: 11px; letter-spacing: .14em; text-transform: uppercase; color: #9a9ea6; margin: 12px 0 6px; }
    #hud-b .ev { border: 0; padding: 6px 0; font-size: 14px; } #hud-b .ev + .ev { border-top: 1px solid #24272b; }
    #highlights { margin-top: 16px; display: flex; flex-direction: column; align-items: flex-start; gap: 6px; } #highlights .pill { font-size: 13px; }
  ` });
  await p.evaluate(() => {
    const $ = (id) => document.getElementById(id), lab = (t) => { const d = document.createElement("div"); d.className = "hlab"; d.textContent = t; return d; };
    const L = document.createElement("div"); L.id = "hud-l";
    L.innerHTML = `<div class="brand2">Candor<i>.</i></div><div class="sub">Factory Twin · a fictional Indore machine shop<br>replaying real NASA milling &amp; UCI steel-plant data</div>`;
    L.append($("clock"), $("highlights"));
    const T = document.createElement("div"); T.id = "hud-t";
    T.append(lab("Telemetry source"), $("telSrc"), lab("Spindle vibration · measured"), $("trace"), lab("Abnormal-condition score"), $("scores"));
    const Bt = document.createElement("div"); Bt.id = "hud-b"; Bt.innerHTML = `<div class="hlab" style="margin-top:0">Signed evidence stream</div><div id="tick"></div>`;
    const V = document.createElement("div"); V.id = "vig"; document.body.append(V, L, T, Bt);
    const upd = () => { const evs = [...document.querySelectorAll("#stream .ev")].slice(0, 3); $("tick").innerHTML = evs.map((e) => e.outerHTML).join(""); };
    new MutationObserver(upd).observe($("stream"), { childList: true, subtree: true });
  });
  // camera: centre a point (SVG user units) on the floor's centre at a given zoom, with a smooth eased move
  await p.evaluate(() => {
    const svg = document.querySelector("#floor svg"), box = document.getElementById("floor");
    const toLocal = (sx, sy) => { const r = box.getBoundingClientRect(); return [sx - r.left, sy - r.top]; };
    const ctm = svg.getScreenCTM();
    const at = (x, y) => { const pt = svg.createSVGPoint(); pt.x = x; pt.y = y; const q = pt.matrixTransform(ctm); return toLocal(q.x, q.y); };
    const centreOf = (sel) => { const r = document.querySelector(sel).getBoundingClientRect(); return toLocal(r.left + r.width / 2, r.top + r.height / 2); };
    const P = (x, y, z = 0) => [300 + (x - y) * 21 * 0.866, 70 + (x + y) * 21 * 0.5 - z * 21];   // the floor's isometric projection
    const T = {
      wide: null,
      cnc1: centreOf("#m-CNC-01"), cnc2: centreOf("#m-CNC-02"),
      qc: at(...P(12.4, 4.1, 0)), bins: at(...P(16.3, 4.4, 0)), meter: centreOf("#needle"),
    };
    window.cam = (name, s = 1, dur = 2.5, dx = 0, dy = 0) => {
      const r = box.getBoundingClientRect(), c = [r.width / 2 + dx, r.height / 2 + dy];
      svg.style.transition = `transform ${dur}s cubic-bezier(.65,0,.25,1)`;
      if (!T[name]) { svg.style.transform = "none"; return; }
      const [ex, ey] = T[name]; svg.style.transform = `translate(${c[0] - s * ex}px, ${c[1] - s * ey}px) scale(${s})`;
    };
  });
  const cam = (n, s, d, dx, dy) => p.evaluate(([n, s, d, dx, dy]) => window.cam(n, s, d, dx, dy), [n, s, d, dx || 0, dy || 0]);
  await p.waitForTimeout(2500); marks.push([now(), "cinema: floor at rest"]);
  await p.evaluate((v) => { const s = document.getElementById("speed"); s.value = v; s.dispatchEvent(new Event("change")); document.getElementById("play").click(); }, SPEED); marks.push([now(), "play"]);
  const at = async (pred, label) => { await p.waitForFunction(pred, null, { timeout: 180000, polling: 100 }); marks.push([now(), label]); };
  await cam("wide", 1.06, 6);
  await at(() => document.getElementById("clock").textContent >= "08:30", "08:30 B-0248 starts");
  await cam("cnc1", 1.6, 3, -150, 150);
  await at(() => document.getElementById("clock").textContent >= "09:30", "09:30 follow parts to QC");
  await cam("qc", 1.45, 4, 40, 0);
  await at(() => document.getElementById("clock").textContent >= "10:35", "10:35 back to CNC-01");
  await cam("cnc1", 1.85, 2.2, -190, 190);
  await at(() => document.querySelectorAll("#highlights .pill.warn").length >= 1, "10:53 alert 1");
  await at(() => document.querySelectorAll("#highlights .pill.warn").length >= 2, "11:24 alert 2");
  await p.waitForTimeout(1200); await cam("wide", 1, 2.6); marks.push([now(), "pull back wide"]);
  await at(() => document.getElementById("clock").textContent >= "14:00", "14:00 B-0250 starts");
  await cam("cnc2", 1.6, 3, 170, 60);
  await at(() => document.getElementById("clock").textContent >= "15:20", "15:20 to the bins");
  await cam("bins", 1.9, 3.5, 60, 0);
  await at(() => document.getElementById("clock").textContent >= "16:05", "16:05 shift end");
  await p.waitForTimeout(2500); await cam("wide", 1, 2.5); await p.waitForTimeout(3000); marks.push([now(), "END"]);
  await ctx.request.post(B + "/api/twin/reset");
  const vid = await p.video().path(); await ctx.close(); await br.close();
  console.log(JSON.stringify({ marks, video: vid }));
})().catch((e) => { console.error("CINEMA FAILED:", e.message); process.exit(1); });
