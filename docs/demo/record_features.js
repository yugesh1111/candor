// Records one short, clean B-roll clip per feature for the launch-video edit (dark theme, 1920×1080, visible cursor).
// Every clip drives the real app; nothing on screen is mocked. The shared twin is reset before and after.
//   CANDOR_URL=https://candor-build2036.onrender.com node docs/demo/record_features.js <outdir>
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
const B = process.env.CANDOR_URL || "http://localhost:8011";
const PROXY = /localhost|127\.0\.0\.1/.test(B) || !process.env.HTTPS_PROXY ? undefined : { server: process.env.HTTPS_PROXY };
const OUT = process.argv[2] || ".";
const ONLY = (process.argv[3] || "").split(",").filter(Boolean);

// A visible cursor with a click ripple, so viewers can follow what is being pressed.
const CURSOR = () => {
  addEventListener("DOMContentLoaded", () => {
    const c = document.createElement("div");
    c.style.cssText = "position:fixed;z-index:2147483647;width:22px;height:22px;margin:-3px 0 0 -3px;pointer-events:none;left:-50px;top:-50px;transition:transform .12s";
    c.innerHTML = `<svg width="22" height="22" viewBox="0 0 22 22"><path d="M3 2 L3 18 L7.5 14 L10.5 20.5 L13.2 19.3 L10.3 13 L16.5 13 Z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>`;
    document.body.appendChild(c);
    addEventListener("mousemove", (e) => { c.style.left = e.clientX + "px"; c.style.top = e.clientY + "px"; }, true);
    addEventListener("mousedown", (e) => {
      c.style.transform = "scale(.85)"; setTimeout(() => (c.style.transform = ""), 140);
      const r = document.createElement("div");
      r.style.cssText = `position:fixed;z-index:2147483646;pointer-events:none;left:${e.clientX - 22}px;top:${e.clientY - 22}px;width:44px;height:44px;border-radius:50%;border:2px solid #e0895a;opacity:.9;transition:transform .5s ease-out,opacity .5s ease-out`;
      document.body.appendChild(r); requestAnimationFrame(() => { r.style.transform = "scale(1.8)"; r.style.opacity = "0"; }); setTimeout(() => r.remove(), 600);
    }, true);
  });
};

(async () => {
  const br = await chromium.launch({ proxy: PROXY, args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] });
  const log = [];
  const clip = async (name, opts, fn) => {
    if (ONLY.length && !ONLY.includes(name)) return;
    const vp = opts.viewport || { width: 1600, height: 900 }, dsf = opts.dsf || 1.2;
    const size = { width: Math.round(vp.width * dsf), height: Math.round(vp.height * dsf) };
    const ctx = await br.newContext({ viewport: vp, deviceScaleFactor: dsf, colorScheme: "dark", permissions: ["microphone"], recordVideo: { dir: OUT, size } });
    await ctx.addInitScript(CURSOR);
    const p = await ctx.newPage(), errs = [];
    p.on("pageerror", (e) => errs.push(e.message));
    p.on("response", (r) => r.status() >= 500 && errs.push(`${r.status()} ${r.url()}`));
    const t0 = Date.now();
    const h = {
      wait: (s) => p.waitForTimeout(s * 1000),
      go: async (u) => { await p.goto(B + u); await p.waitForLoadState("networkidle").catch(() => {}); await p.mouse.move(vp.width * 0.62, vp.height * 0.55); },
      tap: async (sel, pause = 0.35) => {
        const el = p.locator(sel).first(); await el.scrollIntoViewIfNeeded(); const bb = await el.boundingBox();
        await p.mouse.move(bb.x + bb.width / 2, bb.y + bb.height / 2, { steps: 22 }); await h.wait(pause); await p.mouse.down(); await p.mouse.up();
      },
      type: async (sel, text) => { await h.tap(sel, 0.2); await p.keyboard.type(text, { delay: 55 }); },
      scroll: (sel, block = "center") => p.evaluate(([s, b]) => document.querySelector(s)?.scrollIntoView({ block: b, behavior: "smooth" }), [sel, block]),
      scrollBy: (y) => p.evaluate((dy) => scrollBy({ top: dy, behavior: "smooth" }), y),
      top: () => p.evaluate(() => scrollTo({ top: 0, behavior: "smooth" })),
    };
    let extra = {};
    try { extra = (await fn(p, h, ctx)) || {}; } catch (e) { errs.push("CLIP ERROR " + e.message); }
    const secs = ((Date.now() - t0) / 1000).toFixed(1);
    const v = p.video(); await ctx.close();
    const dest = path.join(OUT, name + ".webm"); fs.renameSync(await v.path(), dest);
    log.push({ name, secs, errs, ...extra }); console.error(`${name}: ${secs}s ${errs.length ? errs.join(" | ") : "ok"}`);
    return extra;
  };
  const reset = () => br.newContext().then(async (c) => { await c.request.post(B + "/api/twin/reset"); await c.close(); });

  await reset();
  // 1. Owner dashboard: ask the machine, agents, carbon certificate, money, integrity, decisions
  const own = await clip("f01_owner_dashboard", {}, async (p, h) => {
    await h.go("/login"); await h.wait(1.6); await h.tap("[data-role=owner]"); await p.waitForURL(/\/floor/); await p.waitForLoadState("networkidle").catch(() => {}); await h.wait(2.5);
    await h.type("#q", "why so much idling?"); await h.tap("#askb"); await h.wait(3.5);
    await h.tap("[data-t=agents]"); await h.wait(2.2); await h.scrollBy(420); await h.wait(2.2); await h.top(); await h.wait(0.8);
    await h.tap("[data-t=carbon]"); await h.wait(1.6); await h.tap("#issue"); await p.waitForSelector("#cert a", { timeout: 30000 }); await h.scroll("#cert"); await h.wait(3);
    const cert = await p.locator("#cert a").first().getAttribute("href");
    await h.top(); await h.tap("[data-t=money]"); await h.wait(3);
    await h.tap("[data-t=integrity]"); await h.wait(3);
    await h.tap("[data-t=decisions]"); await h.wait(2.5);
    return { cert: cert.replace(/^https?:\/\/[^/]+/, "") };
  });
  // 2. The carbon certificate: zero-knowledge proof checked in the buyer's browser
  if (own && own.cert) await clip("f02_zk_certificate", {}, async (p, h) => {
    await h.go(own.cert); await h.wait(6); await h.scrollBy(450); await h.wait(3); await h.scrollBy(450); await h.wait(3);
  });
  // 3. The independent verifier signs a clean batch → "Independently verified"
  await clip("f03_verifier_signs", {}, async (p, h) => {
    await h.go("/login?next=/batch/B-0248"); await h.wait(1.5); await h.tap("[data-role=verifier]"); await p.waitForURL(/batch\/B-0248/);
    await p.waitForLoadState("networkidle").catch(() => {}); await h.wait(2.5);
    await h.scroll("#ladder"); await h.wait(1.5); await h.tap("#sign");
    await p.waitForFunction(() => /Independently verified/i.test(document.getElementById("ladder").textContent), null, { timeout: 30000 }).catch(() => {});
    await h.wait(1); await h.scroll("#ladder"); await h.wait(4);
  });
  await reset();
  // 4. The attack console: seven ways to cheat, each caught
  await clip("f04_attack_console", {}, async (p, h) => {
    await h.go("/"); await h.scroll("#attackPanel", "start"); await h.wait(2);
    for (const a of ["tamper_scrap", "replay_sample", "sequence_gap", "clock_rollback", "missing_material", "energy_mismatch", "expired_calibration"]) {
      await h.tap(`[data-a=${a}]`);
      await p.waitForFunction(() => { const r = document.querySelector("#attackResult .result"); return r && !/Running/.test(r.textContent); }, null, { timeout: 60000 });
      await h.wait(1.8);
    }
    await h.scroll("#batches"); await h.wait(4);
  });
  await reset();
  // 5. A phone becomes a signed sensor (microphone vibration → signed records)
  await clip("f05_phone_sensor", { viewport: { width: 390, height: 844 }, dsf: 2 }, async (p, h, ctx) => {
    await ctx.request.post(B + "/api/auth/demo", { data: { role: "owner" } });
    await h.go("/sensor"); await h.wait(1.5); await p.fill("#devid", ""); await h.type("#devid", "lathe-" + Date.now().toString(36).slice(-4)); await h.tap("#go");
    await p.waitForSelector("#live:not(.hidden)", { timeout: 60000 }); await h.wait(2); await h.tap("#part"); await h.wait(5); await h.tap("#part"); await h.wait(4);
  });
  // 6. The rest of the product, a few seconds each
  for (const [name, url, role] of [["f06_cluster", "/cluster", "owner"], ["f07_settings", "/settings", "owner"], ["f08_watch", "/watch", "owner"], ["f09_machine_passport", "/passport/cnc-07"], ["f10_bank", "/bank", "bank"], ["f11_tags", "/tags", "owner"]]) {
    await clip(name, {}, async (p, h, ctx) => {
      if (role) await ctx.request.post(B + "/api/auth/demo", { data: { role } });
      await h.go(url); await h.wait(5); await h.scrollBy(380); await h.wait(3);
    });
  }
  // 7. A clean B-0248 passport, re-verified in the browser
  await clip("f12_passport_verify", {}, async (p, h) => {
    await h.go("/batch/B-0248"); await h.wait(2.5); await h.scroll("#calc"); await h.wait(2.5); await h.tap("#vbtn");
    await p.waitForFunction(() => /verified|altered/.test(document.getElementById("vout").textContent), null, { timeout: 60000 }); await h.scroll("#vout"); await h.wait(3.5);
  });
  // 8. The insight: the batch table, B-0248 vs B-0249 energy per good unit
  await clip("f13_insight_batches", {}, async (p, h) => {
    await h.go("/"); await h.scroll("#batches"); await h.wait(1.5);
    await p.evaluate(() => [...document.querySelectorAll("#batches tr")].filter((r) => /B-024[89]/.test(r.textContent))
      .forEach((r) => { r.style.outline = "2px solid #e0895a"; r.style.outlineOffset = "-2px"; }));
    await h.wait(5);
  });
  // 9. The dishonest operator: edit B-0250's scrap, the batch is quarantined, the buyer's browser names the record
  await clip("f14_tamper_withheld", {}, async (p, h) => {
    await h.go("/"); await h.scroll("#attackPanel", "start"); await h.wait(1.5); await h.tap("[data-a=tamper_scrap]");
    await p.waitForFunction(() => { const r = document.querySelector("#attackResult .result"); return r && !/Running/.test(r.textContent); }, null, { timeout: 60000 });
    await h.scroll("#attackResult"); await h.wait(4);
    await h.go("/batch/B-0250"); await h.wait(3); await h.tap("#vbtn");
    await p.waitForFunction(() => /verified|altered/.test(document.getElementById("vout").textContent), null, { timeout: 60000 }); await h.scroll("#vout"); await h.wait(4);
  });
  await reset();
  // 10. The evaluation: correlation with measured tool wear, weak cases shown, limits stated
  await clip("f15_evaluation", {}, async (p, h) => {
    await h.go("/"); await h.scroll("#evaluation", "start"); await h.wait(5); await h.scrollBy(400); await h.wait(4);
  });
  await reset();
  await br.close();
  fs.writeFileSync(path.join(OUT, "features.json"), JSON.stringify(log, null, 1));
  console.log(JSON.stringify(log, null, 1));
})().catch((e) => { console.error("FEATURES FAILED:", e.message); process.exit(1); });
