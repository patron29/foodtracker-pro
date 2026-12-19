# 0001. Record architecture decisions

- Status: Accepted
- Date: 2026-12-18
- Deciders: the project owner

## Context

Significant technical choices are made in conversations, pull requests and
people's heads. Months later nobody can say why something was built the way
it was, whether the reason still holds, or what else was considered. The
choice is then either treated as untouchable or reversed without knowing
what it protected against.

This matters more when AI coding assistants do part of the work. An
assistant starts every session without memory. Anything that is not written
in the repository does not exist for it, and it will cheerfully undo a
decision it cannot see.

## Decision

We will record every significant decision as an Architecture Decision
Record in `docs/adr/`, one decision per file, following
[template.md](template.md), with an index in [README.md](README.md).

A decision is significant when it is expensive to reverse, affects more
than one part of the system, or is one a newcomer would question.

An accepted record is never edited. A changed decision gets a new record,
and the old one is marked as superseded with a link to its replacement.

## Consequences

- The reasons behind the system can be read in order, by people and by
  assistants, without asking anyone.
- Writing the record forces the alternatives to be named before the choice
  is made, which sometimes changes the choice.
- Each significant change costs a few more minutes of writing.
- Records can go stale if a decision is changed without a new record. The
  validator checks their form and the index, but only review can check that
  the system still follows them.

## Alternatives considered

- **Keep decisions in pull request descriptions and commit messages.**
  They are already written, but they are scattered, hard to find by topic,
  and describe a change rather than a standing decision.
- **A single design document.** It reads well at first and then has to be
  rewritten whenever anything changes, which loses the history of why.
- **A wiki outside the repository.** It is not versioned with the code,
  not available to an assistant working in the repository, and drifts.
