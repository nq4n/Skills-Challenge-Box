"""Repository factory.

Selects the Supabase backend when SUPABASE_URL and SUPABASE_KEY are set,
otherwise falls back to the local SQLite backend (default for dev/tests).
"""

import os


def get_repo():
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_KEY")
    if url and key:
        from db.supabase_repo import SupabaseRepo  # imported lazily
        return SupabaseRepo(url, key)
    from db.sqlite_repo import SqliteRepo
    return SqliteRepo(os.environ.get("APP_DB_PATH", "data/app.db"))
