// Small shared helpers for the wave-7 pages (Supplier Room, Machine Doctor, Camera, Who benefits).
export const $ = (id) => document.getElementById(id);
export const j = async (u, o) => { const r = await fetch(u, o); const d = await r.json(); if (!r.ok) throw new Error(d.detail || d.error || r.status); return d; };
export const post = (u, body) => j(u, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
export const inr = (x) => x == null ? "–" : "₹" + Math.round(x).toLocaleString("en-IN");
export const lakh = (x) => x >= 1e7 ? `₹${(x / 1e7).toFixed(2)} cr` : x >= 1e5 ? `₹${(x / 1e5).toFixed(1)} L` : inr(x);
export const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
export const tone = (pct, warn = 70, bad = 90) => pct >= bad ? "bad" : pct >= warn ? "warn" : "ok";
export const gradeTone = (g) => ({ A: "ok", B: "ok", C: "warn", D: "bad", E: "bad" }[g] || "");
export const short = (h) => h ? h.slice(0, 10) + "…" : "";

// A score ring: value 0–100, label in the middle.
export function ring(value, { size = 168, stroke = 12, label = "", sub = "", toneName = "acc" } = {}) {
  const r = (size - stroke) / 2, c = 2 * Math.PI * r, off = c * (1 - Math.max(0, Math.min(100, value)) / 100);
  const col = { ok: "var(--ok)", warn: "var(--warn)", bad: "var(--bad)", acc: "var(--accent)" }[toneName];
  return `<svg class="ring" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" role="img" aria-label="${esc(label)} ${value}">
    <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="var(--line)" stroke-width="${stroke}"/>
    <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${col}" stroke-width="${stroke}" stroke-linecap="round"
      stroke-dasharray="${c}" stroke-dashoffset="${off}" transform="rotate(-90 ${size / 2} ${size / 2})" style="transition:stroke-dashoffset .9s cubic-bezier(.2,.8,.2,1)"/>
    <text x="50%" y="${sub ? "46%" : "52%"}" text-anchor="middle" dominant-baseline="middle" class="ring-v">${esc(label)}</text>
    ${sub ? `<text x="50%" y="66%" text-anchor="middle" class="ring-s">${esc(sub)}</text>` : ""}</svg>`;
}

// Draw a ring once, then animate it: from empty on first paint, from its previous value on later updates.
export function setRing(el, value, opts = {}) {
  const old = el.querySelector("svg");
  if (!old) {
    el.innerHTML = ring(value, opts);
    const arc = el.querySelectorAll("circle")[1], c = +arc.getAttribute("stroke-dasharray"), off = arc.getAttribute("stroke-dashoffset");
    arc.style.strokeDashoffset = c; requestAnimationFrame(() => requestAnimationFrame(() => (arc.style.strokeDashoffset = off)));
    const t = el.querySelector(".ring-v"), to = +value; let k = 0;
    if (!isNaN(to)) { const step = () => { k = Math.min(1, k + 0.035); t.textContent = Math.round(to * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(step); }; requestAnimationFrame(step); }
    return;
  }
  const tmp = document.createElement("div"); tmp.innerHTML = ring(value, opts);
  const arcNew = tmp.querySelectorAll("circle")[1], arc = old.querySelectorAll("circle")[1];
  arc.setAttribute("stroke", arcNew.getAttribute("stroke")); arc.style.strokeDashoffset = arcNew.getAttribute("stroke-dashoffset");
  old.querySelector(".ring-v").textContent = opts.label ?? value;
}

// A horizontal meter: points of max, coloured by share.
export function meter(points, max, t) {
  const pct = Math.max(0, Math.min(100, 100 * points / max));
  const k = t || (pct >= 70 ? "ok" : pct >= 45 ? "warn" : "bad");
  return `<div class="hbar"><span class="${k}" style="width:${pct}%"></span></div>`;
}

export function header(active) {
  const L = [["/factory", "Factory Twin"], ["/doctor", "Machine Doctor"], ["/buyer", "Supplier Room"], ["/camera", "Camera"], ["/impact", "Who benefits"], ["/login", "Sign in"]];
  return `<header class="top"><div class="wrap" style="max-width:1320px"><a href="/factory" class="brand">Candor<i>.</i></a>
    <span class="crumb">Indore Components <span class="muted">(fictional)</span></span>
    <nav class="links">${L.map(([h, t]) => `<a href="${h}" class="${h === active ? "on" : ""}">${t}</a>`).join("")}</nav></div></header>`;
}

// Candor Mini chat box. el: container, chips: suggested questions.
export function miniBox(el, chips) {
  el.innerHTML = `<div class="mini-chips">${chips.map((c) => `<button class="ghost chip">${esc(c)}</button>`).join("")}</div>
    <form class="mini-form"><input aria-label="Ask Candor Mini" placeholder="Ask in English, Hindi or Hinglish…"><button class="primary">Ask</button></form>
    <div class="mini-out"></div>`;
  const out = el.querySelector(".mini-out"), inp = el.querySelector("input");
  const ask = async (q) => {
    inp.value = q; out.innerHTML = `<div class="muted small">Candor Mini is reading the signed record…</div>`;
    try {
      const a = await post("/api/mini/ask", { q });
      out.innerHTML = `<div class="mini-a fade"><div class="row" style="gap:6px;margin-bottom:6px"><span class="pill acc">${esc(a.intent.replace("_", " "))}</span>
        <span class="pill">confidence ${Math.round(a.confidence * 100)}%</span>${a.slots && a.slots.machine ? `<span class="pill">${a.slots.machine}</span>` : ""}</div>
        <div>${esc(a.answer)}</div>${a.cites && a.cites.length ? `<div class="cite">records ${a.cites.map(short).join(" · ")}</div>` : ""}</div>`;
    } catch (e) { out.innerHTML = `<div class="small" style="color:var(--bad)">${esc(e.message)}</div>`; }
  };
  el.querySelectorAll(".chip").forEach((b) => (b.onclick = () => ask(b.textContent)));
  el.querySelector("form").onsubmit = (e) => { e.preventDefault(); if (inp.value.trim()) ask(inp.value.trim()); };
  return ask;
}

export const CSS = `
  .wrapx { max-width: 1320px; margin: 0 auto; padding: 0 20px 60px; }
  .hero7 { display: flex; justify-content: space-between; align-items: center; gap: 24px; flex-wrap: wrap; margin: 26px 0 18px; }
  .hero7 h1 { font-size: 34px; letter-spacing: -.02em; margin: 0; }
  .hero7 .kick { font-size: 11px; letter-spacing: .12em; text-transform: uppercase; color: var(--accent-ink); font-weight: 600; }
  .grid7 { display: grid; gap: 14px; grid-template-columns: repeat(12, minmax(0, 1fr)); margin-bottom: 14px; }
  .s4 { grid-column: span 4; } .s5 { grid-column: span 5; } .s6 { grid-column: span 6; } .s7 { grid-column: span 7; } .s8 { grid-column: span 8; } .s12 { grid-column: span 12; } .s3 { grid-column: span 3; }
  @media (max-width: 1080px) { .s3, .s4, .s5, .s6, .s7, .s8 { grid-column: span 12; } }
  .panel { min-width: 0; }
  .ptitle { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin-bottom: 12px; }
  .ptitle h3 { margin: 0 !important; }
  .ring .ring-v { font: 600 34px "Geist Mono", monospace; fill: var(--ink); letter-spacing: -.03em; }
  .ring .ring-s { font: 500 11px Geist, sans-serif; fill: var(--muted); letter-spacing: .08em; text-transform: uppercase; }
  .hbar { height: 8px; border-radius: 4px; background: var(--line-2); overflow: hidden; }
  .hbar span { display: block; height: 100%; border-radius: 4px; transition: width .8s cubic-bezier(.2,.8,.2,1); }
  .hbar .ok { background: var(--ok); } .hbar .warn { background: var(--warn); } .hbar .bad { background: var(--bad); } .hbar .acc { background: var(--accent); }
  .kv { display: grid; grid-template-columns: 1fr auto; gap: 6px 14px; font-size: 13px; }
  .kv .k { color: var(--muted); }
  .big { font: 600 30px "Geist Mono", monospace; letter-spacing: -.03em; }
  .mid { font: 600 20px "Geist Mono", monospace; letter-spacing: -.02em; }
  .tag { font-size: 10px; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); border: 1px solid var(--line); border-radius: 4px; padding: 0 5px; }
  .tag.m { color: var(--ok); border-color: color-mix(in srgb, var(--ok) 35%, transparent); }
  .tag.d { color: var(--warn); border-color: color-mix(in srgb, var(--warn) 35%, transparent); }
  .mini-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
  .mini-chips .chip { border: 1px solid var(--line); font-size: 12px; padding: 4px 10px; color: var(--ink-2); }
  .mini-form { display: flex; gap: 8px; } .mini-form input { flex: 1; }
  .mini-out { margin-top: 12px; } .mini-a { background: var(--raised); border: 1px solid var(--line); border-radius: 8px; padding: 12px 14px; font-size: 14px; line-height: 1.5; }
  .cite { font: 11px "Geist Mono", monospace; color: var(--muted); margin-top: 6px; word-break: break-all; }
  .seg { display: flex; height: 14px; border-radius: 4px; overflow: hidden; background: var(--line-2); }
  .seg span { display: block; height: 100%; }
  .legend { display: flex; gap: 12px; flex-wrap: wrap; font-size: 11.5px; color: var(--muted); margin-top: 6px; }
  .legend i { display: inline-block; width: 9px; height: 9px; border-radius: 2px; margin-right: 5px; vertical-align: -1px; }
  table.t7 { width: 100%; border-collapse: collapse; font-size: 13px; }
  table.t7 th { text-align: left; font-weight: 500; color: var(--muted); font-size: 11px; letter-spacing: .06em; text-transform: uppercase; padding: 6px 8px; border-bottom: 1px solid var(--line); }
  table.t7 td { padding: 8px; border-bottom: 1px solid var(--line-2); vertical-align: top; }
  table.t7 tr.rec td { background: var(--ok-soft); }
  input, select { font: inherit; font-size: 13px; padding: 7px 10px; border: 1px solid var(--line); border-radius: 6px; background: var(--raised); color: var(--ink); }
  .note7 { font-size: 11.5px; color: var(--muted); margin-top: 10px; line-height: 1.5; }
`;
