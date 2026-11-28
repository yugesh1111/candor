"""Accounts: Sign in with Google, factories, roles.

Roles
  owner     runs the factory: sees everything, issues certificates, approves agent actions
  operator  on the floor: registers phone sensors, sees alerts, voice briefings
  bank      lender with consent: read-only green-loan view of the factories that shared with it
Buyers never need an account: certificate verification is public by design.

Google: the browser gets an ID token from Google Identity Services and posts it here. We verify it
with Google (signature, audience == GOOGLE_CLIENT_ID, verified email) and set a signed session cookie.
Demo login (CANDOR_DEMO_LOGIN=1, default) lets judges in without a Google account.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

import httpx
from fastapi import HTTPException, Request, Response

COOKIE = "candor_session"
ROLES = ("owner", "operator", "bank", "verifier")
DEMO = os.environ.get("CANDOR_DEMO_LOGIN", "1") == "1"
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")

SCHEMA = """
CREATE TABLE IF NOT EXISTS factories (id TEXT PRIMARY KEY, name TEXT NOT NULL, city TEXT NOT NULL, created REAL NOT NULL,
  invite TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS users (email TEXT PRIMARY KEY, name TEXT, picture TEXT, role TEXT NOT NULL,
  factory_id TEXT, provider TEXT NOT NULL, created REAL NOT NULL, last_login REAL);
CREATE TABLE IF NOT EXISTS consents (id INTEGER PRIMARY KEY AUTOINCREMENT, factory_id TEXT NOT NULL, grantee TEXT NOT NULL,
  scope TEXT NOT NULL, created REAL NOT NULL, revoked REAL);
"""


def _secret(data_dir: Path) -> bytes:
    env = os.environ.get("CANDOR_SESSION_SECRET")
    if env:
        return env.encode()
    p = data_dir / "session.secret"
    if not p.exists():
        p.write_bytes(secrets.token_bytes(32))
    return p.read_bytes()


class Auth:
    def __init__(self, ledger, data_dir: Path):
        self.ledger = ledger
        self.key = _secret(data_dir)
        ledger.db.executescript(SCHEMA)

    # ---------------------------------------------------------- cookies
    def _sign(self, payload: dict) -> str:
        raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode()
        mac = hmac.new(self.key, raw.encode(), hashlib.sha256).hexdigest()
        return f"{raw}.{mac}"

    def _unsign(self, token: str) -> dict | None:
        try:
            raw, mac = token.rsplit(".", 1)
            if not hmac.compare_digest(mac, hmac.new(self.key, raw.encode(), hashlib.sha256).hexdigest()):
                return None
            d = json.loads(base64.urlsafe_b64decode(raw))
            return d if d.get("exp", 0) > time.time() else None
        except Exception:
            return None

    def set_session(self, resp: Response, email: str, secure: bool):
        resp.set_cookie(COOKIE, self._sign({"email": email, "exp": time.time() + 14 * 86400}),
                        httponly=True, samesite="lax", secure=secure, max_age=14 * 86400)

    # ---------------------------------------------------------- users
    def user(self, email: str) -> dict | None:
        r = self.ledger.db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if not r:
            return None
        u = dict(r)
        f = self.factory(u["factory_id"]) if u["factory_id"] else None
        u["factory"] = f
        return u

    def current(self, request: Request) -> dict | None:
        tok = request.cookies.get(COOKIE)
        d = self._unsign(tok) if tok else None
        return self.user(d["email"]) if d else None

    def require(self, request: Request, *roles: str) -> dict:
        u = self.current(request)
        if not u:
            raise HTTPException(401, "sign in required")
        if roles and u["role"] not in roles:
            raise HTTPException(403, f"needs role: {', '.join(roles)}")
        return u

    def upsert(self, email: str, name: str, picture: str, provider: str) -> dict:
        with self.ledger.lock, self.ledger.db:
            self.ledger.db.execute(
                "INSERT INTO users(email,name,picture,role,factory_id,provider,created,last_login) VALUES(?,?,?,?,?,?,?,?) "
                "ON CONFLICT(email) DO UPDATE SET name=excluded.name, picture=excluded.picture, last_login=excluded.last_login",
                (email, name, picture, "owner", None, provider, time.time(), time.time()))
        return self.user(email)

    def set_role(self, email: str, role: str, factory_id: str | None):
        if role not in ROLES:
            raise HTTPException(400, "unknown role")
        with self.ledger.lock, self.ledger.db:
            self.ledger.db.execute("UPDATE users SET role=?, factory_id=? WHERE email=?", (role, factory_id, email))

    # ---------------------------------------------------------- factories
    def factory(self, fid: str) -> dict | None:
        r = self.ledger.db.execute("SELECT * FROM factories WHERE id=?", (fid,)).fetchone()
        return dict(r) if r else None

    def create_factory(self, name: str, city: str, fid: str | None = None) -> dict:
        fid = fid or secrets.token_hex(4)
        with self.ledger.lock, self.ledger.db:
            self.ledger.db.execute("INSERT OR IGNORE INTO factories(id,name,city,created,invite) VALUES(?,?,?,?,?)",
                                   (fid, name, city, time.time(), secrets.token_hex(3).upper()))
        return self.factory(fid)

    def by_invite(self, code: str) -> dict | None:
        r = self.ledger.db.execute("SELECT * FROM factories WHERE invite=?", (code.strip().upper(),)).fetchone()
        return dict(r) if r else None

    # ---------------------------------------------------------- consent (bank access)
    def grant(self, factory_id: str, grantee: str, scope: str = "green_loan"):
        with self.ledger.lock, self.ledger.db:
            self.ledger.db.execute("INSERT INTO consents(factory_id,grantee,scope,created) VALUES(?,?,?,?)",
                                   (factory_id, grantee.lower(), scope, time.time()))

    def revoke(self, consent_id: int, factory_id: str):
        with self.ledger.lock, self.ledger.db:
            self.ledger.db.execute("UPDATE consents SET revoked=? WHERE id=? AND factory_id=?", (time.time(), consent_id, factory_id))

    def consents(self, factory_id: str) -> list[dict]:
        return [dict(r) for r in self.ledger.db.execute("SELECT * FROM consents WHERE factory_id=? ORDER BY id DESC", (factory_id,))]

    def shared_with(self, email: str) -> list[str]:
        return [r["factory_id"] for r in self.ledger.db.execute(
            "SELECT DISTINCT factory_id FROM consents WHERE grantee=? AND revoked IS NULL", (email.lower(),))]


async def verify_google(credential: str) -> dict:
    """Validate a Google ID token with Google's tokeninfo endpoint (checks signature and expiry server-side)."""
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(503, "Google sign-in is not configured (set GOOGLE_CLIENT_ID)")
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get("https://oauth2.googleapis.com/tokeninfo", params={"id_token": credential})
    if r.status_code != 200:
        raise HTTPException(401, "Google rejected the sign-in token")
    info = r.json()
    if info.get("aud") != GOOGLE_CLIENT_ID:
        raise HTTPException(401, "token was issued for a different app")
    if info.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
        raise HTTPException(401, "unexpected token issuer")
    if str(info.get("email_verified")).lower() != "true":
        raise HTTPException(401, "Google email not verified")
    return {"email": info["email"].lower(), "name": info.get("name", info["email"]), "picture": info.get("picture", "")}
