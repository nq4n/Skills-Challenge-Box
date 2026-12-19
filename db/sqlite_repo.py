"""SQLite-backed Repository for local development and tests (no network)."""

import json
import os
import sqlite3

from db.base import Repository

_SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")

# User fields stored as JSON TEXT in SQLite.
_JSON_USER_FIELDS = ("owned_cards", "badges", "skill_progress")


class SqliteRepo(Repository):
    def __init__(self, path="data/app.db"):
        self.path = path
        if path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with open(_SCHEMA_PATH, "r", encoding="utf-8") as f:
            self._conn.executescript(f.read())
        self._conn.commit()

    # --- helpers ---
    def _user_row_to_dict(self, row):
        if row is None:
            return None
        d = dict(row)
        for field in _JSON_USER_FIELDS:
            d[field] = json.loads(d[field]) if d.get(field) else ([] if field != "skill_progress" else {})
        return d

    @staticmethod
    def _encode_user_fields(fields):
        out = {}
        for k, v in fields.items():
            if k in _JSON_USER_FIELDS and not isinstance(v, str):
                out[k] = json.dumps(v, ensure_ascii=False)
            else:
                out[k] = v
        return out

    # --- users ---
    def get_user(self, username):
        cur = self._conn.execute("SELECT * FROM users WHERE username = ?", (username,))
        return self._user_row_to_dict(cur.fetchone())

    def get_user_by_id(self, user_id):
        cur = self._conn.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        return self._user_row_to_dict(cur.fetchone())

    def list_users(self):
        cur = self._conn.execute("SELECT * FROM users ORDER BY id")
        return [self._user_row_to_dict(r) for r in cur.fetchall()]

    def upsert_user(self, user):
        existing = self.get_user(user["username"])
        if existing:
            fields = {k: v for k, v in user.items() if k not in ("id", "username")}
            self.update_user(user["username"], fields)
            return
        data = self._encode_user_fields({k: v for k, v in user.items() if k != "id"})
        cols = list(data.keys())
        placeholders = ", ".join("?" for _ in cols)
        self._conn.execute(
            f"INSERT INTO users ({', '.join(cols)}) VALUES ({placeholders})",
            [data[c] for c in cols],
        )
        self._conn.commit()

    def update_user(self, username, fields):
        if not fields:
            return
        data = self._encode_user_fields(fields)
        assignments = ", ".join(f"{c} = ?" for c in data)
        self._conn.execute(
            f"UPDATE users SET {assignments} WHERE username = ?",
            [*data.values(), username],
        )
        self._conn.commit()

    # --- cards ---
    def insert_cards(self, cards):
        for c in cards:
            cols = list(c.keys())
            placeholders = ", ".join("?" for _ in cols)
            self._conn.execute(
                f"INSERT INTO cards ({', '.join(cols)}) VALUES ({placeholders})",
                [c[col] for col in cols],
            )
        self._conn.commit()

    def get_card(self, serial):
        cur = self._conn.execute("SELECT * FROM cards WHERE id = ?", (serial,))
        row = cur.fetchone()
        return dict(row) if row else None

    def list_cards(self):
        cur = self._conn.execute(
            "SELECT * FROM cards ORDER BY created_at DESC, id DESC"
        )
        return [dict(r) for r in cur.fetchall()]

    def update_card(self, serial, fields):
        if not fields:
            return
        assignments = ", ".join(f"{c} = ?" for c in fields)
        self._conn.execute(
            f"UPDATE cards SET {assignments} WHERE id = ?",
            [*fields.values(), serial],
        )
        self._conn.commit()
