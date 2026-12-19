# Draft a decision record

Turn a proposal into an Architecture Decision Record (ADR) in `docs/adr/`.
Rule DOC-07 says when one is needed.

## Inputs

- `proposal`: the decision to record, in a paragraph. What is being chosen,
  and what prompted it.
- `status`: `Proposed` unless the owner has already agreed, then `Accepted`.
- `supersedes` (optional): the number of the record this one replaces.

## Steps

1. Read `docs/adr/README.md` and `docs/adr/template.md`. Read every existing
   record that touches the same area, and `docs/architecture/`.
2. If an existing record already decided this, stop and say so. A changed
   decision needs a new record that supersedes the old one (DOC-08); it is
   never an edit.
3. Take the next number: the highest `NNNN` in `docs/adr/` plus one, four
   digits. Name the file `NNNN-short-title.md` in lowercase with hyphens.
4. Copy the template and fill in every section:
   - **Context**: the forces that make a decision necessary. Cite the real
     files, routes, tables and numbers involved. No solution yet.
   - **Decision**: what will be done, stated as a fact in the present tense,
     with the mechanism: which parts change and how.
   - **Consequences**: what gets easier, what gets harder, and what now has
     to be done because of this: migrations, tests, documents, operations.
   - **Alternatives considered**: at least one real alternative, and the
     specific reason it lost. "Do nothing" counts when it was a live option.
5. Write every fact from a file you opened (AC-02). Mark anything only the
   owner knows as an open question for them, as DOC-02 describes.
6. Set the date to today as `YYYY-MM-DD`.
7. Add a row for the record to the index table in `docs/adr/README.md`.
8. If this record supersedes another: change the old record's status line
   to `Superseded by [NNNN](NNNN-short-title.md)`, change nothing else in
   it, and update its row in the index.
9. Run `python3 .skills/scripts/validate.py` and fix what it reports.

## Output

- The new file's path, with its status.
- The index row you added, and any record you marked superseded.
- Open questions for the owner, if any.
- The validator result.
