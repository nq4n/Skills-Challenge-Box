import os
import sys

import pytest

# Ensure project root is importable when running pytest from anywhere.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.sqlite_repo import SqliteRepo


@pytest.fixture
def repo(tmp_path):
    """A fresh SQLite-backed repository in a temp dir (no network)."""
    return SqliteRepo(str(tmp_path / "test.db"))
