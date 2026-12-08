"""Initialization failures must release SQLite handles before another request retries."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from freehand import workbench_state


@pytest.mark.parametrize("failure", ["permissions", "ui schema", "revision schema"])
def test_connection_is_closed_when_database_initialization_fails(monkeypatch, failure):
    opened = []
    connect = sqlite3.connect

    class Connection(sqlite3.Connection):
        def execute(self, sql, *args, **kwargs):
            if (failure == "ui schema" and sql.startswith("CREATE TABLE IF NOT EXISTS ui")
                    or failure == "revision schema" and sql.startswith("CREATE TABLE IF NOT EXISTS revisions")):
                raise sqlite3.OperationalError("fixture schema failure")
            return super().execute(sql, *args, **kwargs)

    def record(*args, **kwargs):
        db = connect(*args, **kwargs, factory=Connection)
        opened.append(db)
        return db

    monkeypatch.setattr(sqlite3, "connect", record)
    if failure == "permissions":
        chmod = Path.chmod

        def deny(path, *args, **kwargs):
            if path.name == "workbench.sqlite3":
                raise PermissionError("fixture permissions failure")
            return chmod(path, *args, **kwargs)

        monkeypatch.setattr(Path, "chmod", deny)
    with pytest.raises((PermissionError, sqlite3.OperationalError)):
        workbench_state.read()
    assert len(opened) == 1
    try:
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            opened[0].execute("SELECT 1")
    finally:
        opened[0].close()
