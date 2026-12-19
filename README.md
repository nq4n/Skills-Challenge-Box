# Skills Challenge Box — IT Skill Cards (Flask)

A bilingual (العربية / English) web app for selling **age-labeled IT-skill
cards** to young learners. Each card has a **unique QR code** and a **price**.
A learner scans a card to claim it, reads the bilingual skill lesson, and takes
a quiz to earn points, badges, and streaks. Cards are **collectible and
transferable** — one owner at a time, re-assignable by an admin — and payment is
handled **offline** (no online checkout yet).

## Features

- 10 IT skills (coding, databases, system management, and more), each tagged
  with a recommended age, in Arabic and English.
- Unique, single-use QR cards; one owner at a time; admin transfer / clear.
- Printable, branded QR card sheets per skill.
- Full Arabic + English UI with a language toggle and right-to-left layout.
- Points, badges, and daily streaks.

## Run locally (no database needed)

```bash
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                   # http://127.0.0.1:5000
```

With no `SUPABASE_*` environment variables, the app uses a local **SQLite**
database at `data/app.db` (created automatically). Seed an admin + a student to
log in, e.g.:

```bash
python -c "from db import get_repo; r=get_repo(); \
r.upsert_user({'username':'admin','password':'adminpass','role':'admin'}); \
r.upsert_user({'username':'student_1','password':'pw1','role':'student'})"
```

## Run against Supabase (production)

Set the environment variables and the app switches to the Supabase backend
automatically:

```bash
export SUPABASE_URL=...        # or put them in .env
export SUPABASE_KEY=...
```

Apply the schema once in the Supabase SQL editor:

```
docs/supabase_migration.sql
```

Deployment uses `gunicorn app:app` (see `build.sh`).

## Currency

Prices default to **Omani rial (OMR)**, shown with **3 decimal places**
(e.g. `OMR 2.500`).

## Tests

```bash
pytest
```

## Architecture

- `db/` — pluggable `Repository` (`SqliteRepo` for dev, `SupabaseRepo` for prod).
- `skills.py` + `data/skills_content.json` — bilingual skill content.
- `data/questions.json` — bilingual quizzes.
- `i18n.py` — AR/EN strings + RTL helpers.
- `utils/` — card serial generator, OMR money formatting, QR (SVG) generation.
- `app.py` — Flask app factory and routes.

Design and plan docs live in `docs/superpowers/`.
