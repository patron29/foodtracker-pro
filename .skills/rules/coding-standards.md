# Coding standards — foodtracker-pro

Always-on rules for every change. Each rule traces to a real repo file.

## Language and strictness

- Python 3.11 (`runtime.txt` pins `python-3.11.0`; CI uses setup-python
  3.11). Backend deps pinned in `backend/requirements.txt`: Flask 2.3.0,
  Flask-CORS 4.0.0, requests 2.31.0, pytest 7.4.0, pytest-cov 4.1.0,
  Werkzeug 2.3.7. Keep pins exact; do not upgrade casually.
- Lint gate: `flake8 backend/app.py --select=E9,F63,F7,F82
  --show-source --statistics` (selectors inline in
  `.github/workflows/test-and-deploy.yml`; there is no flake8 config
  file). Fatal errors must be zero.
- Change only the files the task needs. No re-architecting, renames, or
  migrations as a side effect. The backend is one file (`backend/app.py`,
  ~534 lines) and the frontend is one file (`frontend/index.html`,
  ~53 KB) — keep it that way unless the owner asks for a split.

## Imports and module layout

- Backend: everything lives in `backend/app.py` (auth, food entries,
  friends/feed, USDA search + demo food list, static frontend serving,
  `init_db()` schema). Tests live in `backend/tests/test_api.py` with an
  empty `backend/tests/__init__.py` package marker. New backend code goes
  in `app.py` next to its route group; new tests go in `test_api.py`.
- Frontend: `frontend/index.html` holds inline CSS + React 18 via CDN
  (`react.production.min.js`, `react-dom`, `@babel/standalone`) with
  in-browser JSX. No build step, no bundler, no package.json — do not
  add one unasked. PWA shell: `frontend/manifest.json`
  (theme `#4CAF50`) + `frontend/service-worker.js`
  (`CACHE_NAME foodtracker-v1`, cache-first for `/`, index.html,
  manifest, icons) + `icon-192.png` / `icon-512.png`.
- Auth boundary: API auth is a raw hex token in the `Authorization`
  header with NO `Bearer` prefix, 30-day expiry, stored in the `tokens`
  table. Keep that contract; clients already send it.

## Domain conventions

Conventions below are observed in `backend/app.py` — follow them:

- **Passwords:** currently unsalted SHA-256 in `hash_password`
  (app.py:64). Do not extend this scheme to new code; new password
  handling must use `werkzeug.security.generate_password_hash` /
  `check_password_hash` (Werkzeug 2.3.7 is already a dependency).
  Migrating existing hashes is TODO(owner).
- **Nutrition values:** `meal_name` + `calories`, `protein`, `carbs`,
  `fats` per entry; `GET /api/food/stats` aggregates per day. Validate
  types/ranges on write and return 400s — the current `add_food`
  (app.py:136-144) KeyErrors on missing keys, which is a bug, not a
  pattern to copy.
- **Dates:** `?date=` query param filters diary/stats/friend-food reads.
  Keep the existing string format the frontend sends; do not invent a
  new date scheme.
- **API error shape:** JSON error bodies with the fitting status
  (400 validation, 401 auth, 403 not-friends). Never leak raw SQLite
  errors to clients.
- **Logging:** no logging framework exists in the repo. Do not add
  print-debug noise; never log tokens, passwords, or full user rows.

## Third-party usage limits

- USDA FoodData Central search API: key from the `USDA_API_KEY` env var
  (default `DEMO_KEY`). The ~100-item hard-coded demo/restaurant food
  list in `app.py` is the fallback when the API fails — keep the
  fallback working when touching search.
- `CORS(app)` in app.py:12 is wide open (no origins). Do not widen it
  further; restricting it to the deployed origin is TODO(owner).
- React/Babel load from CDN at runtime and are NOT cached by the
  service worker (shell only). Do not add more CDN scripts without
  pinning versions; adding SRI hashes is TODO(owner).
