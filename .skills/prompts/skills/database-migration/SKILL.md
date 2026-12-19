---
name: database-migration
description: Plans and writes database schema and data migrations that can be deployed without downtime and rolled back without data loss. Use when adding, changing or removing a table, column, index or constraint, backfilling or transforming stored data, or reviewing a migration.
---

# Change the database safely

Code can be rolled back in a minute. Data cannot. A migration is safe when
the old code and the new code can both run against the database at every
moment during the rollout, and when undoing it loses nothing.

Running a migration against any database other people use needs the owner's
explicit go-ahead (rule AC-09). Writing and testing one locally does not.

## Before writing anything

1. Read how this project runs migrations: where the files live, how they
   are named and ordered, and how they are applied in each environment.
   This is in `docs/guides/local-development.md` and
   `docs/runbooks/deployment.md`. Follow the existing convention exactly.
2. Find everything that reads or writes what you are about to change.
   Search the whole repository for the table and column names, including
   raw queries, reports, scheduled jobs and anything outside the main
   application.
3. Find out how much data there is. A change that is instant on a thousand
   rows can lock a table of ten million for minutes.

## Make it in compatible steps

Never change something in a way the running code cannot handle. Split the
change so each deployment is compatible with the one before it:

| Goal | Step 1 | Step 2 | Step 3 |
|------|--------|--------|--------|
| Add a required column | Add it as optional, or with a default | Deploy code that writes it; backfill old rows | Make it required |
| Rename a column | Add the new column; write to both | Backfill; switch reads to the new one | Stop writing the old one, then drop it |
| Remove a column | Deploy code that no longer uses it | Confirm nothing reads it | Drop it in a later release |
| Add a constraint | Clean up rows that violate it | Add the constraint | |
| Change a type | Add a new column of the new type | Backfill and switch, as for a rename | Drop the old column |

Dropping and renaming in a single step are the two changes that most often
take a system down. They are always split.

## Writing the migration

1. One purpose per migration file. Schema changes and large data backfills
   go in separate files.
2. Make it safe to run twice (`IF NOT EXISTS`, `IF EXISTS`, upserts), since
   a migration that fails halfway will be run again.
3. Write the way back. For every migration, write down the statement that
   undoes it and say what data, if any, cannot be recovered. A dropped
   column is not recovered by re-adding it.
4. Backfill in batches with a pause between them, not in one statement,
   when the table is large. Make the backfill resumable.
5. Avoid long locks: build indexes without blocking writes where the
   database supports it, and add constraints in the non-blocking form the
   database provides.
6. Never put real data, credentials or environment-specific values in a
   migration file (SEC-01).

## Testing it

1. Apply it to a local database built from the current schema, with
   realistic data in the tables it touches.
2. Run the whole test suite against the migrated schema.
3. Run the previous version of the application against the migrated schema
   too. This is the state during a rollout and after a code rollback.
4. Run the way back, then the migration again. Both must succeed.
5. Check the things tests miss: row counts before and after, no unexpected
   nulls, constraints present, queries still using their indexes.

## Rolling it out

1. Confirm a recent backup exists and that restoring from it has been
   tried. State when the backup was taken.
2. Apply to a non-production environment first if one exists.
3. Apply to production with the owner's go-ahead, at a quiet time, watching
   errors and lock waits. Have the way back open in another window.
4. Record what was run, when, and the result. Update
   `docs/architecture/data-flow.md` if the shape of the data changed
   (DOC-01), and write a decision record if DOC-07 applies.

## Report

```text
Change: <what and why>
Steps: <each deployment, in order, and what must be true before the next>
Readers and writers found: <files>
Size: <rows affected> ; locking: <expected>
Way back: <statement> ; data that cannot be recovered: <what> | none
Tested: applied, old code ran, rolled back, re-applied — <results>
Applied to: local | <environment> | waiting for go-ahead
```

## Do not

- Do not edit a migration that has already been applied anywhere shared.
  Write a new one.
- Do not drop, rename or retype in the same deployment as the code change
  that stops using the old shape.
- Do not run a migration against a shared database to "see if it works".
- Do not disable a constraint or a check to get a migration through.
