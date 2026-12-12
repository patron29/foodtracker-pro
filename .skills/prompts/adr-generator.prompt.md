# ADR generator prompt — foodtracker-pro

Draft a new Architecture Decision Record from a proposal. Fill the
variables, then run the steps in order.

Note: this repo has no `docs/adr/` folder yet. Creating `docs/adr/`
with a `README.md` index and a `template.md` is TODO(owner); until
then, draft the ADR text and report it without an index row.

## Variables

- `PROPOSAL`: the decision to record, in one paragraph.
- `STATUS`: `Proposed` (flip to `Accepted` when agreed).
- `DATE`: today's date, YYYY-MM-DD.
- `NUMBER`: next free ADR number (see step 2).

## Steps

1. Read `SKILLS.md`, `.skills/config.yaml`,
   `.muse/skills/foodtracker-pro/SKILL.md`, `backend/app.py`
   (`init_db()` for the schema), and
   `.github/workflows/test-and-deploy.yml` before drafting. Every
   command, path, env name, number, and schedule in the ADR must come
   from those files or from source you open — never invent; mark
   anything uncertain as TODO(owner).
2. Pick the next free ADR number: highest `NNNN` in the `docs/adr/`
   index plus one, zero-padded to 4 digits. If the index does not
   exist yet, use `0001` and note the missing index.
3. Draft the ADR with exactly these sections:
   `Status / Date / Context / Decision / Consequences / Alternatives
   considered`. Status starts as `STATUS`.
4. In Context, describe the forces using real evidence: cite the
   routes, `app.py` line ranges, tables (`users`, `food_entries`,
   `friends`, `tokens`), env vars (`PORT`, `USDA_API_KEY`), and the
   Railway-vs-Render deploy ambiguity where relevant.
5. In Decision, state the concrete mechanism: which parts of
   `backend/app.py`, `frontend/index.html`, tables, env vars, or
   deploy files (`Procfile`, `railway.json`, `runtime.txt`, CI
   workflow) change. For superseding ADRs, name the superseded ADR
   number explicitly.
6. In Consequences, include operational follow-through: setup steps,
   migration notes, test updates in `backend/tests/test_api.py`, and
   `SKILLS.md` updates the decision requires.
7. In Alternatives, record at least one rejected option with the
   reason it lost. Do not propose architectures the repo has
   rejected (check existing ADRs first).
8. Add the ADR row to the index in `docs/adr/README.md` and report
   the new file path — or, if the index does not exist, report that
   step 8 is blocked on TODO(owner).
