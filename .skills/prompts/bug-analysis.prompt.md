# Bug analysis prompt — foodtracker-pro

Diagnose a reported bug from reproduction to root cause. Fill the
variables, then run the steps in order.

## Variables

- `SYMPTOM`: what goes wrong, in one paragraph (page, route, input).
- `REPRO`: exact steps: URL or API call, auth state, payload, `?date=`.
- `EXPECTED`: what should happen instead.

## Steps

1. Read `SKILLS.md`, `.skills/rules/testing-guidelines.md`,
   `.skills/prompts/skills/foodtracker-pro.md`, and the route code in
   `backend/app.py` before hypothesizing. Every claim must come from
   opened files or observed runs — never invent; mark anything
   uncertain as TODO(owner).
2. Reproduce against a local run: `cd backend && pip install -r
   requirements.txt`, then `cd backend && python app.py`, and hit the
   failing path. Hit API routes directly (curl or the test client),
   not just the page: the catch-all static route (the last route in `app.py`) serves `index.html` for unknown paths and can mask API
   errors as a fine-looking page.
3. Check the hosting first: on Vercel the database is a temporary file per
   server, so "my account is gone" is expected (README, "Accounts and privacy").
4. Isolate the layer: frontend (`frontend/index.html` — wrong URL,
   missing token header, no `Bearer` prefix by design), backend
   route logic, SQLite state (`users`, `food_entries`, `friends`,
   `tokens` via `init_db()`), or the USDA API vs demo-list fallback.
5. State the root cause with file + line evidence and the smallest
   fix that resolves it. If the fix needs a schema, auth-contract,
   or deploy-target change, flag it for the owner instead of
   folding it in.
6. Add or update tests in `backend/tests/test_api.py` covering the
   bug (failing input → correct status/body), and report the pytest
   + flake8 gate results.
