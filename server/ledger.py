"""Candor ledger: signed, hash-chained, Merkle-anchored records.

Rules (mirrored exactly in web/js/crypto.js):
  * A device sends `body`: an exact JSON string. We never re-serialise it.
  * hash = sha256(utf8(body)) as lowercase hex.
  * sig  = Ed25519 signature over the 32 raw hash bytes, base64.
  * body contains "prev" = previous record hash of that device ("0"*64 for genesis)
    and "seq" = previous seq + 1. So the chain lives inside the signed bytes.
  * Merkle: leaf = sha256(0x00 || hash_bytes), node = sha256(0x01 || left || right),
    an odd node at the end of a level is promoted unchanged.
"""
from __future__ import annotations

import base64
import hashlib
import json
import sqlite3
import threading
import time
from dataclasses import dataclass
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

GENESIS = "0" * 64

SCHEMA = """
CREATE TABLE IF NOT EXISTS devices (
  device_id TEXT PRIMARY KEY,
  pubkey TEXT NOT NULL,            -- raw 32-byte Ed25519 key, base64
  machine TEXT NOT NULL,
  kind TEXT NOT NULL,              -- phone | edge
  meta TEXT NOT NULL DEFAULT '{}',
  created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS records (
  hash TEXT PRIMARY KEY,
  device_id TEXT NOT NULL,
  seq INTEGER NOT NULL,
  ts REAL NOT NULL,
  body TEXT NOT NULL,
  sig TEXT NOT NULL,
  received REAL NOT NULL,
  anchor_id INTEGER,
  UNIQUE(device_id, seq)
);
CREATE INDEX IF NOT EXISTS rec_dev ON records(device_id, seq);
CREATE TABLE IF NOT EXISTS anchors (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  root TEXT NOT NULL,
  size INTEGER NOT NULL,
  created REAL NOT NULL,
  prev_root TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS device_keys (      -- key history: rotation and revocation (#25)
  device_id TEXT NOT NULL,
  pubkey TEXT NOT NULL,
  from_seq INTEGER NOT NULL,
  revoked REAL,
  reason TEXT,
  PRIMARY KEY (device_id, from_seq)
);
CREATE TABLE IF NOT EXISTS certificates (
  id TEXT PRIMARY KEY,
  doc TEXT NOT NULL,
  created REAL NOT NULL
);
"""


class LedgerError(ValueError):
    pass


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def b64d(s: str) -> bytes:
    return base64.b64decode(s + "=" * (-len(s) % 4))


def verify_sig(pubkey_b64: str, hash_hex: str, sig_b64: str) -> bool:
    try:
        Ed25519PublicKey.from_public_bytes(b64d(pubkey_b64)).verify(b64d(sig_b64), bytes.fromhex(hash_hex))
        return True
    except (InvalidSignature, ValueError):
        return False


# ---------------------------------------------------------------- Merkle
def _leaf(h: str) -> bytes:
    return hashlib.sha256(b"\x00" + bytes.fromhex(h)).digest()


def _node(a: bytes, b: bytes) -> bytes:
    return hashlib.sha256(b"\x01" + a + b).digest()


def merkle_root(hashes: list[str]) -> str:
    if not hashes:
        return GENESIS
    level = [_leaf(h) for h in hashes]
    while len(level) > 1:
        nxt = []
        for i in range(0, len(level), 2):
            nxt.append(_node(level[i], level[i + 1]) if i + 1 < len(level) else level[i])
        level = nxt
    return level[0].hex()


def merkle_proof(hashes: list[str], index: int) -> list[dict[str, str]]:
    """Audit path: list of {side: 'L'|'R', hash} siblings from leaf to root."""
    level = [_leaf(h) for h in hashes]
    path = []
    i = index
    while len(level) > 1:
        sib = i ^ 1
        if sib < len(level):
            path.append({"side": "L" if sib < i else "R", "hash": level[sib].hex()})
        nxt = []
        for j in range(0, len(level), 2):
            nxt.append(_node(level[j], level[j + 1]) if j + 1 < len(level) else level[j])
        level = nxt
        i //= 2
    return path


def verify_merkle(h: str, path: list[dict[str, str]], root: str) -> bool:
    cur = _leaf(h)
    for step in path:
        sib = bytes.fromhex(step["hash"])
        cur = _node(sib, cur) if step["side"] == "L" else _node(cur, sib)
    return cur.hex() == root


# ---------------------------------------------------------------- Ledger
@dataclass
class ChainReport:
    device_id: str
    ok: bool
    count: int
    first_bad_seq: int | None
    reason: str | None


class Ledger:
    def __init__(self, path: str = "candor.db"):
        self.path = path
        self._local = threading.local()
        self.lock = threading.RLock()
        self.db.executescript(SCHEMA)
        with self.db:  # migrate databases created before key history existed
            self.db.execute("INSERT OR IGNORE INTO device_keys(device_id,pubkey,from_seq) "
                            "SELECT device_id,pubkey,1 FROM devices WHERE device_id NOT IN (SELECT device_id FROM device_keys)")

    @property
    def db(self) -> sqlite3.Connection:
        """One SQLite connection per thread (FastAPI serves sync endpoints from a thread pool)."""
        c = getattr(self._local, "conn", None)
        if c is None:
            c = sqlite3.connect(self.path, timeout=30, check_same_thread=False)
            c.row_factory = sqlite3.Row
            c.execute("PRAGMA journal_mode=WAL")
            c.execute("PRAGMA synchronous=NORMAL")
            self._local.conn = c
        return c

    # -- devices
    def register(self, device_id: str, pubkey: str, machine: str, kind: str = "phone", meta: dict | None = None):
        if len(b64d(pubkey)) != 32:
            raise LedgerError("pubkey must be a raw 32-byte Ed25519 key (base64)")
        with self.lock, self.db:
            row = self.db.execute("SELECT pubkey FROM devices WHERE device_id=?", (device_id,)).fetchone()
            if row and row["pubkey"] != pubkey:
                raise LedgerError("device already registered with a different key")
            self.db.execute(
                "INSERT INTO devices(device_id,pubkey,machine,kind,meta,created) VALUES(?,?,?,?,?,?) "
                "ON CONFLICT(device_id) DO UPDATE SET machine=excluded.machine, meta=excluded.meta",
                (device_id, pubkey, machine, kind, json.dumps(meta or {}), time.time()),
            )
            self.db.execute("INSERT OR IGNORE INTO device_keys(device_id,pubkey,from_seq) VALUES(?,?,1)", (device_id, pubkey))

    # -- key rotation & revocation (#25)
    def keys(self, device_id: str) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM device_keys WHERE device_id=? ORDER BY from_seq", (device_id,))]

    def key_at(self, device_id: str, seq: int) -> str | None:
        r = self.db.execute("SELECT pubkey FROM device_keys WHERE device_id=? AND from_seq<=? ORDER BY from_seq DESC LIMIT 1",
                            (device_id, seq)).fetchone()
        return r["pubkey"] if r else None

    def rotate(self, device_id: str, new_pubkey: str, reason: str = "rotated") -> dict:
        """Retire the current key (e.g. phone lost or replaced) and accept a new one from the next record on.
        History signed by the old key stays valid; anything the old key signs from now on is rejected."""
        if len(b64d(new_pubkey)) != 32:
            raise LedgerError("pubkey must be a raw 32-byte Ed25519 key (base64)")
        with self.lock, self.db:
            seq, _ = self.head(device_id)
            now = time.time()
            self.db.execute("UPDATE device_keys SET revoked=?, reason=? WHERE device_id=? AND revoked IS NULL", (now, reason, device_id))
            self.db.execute("INSERT OR REPLACE INTO device_keys(device_id,pubkey,from_seq) VALUES(?,?,?)", (device_id, new_pubkey, seq + 1))
            self.db.execute("UPDATE devices SET pubkey=? WHERE device_id=?", (new_pubkey, device_id))
        return {"device_id": device_id, "from_seq": seq + 1, "keys": self.keys(device_id)}

    def revoke(self, device_id: str, reason: str = "revoked") -> dict:
        """Stop accepting anything from this device until a new key is registered."""
        with self.lock, self.db:
            self.db.execute("UPDATE device_keys SET revoked=?, reason=? WHERE device_id=? AND revoked IS NULL", (time.time(), reason, device_id))
        return {"device_id": device_id, "keys": self.keys(device_id)}

    def active_key(self, device_id: str) -> str | None:
        r = self.db.execute("SELECT pubkey FROM device_keys WHERE device_id=? AND revoked IS NULL ORDER BY from_seq DESC LIMIT 1",
                            (device_id,)).fetchone()
        return r["pubkey"] if r else None

    def device(self, device_id: str) -> dict | None:
        r = self.db.execute("SELECT * FROM devices WHERE device_id=?", (device_id,)).fetchone()
        return dict(r) | {"meta": json.loads(r["meta"])} if r else None

    def devices(self) -> list[dict]:
        return [dict(r) | {"meta": json.loads(r["meta"])} for r in self.db.execute("SELECT * FROM devices ORDER BY created")]

    def head(self, device_id: str) -> tuple[int, str]:
        r = self.db.execute(
            "SELECT seq, hash FROM records WHERE device_id=? ORDER BY seq DESC LIMIT 1", (device_id,)
        ).fetchone()
        return (r["seq"], r["hash"]) if r else (0, GENESIS)

    # -- records
    def append(self, body: str, sig: str) -> dict:
        try:
            doc = json.loads(body)
        except json.JSONDecodeError as e:
            raise LedgerError(f"body is not JSON: {e}") from e
        device_id = doc.get("device")
        dev = self.device(device_id) if isinstance(device_id, str) else None
        if not dev:
            raise LedgerError("unknown device")
        h = sha256_hex(body.encode())
        key = self.active_key(device_id)
        if key is None:
            raise LedgerError("device key revoked; register a new key")
        if not verify_sig(key, h, sig):
            raise LedgerError("bad signature")
        with self.lock, self.db:
            seq, prev = self.head(device_id)
            if doc.get("seq") != seq + 1 or doc.get("prev") != prev:
                # Idempotent re-send of an already stored record (offline sync retries).
                if self.db.execute("SELECT 1 FROM records WHERE hash=?", (h,)).fetchone():
                    return {"hash": h, "seq": doc.get("seq"), "duplicate": True}
                raise LedgerError(f"chain break: expected seq {seq + 1} prev {prev[:12]}…")
            self.db.execute(
                "INSERT INTO records(hash,device_id,seq,ts,body,sig,received) VALUES(?,?,?,?,?,?,?)",
                (h, device_id, doc["seq"], float(doc.get("ts", time.time())), body, sig, time.time()),
            )
        return {"hash": h, "seq": doc["seq"]}

    def records(self, device_id: str, limit: int = 500, since_seq: int = 0) -> list[dict]:
        rows = self.db.execute(
            "SELECT * FROM (SELECT * FROM records WHERE device_id=? AND seq>? ORDER BY seq DESC LIMIT ?) ORDER BY seq",
            (device_id, since_seq, limit),
        )
        return [dict(r) for r in rows]

    def record(self, h: str) -> dict | None:
        r = self.db.execute("SELECT * FROM records WHERE hash=?", (h,)).fetchone()
        return dict(r) if r else None

    def verify_chain(self, device_id: str) -> ChainReport:
        dev = self.device(device_id)
        if not dev:
            return ChainReport(device_id, False, 0, None, "unknown device")
        prev, n = GENESIS, 0
        for r in self.db.execute("SELECT * FROM records WHERE device_id=? ORDER BY seq", (device_id,)):
            n += 1
            h = sha256_hex(r["body"].encode())
            if h != r["hash"]:
                return ChainReport(device_id, False, n, r["seq"], "record contents changed after signing")
            if not verify_sig(self.key_at(device_id, r["seq"]) or dev["pubkey"], h, r["sig"]):
                return ChainReport(device_id, False, n, r["seq"], "signature does not match")
            doc = json.loads(r["body"])
            if doc.get("prev") != prev:
                return ChainReport(device_id, False, n, r["seq"], "chain link broken")
            prev = h
        return ChainReport(device_id, True, n, None, None)

    # -- anchoring
    def anchor(self) -> dict | None:
        """Seal every not-yet-anchored record into a new Merkle root. The public Factory Twin is a resettable sandbox:
        its records (devices 'twin-*') are never sealed, so resetting it can't break another factory's anchor proofs."""
        with self.lock, self.db:
            rows = self.db.execute("SELECT hash FROM records WHERE anchor_id IS NULL AND device_id NOT LIKE 'twin-%' ORDER BY received, hash").fetchall()
            if not rows:
                return None
            hashes = [r["hash"] for r in rows]
            last = self.db.execute("SELECT root FROM anchors ORDER BY id DESC LIMIT 1").fetchone()
            root = merkle_root(hashes)
            cur = self.db.execute(
                "INSERT INTO anchors(root,size,created,prev_root) VALUES(?,?,?,?)",
                (root, len(hashes), time.time(), last["root"] if last else GENESIS),
            )
            aid = cur.lastrowid
            self.db.executemany("UPDATE records SET anchor_id=? WHERE hash=?", [(aid, h) for h in hashes])
        return self.anchor_info(aid)

    def anchor_info(self, aid: int) -> dict | None:
        r = self.db.execute("SELECT * FROM anchors WHERE id=?", (aid,)).fetchone()
        return dict(r) if r else None

    def anchors(self) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM anchors ORDER BY id DESC LIMIT 100")]

    def inclusion(self, h: str) -> dict | None:
        rec = self.record(h)
        if not rec or rec["anchor_id"] is None:
            return None
        hashes = [
            r["hash"]
            for r in self.db.execute("SELECT hash FROM records WHERE anchor_id=? ORDER BY received, hash", (rec["anchor_id"],))
        ]
        anchor = self.anchor_info(rec["anchor_id"])
        return {"hash": h, "anchor": anchor, "index": hashes.index(h), "path": merkle_proof(hashes, hashes.index(h))}

    # -- certificates
    def save_certificate(self, cert_id: str, doc: dict):
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO certificates(id,doc,created) VALUES(?,?,?)", (cert_id, json.dumps(doc), time.time()))

    def certificate(self, cert_id: str) -> dict | None:
        r = self.db.execute("SELECT doc FROM certificates WHERE id=?", (cert_id,)).fetchone()
        return json.loads(r["doc"]) if r else None

    # -- demo only: simulate an insider editing the database
    def tamper(self, device_id: str, field: str = "kwh", factor: float = 0.5) -> dict | None:
        rows = self.records(device_id, limit=50)
        if not rows:
            return None
        r = rows[len(rows) // 2]
        doc: dict[str, Any] = json.loads(r["body"])
        m = doc.setdefault("m", {})
        old = m.get(field, 0)
        m[field] = round(old * factor, 6) if isinstance(old, (int, float)) else old
        with self.lock, self.db:
            self.db.execute("UPDATE records SET body=? WHERE hash=?", (json.dumps(doc, separators=(",", ":")), r["hash"]))
        return {"seq": r["seq"], "field": field, "old": old, "new": m[field]}
