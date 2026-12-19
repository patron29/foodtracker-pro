# Contributing to FoodTracker Pro

These rules apply to everyone who changes this repository, people and AI
assistants alike. Assistants also follow the numbered rules in
[`.skills/rules/`](.skills/rules); this page is the short version for a
change from start to finish.

## Before you start

- Read [README.md](README.md).
- Set up as its Setup section describes.
- Check whether a decision record in [docs/adr/](docs/adr/README.md)
  already covers what you plan to change.
- Check `protected` in [.skills/config.yaml](.skills/config.yaml). Some
  files may only be changed under a stated condition.

## Making a change

1. **Branch** from the default branch. Name it for the change:
   `fix/...`, `feat/...`, `docs/...`, `chore/...`. Do not commit to the
   default branch directly.
2. **Keep it small.** One logical change per pull request. Leave unrelated
   clean-ups out; note them instead.
3. **Write the test with the change.** A change in behaviour comes with a
   test that fails without it. A bug fix starts with a test that reproduces
   the bug.
4. **Update the documents** your change makes untrue, in the same change,
   and add a line under `## [Unreleased]` in [CHANGELOG.md](CHANGELOG.md)
   for anything a user or operator could notice.
5. **Record significant decisions** as a decision record. See
   [docs/adr/README.md](docs/adr/README.md).

## Commit messages

- A short subject in the imperative, saying what the change does:
  `fix: release the hold when checkout is abandoned`.
- An optional conventional prefix: `feat:`, `fix:`, `docs:`, `test:`,
  `refactor:`, `chore:`.
- A body that says why, when the reason is not obvious from the subject.

## Before you submit

Every gate passes. Run them all, every time:

```bash
(cd backend && pytest tests/ --cov=. --cov-report=html)
flake8 backend/app.py --select=E9,F63,F7,F82 --show-source --statistics
python3 .skills/scripts/validate.py
```

Then check:

- [ ] Each changed behaviour has a test, and the test fails without the change.
- [ ] No test was deleted, skipped or weakened to get a green run.
- [ ] No secret, credential or environment value is in the diff. New
      environment variables are added to `.env.example` by NAME only.
- [ ] Documents and the changelog are updated.
- [ ] The diff contains only this change.

If a gate was already failing before your change, say so in the pull
request and show that it fails without your change. Do not hide it and do
not fix it in the same pull request unless that is the task.

## Review and merge

- Describe what changed, why, and how you verified it. Say plainly what you
  did not verify.
- A change to money, authentication, personal data, data deletion or a
  database migration needs a second reviewer before it merges.
- Merging to the default branch and deploying need the owner's go-ahead.

## Reporting a security problem

Do not open a public issue. Tell the repository owner privately, with where the
problem is and how it can be reached, and without including any secret
value. See [.skills/rules/security-rules.md](.skills/rules/security-rules.md).
