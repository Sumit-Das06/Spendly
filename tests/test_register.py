import pytest
from werkzeug.security import check_password_hash

import app as app_module
from database import db

VALID = {"name": "Test User", "email": "Test@Example.com", "password": "password123"}
SUCCESS_MSG = "Account created — please sign in"
DUPLICATE_MSG = "An account with that email already exists."


def _query(sql, params=()):
    conn = db.get_db()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def _user_count():
    return _query("SELECT COUNT(*) FROM users")[0][0]


def _post(client, **overrides):
    data = {**VALID, **overrides}
    return client.post("/register", data=data)


def test_get_register_renders_form(client):
    response = client.get("/register")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'action="/register"' in html
    assert 'name="password"' in html
    assert 'minlength="8"' in html


def test_register_success_redirects_to_login(client):
    response = _post(client)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_register_success_flashes_message(client):
    response = client.post("/register", data=VALID, follow_redirects=True)
    html = response.get_data(as_text=True)
    assert response.request.path == "/login"
    assert SUCCESS_MSG in html
    assert "auth-success" in html


def test_register_stores_lowercased_email_and_hash(client):
    _post(client)
    rows = _query("SELECT name, email, password_hash FROM users WHERE email = ?",
                  ("test@example.com",))
    assert len(rows) == 1
    row = rows[0]
    assert row["name"] == "Test User"
    assert row["password_hash"] != "password123"
    assert check_password_hash(row["password_hash"], "password123")


def test_register_duplicate_email(client):
    _post(client)
    response = _post(client, email="TEST@example.com")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert DUPLICATE_MSG in html
    assert 'value="Test User"' in html
    assert 'value="test@example.com"' in html
    assert len(_query("SELECT id FROM users WHERE email = ?", ("test@example.com",))) == 1


def test_register_duplicate_of_demo_user(client):
    response = _post(client, email="demo@spendly.com")
    assert response.status_code == 200
    assert DUPLICATE_MSG in response.get_data(as_text=True)


def test_register_short_password(client):
    before = _user_count()
    response = _post(client, password="abcde")
    assert response.status_code == 200
    assert "Password must be at least 8 characters." in response.get_data(as_text=True)
    assert _user_count() == before


@pytest.mark.parametrize("email", ["foo", "foo@bar", "@bar.com", "foo@.com", "foo@bar."])
def test_register_invalid_email(client, email):
    before = _user_count()
    response = _post(client, email=email)
    assert response.status_code == 200
    assert "Please enter a valid email address." in response.get_data(as_text=True)
    assert _user_count() == before


@pytest.mark.parametrize(
    "overrides",
    [
        {"name": "", "email": "", "password": ""},
        {"name": "   "},
        {"email": "   "},
        {"password": ""},
        {"password": "        "},
    ],
)
def test_register_blank_fields(client, overrides):
    before = _user_count()
    response = _post(client, **overrides)
    assert response.status_code == 200
    assert "All fields are required." in response.get_data(as_text=True)
    assert _user_count() == before


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "foo", "password": "secretpass99"},
        {"password": "short7x"},
        {"email": "demo@spendly.com", "password": "secretpass99"},
    ],
)
def test_password_never_echoed(client, overrides):
    response = _post(client, **overrides)
    assert overrides["password"] not in response.get_data(as_text=True)


def test_demo_user_unaffected(client):
    _post(client)
    rows = _query("SELECT name, password_hash FROM users WHERE email = ?",
                  ("demo@spendly.com",))
    assert len(rows) == 1
    assert rows[0]["name"] == "Demo User"
    assert check_password_hash(rows[0]["password_hash"], "demo123")
    assert _user_count() == 2


def test_register_does_not_log_in(client):
    _post(client)
    with client.session_transaction() as session:
        assert "user_id" not in session


def test_create_user_race_returns_duplicate_error(client, monkeypatch):
    monkeypatch.setattr(app_module, "get_user_by_email", lambda email: None)
    before = _user_count()
    response = _post(client, email="demo@spendly.com")
    assert response.status_code == 200
    assert DUPLICATE_MSG in response.get_data(as_text=True)
    assert _user_count() == before


def test_create_user_and_get_user_by_email(app):
    user_id = db.create_user("Unit User", "unit@example.com", "password123")
    assert isinstance(user_id, int)

    row = db.get_user_by_email("unit@example.com")
    assert row is not None
    assert row["id"] == user_id
    assert row["name"] == "Unit User"

    assert db.create_user("Again", "unit@example.com", "password123") is None
    assert db.get_user_by_email("nobody@example.com") is None


def test_name_is_escaped(client):
    response = _post(client, name="<b>x</b>", email="foo")
    html = response.get_data(as_text=True)
    assert "&lt;b&gt;x&lt;/b&gt;" in html
    assert "<b>x</b>" not in html
