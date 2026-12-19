# 0003. One entry point for AI coding assistants

- Status: Accepted
- Date: 2026-12-19
- Deciders: the repository owner

## Context

AI coding assistants do part of the work here, and each looks for its
instructions in a different file. This repository held two full playbooks,
under `.muse/` and `.skills/`. They repeated each other, and both had stopped
matching the code.

## Decision

`SKILLS.md` is the single entry point. Rules, agents, prompts and skills live
once, under `.skills/`. `CLAUDE.md`, `GEMINI.md` and `AGENTS.md` only point
there. Claude Code's copies in `.claude/` are written by `.skills/scripts/sync.py`.
`.skills/scripts/validate.py` checks all of it, as a gate and in CI.

## Consequences

- A rule is changed in one place.
- Another assistant needs one adapter file and one entry under `assistants` in
  `.skills/config.yaml`.
- The copies in `.claude/` are committed and must not be edited by hand.

## Alternatives considered

- **A full instruction file per assistant.** Nothing to copy, but the files
  drift apart, as the two playbooks did.
- **Symbolic links instead of copies.** Not preserved on every platform, and a
  broken link fails silently.
