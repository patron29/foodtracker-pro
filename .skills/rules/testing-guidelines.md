# Testing guidelines — foodtracker-pro

Always-on rules for testing. Each rule traces to a real repo file.

## Runner and layout

- Runner: pytest 7.4.0 + pytest-cov 4.1.0 (pinned in
  `backend/requirements.txt`). There is no pytest config file; CI runs
  the flags inline: `cd backend && pytest tests/ --cov=. --cov-report=html`
  (`.github/workflows/test-and-deploy.yml`).
- All tests live in `backend/tests/test_api.py` (7 tests as of the
  Dec 12, 2026 inspection): health, register, login, search auth,
  search with auth, log food, get diary. New tests go in that file.
- The frontend (`frontend/index.html`) has no tests and no test runner.
  Verify frontend changes by running the app (`cd backend && python
  app.py`) and loading `http://localhost:5000/`.

## Known fixture hazard (read before running tests)

- The test fixture calls `init_db()` on the real dev database file
  `backend/foodtracker.db` with fixed usernames (`testuser`,
  `testuser2`, …). A second run against the same file can fail on
  UNIQUE conflicts. Prefer a fresh checkout copy or a temp DB for
  test runs, and never treat "fails on rerun against a dirty DB" as a
  code regression without checking the DB state first.
- Pointing tests at a temp DB via env var or fixture is TODO(owner);
  until then, document which DB file a test run used when reporting.

## What to test

- New behavior gets tests in `test_api.py` following the existing
  style (Flask test client via the fixture). Cover:
  - the happy path with auth (raw token in `Authorization`, no
    `Bearer` prefix);
  - the auth failure (missing/invalid token → 401);
  - validation failures (missing keys, wrong types → 400).
- Auth, friends/feed, and food-entry changes must add or update tests
  for every route touched. The suite has no negative-path coverage
  today (no 401/400/403-not-friends/expired-token tests) — do not
  reduce coverage further.
- USDA search changes must keep the hard-coded demo-list fallback
  working; test the fallback path (API failure → demo results).

## Verification before submitting

- Run `cd backend && pytest tests/ --cov=. --cov-report=html` — all
  tests must pass.
- Run the flake8 fatal gate from `SKILLS.md` — zero errors.
- Load `/` in the app and hit at least one API route directly: the
  catch-all static route (app.py:528, bare `except:`) serves
  `index.html` for unknown paths, so a broken API can hide behind a
  fine-looking page.

## Must not

- Do not delete, skip, or weaken a test to make the suite pass.
- Do not commit a `foodtracker.db` file created by test runs.
- Do not invent test commands, runners, or config files that are not
  in the repo; mark anything uncertain as `TODO(owner)`.
