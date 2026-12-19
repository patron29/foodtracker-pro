# SKILLS.md — foodtracker-pro skills system index

Social food diary / meal-tracking app with friends and a shared feed (Flask 2.3 backend on Postgres, or SQLite locally, serving a single-file React 18 frontend). Live at TODO(owner) — deploy target undecided: railway.json says Railway, CI says Render.
Start here, then read the rules in `.skills/rules/` before editing.
Think of this file as the table of contents: the entry point to
everything an agent needs for this repo.

## What `.skills/` holds

- [`.skills/config.yaml`](.skills/config.yaml) — system config: project and
  version, inventory of rules/agents/prompts paths, pre-submit gates,
  schedules, and protected paths.
- [`.skills/rules/`](.skills/rules) — always-on working rules (see below).
- [`.skills/agents/`](.skills/agents) — task agents:
  - [code-reviewer](.skills/agents/code-reviewer.md) — review gate
  - [test-generator](.skills/agents/test-generator.md) — test author
  - [refactor-specialist](.skills/agents/refactor-specialist.md) — safe refactors
  - [security-auditor](.skills/agents/security-auditor.md) — security checklist audit
- [`.skills/prompts/`](.skills/prompts) — reusable prompts:
  - [adr-generator](.skills/prompts/adr-generator.prompt.md) — draft a new ADR
  - [bug-analysis](.skills/prompts/bug-analysis.prompt.md) — diagnose a bug
  - [foodtracker-pro](.skills/prompts/skills/foodtracker-pro.md) — project-level skill playbook

## How rules, agents, and prompts are used

- **Rules** apply to every change: follow
  [coding-standards](.skills/rules/coding-standards.md),
  [testing-guidelines](.skills/rules/testing-guidelines.md), and
  [security-rules](.skills/rules/security-rules.md) before editing, and
  re-check the protected paths in `.skills/config.yaml` before submitting.
- **Agents** are picked per task: an auth or friends/feed change gets code-reviewer
  plus security-auditor; new behavior gets test-generator; cleanup gets
  refactor-specialist. Open the agent file, follow its checklist, and
  report in its output format.
- **Prompts** are copy-in starters for recurring jobs: fill the variables
  at the top of the prompt file, then run its steps in order.

## Exact commands

```bash
cd backend && pip install -r requirements.txt               # install dependencies (CI also: pip install pytest pytest-cov)
cd backend && python app.py                                 # run app: serves API + frontend at http://localhost:5000/ (PORT env var, default 5000)
cd backend && pytest tests/ --cov=. --cov-report=html       # full test suite (throwaway databases; set TEST_DATABASE_URL to include Postgres, as CI does)
flake8 backend/app.py --select=E9,F63,F7,F82 --show-source --statistics  # lint gate — fatal errors only, must be zero (CI pip-installs flake8 first)
```

There is no build step, no watch mode, and no separate coverage command:
the frontend is a static file served by Flask, and coverage runs inside
the pytest command above. Env vars: `PORT` (default 5000), `USDA_API_KEY`
(default `DEMO_KEY`), `DATABASE_URL`, `DATABASE_PATH`, `ALLOWED_ORIGINS`,
`FLASK_DEBUG`, and `TEST_DATABASE_URL` for tests; see `.env.example`. Do not
invent other env names. `public/` must stay identical to `frontend/`.

Before submitting any change, run the pytest command and the flake8 gate
above — both must pass — and confirm the frontend still loads at `/`.

## Links

Rules:

- [coding-standards](.skills/rules/coding-standards.md)
- [testing-guidelines](.skills/rules/testing-guidelines.md)
- [security-rules](.skills/rules/security-rules.md)

Agents and prompts:

- [code-reviewer](.skills/agents/code-reviewer.md)
- [test-generator](.skills/agents/test-generator.md)
- [refactor-specialist](.skills/agents/refactor-specialist.md)
- [security-auditor](.skills/agents/security-auditor.md)
- [adr-generator](.skills/prompts/adr-generator.prompt.md)
- [bug-analysis](.skills/prompts/bug-analysis.prompt.md)
- [foodtracker-pro project skill](.skills/prompts/skills/foodtracker-pro.md)

Repo docs:

- [SKILLS.md](SKILLS.md) — this index, read first
- `.muse/skills/foodtracker-pro/SKILL.md` — agent playbook (prime source for this system)
- `backend/app.py` — entire backend; schema in `init_db()`
- `backend/tests/test_api.py` — the pytest tests
- `.github/workflows/test-and-deploy.yml` — CI: install, pytest with coverage, flake8 fatals, deploy note

There is no README.md, CONTRIBUTING.md, CHANGELOG.md, AGENTS.md, or docs/
folder in this repo; references to them in agent/prompt files mean
TODO(owner) until those docs exist.
