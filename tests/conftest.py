import os
import sys
import tempfile
import sqlite3
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
import repository
from repository import DatabaseManager, HabitRepository, CheckinRepository, init_db


@pytest.fixture
def temp_db(monkeypatch):
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    db_path = tmp.name

    old_db_path = repository.DATABASE_PATH
    old_instance = DatabaseManager._instance
    old_db_manager = repository.db_manager

    DatabaseManager._instance = None
    monkeypatch.setattr(repository, "DATABASE_PATH", db_path)
    monkeypatch.setattr(config, "DATABASE_PATH", db_path)

    new_manager = DatabaseManager()
    monkeypatch.setattr(repository, "db_manager", new_manager)

    new_manager.init_db()

    yield new_manager

    DatabaseManager._instance = old_instance
    repository.db_manager = old_db_manager
    repository.DATABASE_PATH = old_db_path

    try:
        os.unlink(db_path)
    except:
        pass
