// Browser smoke test: every page, every role, every dashboard tab. Fails on any 5xx, page error or console error.
// Usage: start the server on :8011 (CANDOR_OTS=0 uvicorn server.app:app --port 8011), then: node tests/smoke.js [outdir]
const { chromium } = require("playwright");
const B = process.env.CANDOR_URL || "http://localhost:8011";
const OUT = process.argv[2] || null;
(async () => {
  const b = await chromium.launch({ args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] });
  const errs = [];
  const watch = (p, tag) => {
    p.on("pageerror", (e) => errs.push(`${tag} pageerror ${e.message}`));
    p.on("console", (m) => m.type() === "error" && !/401|gsi|accounts\.google|TUNNEL|fonts\.g/.test(m.text()) && errs.push(`${tag} console ${m.text()}`));
    p.on("response", (r) => r.status() >= 500 && errs.push(`${tag} ${r.status()} ${r.url()}`));
  };
  const shot = async (p, name, full = true) => OUT && p.screenshot({ path: `${OUT}/${name}.png`, fullPage: full });
  const ctx = await b.newContext({ viewport: { width: 1440, height: 1000 }, permissions: ["microphone"] });
  const p = await ctx.newPage(); watch(p, "owner");
  await p.goto(B + "/login"); await p.click("[data-role=owner]"); await p.waitForURL(B + "/"); await p.waitForTimeout(3000);
  await p.fill("#q", "why so much idling?"); await p.click("#askb"); await p.waitForTimeout(600);
  await shot(p, "overview", false);
  for (const t of ["agents", "carbon", "money", "integrity", "decisions"]) { await p.click(`[data-t=${t}]`); await p.waitForTimeout(1200); await shot(p, "tab-" + t); }
  await p.click("[data-t=carbon]"); await p.click("#issue"); await p.waitForTimeout(2500);
  const certUrl = await p.locator("#cert a").first().getAttribute("href");
  await p.click("[data-t=decisions]"); await p.waitForTimeout(800);
  const ok = p.locator("[data-ok]").first(); if (await ok.count()) { await ok.click(); await p.waitForTimeout(800); }
  await p.click("#seal"); await p.waitForTimeout(800);
  for (const u of ["/cluster", "/settings", "/tags", "/watch", "/passport/cnc-07", certUrl.replace(/^https?:\/\/[^/]+/, "")]) {
    const q = await ctx.newPage(); watch(q, u); await q.goto(B + u); await q.waitForTimeout(u.startsWith("/verify") ? 5000 : 2500);
    if (u.startsWith("/verify")) { const bad = await q.locator(".check.bad").count(); if (bad) errs.push(`verify: ${bad} failed checks`); }
    await shot(q, u.split("/")[1] || "x"); await q.close();
  }
  const s = await ctx.newPage(); watch(s, "sensor");
  await s.goto(B + "/sensor"); await s.fill("#devid", "phone-smoke"); await s.click("#go");
  await s.waitForTimeout(27000); await s.click("#part"); await s.waitForTimeout(6000);
  const seq = +(await s.textContent("#seq")); if (!(seq >= 1)) errs.push("sensor signed no records");
  await shot(s, "sensor");
  for (const role of ["operator", "bank"]) {
    const c2 = await b.newContext({ viewport: { width: 1300, height: 1000 } }); const q = await c2.newPage(); watch(q, role);
    await q.goto(B + "/login"); await q.click(`[data-role=${role}]`); await q.waitForTimeout(3000); await shot(q, role);
    if (role === "bank" && !q.url().endsWith("/bank")) errs.push("bank not routed to /bank");
    await c2.close();
  }
  console.log(errs.length ? "SMOKE FAILED\n" + errs.join("\n") : `SMOKE OK (sensor signed ${seq} records)`);
  await b.close(); process.exit(errs.length ? 1 : 0);
})();
