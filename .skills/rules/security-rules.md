# Security rules — foodtracker-pro

Always-on rules for every change. Each rule traces to a real repo file.
Known weaknesses are listed honestly — do not copy them into new code.

## Authentication and passwords

- API auth is a random hex token in the raw `Authorization` header (no
  `Bearer` prefix), 30-day expiry, stored in the SQLite `tokens`
  table (`backend/app.py`). Every `/api/*` route except register/login
  must verify the token and return 401 otherwise.
- Passwords are stored as salted PBKDF2 (`hash_password`). New ones need 8
  characters. An old unsalted hash is accepted once and replaced at login.
- Read input with `json_body`, `clean_text` and `clean_number`; they answer
  400. Login, registration and account deletion count tries through
  `start_attempt`. The counts live in the database file, so on Vercel they are
  per server instance.
- `DELETE /api/account` erases everything stored about a person. A new table
  with personal data is added there, and `frontend/privacy.html` is kept true.

## Secrets and env vars

- Only two env vars exist: `PORT` (default 5000) and `USDA_API_KEY`
  (default `DEMO_KEY`). There is no `.env` file or example in the
  repo. Never commit real keys; new var names must be added to
  `SKILLS.md` in the same change.
- Never log tokens, passwords, or full user rows.

## Transport, CORS, and serving

- No other site may call the API: there are no CORS headers. Do not add them.
- `vercel.json` sends the security headers. A new outside script, style or
  address is added to its content security policy, or browsers block it.
- `app.run(..., debug=True)` (app.py:534) must not reach production;
  gating debug on an env var and documenting a real WSGI server
  (gunicorn) for deploy is TODO(owner).
- The catch-all static route answers `index.html` for `NotFound` only; do not
  add bare `except:` clauses.

## Data and dependencies

- SQLite file `foodtracker.db` is created at runtime in the working
  directory by `init_db()` (tables: `users`, `food_entries`,
  `friendships` with `accepted_at`, `auth_attempts`, `tokens`). It will not persist
  on Railway/Render ephemeral disks and breaks multi-instance
  deploys — document or fix per the owner's decision (TODO(owner)).
- Friends' food (`GET /api/friends/<id>/food`) and the feed
  (`GET /api/feed`) must only expose entries of accepted friends;
  new read endpoints must enforce the same check and return 403 for
  non-friends.
- Frontend loads React 18 + Babel from CDN with no SRI hashes and the
  service worker does not cache them. Do not add secrets or
  authenticated fetches with tokens in URLs to the frontend.
