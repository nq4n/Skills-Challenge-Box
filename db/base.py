"""Repository interface shared by the SQLite (dev) and Supabase (prod) backends.

Both backends return and accept plain dicts. JSON-valued user fields
(`owned_cards`, `badges`, `skill_progress`) are always Python structures at
this boundary; each backend handles its own serialization.
"""

from abc import ABC, abstractmethod


class Repository(ABC):
    # --- users ---
    @abstractmethod
    def get_user(self, username):
        """Return the user dict for `username`, or None."""

    @abstractmethod
    def get_user_by_id(self, user_id):
        """Return the user dict for the numeric id, or None."""

    @abstractmethod
    def list_users(self):
        """Return all users as a list of dicts."""

    @abstractmethod
    def upsert_user(self, user):
        """Insert a user (by username) or update it if it already exists."""

    @abstractmethod
    def update_user(self, username, fields):
        """Update the given fields on the user with `username`."""

    # --- cards ---
    @abstractmethod
    def insert_cards(self, cards):
        """Insert a list of card dicts."""

    @abstractmethod
    def get_card(self, serial):
        """Return the card dict for `serial`, or None."""

    @abstractmethod
    def list_cards(self):
        """Return all cards, newest (by created_at) first."""

    @abstractmethod
    def update_card(self, serial, fields):
        """Update the given fields on the card with id `serial`."""
