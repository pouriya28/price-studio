"""Local SQLite storage: department tags and export history."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path

DEPARTMENTS = ["کافه", "رستوران", "آبمیوه"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS departments (
    code TEXT, name TEXT, department TEXT NOT NULL, PRIMARY KEY (code, name));
CREATE TABLE IF NOT EXISTS history (
    created_at TEXT DEFAULT CURRENT_TIMESTAMP, source TEXT,
    code TEXT, name TEXT, old_price TEXT, new_price TEXT);
"""


class Store:
    def __init__(self, path: Path | None = None):
        self.path = path or Path(os.getenv("APPDATA") or Path.home()) / "PriceStudio" / "data.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript(SCHEMA)

    def _write(self, sql: str, rows: list[tuple]) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:  # one transaction
            db.executemany(sql, rows)

    def departments(self) -> dict[tuple[str, str], str]:
        # keyed by code + name: different Baran databases reuse the same codes
        with closing(sqlite3.connect(self.path)) as db:
            return {(c, n): d for c, n, d in db.execute("SELECT * FROM departments")}

    def set_department(self, products, department: str) -> None:
        if department:
            self._write("INSERT OR REPLACE INTO departments VALUES (?, ?, ?)",
                        [(p.code, p.name, department) for p in products])
        else:
            self._write("DELETE FROM departments WHERE code = ? AND name = ?",
                        [(p.code, p.name) for p in products])

    def log_export(self, source: str, changes) -> None:
        self._write("INSERT INTO history (source, code, name, old_price, new_price) "
                    "VALUES (?, ?, ?, ?, ?)",
                    [(source, p.code, p.name, str(r.old), str(r.new)) for p, r in changes])