# Spec: Login and Logout

## Overview
This step lets a registered user sign in and sign out of Spendly. `GET /login` renders a form that posts to `/login`, but the route does not accept POST, so submitting it returns 405. `/logout` is still a raw-string stub. This step adds POST handling to `/login`. The route looks up the user by email and checks the password against the stored werkzeug hash. On success it stores the user's id and name in Flask's signed `session` cookie. `/logout` clears the session and redirects to the landing page. The navbar changes with login state: logged-out visitors see "Sign in" / "Get started", and logged-in users see their name and a "Log out" link. Registration (Step 2) is already in place. Session-based login is what the profile page (Step 4) and all expense routes (Steps 7–9) will use to identify the current user.

## Depends on
- **Step 1 — Database setup:** the `users` table, `get_db()` with `PRAGMA foreign_keys = ON`, and the seeded demo user (`demo@spendly.com` / `demo123`).
- **Step 2 — Registration:** `get_user_by_email()` in `database/db.py`, `app.secret_key`, and flash message display on `login.html`.

## Routes
- `GET /login` — renders the sign-in form. Already exists and stays unchanged in behaviour. Public.
- `POST /login` — validates input, authenticates the user, sets `session["user_id"]` and `session["user_name"]`, flashes "Welcome back, <name>!" and redirects to `url_for('profile')`. On failure it re-renders `login.html` with `error` and the submitted `email`. Public.
- `GET /logout` — replaces the raw-string stub. Clears the session, flashes "You have been logged out.", and redirects to `url_for('landing')`. Public. Visiting it while logged out is harmless and still redirects.

No other new routes. `/profile` stays a stub. It only becomes the post-login redirect target.

## Database changes
No database changes. The existing `users` table already stores `password_hash`.

No new DB helpers are required. The route uses the existing `get_user_by_email(email)`. Password verification uses `werkzeug.security.check_password_hash` against `user["password_hash"]`. It is not a DB query, so it may live in the route or in a small `verify_user(email, password)` helper in `database/db.py`. The helper is preferred, because it keeps the route to "fetch, decide, render".
- `verify_user(email, password)` (optional, preferred) — returns the user `sqlite3.Row` if the email exists and the password matches, otherwise `None`.

## Templates
- **Create:** none.
- **Modify:**
  - `templates/login.html`:
    - Echo the submitted email back into the email input with `value="{{ email or '' }}"`. Never echo the password.
    - The existing flash block and `{% if error %}` block stay as they are.
  - `templates/base.html`:
    - Make the navbar conditional on `session.get("user_id")`:
      - Logged in: show the user's name (`session.user_name`) and a "Log out" link to `url_for('logout')`.
      - Logged out: keep the current "Sign in" / "Get started" links.
    - Replace the hardcoded footer links `href="/terms"` and `href="/privacy"` with `url_for('terms')` and `url_for('privacy')`. This fixes an existing CLAUDE.md violation in a file this step already touches.
  - `templates/landing.html`: display flashed messages so the "You have been logged out." message appears after the logout redirect. Reuse the `.auth-success` / `.auth-error` classes, or a shared flash partial in `base.html`. Do not create the same markup twice.

## Files to change
- `app.py`:
  - Import `session` from flask (and `verify_user` if added).
  - Change `/login` to `methods=["GET", "POST"]` and add the POST handling.
  - Replace the `/logout` stub with a real implementation.
- `database/db.py` — add `verify_user()` (optional, see above). Import `check_password_hash`.
- `templates/login.html` — echo the email back.
- `templates/base.html` — conditional navbar, plus `url_for` footer links.
- `templates/landing.html` — flash message display, unless it is handled centrally in `base.html`.
- `static/css/style.css` — styles for the logged-in nav state (e.g. `.nav-user`). Use existing CSS variables only.
- `CLAUDE.md` — update the routes table to mark `GET /login` (POST added) and `GET /logout` as implemented.

## Files to create
- `tests/test_auth.py` — route tests using the `app` / `client` fixtures from `tests/conftest.py` (temp DB via monkeypatched `DB_PATH`).

## New dependencies
No new dependencies. `check_password_hash` ships with werkzeug, which is already pinned.

## Rules for implementation
- No SQLAlchemy or ORMs. Use raw `sqlite3` through `get_db()` only.
- Parameterised queries only (`?` placeholders). Never use f-strings or concatenation in SQL.
- Passwords are checked with werkzeug `check_password_hash`. Never compare plaintext, and never store or log passwords.
- Use CSS variables and never hardcode hex values. Do not use inline `<style>` tags.
- All templates extend `base.html`.
- Keep all DB logic in `database/db.py`. The route only calls helpers.
- Use `url_for()` for every internal link, form action and redirect.
- Login validation, done server-side in the route:
  - Strip whitespace from `email` and lowercase it, as registration does.
  - If email or password is blank, show "Email and password are required."
  - If the email is unknown or the password is wrong, show the **same** generic error, "Invalid email or password." Never reveal which part failed.
- On login failure, re-render `login.html` with HTTP 200 and keep the email filled in. Do not use `abort()` for user input errors.
- On login success, call `session.clear()` before setting `session["user_id"]` and `session["user_name"]`, so no stale data from a previous session carries over.
- Logout uses `session.clear()`. Do not just pop one key.
- Do not add a `login_required` decorator or protect routes yet. That arrives with Step 4 (profile) and the expense steps.
- Do not implement `/profile` or any expense stubs.
- Keep port 5001.

## Definition of done
- [ ] `python app.py` starts on port 5001 without errors.
- [ ] Signing in as `demo@spendly.com` / `demo123` redirects to `/profile` (still the stub text). The navbar on the next rendered page shows "Demo User" and a "Log out" link.
- [ ] Signing in with `  DEMO@Spendly.com  ` (mixed case, padded) also succeeds.
- [ ] A wrong password shows "Invalid email or password.", keeps the email filled in, and leaves the password field empty.
- [ ] An unregistered email shows the exact same "Invalid email or password." message.
- [ ] Blank email or password shows "Email and password are required."
- [ ] A user who registers through `/register` can immediately sign in with the new credentials.
- [ ] Clicking "Log out" redirects to `/`, shows "You have been logged out.", and the navbar returns to "Sign in" / "Get started".
- [ ] Visiting `/logout` while logged out redirects to `/` without error.
- [ ] After logout, the session cookie no longer contains `user_id` (check with the test client's `session_transaction()`).
- [ ] Footer "Terms" and "Privacy" links render via `url_for` and still work.
- [ ] `/logout` no longer returns a raw string.
- [ ] `pytest` passes, including the existing `tests/test_db.py` and `tests/test_register.py` and the new `tests/test_auth.py`.
