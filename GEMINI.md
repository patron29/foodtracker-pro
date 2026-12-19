# Gemini CLI

Gemini CLI reads this file. Everything shared with other assistants lives
in `SKILLS.md` and `.skills/rules/`. Keep this file to what is specific to
Gemini CLI; never copy a rule into it.

@./SKILLS.md
@./.skills/rules/agent-conduct.md

The other rule files are not loaded automatically, to keep sessions small.
Read the ones that cover your change before you make it.

## Specific to Gemini CLI

- Skills are in `.skills/prompts/skills/`, one folder each. Read a skill's
  `SKILL.md` when the task matches its line in `SKILLS.md`.
- Antigravity CLI reads `AGENTS.md` in preference to this file. Both lead
  to `SKILLS.md`.
