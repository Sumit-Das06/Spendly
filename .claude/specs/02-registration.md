# Spec: Registration

## Overview
This step lets a new visitor create a Spendly account. Right now `GET /register` only renders the form, and the form posts to `/register`, which does not accept POST, so submitting it returns 405. This step makes `/register` accept POST. The route validates the name, email and password, hashes the password with werkzeug and stores the new user in the `users` table. On success it redirects to the login page with a success message. On failure it re-renders the form with a clear error and keeps the values the user entered. User storage is built here, before login/logout (Step 3) and the profile page (Step 4) are built on top of it.

## Depends on
- **Step 1 — Database setup:** the `users` table, `get_db()` with `PRAGMA foreign_keys = ON`, and `init_db()` / `seed_db()` running on startup.

## Routes
- `GET /register` — renders the registration form. Already exists and stays unchanged. Public.
- `POST /register` — validates the input, creates the user, then redirects to `url_for('login')` with a success flash. If the input is invalid, it re-renders `register.html` with `error` and the submitted `name`/`email`. Public.

`GET /login` is untouched. It only gains the ability to display the flashed success message.

## Database changes
No database changes. The existing `users` table (`id`, `name`, `email UNIQUE`, `password_hash`, `created_at`) already supports registration.

Add these helpers to `database/db.py`. Queries must use `?` placeholders only.
- `get_user_by_email(email)` — returns the `sqlite3.Row` for that email, or `None`.
- `create_user(name, email, password)` — hashes the password with `werkzeug.security.generate_password_hash`, inserts the user and returns the new user `id`. If the email already exists, it catches `sqlite3.IntegrityError` and returns `None` (a safety net for races; the route checks for duplicates first).

## Templates
- **Create:** none.
- **Modify:**
  - `templates/register.html`:
    - Change `action="/register"` to `action="{{ url_for('register') }}"`.
    - Echo submitted values back into the inputs with `value="{{ name or '' }}"` and `value="{{ email or '' }}"`. Never echo the password.
    - Add `minlength="8"` to the password input.
  - `templates/login.html`: render flashed messages above the form, using `get_flashed_messages(with_categories=true)`, so the "Account created" message appears after the redirect.

## Files to change
- `app.py`:
  - Import `request`, `redirect`, `url_for`, `flash` and `abort`, plus the new db helpers.
  - Set `app.secret_key` from `os.environ.get("SECRET_KEY", "dev-secret-change-me")`. Flash needs it.
  - Change the `/register` route to `methods=["GET", "POST"]` and add the POST handling.
- `database/db.py` — add `get_user_by_email()` and `create_user()`.
- `templates/register.html` — the changes listed above.
- `templates/login.html` — the flash message display.
- `static/css/style.css` — add an `.auth-success` class styled like `.auth-error`, using `--accent` / `--accent-light` variables only.

## Files to create
- `tests/test_register.py` — route tests using the Flask test client against a temp DB, by monkeypatching `database.db.DB_PATH` as `tests/test_db.py` does.

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs. Use raw `sqlite3` through `get_db()` only.
- Parameterised queries only (`?` placeholders). Never use f-strings or concatenation in SQL.
- Hash passwords with werkzeug (`generate_password_hash`). Never store or log plaintext.
- Use CSS variables and never hardcode hex values. Do not use inline `<style>` tags.
- All templates extend `base.html`.
- Keep all DB logic in `database/db.py`. The route only calls helpers.
- Use `url_for()` for every internal link and form action.
- Validation, done server-side in the route:
  - Strip whitespace from `name` and `email`, and lowercase `email`.
  - `name`, `email` and `password` are all required. Error: "All fields are required."
  - The email must contain `@` and a `.` after it. Error: "Please enter a valid email address."
  - The password must be at least 8 characters. Error: "Password must be at least 8 characters."
  - If the email is already registered, show "An account with that email already exists."
- On validation failure, re-render with HTTP 200. Do not redirect, and do not use `abort()` for user input errors.
- Do **not** log the user in or set `session["user_id"]`. That belongs to Step 3.
- Do not implement `/logout`, `/profile` or any expense stubs.
- Keep port 5001.

## Definition of done
- [ ] `python app.py` starts on port 5001 without errors.
- [ ] Visiting `/register` shows the form, and its action uses `url_for` (check the page source).
- [ ] Submitting valid details (e.g. "Test User", `Test@Example.com`, `password123`) redirects to `/login`, which shows an "Account created — please sign in" success message.
- [ ] The new row exists in `users` with email `test@example.com` (lowercased), and `password_hash` is a werkzeug hash, not the plaintext.
- [ ] Registering again with the same email shows "An account with that email already exists." on the form, with name and email still filled in.
- [ ] Submitting a 5-character password shows the length error and creates no row.
- [ ] Submitting an invalid email such as `foo` shows the email error.
- [ ] Submitting blank or whitespace-only fields shows "All fields are required."
- [ ] The password field is never re-filled after an error.
- [ ] The demo user (`demo@spendly.com`) still exists and is unaffected.
- [ ] `pytest` passes, including the existing `tests/test_db.py` and the new `tests/test_register.py`.
