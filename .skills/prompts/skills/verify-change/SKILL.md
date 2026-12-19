---
name: verify-change
description: Runs every gate for a change and reports exactly what passed, what failed and what was not checked, before the change is called done. Use when finishing any change, before committing or opening a pull request, or when asked whether something works, is ready, or passes.
---

# Verify a change

"Done" is a claim, and this is how the claim is checked. The aim is a
report someone can trust without re-running anything: what was run, what it
printed, and what was not checked.

## Steps

1. **Know what changed.** Read the full diff, including files you did not
   mean to touch. Undo your own edits that are unrelated to the task (rule
   AC-04). Leave changes you did not make alone and mention them: they may
   be someone's work in progress, and git has no copy of them.
2. **Find the gates.** They are listed in `SKILLS.md` and defined under
   `commands` and `gates` in `.skills/config.yaml`. Run every one, each
   time; do not choose a subset because the change "only touches" one area.
3. **Run each gate after your last edit** and read its whole output, not just
   the last line. A run that prints warnings, skipped tests or "0 tests"
   has not passed just because it exited with status 0.
4. **Record the real numbers**: tests run, passed, failed, skipped; lint
   errors and warnings; whether the build finished.
5. **For each failure, find out whose it is.** Check whether it fails
   without your change, on the default branch. Use a separate
   `git worktree` for that; never stash, reset or check out over
   uncommitted changes:
   - Yours: fix the cause and start again from step 2.
   - Already there: leave it, name it in the report, and show that it fails
     without your change (rule AC-13).
6. **Check the change does what was asked.** Passing gates show nothing was
   broken; they do not show the feature works. Exercise the changed
   behaviour itself: the new test, the command, the page, the request.
7. **Check the new tests can fail** (rule TG-03) if you added any.
8. **Check the paperwork**: documents the change made untrue are fixed
   (DOC-01), the changelog has its line (DOC-09), and the validator passes.
9. **Write the report** in the format below. If something was not run or
   could not be checked, say so in the report rather than leaving it out.

## Report format

```text
Change: <one line>

Gates
- <command> -> passed | FAILED: <what>   (<counts>)

Behaviour checked: <what you exercised and what you saw>

Failures that predate this change: <test or check, and how you know> | none

Not verified: <what, and why> | nothing

Verdict: ready | not ready because <reason>
```

## When a gate cannot run

If a gate cannot run here (missing credentials, no network, a service that
is down), do not skip it silently and do not mark it passed. Say which gate
did not run and why, and say what would be needed to run it. The verdict is
then "not verified", not "ready".

## Do not

- Do not make a gate pass by weakening it: no skipped or deleted tests, no
  loosened assertions, no disabled rules, no bypassed hooks (rule AC-12).
- Do not report from memory. Report from output produced in this session,
  after the last edit.
- Do not write "should pass" or "should work". Either it was run and
  passed, or it was not verified.
