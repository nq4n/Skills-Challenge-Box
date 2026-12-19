"""Task 11: Supabase backend implements the Repository interface (no network)."""

from db.base import Repository
from db.supabase_repo import SupabaseRepo


def test_supabase_repo_implements_interface():
    for name in Repository.__abstractmethods__:
        assert callable(getattr(SupabaseRepo, name, None)), f"missing {name}"
    # A fully-implemented subclass has no remaining abstract methods.
    assert not getattr(SupabaseRepo, "__abstractmethods__", set())
