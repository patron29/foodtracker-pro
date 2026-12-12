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
- `POST /api/register`, `POST /api/login`, and `POST /api/food` assume
  `request.json` is non-null and (login, app.py:103-112; add_food,
  app.py:136-144) hash/index fields without null checks — missing
  fields crash instead of returning 400. New endpoints must validate
  input and return 400s; fixing the existing endpoints is TODO(owner)
  unless the task covers them.

## Secrets and env vars

- Only two env vars exist: `PORT` (default 5000) and `USDA_API_KEY`
  (default `DEMO_KEY`). There is no `.env` file or example in the
  repo. Never commit real keys; new var names must be added to
  `SKILLS.md` in the same change.
- Never log tokens, passwords, or full user rows.

## Transport, CORS, and serving

- `CORS(app)` (app.py:12) allows all origins. Do not rely on it as a
  security boundary; restricting origins is TODO(owner).
- `app.run(..., debug=True)` (app.py:534) must not reach production;
  gating debug on an env var and documenting a real WSGI server
  (gunicorn) for deploy is TODO(owner).
- The catch-all static route (app.py:528) uses a bare `except:` that
  masks backend errors as `index.html`. Narrowing it to `NotFound` is
  TODO(owner); new routes must not add bare `except:` clauses.

## Data and dependencies

- SQLite file `foodtracker.db` is created at runtime in the working
  directory by `init_db()` (tables: `users`, `food_entries`,
  `friends` with bidirectional rows, `tokens`). It will not persist
  on Railway/Render ephemeral disks and breaks multi-instance
  deploys — document or fix per the owner's decision (TODO(owner)).
- Friends' food (`GET /api/friends/<id>/food`) and the feed
  (`GET /api/feed`) must only expose entries of accepted friends;
  new read endpoints must enforce the same check and return 403 for
  non-friends.
- Frontend loads React 18 + Babel from CDN with no SRI hashes and the
  service worker does not cache them. Do not add secrets or
  authenticated fetches with tokens in URLs to the frontend.
