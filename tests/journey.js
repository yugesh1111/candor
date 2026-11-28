// Judge journey: the full Factory Twin experience in a real browser, checking content, not just "no errors".
// Usage: server running (default http://localhost:8011), then: node tests/journey.js [outdir]
const { chromium } = require("playwright");
// When testing a remote URL from behind an HTTPS proxy (e.g. a sandbox), route the browser through it.
const PROXY = /localhost|127\.0\.0\.1/.test(process.env.CANDOR_URL || "localhost") || !process.env.HTTPS_PROXY ? undefined : { server: process.env.HTTPS_PROXY };
const B = process.env.CANDOR_URL || "http://localhost:8011";
const OUT = process.argv[2] || null;
const fails = [], notes = [];
const ok = (cond, msg) => { (cond ? notes : fails).push((cond ? "PASS " : "FAIL ") + msg); };
const api = async (ctx, path, method = "GET") => (await (method === "GET" ? ctx.request.get(B + path) : ctx.request.post(B + path))).json();

(async () => {
  const br = await chromium.launch({ proxy: PROXY, args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] });
  const errs = [];
  const watch = (p, tag) => {
    p.on("pageerror", (e) => errs.push(`${tag} pageerror ${e.message}`));
    p.on("console", (m) => m.type() === "error" && !/401|gsi|accounts\.google|TUNNEL|fonts\.g|ERR_CONNECTION|net::/.test(m.text()) && errs.push(`${tag} console ${m.text()}`));
    p.on("response", (r) => r.status() >= 500 && errs.push(`${tag} ${r.status()} ${r.url()}`));
  };
  const shot = async (p, n, full = true) => OUT && p.screenshot({ path: `${OUT}/${n}.png`, fullPage: full });
  const ctx = await br.newContext({ viewport: { width: 1440, height: 1000 } });
  const p = await ctx.newPage(); watch(p, "twin");

  // ---------------------------------------------------------------- A. clean shift, determinism
  await api(ctx, "/api/twin/reset", "POST");
  const ev1 = (await api(ctx, "/api/twin/events")).map((e) => e.hash);
  await api(ctx, "/api/twin/reset", "POST");
  const ev2 = (await api(ctx, "/api/twin/events")).map((e) => e.hash);
  ok(ev1.length > 100 && JSON.stringify(ev1) === JSON.stringify(ev2), `deterministic shift: ${ev1.length} events, identical hashes after reset`);
  const st = await api(ctx, "/api/twin/state");
  ok(st.batches.length === 3 && st.batches.every((b) => b.status === "evidence checked"), "3 batches, all 'evidence checked' on a clean shift");
  ok(st.evaluation.cases.length === 14 && Math.abs(st.evaluation.median_spearman - 0.893) < 0.01, `evaluation: 14 cases, median ρ ${st.evaluation.median_spearman}`);
  const b48 = st.batches.find((b) => b.batch === "B-0248"), b49 = st.batches.find((b) => b.batch === "B-0249");
  const up = (b49.kwh / b49.good) / (b48.kwh / b48.good) - 1;
  ok(up > 0.5 && up < 0.65, `worn-tool batch uses ${(up * 100).toFixed(0)}% more energy per good unit (expected ~57%)`);
  ok(b48.scrap === 4 && b49.scrap === 19, "scrap 4 → 19");

  // ---------------------------------------------------------------- B. home page renders and plays
  await p.goto(B + "/"); await p.waitForTimeout(1500);
  ok((await p.title()).includes("Factory Twin"), "home page is the Factory Twin");
  ok((await p.locator("#prov .pill").count()) === 4, "4 provenance chips shown");
  ok((await p.locator("#btable tr").count()) === 3, "batch table lists 3 batches");
  ok((await p.locator("#evalBody .pill").count()) === 14, "evaluation shows all 14 cases (weak ones included)");
  await p.selectOption("#speed", "60"); await p.click("#play"); await p.waitForTimeout(3200);
  const midClock = await p.textContent("#clock");
  ok(midClock > "09:00" && midClock < "16:05", `playback advances (clock ${midClock})`);
  ok((await p.locator("#m-CNC-01.running").count()) === 1, "CNC-01 shown running mid-shift");
  await shot(p, "j-mid", false);
  await p.waitForFunction(() => document.getElementById("clock").textContent === "16:05", null, { timeout: 30000 });
  const evCount = await p.textContent("#evCount");
  ok(evCount.startsWith(String(ev1.length)), `all ${ev1.length} events streamed by end of shift (${evCount})`);
  ok((await p.locator("#m-CNC-01.running").count()) === 0 && (await p.locator("#m-CNC-02.running").count()) === 0, "machines idle after the shift");
  ok((await p.locator(".ev.alert").count()) === 2, "both abnormal-condition acknowledgements are in the stream");
  ok((await p.locator("#highlights .pill.warn").count()) === 2, "alerts pinned as highlights above the stream");
  ok((await p.locator(".timeline .mk.alert").count()) === 2, "two alert markers on the timeline");

  // ---------------------------------------------------------------- C. passports verify in-browser
  for (const b of ["B-0248", "B-0249", "B-0250"]) {
    const q = await ctx.newPage(); watch(q, "passport " + b);
    await q.goto(`${B}/batch/${b}`); await q.waitForTimeout(1200);
    const d = await api(ctx, `/api/twin/batches/${b}`);
    ok((await q.textContent("#claim")).trim() === String(d.attribution.per_good_unit_kg), `${b}: headline equals calculated ${d.attribution.per_good_unit_kg} kg/unit`);
    ok((await q.locator(".step.on").count()) === 2, `${b}: ladder shows Calculated + Evidence checked`);
    ok((await q.locator("#checks .chk").count()) === 10, `${b}: 10 evidence checks listed`);
    await q.click("#vbtn"); await q.waitForFunction(() => /verified|altered/.test(document.getElementById("vout").textContent), null, { timeout: 20000 });
    ok((await q.locator("#vout .pill.ok").count()) === 4 && /All \d+ records of this batch verified/.test(await q.textContent("#vout")), `${b}: browser re-verified every record (4 devices intact)`);
    await q.close();
  }

  // ---------------------------------------------------------------- D. verifier signs, then evidence changes → void
  const vctx = await br.newContext({ viewport: { width: 1200, height: 1000 } }); const v = await vctx.newPage(); watch(v, "verifier");
  await v.goto(B + "/login?next=/batch/B-0250"); await v.click("[data-role=verifier]"); await v.waitForURL(/batch\/B-0250/); await v.waitForTimeout(1200);
  await v.waitForSelector("#sign", { timeout: 20000 }).catch(() => {});
  ok(await v.isVisible("#sign"), "verifier sees 'Sign as independent verifier' on a clean batch");
  await v.click("#sign");
  await v.waitForFunction(() => document.querySelectorAll(".step.on").length === 3, null, { timeout: 20000 }).catch(() => {});
  ok((await v.locator(".step.on").count()) === 3, "after signing: ladder reaches Independently verified");
  ok(((await api(ctx, "/api/twin/state")).batches.find((x) => x.batch === "B-0250")).status === "independently verified", "API status 'independently verified'");
  const blocked = await vctx.request.post(B + "/api/twin/batches/B-0248/verify");
  ok(blocked.status() === 200, "verifier can also sign B-0248 (clean)");
  const notVerifier = await ctx.request.post(B + "/api/twin/batches/B-0249/verify");
  ok(notVerifier.status() === 401 || notVerifier.status() === 403, `anonymous user cannot sign (HTTP ${notVerifier.status()})`);

  // ---------------------------------------------------------------- E. all 7 attacks through the UI
  const expect = {
    tamper_scrap: ["B-0250", "integrity", "quarantined"], replay_sample: ["B-0250", "replay", null], sequence_gap: ["B-0250", "incidents", null],
    clock_rollback: ["B-0250", "clock", null], missing_material: ["B-0251", "material", "calculated"], energy_mismatch: ["B-0250", "energy", null],
    expired_calibration: ["B-0250", "calibration", null],
  };
  // run energy_mismatch first so the verified B-0250 shows "verification void"
  const order = ["energy_mismatch", "replay_sample", "sequence_gap", "clock_rollback", "expired_calibration", "missing_material", "tamper_scrap"];
  await p.goto(B + "/"); await p.waitForTimeout(1200);
  for (const a of order) {
    const title = (await p.textContent(`[data-a=${a}] b`)).trim();
    await p.click(`[data-a=${a}]`);
    await p.waitForFunction((t) => { const r = document.querySelector("#attackResult .result"); return r && !/Running/.test(r.textContent) && r.textContent.includes(t); }, title, { timeout: 30000 });
    const card = await p.textContent("#attackResult");
    const [batch, check, status] = expect[a];
    const audit = (await api(ctx, `/api/twin/batches/${batch}`)).audit;
    const fired = audit.checks.filter((c) => c.status !== "pass").map((c) => c.id);
    ok(fired.includes(check), `${a}: '${check}' check fired on ${batch} (fired: ${fired.join(", ")})`);
    if (status) ok(audit.status === status, `${a}: ${batch} status '${audit.status}' (expected '${status}')`);
    ok(card.includes(batch), `${a}: result card names ${batch}`);
    ok(await p.locator(`[data-a=${a}]`).isDisabled(), `${a}: button disabled after use`);
    if (a === "energy_mismatch") {
      const au = (await api(ctx, "/api/twin/batches/B-0250")).audit;
      ok(au.verifier && au.verifier.valid === false && au.status === "calculated", "verifier signature voided when new evidence arrived");
    }
  }
  await shot(p, "j-attacks");
  const st2 = await api(ctx, "/api/twin/state");
  ok(st2.batches.find((x) => x.batch === "B-0248").status === "independently verified" && st2.batches.find((x) => x.batch === "B-0249").status === "evidence checked",
    "attacks never touched B-0248 / B-0249");
  ok(st2.batches.find((x) => x.batch === "B-0250").status === "quarantined", "B-0250 quarantined after tampering");
  ok((await p.locator("#btable").textContent()).includes("withheld"), "batch table shows the tampered claim as 'withheld'");
  const inc = (await api(ctx, "/api/twin/events")).filter((e) => e.device === "twin-auditor");
  ok(inc.length >= 1, "auditor wrote a signed incident for the rejected submission");

  // tampered passport
  const t = await ctx.newPage(); watch(t, "passport tampered");
  await t.goto(B + "/batch/B-0250"); await t.waitForTimeout(1200);
  ok((await t.textContent("#claim")).trim() === "Withheld", "B-0250 passport withholds the claim");
  ok((await t.locator(".step.q").count()) === 1, "B-0250 ladder shows Quarantined");
  await t.click("#vbtn"); await t.waitForFunction(() => /verified|altered/.test(document.getElementById("vout").textContent), null, { timeout: 20000 });
  const vt = await t.textContent("#vout");
  ok(/altered after signing/.test(vt) && /this batch/.test(vt), "buyer's browser names the altered record as part of this batch");
  await shot(t, "j-tampered");
  const t2 = await ctx.newPage(); await t2.goto(B + "/batch/B-0248"); await t2.waitForTimeout(1000); await t2.click("#vbtn");
  await t2.waitForFunction(() => /verified|altered/.test(document.getElementById("vout").textContent), null, { timeout: 20000 });
  ok(/All \d+ records of this batch verified/.test(await t2.textContent("#vout")) && (await t2.locator("#vout .pill.warn").count()) === 1,
    "B-0248 still verifies; the shared terminal's altered record is reported as 'elsewhere'");
  const b51 = await ctx.newPage(); await b51.goto(B + "/batch/B-0251"); await b51.waitForTimeout(1000);
  ok((await b51.textContent("#calc")).includes("missing"), "B-0251 passport shows material as missing");
  await t.close(); await t2.close(); await b51.close();

  // ---------------------------------------------------------------- F. reset restores the clean demo
  await p.click("#reset"); await p.waitForTimeout(2500);
  const st3 = await api(ctx, "/api/twin/state");
  ok(st3.batches.length === 3 && st3.batches.every((b) => b.status === "evidence checked"), "Reset shift restores 3 clean batches");
  ok((await p.locator("[data-a]:disabled").count()) === 0, "attack buttons re-enabled after reset");
  ok(JSON.stringify((await api(ctx, "/api/twin/events")).map((e) => e.hash)) === JSON.stringify(ev1), "reset reproduces the exact same signed shift");

  // ---------------------------------------------------------------- G. phone width + dark mode
  const m = await br.newContext({ viewport: { width: 390, height: 844 } }); const mp = await m.newPage(); watch(mp, "mobile");
  for (const u of ["/", "/batch/B-0248"]) {
    await mp.goto(B + u); await mp.waitForTimeout(1500);
    const sw = await mp.evaluate(() => document.documentElement.scrollWidth);
    ok(sw <= 392, `phone width ${u}: no sideways scroll (${sw}px)`);
  }
  await shot(mp, "j-mobile");
  const dk = await br.newContext({ viewport: { width: 1440, height: 1000 }, colorScheme: "dark" }); const dp = await dk.newPage(); watch(dp, "dark");
  await dp.goto(B + "/"); await dp.waitForTimeout(1500); await shot(dp, "j-dark", false);
  const bg = await dp.evaluate(() => getComputedStyle(document.body).backgroundColor);
  ok(bg !== "rgb(244, 243, 239)", `dark mode applies (body ${bg})`);

  // ---------------------------------------------------------------- H. every route answers
  for (const u of ["/", "/factory", "/floor", "/login", "/sensor", "/watch", "/settings", "/bank", "/cluster", "/tags", "/batch/B-0248", "/passport/cnc-07", "/verify/x",
    "/api/health", "/api/twin/state", "/api/twin/events", "/api/twin/traces", "/api/config", "/api/spec", "/api/anchors"]) {
    const r = await ctx.request.get(B + u); ok(r.status() < 400, `GET ${u} → ${r.status()}`);
  }
  const head = await ctx.request.head(B + "/"); ok(head.status() === 200, `HEAD / → ${head.status()} (host health probe)`);
  ok((await ctx.request.get(B + "/api/twin/batches/NOPE")).status() === 404, "unknown batch → 404");
  ok((await ctx.request.post(B + "/api/twin/attack/nope")).status() === 404, "unknown attack → 404");

  await api(ctx, "/api/twin/reset", "POST");
  ok(errs.length === 0, "no page errors, console errors or 5xx responses" + (errs.length ? ":\n    " + errs.join("\n    ") : ""));
  console.log(notes.concat(fails).join("\n"));
  console.log(`\n${notes.length} passed, ${fails.length} failed`);
  await br.close(); process.exit(fails.length ? 1 : 0);
})().catch((e) => { console.error("JOURNEY CRASHED:", e.message); console.log(notes.concat(fails).join("\n")); process.exit(2); });
