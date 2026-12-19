---
name: skill-authoring
description: Creates or revises a skill, agent, prompt or rule in this repository's .skills system so that it is found, loaded and followed. Use when asked to add, write, improve, rename or remove a skill, agent profile, prompt or rule, or when an existing one is not being picked up.
---

# Write a skill, agent, prompt or rule

## First decide which kind it is

| If it is | Then it is a | Because |
|----------|--------------|---------|
| True of every change, in a sentence or two | Rule | Rules are always in force |
| A role with judgement and a fixed report, best run with fresh eyes | Agent | It runs apart from the work it judges |
| A task you start by filling in a few inputs | Prompt | It runs in the current session |
| A procedure with several steps, maybe scripts, needed only sometimes | Skill | It is loaded only when the task matches |

If it would be loaded rarely and is long, it is a skill. If it is short and
must never be forgotten, it is a rule. Do not put the same instruction in
two kinds.

## Writing a skill

A skill is a folder named in lowercase with hyphens, containing `SKILL.md`:

```text
.skills/prompts/skills/my-skill/
  SKILL.md        required
  scripts/        optional: programs the skill runs
  reference.md    optional: detail read only when needed
```

`SKILL.md` starts with front matter:

```yaml
---
name: my-skill
description: What it does, in the third person. Use when <the situations and the words a person would use>.
---
```

- `name` is the folder name: lowercase letters, digits and hyphens, at most
  64 characters.
- `description` is all an assistant sees when deciding whether to load the
  skill, so it does the selling. Say what the skill does and when to use
  it, and include the words someone would actually type. At most 1024
  characters. If it contains `: `, put the whole value in quotes.

Then the body:

1. Write for a capable reader who knows nothing about this project. Leave
   out what any competent assistant already knows; put in what is specific
   here: the order of steps, the exact commands, the traps.
2. Give the steps in order, as instructions. Say what "done" looks like and
   how to check it.
3. Explain why a step matters when skipping it would be tempting. A reason
   is followed more reliably than a command in capitals.
4. Put anything deterministic in a script under `scripts/` and tell the
   reader to run it, rather than describing the logic in prose. Scripts
   default to changing nothing until told to, and say what they did.
5. Keep `SKILL.md` under its line limit. Move long reference material into
   another file in the folder and link to it; it is read only when needed.
6. Link only to files inside the skill's folder. The folder is copied to
   other places, so a link that leaves it breaks. Name repository files by
   their path in backticks instead.
7. End with what must not be done, if there is a mistake worth naming.

## Writing an agent, a prompt or a rule

Follow the shapes in `.skills/README.md` under "Changing the system". In
brief:

- **Agent**: front matter (`name`, `description`), then `## Use when`,
  `## Inputs`, `## Procedure`, `## Output`, `## Must not`. Give the output
  an exact format so two runs can be compared.
- **Prompt**: `<name>.prompt.md` with `## Inputs`, `## Steps`, `## Output`.
- **Rule**: one line item starting with the next free id in its file,
  `- **XX-NN** — text`. State what to do and, when it is not obvious, why.
  A rule that needs a paragraph of exceptions is two rules or a skill.

## Register it and check it

1. Add it to `registry` in `.skills/config.yaml`.
2. Add a line for it in `SKILLS.md`.
3. Run `python3 .skills/scripts/sync.py` so each assistant gets its copy.
4. Run `python3 .skills/scripts/validate.py` until there are no errors.
5. Try it: in a fresh session, give the request a person would give, and
   see whether the skill is chosen and whether following it works. Fix the
   description if it was not chosen; fix the body if it was misread.

## Renaming or removing

Ids, names and paths are referred to from other files. Search the
repository for every mention before you rename or remove one, update each,
and delete the old copies under the assistants' folders. A rule id is never
given to a different rule.

## Do not

- Do not edit a copy under `.claude/`; edit the original and
  run the sync.
- Do not write a description that only names the topic. "Database skill"
  will never be chosen; "Use when adding a column, table or index" will.
- Do not put secrets, real customer data or machine-specific paths in a
  skill.
