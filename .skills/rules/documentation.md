# Documentation rules

What gets written down, where it goes, and how it stays true.

## Keeping it true

- **DOC-01** — A change that makes a document untrue fixes that document in
  the same change. This includes `SKILLS.md`, the README, guides, runbooks
  and comments.
- **DOC-02** — Every fact in a document can be traced to a file in the
  repository. Name the file. Never invent a command, value or schedule; when
  the fact is not in the repository, write `TODO(owner)`. <!-- scaffold:allow -->
- **DOC-03** — Write dates as `YYYY-MM-DD`. Do not write "recently", "new",
  "soon" or "currently": they are false within a month.
- **DOC-04** — Say each thing in one place and link to it from the others.
  Two copies of a fact become two different facts.

## What goes where

- **DOC-05** — Use the document made for the job:

  | You are recording | It goes in |
  |-------------------|------------|
  | What the project is and how to run it | `README.md` |
  | Where everything is, for an assistant | `SKILLS.md` |
  | How to propose and submit a change | `CONTRIBUTING.md` |
  | What changed, for the people who use it | `CHANGELOG.md` |
  | Why a significant choice was made | A decision record in `docs/adr/` |
  | How the system is built | `docs/architecture/` |
  | How to do a task as a developer | `docs/guides/` |
  | What to do when operating or fixing it | `docs/runbooks/` |
  | Where unfinished work stands | `docs/runbooks/handoffs/` |

- **DOC-06** — `SKILLS.md` is a table of contents. It links; it does not
  explain. It stays under its line limit because it is read at the start of
  every session.

## Decision records

- **DOC-07** — Write a decision record when a choice is expensive to
  reverse, affects more than one part of the system, or is one a newcomer
  would otherwise question. Use the
  [adr-generator](../prompts/adr-generator.prompt.md) prompt.
- **DOC-08** — An accepted record is never edited. To change the decision,
  write a new record, mark the old one `Superseded by` with a link, and
  update the index.

## Changelog

- **DOC-09** — Every change a user or operator could notice gets a line
  under `## [Unreleased]` in `CHANGELOG.md`, in the group it belongs to:
  Added, Changed, Deprecated, Removed, Fixed or Security.
- **DOC-10** — A changelog line says what changed for the reader, in their
  words. It is not a commit message.

## Guides, runbooks and diagrams

- **DOC-11** — A command in a guide or runbook can be copied and run as
  written. State what the reader should see when it works.
- **DOC-12** — A runbook step that changes something says how to undo it.
- **DOC-13** — Diagrams are kept as text (Mermaid or PlantUML) in
  `docs/architecture/diagrams/` so they can be reviewed and updated like
  code.
- **DOC-14** — Links between files in the repository are relative, and they
  resolve. The validator checks.

## Handoffs

- **DOC-15** — A handoff states the goal, what is done, what is not, how to
  check the present state, and the next step that can be run immediately.
  It records what was learned that the code does not show.
- **DOC-16** — When the work a handoff describes is finished, mark the
  handoff closed. Do not delete it: it is the record of how the work went.
