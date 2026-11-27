// Candor browser crypto. Mirrors server/ledger.py exactly:
//   hash = sha256(utf8(body)) hex; sig = Ed25519(hash bytes) base64
//   Merkle leaf = sha256(0x00||h), node = sha256(0x01||l||r), odd node promoted.
// Uses WebCrypto Ed25519 (non-extractable key: it never leaves the device).
// Falls back to @noble/ed25519 on browsers without WebCrypto Ed25519.

const enc = new TextEncoder();
export const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
export const unhex = (h) => new Uint8Array(h.match(/../g).map((x) => parseInt(x, 16)));
export const b64 = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf)));
export const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));

export async function sha256(data) {
  return new Uint8Array(await crypto.subtle.digest("SHA-256", typeof data === "string" ? enc.encode(data) : data));
}
export async function sha256hex(str) { return hex(await sha256(str)); }

let _noble = null;
async function noble() {
  if (!_noble) _noble = await import("https://cdn.jsdelivr.net/npm/@noble/ed25519@2.1.0/+esm");
  return _noble;
}
let _native = null;
export async function hasNativeEd25519() {
  if (_native !== null) return _native;
  try { await crypto.subtle.generateKey({ name: "Ed25519" }, false, ["sign", "verify"]); _native = true; }
  catch { _native = false; }
  return _native;
}

// ---------------------------------------------------------------- key storage (IndexedDB)
function idb() {
  return new Promise((res, rej) => {
    const r = indexedDB.open("candor", 1);
    r.onupgradeneeded = () => { r.result.createObjectStore("kv"); };
    r.onsuccess = () => res(r.result);
    r.onerror = () => rej(r.error);
  });
}
export async function kvGet(k) {
  const db = await idb();
  return new Promise((res, rej) => { const t = db.transaction("kv").objectStore("kv").get(k); t.onsuccess = () => res(t.result); t.onerror = () => rej(t.error); });
}
export async function kvSet(k, v) {
  const db = await idb();
  return new Promise((res, rej) => { const t = db.transaction("kv", "readwrite").objectStore("kv").put(v, k); t.onsuccess = () => res(); t.onerror = () => rej(t.error); });
}

// Returns {pub: base64 raw 32 bytes, sign(hashBytes) -> base64 sig, kind}
export async function deviceKey(deviceId) {
  let stored = await kvGet("key:" + deviceId);
  if (!stored) {
    if (await hasNativeEd25519()) {
      const kp = await crypto.subtle.generateKey({ name: "Ed25519" }, false, ["sign", "verify"]);
      const pub = b64(await crypto.subtle.exportKey("raw", kp.publicKey));
      stored = { kind: "webcrypto", priv: kp.privateKey, pub };
    } else {
      const ed = await noble();
      const priv = ed.utils.randomPrivateKey();
      stored = { kind: "noble", privRaw: priv, pub: b64(await ed.getPublicKeyAsync(priv)) };
    }
    await kvSet("key:" + deviceId, stored);
  }
  return {
    pub: stored.pub,
    kind: stored.kind,
    async sign(hashBytes) {
      if (stored.kind === "webcrypto") return b64(await crypto.subtle.sign({ name: "Ed25519" }, stored.priv, hashBytes));
      const ed = await noble();
      return b64(await ed.signAsync(hashBytes, stored.privRaw));
    },
  };
}

export async function verifySig(pubB64, hashHex, sigB64) {
  const pub = unb64(pubB64), sig = unb64(sigB64), msg = unhex(hashHex);
  if (await hasNativeEd25519()) {
    try {
      const k = await crypto.subtle.importKey("raw", pub, { name: "Ed25519" }, false, ["verify"]);
      return await crypto.subtle.verify({ name: "Ed25519" }, k, sig, msg);
    } catch { return false; }
  }
  const ed = await noble();
  try { return await ed.verifyAsync(sig, msg, pub); } catch { return false; }
}

// ---------------------------------------------------------------- Merkle
async function leaf(h) { const b = new Uint8Array(33); b[0] = 0; b.set(unhex(h), 1); return sha256(b); }
async function node(a, c) { const b = new Uint8Array(65); b[0] = 1; b.set(a, 1); b.set(c, 33); return sha256(b); }
export async function verifyMerkle(h, path, root) {
  let cur = await leaf(h);
  for (const s of path) cur = s.side === "L" ? await node(unhex(s.hash), cur) : await node(cur, unhex(s.hash));
  return hex(cur) === root;
}

// ---------------------------------------------------------------- record building
export async function makeRecord(key, deviceId, seq, prev, m, ts = Date.now() / 1000) {
  const body = JSON.stringify({ v: 1, device: deviceId, seq, prev, ts: Math.round(ts * 1000) / 1000, m });
  const h = await sha256(body);
  return { body, sig: await key.sign(h), hash: hex(h) };
}

// Verify a whole chain of records {body, sig, hash} for one device key. Returns {ok, count, badSeq, reason}
export async function verifyChain(pub, records, startPrev = null) {
  let prev = startPrev;
  let n = 0;
  for (const r of records) {
    n++;
    const h = await sha256hex(r.body);
    const d = JSON.parse(r.body);
    if (h !== r.hash) return { ok: false, count: n, badSeq: d.seq, reason: "record contents changed after signing" };
    if (!(await verifySig(pub, h, r.sig))) return { ok: false, count: n, badSeq: d.seq, reason: "signature does not match the machine's key" };
    if (prev !== null && d.prev !== prev) return { ok: false, count: n, badSeq: d.seq, reason: "chain link broken" };
    prev = h;
  }
  return { ok: true, count: n };
}
