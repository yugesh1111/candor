// Browser smoke test: every page, every role, every dashboard tab. Fails on any 5xx, page error or console error.
// Usage: start the server on :8011 (CANDOR_OTS=0 uvicorn server.app:app --port 8011), then: node tests/smoke.js [outdir]
const { chromium } = require("playwright");
// When testing a remote URL from behind an HTTPS proxy (e.g. a sandbox), route the browser through it.
const PROXY = /localhost|127\.0\.0\.1/.test(process.env.CANDOR_URL || "localhost") || !process.env.HTTPS_PROXY ? undefined : { server: process.env.HTTPS_PROXY };
const B = process.env.CANDOR_URL || "http://localhost:8011";
const OUT = process.argv[2] || null;
(async () => {
  const b = await chromium.launch({ proxy: PROXY, args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] });
  const errs = [];
  const watch = (p, tag) => {
    p.on("pageerror", (e) => errs.push(`${tag} pageerror ${e.message}`));
    p.on("console", (m) => m.type() === "error" && !/401|gsi|accounts\.google|TUNNEL|fonts\.g/.test(m.text()) && errs.push(`${tag} console ${m.text()}`));
    p.on("response", (r) => r.status() >= 500 && errs.push(`${tag} ${r.status()} ${r.url()}`));
  };
  const shot = async (p, name, full = true) => OUT && p.screenshot({ path: `${OUT}/${name}.png`, fullPage: full });
  const ctx = await b.newContext({ viewport: { width: 1440, height: 1000 }, permissions: ["microphone"] });
  const p = await ctx.newPage(); watch(p, "owner");
  await p.goto(B + "/login"); await p.click("[data-role=owner]"); await p.waitForURL(B + "/floor"); await p.waitForTimeout(3000);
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
  // Factory Twin: play, attack, passports (public, no sign-in)
  const tw = await ctx.newPage(); watch(tw, "twin");
  await tw.request.post(B + "/api/twin/reset");
  await tw.goto(B + "/factory"); await tw.waitForTimeout(1500);
  await tw.selectOption("#speed", "60"); await tw.click("#play"); await tw.waitForTimeout(1500); await tw.click("#skip");
  await shot(tw, "twin-play", false);
  for (const a of ["tamper_scrap", "missing_material", "energy_mismatch"]) { await tw.click(`[data-a=${a}]`); await tw.waitForTimeout(900); }
  await shot(tw, "twin-attacks");
  const st = await (await tw.request.get(B + "/api/twin/state")).json();
  const want = { "B-0248": "evidence checked", "B-0249": "evidence checked", "B-0250": "quarantined", "B-0251": "calculated" };
  for (const b of st.batches) if (want[b.batch] && want[b.batch] !== b.status) errs.push(`twin: ${b.batch} is ${b.status}, expected ${want[b.batch]}`);
  for (const b of ["B-0248", "B-0250"]) {
    await tw.goto(B + "/batch/" + b); await tw.waitForTimeout(1200); await tw.click("#vbtn"); await tw.waitForTimeout(2500);
    const altered = await tw.locator("#vout .pill.bad").count();   // "altered" = a record of THIS batch failed
    if ((b === "B-0250") !== (altered > 0)) errs.push(`passport ${b}: in-browser verification ${altered ? "found" : "missed"} alterations`);
    await shot(tw, "passport-" + b);
  }
  await tw.request.post(B + "/api/twin/reset");
  await tw.close();

  // Wave 7: Supplier Room, Machine Doctor, camera witness and Who benefits, in light and dark themes
  for (const scheme of ["light", "dark"]) {
    const c7 = await b.newContext({ viewport: { width: 1440, height: 1000 }, colorScheme: scheme });
    for (const [u, ready] of [["/buyer", "#ring svg"], ["/doctor", "#machineSvg svg"], ["/camera?demo=1", "#demoBtn"], ["/impact", "#map svg"]]) {
      const q = await c7.newPage(); watch(q, `${u} ${scheme}`); await q.goto(B + u);
      await q.waitForSelector(ready, { timeout: 60000 }).catch(() => errs.push(`${u} (${scheme}): ${ready} never rendered`));
      if (u === "/buyer" && scheme === "light") {
        const v = +(await q.textContent("#ring .ring-v")); if (!(v > 0 && v <= 100)) errs.push(`buyer: credibility ${v}`);
        await q.fill("#mini input", "Will NF-2612 be late?"); await q.click("#mini form button");
        await q.waitForSelector("#mini .mini-a", { timeout: 30000 }).catch(() => errs.push("buyer: Candor Mini gave no answer"));
      }
      await q.waitForTimeout(1500); await shot(q, `w7${u.split("?")[0].replace("/", "-")}-${scheme}`, false); await q.close();
    }
    await c7.close();
  }

  const s = await ctx.newPage(); watch(s, "sensor");
  await s.goto(B + "/sensor"); await s.fill("#devid", "phone-smoke-" + Date.now().toString(36)); await s.click("#go");
  await s.waitForSelector("#live:not(.hidden)", { timeout: 60000 }); await s.click("#part"); await s.waitForTimeout(6000);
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
