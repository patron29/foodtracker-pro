# Write a handoff

Record where unfinished work stands so that a new session, with none of
this one's memory, can continue without rediscovering anything.

Write one when you stop before the work is done, when a task will span
several sessions, or when the owner asks (AC-16).

## Inputs

- `title`: a few words naming the work.
- Everything you learned in this session. Nothing else is needed; the point
  is to write it down before it is lost.

## Steps

1. Copy `docs/runbooks/handoffs/template.md` to
   `docs/runbooks/handoffs/YYYY-MM-DD-short-title.md`, using today's date.
   If a handoff for this work already exists, update that file instead of
   adding a second one.
2. Fill in every section. Write for a reader who has never seen this
   conversation:
   - **Goal**: what the work is for, and what "done" looks like.
   - **State**: the branch and commit, what is finished and verified, what
     is written but not verified, and what is not started. Say which is
     which; do not blur them.
   - **What was learned**: facts that cost effort to find and are not
     visible in the code. Dead ends and why they are dead. Decisions made
     and who made them.
   - **Next steps**: in order. The first one can be run immediately, as
     written, by someone with no context.
   - **How to check the present state**: the exact commands and what they
     should print.
   - **Open questions**: what is blocked on whom.
   - **Do not**: anything the next session must not do, and why.
3. Use real values: commit hashes, file paths, command lines, counts. No
   "the usual", "as discussed" or "the file from before".
4. Never include a secret or personal data (AC-07). Name the environment
   variable or the record id instead.
5. Commit any work in progress on the branch so the handoff points at
   something that exists. Do not commit to the default branch.
6. Run `python3 .skills/scripts/validate.py`.

## Output

- The handoff file's path.
- The first next step, quoted, so the owner can see the work can continue.
