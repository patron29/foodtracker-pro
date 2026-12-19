# Claude Code

Claude Code reads this file. Everything shared with other assistants lives
in `SKILLS.md` and `.skills/rules/`. Keep this file to what is specific to
Claude Code; never copy a rule into it.

@SKILLS.md
@.skills/rules/agent-conduct.md

The other rule files are not loaded automatically, to keep sessions small.
Read the ones that cover your change before you make it.

## Specific to Claude Code

- Skills are in `.claude/skills/` and subagents in `.claude/agents/`. Both
  are copies. Edit the originals under `.skills/`, then run
  `python3 .skills/scripts/sync.py`.
- For the second opinion that rule AC-15 requires, run the `code-reviewer`
  or `security-auditor` subagent so the review starts from a fresh context.
