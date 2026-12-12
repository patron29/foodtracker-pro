# foodtracker-pro — project skill playbook

Working playbook for an agent opening the foodtracker-pro repo
(`patron29/foodtracker-pro`, branch `main`). There is no README,
AGENTS.md, or CONTRIBUTING.md; start with `SKILLS.md`, the rules in
`.skills/rules/`, and this file. Prime source:
`.muse/skills/foodtracker-pro/SKILL.md` (verified against the repo on
Dec 12, 2026).

## What it is

Social food diary / meal-tracking app with friends and a shared feed.
Users register, log meals (calories + protein/carbs/fats), search a
food database, add friends, and see friends' entries in a feed. The
Flask backend also serves the frontend, so the whole app runs from one
process (`cd backend && python app.py`, default port 5000).

## Stack

- Backend: Flask 2.3.0 + Flask-CORS 4.0.0 + requests 2.31.0,
  Werkzeug 2.3.7, SQLite (`foodtracker.db`, created at runtime via
  `init_db()`), token auth (random hex tokens, 30-day expiry, raw
  token in `Authorization` header, no `Bearer` prefix).
- Frontend: single-file React 18 via CDN in one 53 KB
  `frontend/index.html` (inline CSS + JSX, in-browser Babel). No
  build step, no bundler, no package.json.
- PWA: `frontend/manifest.json` + `frontend/service-worker.js`
  (cache-first shell: `/`, index.html, manifest, icons;
  `CACHE_NAME foodtracker-v1`).
- External: USDA FoodData Central search API (`USDA_API_KEY`, default
  `DEMO_KEY`); hard-coded demo/restaurant food list in `app.py` as
  fallback.
- Tests: pytest 7.4.0 + pytest-cov 4.1.0, 7 tests in
  `backend/tests/test_api.py`. CI lints with flake8 fatal-error
  selectors only (`E9,F63,F7,F82`).
- Deploy: Railway (`railway.json`, NIXPACKS, `cd backend && python
  app.py`), same command in `Procfile`, `runtime.txt` pins
  `python-3.11.0`. The CI workflow's deploy step mentions Render
  instead — deploy target is TODO(owner) until confirmed.

## Where things live

```text
backend/app.py            # entire backend: auth, food entries,
                          # friends/feed, USDA search + demo food list,
                          # static frontend serving; DB schema in init_db()
backend/requirements.txt  # all pins (Flask, Flask-CORS, requests,
                          # pytest, pytest-cov, Werkzeug)
backend/tests/test_api.py # 7 pytest tests
frontend/index.html       # entire frontend: inline CSS + React-via-CDN
frontend/manifest.json    # PWA manifest (theme #4CAF50)
frontend/service-worker.js# cache-first shell caching
frontend/icon-192.png / icon-512.png  # PWA icons
Procfile / railway.json / runtime.txt # deploy config
.github/workflows/test-and-deploy.yml # CI gates
```

API routes (all in `backend/app.py`):

- `POST /api/register`, `POST /api/login` → `{token, username, user_id}`
- `POST /api/food`, `GET /api/food[?date=]`, `GET /api/food/stats[?date=]`
- `GET /api/food/search?query=` (also `?q=`, min 2 chars)
- `GET /api/users/search?q=`, `POST /api/friends`, `GET /api/friends`,
  `GET /api/friends/<id>/food[?date=]`, `GET /api/feed`
- `GET /`, `GET /<path>` — frontend (SPA fallback to index.html)

SQLite tables: `users`, `food_entries`, `friends` (bidirectional rows),
`tokens`.

## Bootstrap (agent run steps)

1. Read `SKILLS.md`, `.skills/rules/`, then `backend/app.py`
   (`init_db()` for the schema, route table above for behavior).
2. `cd backend && pip install -r requirements.txt`, then
   `cd backend && python app.py`. Open `http://localhost:5000/`.
3. `cd backend && pytest tests/ --cov=. --cov-report=html`.
4. `flake8 backend/app.py --select=E9,F63,F7,F82 --show-source
   --statistics` (CI pip-installs flake8 first).
5. Before calling a change done: tests + lint pass, the frontend
   still loads at `/`, and touched API routes were hit directly.

## Watch out for

- Login/add_food crash on missing fields instead of 400ing
  (app.py:103-112, 136-144). Never copy that pattern.
- Bare `except:` in the static route (app.py:528) masks backend
  errors as `index.html`.
- Tests write to the real `foodtracker.db` with fixed usernames —
  reruns can hit UNIQUE conflicts. Note which DB a run used.
- Passwords are unsalted SHA-256 (app.py:64); `debug=True`
  (app.py:534); `CORS(app)` wide open (app.py:12). Known weaknesses,
  all TODO(owner) to fix properly — see security-rules.
