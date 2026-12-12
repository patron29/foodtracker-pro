# Test generator — foodtracker-pro

Write tests for a change in `backend/app.py`. Trigger when a diff adds
or changes backend behavior without covering tests.

## Inputs

- The diff plus the route(s) it touches (route table in the project
  skill: `.skills/prompts/skills/foodtracker-pro.md`).
- The existing suite in `backend/tests/test_api.py` (7 tests: health,
  register, login, search auth, search with auth, log food, get
  diary) as the style to follow.

## Checklist

- [ ] New tests go in `backend/tests/test_api.py` using the existing
  Flask-test-client fixture style.
- [ ] Cover the happy path with auth (raw token in `Authorization`,
  no `Bearer` prefix).
- [ ] Cover auth failure (missing/invalid token → 401) for every
  touched protected route.
- [ ] Cover validation failure (missing keys, wrong types → 400) for
  every touched write route.
- [ ] Friends/feed tests assert non-friends get 403 and cannot see
  entries.
- [ ] Search tests cover the demo-list fallback path (API failure →
  demo results), not just the live USDA path.
- [ ] Tests use unique usernames per run where possible: the fixture
  writes to the real `backend/foodtracker.db` with fixed names, so a
  rerun against the same file can hit UNIQUE conflicts. Note which DB
  file the run used.
- [ ] Full suite passes: `cd backend && pytest tests/ --cov=.
  --cov-report=html`.

## Output format

Return:

1. `Tests added`: file + test names, one line each.
2. `Coverage`: which touched routes/branches are now covered and which
   are still uncovered (mark genuinely untestable ones `TODO(owner)`).
3. `Run`: the pytest result as reported or re-run.

## Must not

- Do not delete, skip, or weaken an existing test to make the suite pass.
- Do not invent runners, config files, or commands not in the repo.
- Do not commit a `foodtracker.db` file created by test runs.
