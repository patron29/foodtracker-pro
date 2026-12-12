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
   not just the page: the catch-all static route (app.py:528, bare
   `except:`) serves `index.html` for unknown paths and can mask API
   errors as a fine-looking page.
3. Check the known-bug list first: login/add_food crash on missing
   fields (app.py:103-112, 136-144), bare `except:` masking errors
   (app.py:528), tests conflicting on rerun against a dirty
   `foodtracker.db` (UNIQUE conflicts on fixed usernames).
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
