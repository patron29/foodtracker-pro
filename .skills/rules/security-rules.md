# Security rules — foodtracker-pro

Always-on rules for every change. Each rule traces to a real repo file.
Known weaknesses are listed honestly — do not copy them into new code.

## Authentication and passwords

- API auth is a random hex token in the raw `Authorization` header (no
  `Bearer` prefix), 30-day expiry, stored in the SQLite `tokens`
  table (`backend/app.py`). Every `/api/*` route except register/login
  must verify the token and return 401 otherwise.
- Passwords are currently unsalted SHA-256 (`hash_password`,
  app.py:64). This is a known weakness: new password code must use
  `werkzeug.security.generate_password_hash` / `check_password_hash`
  (Werkzeug 2.3.7 is already pinned in `backend/requirements.txt`).
  Migrating existing hashes is TODO(owner).
- Validate all input with `json_body`, `clean_text` and `clean_number`; they
  answer 400. Login and registration are rate limited through the
  `auth_attempts` table, which all instances share.

## Secrets and env vars

- Env vars are listed in `.env.example`. Never commit real values; new var
  names must be added there and to `SKILLS.md` in the same change.
- Never log tokens, passwords, or full user rows.

## Transport, CORS, and serving

- No other origin may call the API unless it is listed in `ALLOWED_ORIGINS`.
- `app.run(..., debug=True)` (app.py:534) must not reach production;
  gating debug on an env var and documenting a real WSGI server
  (gunicorn) for deploy is TODO(owner).
- New routes must not add bare `except:` clauses.

## Data and dependencies

- `DATABASE_URL` selects Postgres; otherwise a local SQLite file is used.
  `storage_problem()` refuses a temporary file in production. Keep it that way.
- A row in `friendships` shares nothing until `accepted_at` is set, and only
  the person who was asked can set it.
- Friends' food (`GET /api/friends/<id>/food`) and the feed
  (`GET /api/feed`) must only expose entries of accepted friends;
  new read endpoints must enforce the same check and return 403 for
  non-friends.
- Frontend loads React 18 + Babel from CDN with no SRI hashes and the
  service worker does not cache them. Do not add secrets or
  authenticated fetches with tokens in URLs to the frontend.
