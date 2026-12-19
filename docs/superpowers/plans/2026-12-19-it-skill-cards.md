# Age-Labeled IT Skill Cards — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the free soft-skills demo into a working, bilingual (AR/EN) app that sells age-labeled IT-skill cards as collectible, transferable, one-owner-at-a-time QR cards.

**Architecture:** Flask app on a pluggable `Repository` (SQLite for local dev/tests, Supabase for prod, same interface). Skill content and quizzes live in bilingual JSON rendered by single templates. QR codes are generated server-side as inline SVG (segno). A dict-based i18n layer drives an AR/EN toggle with full RTL.

**Tech Stack:** Python 3, Flask, sqlite3 (stdlib), supabase-py, segno, Werkzeug (password hashing), pytest + Flask test client.

**Spec:** `docs/superpowers/specs/2026-12-18-paid-bilingual-cards-design.md`

## Global Constraints

- Default currency **OMR**, always shown with **3 decimal places** (e.g. `OMR 2.500`).
- Dev/tests must run with **no network and no SUPABASE_* env** (SQLite backend); importing `app` must not raise when env is absent.
- Pure-Python dependencies only (keep Render build simple).
- Every user-facing string must have EN + AR; no English leak when lang=ar; `<html lang dir>` set per language.
- Card serial is unique and unguessable: `SCB-<SKL>-<BBB>-<RRRRRR>` (6-char A–Z0–9 suffix).
- A card has at most **one** `holder_id`; it is transferable/clearable, never duplicable.
- The 10 skills and their recommended-age labels are fixed by the spec table.

## Review Focus

- **Claiming a card already owned by another user** → rejected with a clear message, no points, holder unchanged (Task 7).
- **Re-scanning a card you already own** → re-opens the skill, no double points (Task 7).
- **Accessing a skill page/quiz without owning a matching card** → access denied, not content (Task 8).
- **The removed back-door** `/skills/<skill>.html` → returns 404 (Task 8).
- **Price rendering** for a value like `2.5` or `2` under OMR → `OMR 2.500` / `OMR 2.000`, never 2 decimals (Task 2).

---

### Task 1: Pluggable Repository + SQLite backend + test harness

**Files:**
- Create: `db/__init__.py` (factory `get_repo()`), `db/base.py` (interface), `db/sqlite_repo.py`, `db/schema.sql`
- Create: `tests/conftest.py` (pytest fixture: fresh SQLite repo in a temp dir), `tests/test_repo.py`
- Modify: `requirements.txt` (add `segno`, `pytest`)

**Interfaces:**
- Produces: `get_repo()` → a `Repository` with:
  `get_user(username)->dict|None`, `get_user_by_id(id)->dict|None`, `list_users()->list[dict]`,
  `update_user(username, fields: dict)->None`,
  `insert_cards(cards: list[dict])->None`, `get_card(serial)->dict|None`,
  `list_cards()->list[dict]`, `update_card(serial, fields: dict)->None`.
  Factory picks `SupabaseRepo` when `SUPABASE_URL` and `SUPABASE_KEY` are set, else `SqliteRepo(path)` (default `data/app.db`; `:memory:`/temp in tests).

- [ ] **Step 1: Write failing tests** in `tests/test_repo.py`: `test_insert_and_get_card`, `test_update_card_holder`, `test_list_cards_order`, `test_get_user_none`, `test_update_user_points`. Each uses the `repo` fixture, inserts/fetches, asserts round-trip values (e.g. card `status` defaults persist; `update_card(serial, {"holder_id": 3, "status": "owned"})` then `get_card` reflects it).
- [ ] **Step 2: Run** `pytest tests/test_repo.py -v` → FAIL (module missing).
- [ ] **Step 3: Implement** `db/schema.sql` (tables `users`, `cards` per spec data model; JSON stored as TEXT), `SqliteRepo` (sqlite3, row→dict, JSON encode/decode for list/dict fields `owned_cards, badges, skill_progress`), and `get_repo()`.
- [ ] **Step 4: Run** `pytest tests/test_repo.py -v` → PASS.
- [ ] **Step 5: Commit** (`db/`, `tests/`, `requirements.txt`).

---

### Task 2: Money helper + card generator

**Files:**
- Create: `utils/money.py`, `tests/test_money.py`, `tests/test_card_generator.py`
- Modify: `utils/card_generator.py`
- Delete: `utils/card_generator.cpython-313.py` (stray duplicate)

**Interfaces:**
- Produces: `format_price(amount: float|str, currency: str="OMR") -> str` → `"OMR 2.500"` (3 decimals for OMR; fallback 2 decimals for others).
- Produces: `generate_serial(skill_code, batch_num=1) -> str` (6-char suffix); `create_card(skill_name, price, currency="OMR", serial=None) -> dict` with keys `id, skill_name, price, currency, status="available", holder_id=None, created_at, acquired_at=None`; `batch_generate_cards(skill_name, count, price, currency="OMR") -> list[dict]`.

- [ ] **Step 1: Write failing tests**: `test_format_price_omr_three_decimals` (`format_price(2.5)=="OMR 2.500"`, `format_price(2)=="OMR 2.000"`), `test_serial_format` (regex `^SCB-[A-Z]{3}-\d{3}-[A-Z0-9]{6}$`), `test_serial_unique` (1000 serials distinct enough — assert no dup in a batch), `test_create_card_fields` (all keys present, status `available`, holder_id None, price carried).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** the signatures above.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit.**

---

### Task 3: QR SVG generator

**Files:** Create `utils/qr.py`, `tests/test_qr.py`

**Interfaces:**
- Produces: `qr_svg(data: str, scale:int=4) -> str` → inline `<svg ...>` string (segno `save` to a `StringIO` as SVG, `xmldecl=False`).

- [ ] **Step 1: Write failing test** `test_qr_svg_returns_svg`: result startswith `<svg` (case-insensitive, allowing leading whitespace) and contains `</svg>`; non-empty for a sample URL.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** with `segno.make(data)` → SVG string.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit.**

---

### Task 4: i18n layer (AR/EN + RTL)

**Files:** Create `i18n.py`, `tests/test_i18n.py`

**Interfaces:**
- Produces: `STRINGS: dict[str, dict[str,str]]` (`"en"`/`"ar"` tables); `t(key, lang) -> str` (fallback to `en`, then the key itself); `resolve_lang(value) -> "en"|"ar"` (default `en`); `dir_for(lang) -> "rtl"|"ltr"`.

- [ ] **Step 1: Write failing tests**: `test_t_arabic` (a known key returns Arabic under `ar`), `test_t_fallback` (unknown key returns the key), `test_dir_for` (`ar`→`rtl`, `en`→`ltr`), `test_resolve_lang_default` (`None`/`"fr"`→`en`).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** Seed `STRINGS` with the full UI key set (nav, login, dashboards, buttons, flash messages, quiz, collection, admin, print). (Keys may grow in later tasks; that's fine.)
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit.**

---

### Task 5: Bilingual IT skill content + loader

**Files:** Create `data/skills_content.json`, `skills.py` (loader), `tests/test_skills.py`

**Interfaces:**
- Produces: `load_skills() -> list[dict]` and `get_skill(code) -> dict|None`. Each skill: `code, icon, recommended_age, title:{en,ar}, desc:{en,ar}, article:{en,ar}` where `article` is a list of blocks `{type: "heading"|"para"|"bullets"|"ordered", en, ar}` (bullets/ordered carry `items:{en:[...],ar:[...]}`).

- [ ] **Step 1: Write failing tests**: `test_ten_skills` (exactly the 10 spec codes present), `test_each_skill_bilingual` (every skill has non-empty `title.en/ar`, `desc.en/ar`, `recommended_age`, ≥1 article block with both langs).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** `skills_content.json` with all 10 IT skills (codes/ages from the spec table) and full EN+AR article content; implement the loader.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit.**

---

### Task 6: Bilingual quizzes for the 10 IT skills

**Files:** Modify `data/questions.json`; Create `tests/test_quizzes.py`

**Interfaces:**
- Shape: top-level keyed by the 10 skill codes; each `{name:{en,ar}, description:{en,ar}, questions:[{id, question:{en,ar}, options:{en:[...],ar:[...]}, correct:int, explanation:{en,ar}}]}`.

- [ ] **Step 1: Write failing tests**: `test_quiz_for_every_skill` (a quiz exists for each of the 10 codes), `test_quiz_bilingual_and_valid` (each question has EN+AR text, equal-length EN/AR option lists, `0 <= correct < len(options.en)`).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** `questions.json` rewritten for the 10 IT skills, ≥4 questions each, bilingual.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit.**

---

### Task 7: App core — auth, redemption/claim, persistence

**Files:** Modify `app.py`; Create `tests/test_flow.py`

**Interfaces:**
- Consumes: Task 1 repo, Task 2 generator, Task 5/6 loaders.
- Produces: `create_app(repo=None) -> Flask` (app factory; uses `get_repo()` when none passed — lets tests inject a SQLite repo). Routes: `POST /login`, `GET /logout`, `GET /student`, redemption via `GET /skills/<skill>/<serial>` and `GET /api/validate_card`.
- Redemption rule: `available` → set `holder_id`+`status="owned"`+`acquired_at`, append serial to user `owned_cards` (dedup), `points += 10`; owned by other user → reject; owned by same user → grant access, no points.

- [ ] **Step 1: Write failing tests** (Flask test client, SQLite repo seeded with an admin, two students, one available card): `test_login_ok_bad`, `test_claim_awards_points_and_persists` (serial now in user's `owned_cards`, card `holder_id` set, points +10), `test_second_user_cannot_claim` (rejected, holder unchanged), `test_same_user_rescan_no_double_points`.
- [ ] **Step 2: Run** `pytest tests/test_flow.py -v` → FAIL.
- [ ] **Step 3: Implement** the app factory, auth (Werkzeug `check_password_hash` with plaintext fallback for legacy rows), and redemption against `holder_id`; persist user fields via `repo.update_user`. Fix `DATA_DIR`/`holder` bugs here.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit.**

---

### Task 8: Access control, skill + quiz rendering, back-door removal

**Files:** Modify `app.py`; Create `templates/skill.html`, `templates/quiz.html` (rewrite), `templates/access_denied.html` (keep); Delete `templates/skills/*.html`; Extend `tests/test_flow.py`

**Interfaces:**
- Consumes: Task 5 content, Task 6 quizzes, Task 4 i18n, Task 7 ownership.
- Produces: `GET /skills/<skill>` (gated by `owned_cards`), `GET /quiz/<skill>`, `POST /submit_quiz/<skill>` (score, pass ≥70% → `points += 20`, persist `skill_progress`). `/skills/<skill>.html` route removed.

- [ ] **Step 1: Write failing tests**: `test_skill_denied_without_ownership` (owns none → access_denied, not article text), `test_skill_allowed_with_ownership`, `test_backdoor_removed` (`GET /skills/communication.html` → 404), `test_quiz_score_and_points` (all-correct → passed True, points persisted), `test_quiz_bilingual_render` (lang=ar cookie → Arabic question text present).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** single `skill.html` rendering content blocks by lang; `quiz.html` by lang; gating + scoring; remove back-door route and old templates.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit.**

---

### Task 9: Admin — generate priced batch, transfer/clear owner, printable cards, revenue

**Files:** Modify `app.py`, `templates/admin_dashboard.html`; Create `templates/print_cards.html`; Extend `tests/test_flow.py`

**Interfaces:**
- Consumes: Task 2 generator + `format_price`, Task 3 `qr_svg`.
- Produces: `POST /admin/generate` (skill, count, price → N `available` cards), `POST /admin/transfer` (serial + target username → set holder/status, or empty target → clear to `available`), `GET /admin/print?skill=<code>` (print sheet of that skill's cards with `qr_svg` of each scan URL), revenue = sum of price for `status in (sold, owned)`.

- [ ] **Step 1: Write failing tests**: `test_generate_creates_priced_cards` (N cards, status available, price set), `test_transfer_changes_holder`, `test_clear_owner_returns_available`, `test_print_route_renders_qr` (200, body contains `<svg` and `OMR ` with 3 decimals).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** routes + admin UI controls + `print_cards.html` (`@media print`, bilingual title, recommended age, `format_price`, serial, inline QR).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit.**

---

### Task 10: Templates, language toggle, student collection, CSS/RTL refresh

**Files:** Modify `templates/base.html`, `login.html`, `student_dashboard.html`, `admin_dashboard.html`; Modify `static/css/styles.css`; Modify `app.py` (add `GET /lang/<code>`, inject `lang`, `dir`, `t` into Jinja via context processor, add student QR scanner + `My Collection`); Extend `tests/test_flow.py`

**Interfaces:**
- Produces: `/lang/<code>` sets a `lang` cookie and redirects back; a Jinja context processor exposing `lang`, `dir`, and `t(key)`. Student dashboard shows a QR scanner (reuse `static/js/qr-scanner.umd.min.js`) and a "My Collection" list of owned skills.

- [ ] **Step 1: Write failing tests**: `test_lang_toggle_sets_cookie` (`GET /lang/ar` → redirect + `lang=ar` cookie; subsequent page has `dir="rtl"` and `lang="ar"`), `test_collection_lists_owned` (owned skill title appears on `/student`), `test_pages_render_both_langs` (login/student/admin → 200 under en and ar).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** base layout (header brand, user, logout, **AR/EN toggle**, `<html lang dir>`), translate all template chrome via `t`, student scanner wiring to `/api/validate_card`, collection view, and a cohesive CSS refresh with `[dir=rtl]` + logical properties. (May consult the frontend-design skill for the visual pass.)
- [ ] **Step 4: Run** full suite `pytest -q` → PASS.
- [ ] **Step 5: Commit.**

---

### Task 11: Supabase prod parity + docs

**Files:** Create `db/supabase_repo.py`, `docs/supabase_migration.sql`; Modify `README.md`

**Interfaces:**
- Produces: `SupabaseRepo` implementing the Task 1 interface over supabase-py (mirrors the methods; JSON fields stored as jsonb/array). `docs/supabase_migration.sql`: `ALTER TABLE`/`CREATE` to add `price, currency, status, holder_id, acquired_at` to `cards` and `owned_cards, points, badges, badges_earned, streak, last_activity, skill_progress` to `users`.

- [ ] **Step 1:** Add `test_supabase_repo_interface` — assert `SupabaseRepo` defines every method name in `Repository` (introspection only; no network).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** `SupabaseRepo` + migration SQL; update README (run, dev=SQLite, prod=Supabase, apply migration, OMR note).
- [ ] **Step 4: Run** full suite → PASS; `python -c "import app"` with no env succeeds.
- [ ] **Step 5: Commit.**
