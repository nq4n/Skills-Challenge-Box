# Design: Paid Cards, Bilingual UI, and a Working Skills Challenge Box

Date: 2026-12-18

## Intent & Why

Skills Challenge Box is an educational gamification app: an admin generates QR
cards, a student scans a card to unlock one of 10 skills, reads the skill, takes
a quiz, and earns points/badges/streaks. Today everything is **free** — any card
grants its skill — and several core paths are **broken** (the quiz crashes, card
claiming crashes, one-time use is never enforced).

The owner wants to turn this into a **paid service** where **cards are a
purchasable product**, make the whole thing **work end-to-end without issues**,
prepare **proper printable QR cards** for each skill, and make the UI **pleasant
for both Arabic and English** speakers. The "paid" money changes hands
**offline** (no online checkout); the app's job is to enforce *paid once, used
once* and to track what was sold/redeemed.

## Goals

1. **Paid model — prepaid redeemable cards.** Each card carries a price and a
   status lifecycle (`available → sold → redeemed`). An admin sets the price when
   generating a batch. Cards are printed and sold/handed out offline. A student
   **redeems** a card by scanning its QR; redemption binds the card to that one
   student, awards points, and consumes the card.
2. **Prevent storing / one-time QR.** Every card's serial is unique and
   unguessable. A card can be redeemed **exactly once** and is bound to the first
   redeemer; reuse, sharing, or re-scanning by anyone else is rejected. The
   free-content back-door route is closed.
3. **Make it work.** Fix every known bug so the full flow (login → redeem →
   read → quiz → points/badges/streak) works and persists.
4. **Printable QR cards.** A print-friendly, branded card design per skill —
   skill icon/title (AR+EN), price, serial, and a real scannable QR — generated
   from the admin dashboard and laid out for printing.
5. **Bilingual UI (Arabic + English), toggle + full RTL.** A language switch on
   every page; full right-to-left layout for Arabic; **all** text translated —
   UI chrome, skill titles/descriptions, the full skill article pages, and every
   quiz question/answer/explanation.
6. **Pleasant UI.** A cohesive visual refresh that reads well in both directions.

## Non-Goals

- No real payment gateway, online checkout, refunds, or currency conversion
  (owner chose "skip payment"). The paid model is prepaid/offline.
- No student self-signup; accounts stay admin-managed (as today).
- No change to the deployment target (Flask + gunicorn on Render stays).

## Anti-Goals (would make this a failure even if it "works")

- Breaking the existing Supabase production data/schema.
- Making the app unrunnable when Supabase isn't configured or reachable.
- Any English-only regression, or an Arabic layout that leaks LTR artifacts.
- A QR scheme that still lets one card unlock a skill for many people.

## Constraints

- This dev container **cannot reach Supabase** (egress proxy returns 502 for the
  project host). Production (Render) can. So development/testing here must not
  depend on outbound DB network.
- Keep pure-Python dependencies so Render's `pip install` build stays simple
  (avoid native/PIL builds). QR generation will use **`segno`** (pure-Python,
  renders inline SVG — ideal for print and RTL).
- Reuse the vendored `qr-scanner` JS library already in `static/js/`.

## Approaches Considered

### Paid model (owner picked: **Prepaid redeemable cards**)
- **A. Prepaid redeemable cards** *(chosen)* — price + status on each card, sold
  offline, redeemed once by scan. Matches printable cards and the "prevent
  storing" goal exactly; no checkout code.
- B. Simulated in-app "Buy" — a fake checkout marking a card purchased. More
  code; leans toward online selling the owner doesn't want yet.
- C. Price labels only — metadata with no lifecycle. Doesn't really make it a
  paid service.

### Data layer (my call — owner handed me the "how")
- **A. Pluggable repository, SQLite for dev + Supabase for prod** *(chosen)* — a
  single `Repository` interface with two implementations. The app auto-selects:
  Supabase when `SUPABASE_URL/KEY` are set and reachable, else SQLite at
  `data/app.db`. One schema, expressed as code/SQL for both. Lets me build and
  **test everything in this container**, keeps production on Supabase, and makes
  the app run out-of-the-box. Trade-off: one abstraction layer to maintain.
- B. Supabase-only + allowlist the host here — would mutate live production data
  during testing and is currently network-blocked. Rejected.
- C. Revert to JSON files — abandons the production DB and concurrency safety.
  Rejected.

## The How (decided)

### Data model
**cards**
- `id` TEXT PK — serial, format `SCB-<SKL>-<BBB>-<RRRRRR>`; random suffix widened
  to 6 chars (unguessable → supports "prevent storing").
- `skill_name` TEXT
- `price` NUMERIC, `currency` TEXT (default configurable, e.g. `SAR`)
- `status` TEXT in (`available`,`sold`,`redeemed`)
- `holder_id` (nullable) — the student who redeemed it (single binding; replaces
  the ambiguous `holder`/`holder_id` split in the current code)
- `created_at`, `redeemed_at` (nullable)

**users**
- `id`, `username`, `password`, `role`
- `scanned_skills` (array/JSON of redeemed serials) — **now actually persisted**
- `points` INT, `badges` (JSON), `badges_earned` INT, `streak` INT,
  `last_activity`, `skill_progress` (JSON: per-skill scanned/read/quiz_taken)

A migration provides these columns for both backends. For Supabase, migration SQL
is written to `docs/` (and applied with the owner's go-ahead using the `.env`
creds, or run by the owner); SQLite is created automatically from the same schema.

### Paid / redemption flow
- **Generate**: admin picks skill + count + **price** → cards created
  `status=available`.
- **Print**: a print route renders a sheet of branded cards (CSS `@media print`),
  each with bilingual skill title, price, serial, and an inline-SVG QR encoding
  the scan URL `/skills/<skill>/<serial>`.
- **(Optional) Sold**: admin can mark cards `sold` for revenue tracking.
- **Redeem (scan)**: student dashboard gets the QR scanner UI. On scan:
  `available` → bind `holder_id`, set `redeemed`+`redeemed_at`, append serial to
  the user's `scanned_skills`, award points. Already redeemed by **someone else**
  → reject ("already used"). By the **same** student → just grant access. This is
  the one-time-use enforcement.
- **Access**: skill pages and quizzes are gated by `scanned_skills`. The
  unauthenticated `/skills/<skill>.html` back-door route is removed.
- **Paid framing in UI**: cards show price; admin dashboard shows revenue
  (sum of sold/redeemed prices); student sees owned (purchased) skills.

### Bilingual (AR/EN) + RTL
- A light dict-based i18n: `i18n.py` with `EN`/`AR` string tables and a `t(key)`
  helper exposed to Jinja; language in a cookie/session; `/lang/<code>` toggle;
  `<html lang dir>` set per language; RTL handled with CSS logical properties and
  `[dir=rtl]` overrides. A language switch lives in the header.
- **Skill content** is extracted from the 10 bespoke templates into one
  structured bilingual data file (`data/skills_content.json`, EN+AR per skill)
  rendered by a single `skill.html` template — so the toggle works and content is
  maintainable. (Replaces 10 hand-written skill templates.)
- **Quizzes**: `questions.json` gains `*_ar` fields (name, description, each
  question/options/explanation); `quiz.html` renders per active language.
- I will write the Arabic for all UI, all 10 skill articles, and all 50 quiz
  questions.

### Bug fixes rolled in
- Define the data/questions path (removes `DATA_DIR` `NameError`).
- Rewrite card validation/claim against `holder_id` (removes `card`/`holder`
  `NameError`).
- Persist `scanned_skills`, points, streak, badges, and `skill_progress`.
- Remove the free back-door `/skills/<skill>.html` route.
- Unify the card schema (one `holder_id`, no stray `holder`).

### Security (recommended, applied if low-risk)
- Hash passwords with Werkzeug and a one-time migration of existing users. If
  existing Supabase rows can't be safely migrated from here, keep current auth
  and leave a clearly-marked TODO rather than lock anyone out.

## Verification
- App boots with no env/network (SQLite), serves `/`, login works.
- Admin: generate priced batch, print sheet renders with scannable QR.
- Student: scan a serial once → skill unlocks, points awarded, serial persisted;
  scanning the same serial as a different student → rejected; back-door route
  gone.
- Quiz renders and scores; pass awards points; all persist across requests.
- Language toggle flips every page to Arabic/RTL and back with no English leaks;
  skill pages and quizzes show translated content.

## Left to the Builder
- Final currency/default price values, the exact visual palette (a cohesive
  refresh; may use the frontend-design skill), and Arabic copy wording.
- Whether to also expose an admin "mark sold" button or infer revenue from
  redemptions only (minor; builder's call, default: show both available +
  redeemed revenue).
