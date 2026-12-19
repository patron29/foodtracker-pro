# Implement a feature

Build a change from a description to a submission that passes every gate,
with tests and documents in the same change.

## Inputs

- `goal`: what a user or operator will be able to do when this is done.
- `acceptance`: how to tell it works, as things that can be observed.
- `constraints` (optional): what must not change, deadlines, anything ruled
  out.

## Steps

1. **Understand before building.** Read `SKILLS.md`, the rules, and the code
   the feature will touch. Check `protected` in `.skills/config.yaml`
   (AC-03). Restate the goal and the acceptance checks in your own words.
2. **Decide whether it needs a design.** If it spans several modules, adds
   a dependency or a table, or has more than one reasonable shape, use the
   `.skills/agents/architect.md` agent first and get the plan agreed.
3. **Plan the smallest version.** List the files you will change and the
   tests you will add. If the list contains anything the goal did not ask
   for, remove it (AC-04).
4. **Create a branch** off the default branch (AC-05).
5. **Write the tests for the acceptance checks**, including the ways it can
   fail (TG-06). Watch them fail for the right reason.
6. **Build it.** Follow the coding standards. Check input where it enters
   (CS-06), make anything that can be retried safe to run twice (CS-08), and
   keep secrets and personal data out of logs (SEC-01, SEC-12).
7. **Prove the tests can fail** (TG-03) and run the whole suite (TG-16).
8. **Update the documents** the change makes untrue (DOC-01), add a
   changelog line (DOC-09), and write a decision record if DOC-07 applies.
9. **Run every gate** in `SKILLS.md` and read the output (AC-10).
10. **Review it.** Read your own diff from top to bottom as if someone else
    wrote it. For a change to money, authentication, personal data, deletion
    or a migration, run the `.skills/agents/code-reviewer.md` agent in a
    fresh session (AC-15) and resolve what it finds.
11. **Submit** the way `CONTRIBUTING.md` describes. Do not merge or deploy
    without the owner's go-ahead (AC-09).

## Output

- **What now works**, mapped to each acceptance check and the test that
  proves it.
- **Files changed**, grouped by code, tests and documents.
- **Gates**: each command and its result.
- **Decisions made** along the way, and why.
- **Not done or not verified**, stated plainly.
- **Needs the owner**: anything waiting on approval or an answer.
