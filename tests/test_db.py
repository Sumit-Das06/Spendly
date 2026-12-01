import re
import sqlite3
from datetime import date

import pytest
from werkzeug.security import check_password_hash

from database import db


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    return db


def _query(sql, params=()):
    conn = db.get_db()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def test_tables_exist(temp_db):
    rows = _query("SELECT name FROM sqlite_master WHERE type = 'table'")
    names = {row["name"] for row in rows}
    assert {"users", "expenses"} <= names


def test_init_db_is_idempotent(temp_db):
    db.init_db()
    db.init_db()
    rows = _query("SELECT name FROM sqlite_master WHERE type = 'table'")
    assert {"users", "expenses"} <= {row["name"] for row in rows}


def test_foreign_keys_enabled(temp_db):
    assert _query("PRAGMA foreign_keys")[0][0] == 1


def test_seed_db_inserts_once(temp_db):
    db.seed_db()
    db.seed_db()

    assert _query("SELECT COUNT(*) FROM users")[0][0] == 1
    expenses = _query("SELECT category, date, amount FROM expenses")
    assert len(expenses) == 8
    assert {row["category"] for row in expenses} == set(db.CATEGORIES)

    month_prefix = date.today().strftime("%Y-%m-")
    for row in expenses:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["date"])
        assert row["date"].startswith(month_prefix)
        assert isinstance(row["amount"], float)


def test_demo_password_is_hashed(temp_db):
    db.seed_db()
    user = _query(
        "SELECT password_hash FROM users WHERE email = ?", ("demo@spendly.com",)
    )[0]
    assert user["password_hash"] != "demo123"
    assert check_password_hash(user["password_hash"], "demo123")


def test_duplicate_email_rejected(temp_db):
    db.seed_db()
    conn = db.get_db()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                ("Someone", "demo@spendly.com", "x"),
            )
    finally:
        conn.close()


def test_invalid_user_id_rejected(temp_db):
    conn = db.get_db()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO expenses (user_id, amount, category, date) "
                "VALUES (?, ?, ?, ?)",
                (9999, 10.0, "Food", "2026-12-01"),
            )
    finally:
        conn.close()
