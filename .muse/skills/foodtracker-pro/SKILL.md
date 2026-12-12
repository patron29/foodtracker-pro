# foodtracker-pro — agent skill

Working playbook for an agent opening the foodtracker-pro repo
(`patron29/foodtracker-pro`). There is no README, AGENTS.md, or
CONTRIBUTING.md in the repo; this skill is the starting point.

## What it is

Social food diary / meal-tracking app with friends and a shared feed.
Users register, log meals (calories + protein/carbs/fats), search a food
database, add friends, and see friends' entries in a feed. The Flask
backend also serves the frontend, so the whole app runs from one
process. Remote: `https://github.com/patron29/foodtracker-pro.git`,
branch `main`, HEAD `76e4f45` as of the Dec 12, 2026 inspection.

## Stack

- Backend: Flask 2.3.0 + Flask-CORS 4.0.0 + requests 2.31.0,
  Werkzeug 2.3.7, SQLite (`foodtracker.db`, created at runtime via
  `init_db()`), token auth (random hex tokens, 30-day expiry).
- Frontend: single-file React 18 via CDN (`react.production.min.js`,
  `react-dom`, `@babel/standalone`), inline CSS + JSX in one 53 KB
  `index.html`. No build step, no bundler, no package.json.
- PWA: `manifest.json` + `service-worker.js` (cache-first for the
  shell: `/`, `index.html`, manifest, icons).
- External: USDA FoodData Central search API (key from `USDA_API_KEY`
  env var, defaults to `DEMO_KEY`); large hard-coded demo/restaurant
  food list in `app.py` as fallback when the API fails.
- Tests: pytest 7.4.0 + pytest-cov 4.1.0. CI lints with flake8
  (fatal-error selectors only).
- Deploy: Railway (`railway.json`, NIXPACKS builder, start command
  `cd backend && python app.py`), `Procfile` carries the same command,
  `runtime.txt` pins `python-3.11.0`. Note: the CI workflow's deploy
  step mentions Render auto-deploying from `main` — that contradicts
  the Railway config; treat the deploy target as undecided until the
  owner confirms.

## Exact commands

All commands below come from files in the repo (CI workflow,
Procfile, railway.json, test docstring). Nothing was run during
inspection.

```bash
cd backend && pip install -r requirements.txt   # install (CI also: pip install pytest pytest-cov)
cd backend && python app.py                     # run app (Procfile + railway.json; serves API + frontend, default port 5000)
cd backend && pytest tests/ --cov=. --cov-report=html   # backend tests, as CI runs them
flake8 backend/app.py --select=E9,F63,F7,F82 --show-source --statistics  # CI lint gate (CI pip-installs flake8 first)
```

Env vars (names only): `PORT` (default 5000), `USDA_API_KEY`
(default `DEMO_KEY`). No `.env` file or example exists.

## Where things live

```text
backend/app.py            # entire backend (~534 lines): auth, food entries,
                          # friends/feed, USDA search + ~100-item demo food list,
                          # static frontend serving; DB schema in init_db()
backend/requirements.txt  # Flask, Flask-CORS, requests, pytest, pytest-cov, Werkzeug (all pinned)
backend/tests/test_api.py # 7 pytest tests: health, register, login, search auth,
                          # search with auth, log food, get diary
backend/tests/__init__.py # empty package marker
frontend/index.html       # entire frontend (~53 KB): inline CSS + React-via-CDN app
frontend/manifest.json    # PWA manifest (name, icons, theme #4CAF50)
frontend/service-worker.js# cache-first shell caching (CACHE_NAME foodtracker-v1)
frontend/icon-192.png / icon-512.png  # PWA icons
Procfile                  # web: cd backend && python app.py
railway.json              # Railway NIXPACKS build + start command
runtime.txt               # python-3.11.0
.github/workflows/test-and-deploy.yml  # CI: install, pytest with coverage, flake8 fatals, deploy note
```

API routes (all in `backend/app.py`; auth = raw token in the
`Authorization` header, no `Bearer` prefix):

- `POST /api/register`, `POST /api/login` → `{token, username, user_id}`
- `POST /api/food`, `GET /api/food[?date=]`, `GET /api/food/stats[?date=]`
- `GET /api/food/search?query=` (also accepts `?q=`, min 2 chars)
- `GET /api/users/search?q=`, `POST /api/friends`, `GET /api/friends`,
  `GET /api/friends/<id>/food[?date=]`, `GET /api/feed`
- `GET /`, `GET /<path>` — serve the frontend (SPA fallback to index.html)

SQLite tables: `users`, `food_entries`, `friends` (bidirectional rows),
`tokens`.

## Bootstrap (agent run steps)

1. Read this skill, then `backend/app.py` (`init_db()` for the schema,
   route table above for behavior).
2. Install deps and start the app exactly as CI/Procfile do:
   `cd backend && pip install -r requirements.txt`, then
   `cd backend && python app.py`. Open `http://localhost:5000/`.
3. Run the suite from `backend/`: `pytest tests/ --cov=. --cov-report=html`.
4. Run the CI lint gate: `flake8 backend/app.py
   --select=E9,F63,F7,F82 --show-source --statistics`.
5. Before calling a change done: tests + lint gate pass, and the
   frontend still loads at `/` (the catch-all route means backend
   errors can surface as the SPA shell — check API responses too).

## Buff up (concrete agentic improvements from inspection)

- **Passwords are unsalted SHA-256** (`hash_password`, app.py:64).
  Migrate to `werkzeug.security.generate_password_hash` /
  `check_password_hash` (Werkzeug is already a dependency) with a
  migration path for existing hashes.
- **`debug=True` in production** (app.py:534) plus `app.run` as the
  server. Gate debug on an env var and document a real WSGI server
  (gunicorn) for Railway/Render.
- **Login crashes on missing fields** (app.py:103-112): no null check
  on `username`/`password` before hashing, and `request.json` is
  assumed non-null in register/login/add_food. Add the same 400
  validation register has.
- **`add_food` trusts the client blindly** (app.py:136-144):
  `data['meal_name']`/`data['calories']` KeyError on missing keys, no
  type/range validation. Validate and return 400s.
- **Bare `except:` in the static route** (app.py:528) masks backend
  errors as `index.html`. Narrow it to `NotFound`.
- **SQLite file in the working directory** (`foodtracker.db`) will not
  persist on Railway/Render ephemeral disks and breaks multi-instance
  deploys. Document the limitation or move to Postgres.
- **Tests hit the real dev DB**: the fixture calls `init_db()` on
  `foodtracker.db` with fixed usernames (`testuser`, `testuser2`, …),
  so a second run against the same file can fail on UNIQUE conflicts.
  Point tests at a temp DB (env var or fixture) and add negative-path
  tests (401s, 400s, 403 not-friends, expired tokens).
- **Settle the deploy target**: `railway.json` says Railway, the CI
  step says Render. Confirm one, delete/refresh the other, and add the
  live URL to a new README.
- **Add the missing docs**: README (what it is, setup, API summary),
  AGENTS.md, `.env.example` (`PORT`, `USDA_API_KEY`). There are none.
- **Frontend is one 53 KB file on CDN React + in-browser Babel**:
  fine for now, but any growth deserves a split (CSS/JS files) and a
  pinned SRI-hashed CDN or vendored build; the service worker caches
  only the shell, not the CDN scripts.
- **CORS is wide open** (`CORS(app)` with no origins). Restrict to the
  deployed frontend origin.
