"""Supabase-backed Repository for production.

JSON-valued fields (owned_cards, badges, skill_progress) are stored as
jsonb/array in Postgres and come back as Python structures, so no manual
(de)serialization is needed here. The `supabase` client is imported lazily so
this module (and its interface) can be inspected without the package or any
network access.
"""

from db.base import Repository


class SupabaseRepo(Repository):
    def __init__(self, url, key, client=None):
        if client is not None:
            self.client = client
        else:
            from supabase import create_client  # lazy: avoids import at module load
            self.client = create_client(url, key)

    # --- users ---
    def get_user(self, username):
        res = self.client.table("users").select("*").eq("username", username).execute()
        return res.data[0] if res.data else None

    def get_user_by_id(self, user_id):
        res = self.client.table("users").select("*").eq("id", user_id).execute()
        return res.data[0] if res.data else None

    def list_users(self):
        return self.client.table("users").select("*").order("id").execute().data

    def upsert_user(self, user):
        self.client.table("users").upsert(user, on_conflict="username").execute()

    def update_user(self, username, fields):
        if not fields:
            return
        self.client.table("users").update(fields).eq("username", username).execute()

    # --- cards ---
    def insert_cards(self, cards):
        if cards:
            self.client.table("cards").insert(cards).execute()

    def get_card(self, serial):
        res = self.client.table("cards").select("*").eq("id", serial).execute()
        return res.data[0] if res.data else None

    def list_cards(self):
        return (
            self.client.table("cards").select("*")
            .order("created_at", desc=True).execute().data
        )

    def update_card(self, serial, fields):
        if not fields:
            return
        self.client.table("cards").update(fields).eq("id", serial).execute()
