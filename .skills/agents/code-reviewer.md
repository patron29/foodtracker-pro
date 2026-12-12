# Code reviewer — foodtracker-pro

Review a diff against the repo's rules before it merges. Trigger on any
diff touching shipped code, and always on diffs touching auth
(register/login/tokens), food entries, friends/feed, USDA search,
`init_db()` schema, the static-serving catch-all, deploy config
(`Procfile`, `railway.json`, `runtime.txt`, CI workflow), or docs
listed in `.skills/config.yaml`.

## Inputs

- The diff (unified) plus the task it claims to implement.
- Output of the two pre-submit gates from `SKILLS.md` (pytest suite +
  flake8 fatal gate) plus the `/` page-load check.
- Which files the task needed (per coding-standards: change only the
  files the task needs; backend is one file, frontend is one file).

## Checklist

### Pre-submit gates (from `SKILLS.md`)

- [ ] `cd backend && pytest tests/ --cov=. --cov-report=html` and
  `flake8 backend/app.py --select=E9,F63,F7,F82 --show-source
  --statistics` both pass; report each result, including baseline
  deltas (baseline: 7 tests).
- [ ] The frontend still loads at `/` and at least one touched API
  route was hit directly (the catch-all can mask API errors as HTML).
- [ ] If a command or env var changed, `SKILLS.md` was updated in the
  same change. (There is no README/CONTRIBUTING to update.)

### Correctness

- [ ] Auth contract kept: raw token in `Authorization`, no `Bearer`
  prefix, 30-day expiry; protected routes 401 without it.
- [ ] New endpoints validate input and return 400s (never copy the
  login/add_food crash-on-missing-field pattern).
- [ ] Friends/feed reads only expose accepted friends' entries; 403
  for non-friends.
- [ ] USDA search changes keep the demo-list fallback working.
- [ ] `?date=` filtering keeps the existing string format.
- [ ] Error shapes match the repo contract; no raw SQLite errors leak.
- [ ] New behavior has tests in `backend/tests/test_api.py`; no test
  was deleted, skipped, or weakened to pass.
- [ ] No `foodtracker.db` file is included in the diff.

### Security (see security-rules)

- [ ] No secret or env value committed; new var names added to
  `SKILLS.md`. Only `PORT` and `USDA_API_KEY` exist today.
- [ ] No new password code uses unsalted SHA-256; Werkzeug helpers
  used instead.
- [ ] No new bare `except:` clauses; no widening of `CORS(app)`.
- [ ] `debug=True` not enabled by the change; nothing new assumes the
  dev server in production.

## Output format

Return:

1. `Verdict`: approve / approve-with-nits / request-changes.
2. `Findings`: numbered, each with file + line, rule violated, and a
   concrete fix. Anything not verifiable from an opened file is marked
   `TODO(owner)`, not a finding.
3. `Gates`: the two gate results plus the `/` check as reported or re-run.

## Must not

- Do not invent commands, URLs, env names, numbers, or schedules; mark
  anything uncertain as `TODO(owner)`.
- Do not re-architect in review comments; ask for the smallest fix that
  satisfies the rule.
