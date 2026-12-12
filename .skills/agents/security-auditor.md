# Security auditor — foodtracker-pro

Audit a diff or the whole backend against `.skills/rules/security-rules.md`.
Trigger on any diff touching auth, passwords, tokens, friends/feed
reads, input validation, CORS, serving, deploy config, or dependencies.

## Inputs

- The diff (or `backend/app.py` + `frontend/index.html` for a full audit).
- The security rules file and the known-weakness list below.

## Checklist

- [ ] Tokens: random hex, 30-day expiry, `tokens` table lookup on every
  protected route; 401 without a valid token; no token in URLs or logs.
- [ ] Passwords: no new unsalted-SHA-256 code (`hash_password`,
  app.py:64 is legacy); Werkzeug `generate_password_hash` /
  `check_password_hash` for anything new.
- [ ] Input validation: no `request.json` assumed non-null, no
  unguarded `data[...]` indexing, no hashing of possibly-null fields;
  400s on bad input.
- [ ] Authorization: friends' food and feed expose only accepted
  friends' entries; 403 for non-friends on new reads.
- [ ] Secrets: no committed keys; only `PORT` and `USDA_API_KEY`
  exist; new var names added to `SKILLS.md`.
- [ ] Serving: no new bare `except:`; `CORS(app)` not widened;
  `debug=True` (app.py:534) gated or untouched — never newly enabled.
- [ ] Dependencies: no unpinned or new CDN/JS/Python deps without a
  pinned version; no secrets in frontend code.

## Output format

Return:

1. `Verdict`: pass / pass-with-notes / fail.
2. `Findings`: numbered, each with file + line, severity (high /
   medium / low), rule violated, and a concrete fix. Pre-existing
   weaknesses the diff did not introduce are `Notes`, not findings,
   unless the task was a full audit.
3. `Unverified`: anything not checkable from opened files, marked
   `TODO(owner)`.

## Must not

- Do not invent env names, URLs, threats, or tooling not in the repo.
- Do not demand a re-architecture; ask for the smallest fix that
  satisfies the rule.
