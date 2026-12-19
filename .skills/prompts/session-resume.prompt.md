# Resume from a handoff

Continue work that an earlier session left unfinished, starting from what
is true now rather than from what the handoff says was true then.

## Inputs

- `handoff` (optional): the path of the handoff to resume. If it is not
  given, use the most recent file in `docs/runbooks/handoffs/` whose status
  is `open`.

## Steps

1. Read `SKILLS.md` and the rules (AC-01), then read the handoff from top
   to bottom.
2. **Check that the handoff is still true** before acting on it. Time has
   passed and other work may have landed:
   - Check out the branch it names. The recorded commit must be in its
     history (`git merge-base --is-ancestor <commit> HEAD`). The commit that
     added the handoff comes after it, so a newer latest commit is normal.
   - Run the commands under "How to check the present state" and compare
     what they print with what the handoff expects.
   - Look at what has changed on the default branch since the handoff's
     date.
3. If something differs that the history does not explain, stop and report
   it before continuing.
   Do not force the repository back to the state the handoff describes.
4. Read "Do not" and "What was learned". They exist so that you do not
   repeat a mistake or re-open a settled question.
5. Resolve open questions that block the next step. Ask the owner only for
   what the repository cannot answer (AC-08).
6. Do the first next step, then continue down the list. Follow the rules as
   for any other work: tests with the change, gates before done.
7. Keep the handoff current as you go. Move finished items to the finished
   list and add what you learn.
8. When the work is finished: run every gate, set the handoff's status to
   `closed` with today's date and one line on the outcome, and leave the
   file in place (DOC-16). If you stop before the end, update the handoff
   with the `.skills/prompts/session-handoff.prompt.md` prompt.

## Output

- **Handoff resumed**: its path, and whether its recorded state matched
  reality.
- **Differences found**, and how each was handled.
- **Done this session**: each step, with how it was verified.
- **Gates**: each command and its result.
- **Handoff status**: `closed`, or `open` with the next step.
