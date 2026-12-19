# Design: Age-Labeled IT Skill Cards — Collectible, Bilingual, Working

Date: 2026-12-18 (revised after scope pivot to IT-skills / collectible cards)

## Intent & Why

Skills Challenge Box becomes a **kids' IT-learning card product**. A learner
scans a card to unlock an **IT skill** (coding, system management, database
management, and related topics), reads the skill, takes a quiz, and earns
points/badges/streaks. Each skill is **tagged with a recommended age** so cards
can be marketed/sold to the right age. Cards are a **paid product sold offline**
(payment is intentionally deferred), and they are **collectible and
transferable** — a card has one owner at a time, but ownership can change hands
(admin reassign now; learner-to-learner selling once payments exist). Several
core paths are currently **broken** and must be fixed.

## Locked Decisions (from the owner)

- **Scope:** re-theme the existing card → skill → quiz flow to **age-specific IT
  skills**; add an age attribute; make cards collectible/transferable. No
  preschool "management" module (no classes/parents/attendance).
- **Age:** a **label only** — each skill/card shows a recommended age; nothing is
  age-gated, anyone can own any card.
- **Ownership transfer:** **admin reassign + a "My Collection" view.** One owner
  at a time; admin can transfer or clear a card's owner; each learner sees their
  collection. Real buying/selling between users waits for payments.
- **Payment:** skipped for now (prices are modeled, no checkout).
- **Languages:** full **Arabic + English** toggle with RTL; translate
  everything.

## Goals

1. **IT skill content.** Replace the 10 soft-skills with 10 IT skills, each with
   bilingual title/description/article, an icon, a **recommended-age label**, a
   price, and a bilingual quiz.
2. **Collectible, transferable cards.** Unique, unguessable serial per card;
   exactly **one current owner** at a time; **not** permanently locked —
   ownership can be transferred/cleared by an admin; a learner has a
   **"My Collection"** page.
3. **Prevent storing = non-duplicable.** A card can't be cloned/forged or used by
   two people at once; the free content back-door route is removed. (This no
   longer means "locked to the first scanner forever.")
4. **Make it work.** Fix every known bug; the full flow logs in, scans/claims,
   reads, quizzes, and persists points/badges/streaks.
5. **Printable QR cards.** A print-friendly branded card per skill (bilingual
   title, recommended age, price, serial, real scannable QR).
6. **Bilingual UI + full RTL**, pleasant visual refresh reading well both ways.

## Non-Goals

- No real payment gateway / checkout / refunds (deferred).
- No preschool management (children/classes/parents/attendance/reports).
- No student self-signup; accounts stay admin-managed.
- No age-gating of content (age is a label).
- No deployment change (Flask + gunicorn on Render).

## Anti-Goals

- Breaking the existing Supabase production data/schema.
- Making the app unrunnable without Supabase configured/reachable.
- Any English-only regression or LTR leakage in Arabic/RTL.
- A card that can unlock a skill for many people at once, or be duplicated.

## Constraints

- This dev container **cannot reach Supabase** (egress proxy 502). Production
  (Render) can. Dev/testing here must not depend on outbound DB network.
- Pure-Python deps only (keep Render build simple). QR via **`segno`** (inline
  SVG). Reuse the vendored `qr-scanner` JS.

## Approaches Considered

### Data layer (my call — owner handed me the "how")
- **A. Pluggable repository: SQLite for dev + Supabase for prod** *(chosen)* —
  one `Repository` interface, two backends; auto-select Supabase when
  `SUPABASE_URL/KEY` are set and reachable, else SQLite at `data/app.db`. Runs
  out-of-the-box; testable here; prod unchanged.
- B. Supabase-only + allowlist host here — mutates prod during tests; blocked.
- C. JSON files — loses the prod DB and concurrency. Rejected.

### Ownership model
- **A. Single current owner + admin transfer/clear + collection view** *(chosen,
  per owner)*.
- B. Learner-to-learner transfer now — deferred with payments.
- C. Permanent binding — rejected: contradicts "collectible/sellable".

## The How (decided)

### Proposed IT skills (age is a label; owner may edit names/ages/order)
| code | Title (EN) | Icon | Rec. age |
|------|------------|------|----------|
| logic-sequencing | Logic & Sequencing | 🧩 | 4–6 |
| block-coding | Block Coding (Scratch) | 🧱 | 6–8 |
| typing-digital | Typing & Digital Literacy | ⌨️ | 6–9 |
| internet-safety | Internet Safety | 🛡️ | 7–10 |
| how-computers-work | How Computers Work | 🖥️ | 8–11 |
| python-basics | Python Basics | 🐍 | 10–13 |
| web-basics | Web Basics (HTML/CSS) | 🌐 | 10–13 |
| intro-databases | Intro to Databases | 🗄️ | 11–14 |
| database-management | Database Management | 🧮 | 12–15 |
| system-management | System Management | ⚙️ | 12–15 |

Each skill carries Arabic equivalents for title, description, full article, and
quiz. (Covers coding, system management, database management, and core IT.)

### Data model
**skills** (static content, in `data/skills_content.json`, EN+AR): code, title,
desc, icon, `recommended_age` label, article body.

**cards**
- `id` TEXT PK — serial `SCB-<SKL>-<BBB>-<RRRRRR>` (6-char random suffix,
  unguessable).
- `skill_name` TEXT, `price` NUMERIC, `currency` TEXT (default `OMR`). Omani
  rial is shown with **3 decimal places** (e.g. `OMR 2.500`).
- `status` TEXT (`available`,`sold`,`owned`) — `owned` once a learner holds it.
- `holder_id` (nullable) — **current** owner (transferable, clearable).
- `created_at`, `acquired_at` (nullable).

**users**: `id, username, password, role`, `owned_cards` (JSON serial list —
persisted), `points, badges (JSON), badges_earned, streak, last_activity,
skill_progress (JSON)`.

### Flows
- **Generate (admin):** pick skill + count + **price** → cards `available`.
- **Print (admin):** a print route renders a sheet of branded cards (CSS
  `@media print`): bilingual title, recommended age, price, serial, inline-SVG QR
  encoding `/skills/<skill>/<serial>`.
- **Claim (scan):** student dashboard gets the **QR scanner**. Scanning an
  `available` card sets `holder_id` to the scanner, `status=owned`, appends the
  serial to the user's `owned_cards`, awards points. A card already owned by
  **someone else** is rejected; by the **same** user → just opens the skill.
- **Transfer (admin):** admin dashboard can reassign a card to another learner or
  clear its owner (back to `available`) so it can be re-sold — this is the
  "collectible/sellable, not lifetime" behavior.
- **Collection (student):** a "My Collection" view listing owned cards/skills.
- **Access:** skill pages + quizzes gated by `owned_cards`. The unauthenticated
  `/skills/<skill>.html` back-door route is removed.
- **Paid framing:** cards show price + age; admin sees revenue (sum of
  sold/owned prices).

### Bilingual (AR/EN) + RTL
- `i18n.py` with EN/AR string tables + a `t(key)` Jinja helper; language in a
  cookie; `/lang/<code>` toggle; `<html lang dir>` per language; RTL via CSS
  logical properties + `[dir=rtl]` overrides; a language switch in the header.
- Skill content rendered from `data/skills_content.json` by **one `skill.html`
  template** (replaces 10 bespoke templates).
- `questions.json` gains `*_ar` fields; `quiz.html` renders per active language.
- I write all Arabic (UI, 10 articles, all quizzes).

### Bug fixes rolled in
- Define the data path (removes `DATA_DIR` NameError).
- Rewrite claim/validation against `holder_id` (removes `card`/`holder`
  NameError); unify card schema (no stray `holder`).
- Persist `owned_cards`, points, streak, badges, `skill_progress`.
- Remove the free back-door `/skills/<skill>.html` route.

### Security (recommended, applied if low-risk)
- Hash passwords (Werkzeug) with a one-time migration; if existing Supabase rows
  can't be safely migrated from here, keep current auth with a marked TODO.

## Verification
- Boots with no env/network (SQLite); `/` and login work.
- Admin: generate priced batch; print sheet renders scannable QR; reassign/clear
  a card's owner.
- Student: scan once → skill unlocks, points awarded, serial persisted; same card
  by another student rejected; "My Collection" lists owned skills; back-door gone.
- Quiz renders/scores in both languages; pass awards points; all persists.
- Language toggle flips every page AR/RTL ↔ EN with no English leaks.

## Left to the Builder
- Final prices/currency values, exact palette (cohesive refresh; may use the
  frontend-design skill), Arabic copy wording, and whether to surface an explicit
  admin "mark sold" step vs. inferring revenue from owned cards (default: show
  available + owned revenue).
