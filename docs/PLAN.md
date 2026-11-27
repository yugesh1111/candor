# Candor — build plan (BUILD 2036, solo, closes Mon 30 Nov 2026)

Track to lock: **Manufacturing Renaissance**.
Deliverables: working prototype link, code repo, architecture, impact case, demo video.

## Architecture
```
phone web app (sensor)  ─┐  signed readings (Ed25519, hash-chained)
Linux edge daemon        ─┼──────────────►  FastAPI server  ── sqlite ledger
                         ─┘                  │  Merkle anchor / proofs
                                             │  agents (Gemini + rule fallback)
                                             ▼
                     dashboard · buyer verify page (verifies in browser) · watch alerts
```
Hashing rule: the client sends `body` as an exact JSON string. `hash = sha256(body)` and
`sig = Ed25519(hash)`. The body contains `prev` (the previous hash), so the chain lives inside the
signed bytes. No canonicalisation mismatches between JS and Python.

## Priority order (cut from the bottom)
1. Server ledger + signatures + chain verify + tamper demo  (#8 #9)
2. Phone sensor web app: calibration, features, health, fault class, signing  (#1 #2 #3 #4 #5 #7)
3. Dashboard + buyer verify page with in-browser verification + Merkle  (#10 #12)
4. Agents: maintenance, CBAM, skeptic auditor, carbon per part, green-loan  (#14–#18)
5. Machine passport, Hindi voice, cluster benchmark  (#13 #20 #21)
6. Linux edge daemon  (#6)
7. ZK carbon proof  (#11)
8. Watch alerts  (#19)
9. README "Judges: start here", architecture diagram, impact numbers, deploy (Render), video script

## Log
- 2026-11-28 01:05 IST — scaffold, plan, features written. Repo creation blocked in session; user creating `candor` on GitHub.
- 2026-11-28 ~01:30 IST — All 21 core features working end to end (pytest 8 groups + Playwright across owner/operator/bank/sensor/verify). Accounts: Google sign-in (needs GOOGLE_CLIENT_ID), demo roles, factories, invites, bank consent. Second wave ✅: #30 #31 #38 #39 #44 #47 #50 #51 #52 #59 #73. Premium "precision instrument" redesign of design system + owner dashboard (rail + tabs). Repo pushed to yugesh1111/candor.
- NEXT: restyle remaining pages to match (verify/passport/settings/bank/watch already inherit tokens; check each), then remaining IDEAS.md items in order, Dockerfile + Render deploy config, README "Judges: start here".
- 2026-11-28 04:36 IST — Wave 3 (#25 #27 #29 #34 #36 #48 #49 #63 #72) and wave 4 money/agents (#41 #42 #43 #45 #46 #53 #54 #55 #56 #57 #58) built, tested, pushed. New Money tab. tests/smoke.js is the browser check (start server on :8011 with CANDOR_OTS=0, then NODE_PATH=$(npm root -g) node tests/smoke.js).
- 2026-11-28 04:42 IST — Wave 5 people & cluster (#60 #61 #62 #64 #65 #66 #67 #68 #69 #70 #71) built, tested, pushed. New /cluster page; settings gained phones, SMS simulator, night guardian outbox, ONDC badge, operator skill passports. Seed now has 3 factories (pfw + anonymised u2/u3) and shift operators.
- 2026-11-28 04:49 IST — Wave 6 sensing & trust (#22 #23 #24 #26 #28 #32 #33 #35 #37 #40) built, tested, pushed. New ZK circuit zk/uptime.circom; offline certificate HTML; WebAuthn hardware binding; witness co-signing; scoped disclosure links. ALL 52 IDEAS NOW BUILT (each with an API test; phone-only sensors #23/#24/#26/#33 need a real phone to exercise, their server paths are tested).
