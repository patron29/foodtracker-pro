# Coding standards

Style, naming and the habits that keep this codebase easy to change. The
first section holds for any language. The last section is where this
project records its own conventions.

## Style and naming

- **CS-01** — The formatter and linter configuration in the repository is
  the authority on style. Run them; do not argue with them, and do not
  hand-format against them.
- **CS-02** — Match the file you are in: its naming, its layout, its error
  handling, its test style. Consistency with neighbours beats personal
  preference.
- **CS-03** — Name things for what they mean in the problem, not for their
  type or their history. Spell words out. Use the unit in the name when a
  number has one (`timeoutMs`, `price_cents`).
- **CS-04** — Never weaken a compiler, type-checker or linter setting. A
  suppression is a last resort, covers one line, and carries a comment
  saying why it is safe.

## Structure

- **CS-05** — A function does one thing. Keep decisions (pure code) apart
  from actions (network, disk, clock, database) so the decisions can be
  tested without the actions.
- **CS-06** — Check data where it enters the system: requests, files,
  environment, third-party responses. Check its type, its size and its
  range. Past that boundary, trust the types.
- **CS-07** — Handle an error where something useful can be done about it.
  Never swallow one. An empty `catch` or a bare `except` needs a comment
  that says why ignoring it is correct.
- **CS-08** — Anything that can be retried or delivered twice must be safe
  to run twice. A check followed by a write on shared state needs a guard:
  a unique constraint, a transaction or a conditional update.
- **CS-09** — Set a timeout on every call that leaves the process.
- **CS-10** — Configuration comes from the environment or a config file,
  never from constants scattered through the code. No value that differs
  between environments is hard-coded.

## Values that are easy to get wrong

- **CS-11** — Money is an integer count of the smallest unit (cents), with
  its currency. Never floating point. Formatting happens at display time
  only.
- **CS-12** — Store instants in UTC and convert at the edge. Name the time
  zone whenever a calendar date depends on one. Ranges are half-open: start
  included, end excluded.
- **CS-13** — Build SQL, shell commands, HTML and file paths with the
  library's safe interface (parameters, argument lists, escaping, path
  joins), never by gluing strings together (see SEC-04).

## Hygiene

- **CS-14** — No dead code, commented-out code, debug output or stray
  `TODO` without an owner in a commit.
- **CS-15** — A comment says why, not what. When you change code, fix or
  delete the comments it makes untrue.
- **CS-16** — Add a dependency only when the standard library and existing
  dependencies cannot reasonably do the job. Say why in the commit message.
  Commit the lockfile.
- **CS-17** — Logs carry a scope and an identifier, never a secret and never
  personal data (see SEC-12).
- **CS-18** — Do not change a public interface (an API route, a command, a
  file format, a database column other code reads) without updating every
  caller and recording it in `CHANGELOG.md`.

## This project's conventions

- **CS-19** — The backend is one file, `backend/app.py`, and the frontend is
  one file, `frontend/index.html`: React 18 and Babel from a CDN, JSX
  compiled in the browser, no bundler and no `package.json`. Do not split
  either, or add a build step, unless the owner asks.
- **CS-20** — Two pairs of files stay identical: `frontend/` and `public/`
  (the copy Vercel serves; `test_public_matches_frontend` checks it), and
  `requirements.txt` and `backend/requirements.txt`. Change both.
- **CS-21** — Code runs on Python 3.11 (`runtime.txt`, Railway) and 3.12
  (`.python-version`, Vercel). CI tests both. Pins in `requirements.txt`
  stay exact; they take the place of a lockfile.
- **CS-22** — SQL runs on SQLite and Postgres. Write `?` placeholders, which
  `PostgresCursor` translates, so no query may contain a literal `?` or `%`.
  Put `%` wildcards in the parameters, as `search_users` does.
- **CS-23** — Check input with `json_body`, `clean_text` and `clean_number`.
  They raise `BadRequest`, which answers 400. Errors are JSON
  `{"error": "..."}`: 400 input, 401 sign-in, 403 not friends, 404, 429 too
  many attempts, 503 no database.
- **CS-24** — `logged_at` is stored in UTC. A calendar day is the user's own:
  `?date=YYYY-MM-DD` with `tz_offset`, the browser's `getTimezoneOffset()`,
  through `day_range`.
- **CS-25** — Food search falls back to the list in `get_demo_food_results`
  when the USDA API fails. Keep the fallback working.
- **CS-26** — The service worker is network first and never caches `/api/`.
  Keep it so: users get the current page, and the copy is only for offline.
