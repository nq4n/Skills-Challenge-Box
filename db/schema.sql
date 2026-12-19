-- SQLite schema for Skills Challenge Box (dev/test backend).
-- JSON-valued columns are stored as TEXT and (de)serialized in the repo layer.

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT UNIQUE NOT NULL,
    password      TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'student',
    owned_cards   TEXT NOT NULL DEFAULT '[]',
    points        INTEGER NOT NULL DEFAULT 0,
    badges        TEXT NOT NULL DEFAULT '[]',
    badges_earned INTEGER NOT NULL DEFAULT 0,
    streak        INTEGER NOT NULL DEFAULT 0,
    last_activity TEXT,
    skill_progress TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS cards (
    id          TEXT PRIMARY KEY,
    skill_name  TEXT NOT NULL,
    price       REAL NOT NULL DEFAULT 0,
    currency    TEXT NOT NULL DEFAULT 'OMR',
    status      TEXT NOT NULL DEFAULT 'available',
    holder_id   INTEGER,
    created_at  TEXT,
    acquired_at TEXT
);
