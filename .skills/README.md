# The agent system in `.skills/`

This folder holds everything an AI coding assistant needs to work in this
repository the way its owner wants: the rules, the specialist roles, the
reusable prompts and the packaged procedures. [`SKILLS.md`](../SKILLS.md) at
the repository root is the table of contents; this page explains how the
system is built and how to change it without breaking it.

## What is in here

| Kind | Where | What it is | When it applies |
|------|-------|------------|-----------------|
| Config | [`config.yaml`](config.yaml) | Workspace, API and model settings, plus the index of every file below | Read by the validator and by assistants that need a command or a path |
| Rules | [`rules/`](rules) | Short numbered rules with stable ids such as `AC-01` | Always. Conduct is read every session, the others before a change they cover |
| Agents | [`agents/`](agents) | A role with one job, a procedure and a fixed report format | When a task needs that role, ideally in a fresh session |
| Prompts | [`prompts/`](prompts) | A task starter: inputs to fill in, steps to follow | When you start that task in the current session |
| Skills | [`prompts/skills/`](prompts/skills) | A folder with a `SKILL.md` and optional scripts | Loaded on demand when the task matches its description |
| Scripts | [`scripts/`](scripts) | The validator, its tests and the sync tool | Before every submission and in CI |

## How an assistant finds it

Each assistant reads one file at the repository root and nothing else by
default. Those files are thin adapters that all lead to `SKILLS.md`:

| Assistant | Adapter | How it reaches `SKILLS.md` |
|-----------|---------|----------------------------|
| Claude Code | `CLAUDE.md` | Imports `SKILLS.md` and the conduct rules with `@path` lines |
| Gemini CLI | `GEMINI.md` | Imports the same files with `@path` lines |
| Any tool that reads `AGENTS.md` | `AGENTS.md` | Plain instructions to read the same files first |

Only the first rule file under `registry.rules` is loaded every session. The
others are read when a change needs them, which keeps a session small. Never
copy rules into an adapter. An adapter holds only what is specific to that
assistant.

Assistants look for skills and agents only in their own folders, so the
originals here are copied to the folders named under `assistants` in
`config.yaml` (`.claude/skills`, `.claude/agents`).

```bash
python3 .skills/scripts/sync.py          # write the copies after any edit
python3 .skills/scripts/sync.py --check  # report what is out of date
```

Edit the original under `.skills/`. `sync.py` replaces only files it knows to
be copies. It stops and names any other file that is in the way, and it never
writes outside the repository.

## The config file

`config.yaml` is read without any third-party package, so it stays inside a
plain subset of YAML that every parser reads the same way:

- Indent with two spaces. Mappings (`key: value`), lists (`- item`), and
  one-line lists of simple values (`[a, b]`).
- Put quotes around a value that contains `: `, starts with a symbol, or
  looks like a date, a time, or `yes`/`no`/`on`/`off`.
- Long text continues on deeper-indented lines, or uses a `|` or `>` block.
- No anchors, tags, `{a: b}` maps or multiple documents.

The validator refuses anything else and says which line to quote.

## Template and adopted

`scaffold.mode` in `config.yaml` says which of two states the repository is in.

- **template** is the scaffold itself. Files contain placeholders and
  examples.
- **adopted** is a real project. No placeholder and no example may remain.

Three markers make the difference visible and checkable:

| Marker | Meaning | In an adopted project |
|--------|---------|-----------------------|
| An UPPER_SNAKE name in double curly braces, like `{{PROJECT_NAME}}` <!-- scaffold:allow --> | A value the installer fills in. Each one is declared under `scaffold.placeholders` | Error until filled |
| `scaffold:example` in a comment <!-- scaffold:allow --> | Sample content that shows the shape of a good answer. A block runs from `scaffold:example:start` to `scaffold:example:end` <!-- scaffold:allow --> | Error until replaced with the project's real content, or deleted |
| `TODO(owner)` <!-- scaffold:allow --> | A fact only the owner can supply. Never guess it | Warning, listed on every run |

A line that has to mention a marker without being one ends with the comment
`scaffold:allow`. <!-- scaffold:allow -->


## The checks

Run the validator before every submission. It is also a gate in CI.

```bash
python3 .skills/scripts/validate.py            # errors fail, warnings are listed
python3 .skills/scripts/validate.py --strict   # warnings fail too
python3 .skills/scripts/validate.py --json     # for tools
python3 -m unittest discover -s .skills/scripts -p 'test_*.py'
```

| Code | It failed because | Fix |
|------|-------------------|-----|
| `CFG` | `config.yaml` is missing, outside the YAML subset, or has the wrong shape | Follow the message; it names the key or line |
| `REG` | A registered file is missing, or a file on disk is not registered | Add or remove the entry under `registry` |
| `ENT` | `SKILLS.md` does not link to something registered, or shows a gate command that differs from the config | Update `SKILLS.md` |
| `RID` | A rule id is duplicated, has the wrong prefix, or is referenced but not defined | Fix the id. Ids are never reused |
| `AGT` `PRM` `SKL` | An agent, prompt or skill is missing front matter, a section or a file it mentions | Match the shape described below |
| `ADP` | An adapter is missing or does not lead to `SKILLS.md` and the conduct rules, or a copy is out of date | Fix the adapter, or run `sync.py` |
| `ADR` | A decision record is misnamed, misnumbered, missing a section, or missing from the index | See [docs/adr/README.md](../docs/adr/README.md) |
| `HND` | A handoff is misnamed or missing a section from its template | See [docs/runbooks/handoffs/README.md](../docs/runbooks/handoffs/README.md) |
| `CHG` | `CHANGELOG.md` has no `[Unreleased]` section or a malformed release heading | Fix the heading |
| `CMD` | A gate names a command that is missing or empty | Fill in the command or remove the gate |
| `PRT` | A protected path no longer exists | Update or remove the entry |
| `PLH` `EXM` | A placeholder or example is undeclared, unused, or left in an adopted project | Fill it in, replace it, or delete it |
| `TDO` | A `TODO(owner)` is waiting (warning) <!-- scaffold:allow --> | Get the answer from the owner |
| `LNK` | A link or anchor in a document leads nowhere | Fix the link |
| `LEN` | A file is over its line limit | Move detail into `docs/` and link to it |
| `SCR` | Something looks like a credential, `.env.example` holds a credential, or an environment file is committed | Remove it and treat the credential as leaked |

## Changing the system

Every kind of file has a fixed shape so that assistants and the validator can
rely on it.

- **Rule file**: one `# Title`, then rules as list items that start with a
  bold id, `- **AC-01** — text`. Add new rules at the end with the next
  number. Never renumber or reuse an id: other files refer to it.
- **Agent**: front matter with `name` (same as the file name) and
  `description`, one `# Title`, and the sections `## Use when`, `## Inputs`,
  `## Procedure`, `## Output`, `## Must not`.
- **Prompt**: named `<name>.prompt.md`, one `# Title`, and the sections
  `## Inputs`, `## Steps`, `## Output`.
- **Skill**: a folder with `SKILL.md`. See the
  [skill-authoring](prompts/skills/skill-authoring/SKILL.md) skill.

After adding, renaming or removing any of them:

1. Update `registry` in [`config.yaml`](config.yaml).
2. Update the list in [`SKILLS.md`](../SKILLS.md).
3. Run `python3 .skills/scripts/sync.py`.
4. Run `python3 .skills/scripts/validate.py` until it reports no errors.

If a check itself is wrong for this project, change the check in
[`scripts/validate.py`](scripts/validate.py) with a test in
[`scripts/test_validate.py`](scripts/test_validate.py). Do not work around it.
