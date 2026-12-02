import pytest

from database import db
from app import app as flask_app


@pytest.fixture
def app(tmp_path, monkeypatch):
    """Flask app wired to a fresh, seeded temp database.

    get_db() reads db.DB_PATH at call time, so patching the module global
    redirects every helper the routes call. pytest-flask supplies `client`.
    """
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    db.seed_db()
    monkeypatch.setitem(flask_app.config, "TESTING", True)
    return flask_app
