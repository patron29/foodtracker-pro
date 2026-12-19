# Architecture decision records

A decision record (ADR) captures one significant decision: what made it
necessary, what was chosen, and what follows from it. Its value is to the
person who arrives later and asks "why is it like this?". Without a record,
the answer is a guess, and the same argument is held again.

## When to write one

Write a record when a choice is expensive to reverse, affects more than one
part of the system, or is one a newcomer would otherwise question (rule
DOC-07). Examples: choosing a database or a provider, an authentication
model, an API shape other code depends on, a rule about how money or
personal data is handled. A decision that is cheap to change later does not
need one.

## Index

| Record | Decision | Status |
|--------|----------|--------|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-postgres-in-production-sqlite-locally.md) | Postgres in production, SQLite locally | Proposed |
| [0003](0003-one-entry-point-for-assistants.md) | One entry point for AI coding assistants | Accepted |

## Statuses

| Status | Meaning |
|--------|---------|
| Proposed | Written and under discussion. Not yet in force |
| Accepted | Agreed. The system is expected to follow it |
| Rejected | Considered and turned down. Kept so the question is not reopened without new facts |
| Deprecated | No longer applies, and nothing replaced it |
| Superseded | Replaced by a later record, which the status line links to |

## How to add one

Use the [adr-generator](../../.skills/prompts/adr-generator.prompt.md)
prompt, or by hand:

1. Copy [template.md](template.md) to `NNNN-short-title.md`. `NNNN` is the
   highest existing number plus one, in four digits. The title is lowercase
   with hyphens.
2. Fill in every section from facts in the repository. Start with the
   status `Proposed`.
3. Add a row to the index above.
4. When it is agreed, change the status to `Accepted`.

## How to change a decision

An accepted record is never edited (rule DOC-08). Write a new record that
explains what changed, then set the old record's status line to
`Superseded by` with a link to the new one, and update the index. The old
record stays, so the history of the decision can be read in order.

The validator checks the file names, the numbering, the status and date
lines, the sections against the template, and that this index matches the
records: `python3 .skills/scripts/validate.py`.
