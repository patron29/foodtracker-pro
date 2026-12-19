# Handoffs

A handoff records where unfinished work stands, so that a new session can
continue it without rediscovering anything. An AI assistant starts every
session with no memory of the last one; a handoff is the memory.

## When to write one

- You are stopping before the work is finished.
- The work will take several sessions.
- You are passing the work to someone else.

Use the [session-handoff](../../../.skills/prompts/session-handoff.prompt.md)
prompt. To continue from one, use
[session-resume](../../../.skills/prompts/session-resume.prompt.md).

## Rules

- **One file per piece of work**, named `YYYY-MM-DD-short-title.md` with
  the date it was started. Copy [template.md](template.md) and fill in
  every section.
- **Keep it current.** Update the same file as the work moves; do not add a
  second handoff for the same work.
- **Write for a stranger.** Real commit ids, file paths, commands and
  numbers. Nothing that depends on having seen the conversation.
- **Never include a secret or personal data.** Name the environment
  variable or the record id instead.
- **Close it when the work is done**: set the status to `closed` with the
  date and one line on the outcome. Do not delete it (rule DOC-16).

## What makes a good one

The test is whether someone with no context can run the first next step,
as written, within a minute of opening the file.

The most valuable section is "What was learned": the things that cost
effort to find and that the code does not show. Which approach was tried
and failed, and why. Which obvious fix is wrong. What the owner decided.
Without it, the next session repeats the same hour of work.

## Open handoffs

List the open ones here so they can be found at a glance. Remove a line
when its handoff is closed.

- None.
