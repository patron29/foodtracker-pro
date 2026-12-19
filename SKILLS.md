# FoodTracker Pro

A social food diary where people log meals, see daily totals and share their diary with friends they accept. Built with Python, Flask 3.1, Postgres (SQLite locally) and a single-page React PWA without a build step. Open questions go to the repository owner.

This file is the entry point for AI coding assistants: the table of
contents for everything needed to work in this repository. It links; the
detail lives in the files it points to. Read it first, every session.

## At the start of every session

1. Read [agent conduct](.skills/rules/agent-conduct.md), unless it is
   already loaded, and the rule files below that cover your change before
   you make it.
2. Before editing a file, check `protected` in
   [.skills/config.yaml](.skills/config.yaml).
3. If this work was started in an earlier session, find its handoff in
   [docs/runbooks/handoffs/](docs/runbooks/handoffs/README.md) and use the
   [session-resume](.skills/prompts/session-resume.prompt.md) prompt.

## Commands

```bash
# Install dependencies
pip install -r backend/requirements.txt flake8

# Run the project locally, on http://localhost:5000 (PORT changes it)
(cd backend && python app.py)

# Gates: every one must pass before a change is called done
(cd backend && pytest tests/ --cov=. --cov-report=html)
flake8 backend/app.py --select=E9,F63,F7,F82 --show-source --statistics
python3 .skills/scripts/validate.py
```

Run and report the gates with the
[verify-change](.skills/prompts/skills/verify-change/SKILL.md) skill. The
same commands are defined under `commands` and `gates` in
[.skills/config.yaml](.skills/config.yaml).

## Rules: always in force

| Rules | Ids | Covers |
|-------|-----|--------|
| [Agent conduct](.skills/rules/agent-conduct.md) | `AC` | How an assistant works here: grounding, scope, approvals, honest reporting |
| [Coding standards](.skills/rules/coding-standards.md) | `CS` | Style, naming, structure, and this project's conventions |
| [Testing guidelines](.skills/rules/testing-guidelines.md) | `TG` | What a change must prove, and how tests are written |
| [Security rules](.skills/rules/security-rules.md) | `SEC` | Secrets, input, access control, and this project's controls |
| [Documentation rules](.skills/rules/documentation.md) | `DOC` | What gets written down, where, and how it stays true |

## Agents: specialist roles

Run one in a fresh session, or as a subagent, and give it the work rather
than your opinion of the work.

| Agent | Use it to |
|-------|-----------|
| [code-reviewer](.skills/agents/code-reviewer.md) | Review a diff before it is submitted |
| [test-generator](.skills/agents/test-generator.md) | Write tests that can fail, for new or untested behaviour |
| [refactor-specialist](.skills/agents/refactor-specialist.md) | Reshape code without changing what it does |
| [security-auditor](.skills/agents/security-auditor.md) | Look for vulnerabilities, leaked secrets and risky dependencies |
| [architect](.skills/agents/architect.md) | Design an approach and compare options before building |
| [docs-writer](.skills/agents/docs-writer.md) | Write or correct documentation from the code as it is |

## Prompts: task starters

| Prompt | Use it to |
|--------|-----------|
| [feature-implementation](.skills/prompts/feature-implementation.prompt.md) | Build a change from description to submission |
| [bug-analysis](.skills/prompts/bug-analysis.prompt.md) | Find the cause of a failure and fix it with a test |
| [adr-generator](.skills/prompts/adr-generator.prompt.md) | Record a significant decision |
| [session-handoff](.skills/prompts/session-handoff.prompt.md) | Write down where unfinished work stands |
| [session-resume](.skills/prompts/session-resume.prompt.md) | Continue from a handoff |

## Skills: procedures loaded when needed

| Skill | Use it when |
|-------|-------------|
| [verify-change](.skills/prompts/skills/verify-change/SKILL.md) | Finishing any change |
| [dependency-upgrade](.skills/prompts/skills/dependency-upgrade/SKILL.md) | Updating packages or answering a security advisory |
| [database-migration](.skills/prompts/skills/database-migration/SKILL.md) | Changing a schema or stored data |
| [incident-response](.skills/prompts/skills/incident-response/SKILL.md) | Something is broken in production |
| [skill-authoring](.skills/prompts/skills/skill-authoring/SKILL.md) | Adding or changing a rule, agent, prompt or skill |

## Documents

| Read | For |
|------|-----|
| [README.md](README.md) | What the project is and how to run it |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to propose and submit a change |
| [CHANGELOG.md](CHANGELOG.md) | What changed, newest first |
| [docs/adr/](docs/adr/README.md) | Why significant decisions were made |
| [docs/architecture/system-overview.md](docs/architecture/system-overview.md) | How the system is built |
| [docs/architecture/data-flow.md](docs/architecture/data-flow.md) | How data moves through it |
| [docs/guides/local-development.md](docs/guides/local-development.md) | Day-to-day development |
| [docs/runbooks/deployment.md](docs/runbooks/deployment.md) | Releasing and rolling back |
| [docs/runbooks/incident-response.md](docs/runbooks/incident-response.md) | What to do when something breaks |
| [docs/runbooks/handoffs/](docs/runbooks/handoffs/README.md) | Where unfinished work stands |

## Keeping this system working

How the pieces fit, how to add to them, and what each validator check means
is in [.skills/README.md](.skills/README.md). After changing anything under
`.skills/`, run `python3 .skills/scripts/sync.py` and then the validator.
