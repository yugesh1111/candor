// Records every kinetic title card in titles.html as its own 1920×1080 clip, trimmed to start when the card starts.
//   node docs/demo/record_titles.js <outdir> [card,card]
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
const OUT = process.argv[2] || ".", ONLY = (process.argv[3] || "").split(",").filter(Boolean);
const PROXY = process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY } : undefined;   // for the Google Fonts stylesheet
const FILE = "file://" + path.resolve(__dirname, "titles.html");
(async () => {
  const br = await chromium.launch({ proxy: PROXY });
  const probe = await br.newPage(); await probe.goto(FILE); await probe.waitForFunction(() => window.READY);
  const dur = await probe.evaluate(() => window.CARD_DUR); await probe.close();
  const out = {};
  for (const id of Object.keys(dur)) {
    if (ONLY.length && !ONLY.includes(id)) continue;
    const ctx = await br.newContext({ viewport: { width: 1920, height: 1080 }, recordVideo: { dir: OUT, size: { width: 1920, height: 1080 } } });
    const t0 = Date.now(); const p = await ctx.newPage();
    await p.goto(FILE + "?s=" + id); await p.waitForFunction(() => window.READY, null, { timeout: 30000 });
    const start = (Date.now() - t0) / 1000;
    await p.waitForTimeout(dur[id] * 1000 + 300);
    const v = p.video(); await ctx.close();
    const raw = await v.path(), dest = path.join(OUT, `t_${id}.mp4`);
    require("child_process").execFileSync("ffmpeg", ["-v", "error", "-y", "-ss", String(start), "-i", raw, "-t", String(dur[id]), "-vf", "fps=30,format=yuv420p",
      "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-an", dest]);
    fs.unlinkSync(raw); out[id] = { start: +start.toFixed(2), dur: dur[id] }; console.error(id, out[id]);
  }
  await br.close(); console.log(JSON.stringify(out));
})().catch((e) => { console.error("TITLES FAILED:", e.message); process.exit(1); });
