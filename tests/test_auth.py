import pytest

from database import db

DEMO = {"email": "demo@spendly.com", "password": "demo123"}
REQUIRED_MSG = "Email and password are required."
INVALID_MSG = "Invalid email or password."
LOGOUT_MSG = "You have been logged out."
WELCOME_MSG = "Welcome back, Demo User!"


def _login(client, **overrides):
    data = {**DEMO, **overrides}
    return client.post("/login", data=data)


# ------------------------------------------------------------------ #
# Login                                                               #
# ------------------------------------------------------------------ #

def test_get_login_renders_form(client):
    response = client.get("/login")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'action="/login"' in html
    assert 'name="password"' in html


def test_login_success_redirects_to_profile(client):
    response = _login(client)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")


def test_login_success_sets_session(client):
    _login(client)
    with client.session_transaction() as session:
        assert session["user_id"] == 1
        assert session["user_name"] == "Demo User"


def test_login_normalises_email(client):
    response = _login(client, email="  DEMO@Spendly.com  ")
    assert response.status_code == 302
    with client.session_transaction() as session:
        assert session["user_id"] == 1


def test_login_clears_stale_session(client):
    with client.session_transaction() as session:
        session["stale"] = "x"
    _login(client)
    with client.session_transaction() as session:
        assert "stale" not in session
        assert session["user_id"] == 1


def test_login_success_flashes_welcome(client):
    _login(client)
    html = client.get("/").get_data(as_text=True)
    assert WELCOME_MSG in html


def test_login_wrong_password_shows_generic_error(client):
    response = _login(client, password="wrongpass99")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert INVALID_MSG in html
    assert 'value="demo@spendly.com"' in html
    assert "wrongpass99" not in html
    with client.session_transaction() as session:
        assert "user_id" not in session


def test_login_unknown_email_shows_same_error(client):
    response = _login(client, email="nobody@example.com")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert INVALID_MSG in html
    assert 'value="nobody@example.com"' in html


@pytest.mark.parametrize(
    "overrides",
    [{"email": ""}, {"email": "   "}, {"password": ""}, {"password": "   "}],
)
def test_login_blank_fields_required(client, overrides):
    response = _login(client, **overrides)
    assert response.status_code == 200
    assert REQUIRED_MSG in response.get_data(as_text=True)
    with client.session_transaction() as session:
        assert "user_id" not in session


def test_login_after_register(client):
    client.post(
        "/register",
        data={"name": "New User", "email": "new@example.com", "password": "password123"},
    )
    response = _login(client, email="new@example.com", password="password123")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")
    with client.session_transaction() as session:
        assert session["user_name"] == "New User"


# ------------------------------------------------------------------ #
# Navbar                                                              #
# ------------------------------------------------------------------ #

def test_navbar_logged_out_shows_sign_in(client):
    html = client.get("/").get_data(as_text=True)
    assert "Sign in" in html
    assert "Get started" in html
    assert "Log out" not in html


def test_navbar_logged_in_shows_name_and_logout(client):
    _login(client)
    html = client.get("/").get_data(as_text=True)
    assert "Demo User" in html
    assert "Log out" in html
    assert 'href="/logout"' in html
    assert "Get started" not in html


# ------------------------------------------------------------------ #
# Logout                                                              #
# ------------------------------------------------------------------ #

def test_logout_redirects_to_landing(client):
    _login(client)
    response = client.get("/logout")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_logout_clears_session(client):
    _login(client)
    client.get("/logout")
    with client.session_transaction() as session:
        assert "user_id" not in session
        assert "user_name" not in session


def test_logout_flashes_message_on_landing(client):
    _login(client)
    client.get("/")  # consume the welcome flash
    response = client.get("/logout", follow_redirects=True)
    html = response.get_data(as_text=True)
    assert response.request.path == "/"
    assert LOGOUT_MSG in html
    assert "auth-success" in html
    assert "Sign in" in html
    assert "Log out" not in html


def test_logout_when_logged_out_is_harmless(client):
    response = client.get("/logout")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_logout_is_not_stub(client):
    response = client.get("/logout", follow_redirects=True)
    assert "coming in Step 3" not in response.get_data(as_text=True)


# ------------------------------------------------------------------ #
# Footer                                                              #
# ------------------------------------------------------------------ #

def test_footer_links_use_routes(client):
    html = client.get("/").get_data(as_text=True)
    assert 'href="/terms"' in html
    assert 'href="/privacy"' in html
    assert client.get("/terms").status_code == 200
    assert client.get("/privacy").status_code == 200


# ------------------------------------------------------------------ #
# verify_user helper                                                  #
# ------------------------------------------------------------------ #

def test_verify_user_valid(app):
    user = db.verify_user("demo@spendly.com", "demo123")
    assert user is not None
    assert user["name"] == "Demo User"


def test_verify_user_wrong_password_returns_none(app):
    assert db.verify_user("demo@spendly.com", "nope") is None


def test_verify_user_unknown_email_returns_none(app):
    assert db.verify_user("ghost@example.com", "demo123") is None
