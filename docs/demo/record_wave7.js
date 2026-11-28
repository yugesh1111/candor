// Records the wave-7 feature footage for the launch film: Machine Doctor, Supplier Room (live attack, what-if, Candor
// Mini, camera view), Camera witness, Who-benefits map, plus light-mode shots. Native 1920×1080, the page laid out at
// 1440 CSS px (zoom 4/3) so text is large and crisp. A phone-camera page runs alongside (unrecorded) so the Supplier
// Room's camera view has signed frames. Everything on screen is the running app.
//   CANDOR_URL=https://candor-build2036.onrender.com node docs/demo/record_wave7.js <outdir> [clip,clip]
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
const B = process.env.CANDOR_URL || "http://localhost:8011";
const PROXY = /localhost|127\.0\.0\.1/.test(B) || !process.env.HTTPS_PROXY ? undefined : { server: process.env.HTTPS_PROXY };
const OUT = process.argv[2] || ".", ONLY = (process.argv[3] || "").split(",").filter(Boolean);
const W = 1920, H = 1080, Z = 4 / 3;

const PREP = (z) => {
  addEventListener("DOMContentLoaded", () => {
    const st = document.createElement("style"); st.textContent = `html { zoom: ${z}; } ::-webkit-scrollbar { display: none; }`; document.head.appendChild(st);
    const c = document.createElement("div");
    c.style.cssText = "position:fixed;z-index:2147483647;width:22px;height:22px;margin:-3px 0 0 -3px;pointer-events:none;left:-60px;top:-60px;transition:transform .12s";
    c.innerHTML = `<svg width="22" height="22" viewBox="0 0 22 22"><path d="M3 2 L3 18 L7.5 14 L10.5 20.5 L13.2 19.3 L10.3 13 L16.5 13 Z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>`;
    document.body.appendChild(c);
    addEventListener("mousemove", (e) => { c.style.left = e.clientX + "px"; c.style.top = e.clientY + "px"; }, true);
    addEventListener("mousedown", (e) => {
      c.style.transform = "scale(.85)"; setTimeout(() => (c.style.transform = ""), 140);
      const r = document.createElement("div");
      r.style.cssText = `position:fixed;z-index:2147483646;pointer-events:none;left:${e.clientX - 22}px;top:${e.clientY - 22}px;width:44px;height:44px;border-radius:50%;border:2px solid #e0895a;transition:transform .5s ease-out,opacity .5s ease-out`;
      document.body.appendChild(r); requestAnimationFrame(() => { r.style.transform = "scale(1.8)"; r.style.opacity = "0"; }); setTimeout(() => r.remove(), 600);
    }, true);
  });
};

(async () => {
  const br = await chromium.launch({ proxy: PROXY });
  const log = [];
  const api = await br.newContext();
  const clip = async (name, opts, fn) => {
    if (ONLY.length && !ONLY.includes(name)) return;
    const ctx = await br.newContext({ viewport: { width: W, height: H }, colorScheme: opts.scheme || "dark", recordVideo: { dir: OUT, size: { width: W, height: H } } });
    await ctx.addInitScript(PREP, Z);
    const p = await ctx.newPage(), errs = [];
    p.on("pageerror", (e) => errs.push(e.message));
    p.on("response", (r) => r.status() >= 500 && errs.push(`${r.status()} ${r.url()}`));
    const t0 = Date.now(), marks = [];
    const h = {
      wait: (s) => p.waitForTimeout(s * 1000),
      mark: (l) => marks.push([+((Date.now() - t0) / 1000).toFixed(2), l]),
      go: async (u) => { await p.goto(B + u); await p.waitForLoadState("networkidle").catch(() => {}); await p.mouse.move(W * 0.66, H * 0.6); },
      tap: async (sel, pause = 0.3) => {
        const el = p.locator(sel).first(); await el.scrollIntoViewIfNeeded(); const bb = await el.boundingBox();
        await p.mouse.move(bb.x + bb.width / 2, bb.y + bb.height / 2, { steps: 24 }); await h.wait(pause); await p.mouse.down(); await p.mouse.up();
      },
      type: async (sel, text) => { await h.tap(sel, 0.2); await p.keyboard.type(text, { delay: 50 }); },
      scroll: (sel, block = "start") => p.evaluate(([s, b]) => { const e = document.querySelector(s); if (!e) return;
        const y = e.getBoundingClientRect().top + scrollY - (b === "start" ? 70 : innerHeight / 2 - e.getBoundingClientRect().height / 2);
        scrollTo({ top: y, behavior: "smooth" }); }, [sel, block]),
      top: () => p.evaluate(() => scrollTo({ top: 0, behavior: "smooth" })),
    };
    try { await fn(p, h, ctx); } catch (e) { errs.push("CLIP ERROR " + e.message); }
    const secs = ((Date.now() - t0) / 1000).toFixed(1), v = p.video(); await ctx.close();
    fs.renameSync(await v.path(), path.join(OUT, name + ".webm"));
    log.push({ name, secs, marks, errs }); console.error(`${name}: ${secs}s ${errs.length ? errs.join(" | ") : "ok"}`);
  };

  await api.request.post(B + "/api/twin/reset");
  // a phone camera on CNC-01 (demo feed), signing frames in the background for the Supplier Room's camera view
  const camCtx = await br.newContext({ viewport: { width: 1280, height: 800 } });
  const cam = await camCtx.newPage(); await cam.goto(B + "/camera?demo=1");
  await api.request.get(B + "/api/trust/room");                        // warm the cache on slow hosts

  await clip("w01_doctor", {}, async (p, h) => {
    await h.go("/doctor"); await p.waitForSelector("#machineSvg svg"); h.mark("wear map"); await h.wait(5);
    await h.scroll("#comps"); await h.wait(0.2); await p.mouse.move(1500, 420, { steps: 20 }); await h.wait(3.5);
    await h.scroll("#heat"); h.mark("fault history"); await h.wait(4.5);
    await h.scroll("#restart", "center"); h.mark("restart cost"); await h.wait(5);
    await h.scroll("#market"); h.mark("market"); await h.wait(4.5);
    await h.scroll("#ups"); h.mark("upgrades"); await h.wait(4);
  });
  await clip("w02_doctor_cnc02", {}, async (p, h) => {
    await h.go("/doctor"); await p.waitForSelector("#machineSvg svg"); await h.wait(1.5); await h.tap("[data-m=CNC-02]"); h.mark("CNC-02"); await h.wait(4);
  });
  await clip("w03_doctor_mini", {}, async (p, h) => {
    await h.go("/doctor"); await p.waitForSelector("#machineSvg svg"); await h.scroll("#mini", "start"); await h.wait(1.4);
    await h.tap("#mini .chip:nth-child(5)"); await p.waitForSelector("#mini .mini-a", { timeout: 30000 }); h.mark("answer 1"); await h.wait(4.5);
    await p.fill("#mini input", ""); await h.type("#mini input", "Sasta bearing milega kya?"); await h.tap("#mini form button"); await h.wait(1.2);
    await p.waitForFunction(() => /cheaper/.test(document.querySelector("#mini .mini-out").textContent), null, { timeout: 30000 }); h.mark("answer 2"); await h.wait(5);
  });
  await clip("w04_room_top", {}, async (p, h) => {
    await h.go("/buyer"); await p.waitForSelector("#ring svg", { timeout: 90000 }); h.mark("ring"); await h.wait(7);
  });
  await clip("w05_room_scroll", {}, async (p, h) => {
    await h.go("/buyer"); await p.waitForSelector("#ring svg", { timeout: 90000 }); await h.wait(1.5);
    await h.scroll("#orders", "center"); h.mark("orders"); await h.wait(4);
    await h.scroll("#credParts", "start"); h.mark("why score"); await h.wait(4);
    await h.scroll("#commits", "center"); h.mark("commitments"); await h.wait(5);
    await h.scroll("#fin", "start"); h.mark("finance"); await h.wait(5);
  });
  await clip("w06_room_camera", {}, async (p, h) => {
    await h.go("/buyer"); await p.waitForSelector("#ring svg", { timeout: 90000 }); await h.wait(2.5);
    await h.tap("#vCam"); h.mark("camera view"); await h.wait(5); await h.tap("#vAnim"); await h.wait(2);
  });
  await clip("w08_room_whatif", {}, async (p, h) => {
    await h.go("/buyer"); await p.waitForSelector("#ring svg", { timeout: 90000 }); await h.scroll("#wout", "center"); await h.wait(1.5);
    await p.fill("#wd", ""); await h.type("#wd", "2"); await h.tap("#wgo"); await p.waitForSelector("#wout table", { timeout: 60000 }); h.mark("simulated"); await h.wait(6);
  });
  await clip("w09_room_mini", {}, async (p, h) => {
    await h.go("/buyer"); await p.waitForSelector("#ring svg", { timeout: 90000 }); await h.scroll("#mini", "center"); await h.wait(1.5);
    await h.tap("#mini .chip:nth-child(1)"); await p.waitForSelector("#mini .mini-a", { timeout: 30000 }); h.mark("trust answer"); await h.wait(5);
    await h.tap("#mini .chip:nth-child(4)"); await p.waitForFunction(() => /Operational health/.test(document.querySelector("#mini .mini-out").textContent), null, { timeout: 30000 });
    h.mark("finance answer"); await h.wait(5);
  });
  await clip("w07_room_attack", {}, async (p, h) => {
    await h.go("/buyer"); await p.waitForSelector("#ring svg", { timeout: 90000 }); await h.wait(3); h.mark("before");
    await api.request.post(B + "/api/twin/attack/tamper_scrap"); h.mark("tampered");
    await p.waitForFunction(() => +document.querySelector("#ring .ring-v").textContent < 65, null, { timeout: 90000 }); h.mark("dropped"); await h.wait(4);
    await h.scroll("#orders", "center"); await h.wait(4.5);
  });
  await api.request.post(B + "/api/twin/reset");
  await cam.close(); await camCtx.close();
  await clip("w10_camera", {}, async (p, h) => {
    await h.go("/camera"); await h.wait(1.2); await h.tap("#demoBtn"); h.mark("signing"); await h.wait(16);
  });
  await clip("w11_impact", {}, async (p, h) => {
    await p.goto(B + "/impact?film=1&play=1&step=2100"); await p.mouse.move(W + 50, H + 50); h.mark("play"); await h.wait(23);
  });
  await clip("w12_room_light", { scheme: "light" }, async (p, h) => {
    await h.go("/buyer"); await p.waitForSelector("#ring svg", { timeout: 90000 }); await h.wait(5);
  });
  await clip("w13_doctor_light", { scheme: "light" }, async (p, h) => {
    await h.go("/doctor"); await p.waitForSelector("#machineSvg svg"); await h.wait(4.5);
  });
  await clip("w14_room_dark_static", {}, async (p, h) => {
    await h.go("/buyer"); await p.waitForSelector("#ring svg", { timeout: 90000 }); await h.wait(5);
  });
  await clip("w15_doctor_dark_static", {}, async (p, h) => {
    await h.go("/doctor"); await p.waitForSelector("#machineSvg svg"); await h.wait(4.5);
  });
  await api.request.post(B + "/api/twin/reset");
  await br.close();
  fs.writeFileSync(path.join(OUT, "wave7.json"), JSON.stringify(log, null, 1));
  console.log(JSON.stringify(log.map((l) => [l.name, l.secs, l.errs.length])));
})().catch((e) => { console.error("WAVE7 FAILED:", e.message); process.exit(1); });
