# ☀️ STATUS (Sat 28 Nov, ~11:30 IST) — repositioned per review

**Candor is now positioned as a factory evidence layer, with the Factory Twin as the demo.**
- **Live:** https://candor-build2036.onrender.com. The home page is the public Factory Twin; no sign-in needed.
- **Factory Twin** (`server/twin.py`, `web/factory.html`): one deterministic shift. It replays real NASA Milling machine signals and real UCI steel-plant meter load; the factory, orders, lots and output are synthetic and labelled.
- **Batch attribution** with versioned factors and the methodology shown.
- **Adversarial auditor**: 10 checks and 7 attack scenarios, each with an automated test.
- **Buyer passport** (`/batch/B-0248`): per-record in-browser verification, claims withheld on quarantine, verifier role.
- **Evaluation:** abnormal-condition score vs measured flank wear, median ρ 0.89 across 14 cases (weak cases shown).
- **Docs:** README, `docs/PITCH.md` (3-minute script + judge Q&A), `docs/DATA.md` (sources, licences, checksums), `docs/AUDIT.md`; deck v2 at `docs/Candor_BUILD2036.pptx` / `.pdf`.
- **Tests:** 30 groups pass; the browser smoke test covers the Twin, attacks and passports.
- **No hardware needed.** A real sensor node is the pilot step in the pitch.

**Left for you:** rehearse and record the 3-minute video (script in PITCH.md), then submit (repo + live link + deck + video) under Manufacturing Renaissance.

---

# ☀️ MORNING SUMMARY (Sat 28 Nov, updated ~07:15 IST)

**Everything is built, tested and pushed** to `yugesh1111/candor` (all commits by Amritha S).
- **21/21 core features** ([FEATURES.md](FEATURES.md)) and **52/52 extended ideas** ([IDEAS.md](IDEAS.md)) work end to end.
- `python3 -m pytest -q tests`: **12 test groups pass**, covering every API.
- `node tests/smoke.js`: every page, every role and every dashboard tab in a real browser, with **no errors**.
- A clean production install (runtime-only deps) boots and issues a real ZK certificate.
- Premium "precision instrument" redesign across the app, plus phone-width layouts, dark mode, visible keyboard focus and input labels. [README](../README.md) has a judges' guide. [PITCH.md](PITCH.md) has the impact case and a 3-minute demo script. **The submission deck** is `docs/Candor_BUILD2036.pptx` (PDF alongside); rebuild it with `docs/deck/build_deck.js`.

**Figma:** an empty file "Candor — design system" was created in your Figma drafts. Filling it was stopped when you interrupted that step, so nothing was drawn. Delete it or ask Claude to fill it.

**What only you can do (in this order):**
1. **Live link.** Render can't see the repo because it's private. Either make the repo public (GitHub → Settings → Change visibility) or give Render's GitHub app access to `candor`. Then Render → New → Blueprint → this repo; `render.yaml` does the rest. Or ask Claude to deploy once the repo is reachable.
2. **Google sign-in.** Create an OAuth Web Client ID (console.cloud.google.com → Credentials). Add your live URL as an authorised JavaScript origin, then set `GOOGLE_CLIENT_ID` on Render. The demo logins work without it.
3. **Optional:** `GEMINI_API_KEY` (agents write in plain language); `WHATSAPP_TOKEN` + `WHATSAPP_PHONE_ID` (real night alerts).
4. **Record the demo video** using the script in PITCH.md. Use a real phone on a fan or motor for the sensor part.
5. **On Hack2skill:** lock the problem statement under **Manufacturing Renaissance**, then submit the repo, live link, video and deck.

**Simulated or illustrative (labelled in the UI):** supplier catalogue, tariffs, lender offers, insurance pricing, CBAM default value and EU carbon price; WhatsApp, the grid signal and SMS run on simulators until keys or feeds are set; demo machines are simulated, but every record is genuinely signed. Phone-only sensors (camera, magnetometer, WebAuthn) need a real phone; their server paths are tested.

---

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

- 2026-11-28 07:15 IST: Check-ins. All items were already ✅. Accessibility pass (focus-visible, aria-labels, reduced motion). Tests 12/12, browser smoke test OK, clean boot of `uvicorn server.app:app` OK. Figma fill skipped (user interrupted the step).
