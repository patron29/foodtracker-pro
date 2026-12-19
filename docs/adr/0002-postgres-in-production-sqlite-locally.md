# 0002. Postgres in production, SQLite locally

- Status: Proposed
- Date: 2026-12-19
- Deciders: the repository owner

## Context

The app runs on hosts that delete local files: Vercel offers only temporary
ones, and Railway replaces them at each deploy unless a volume is attached.
Accounts and diaries must outlive both. Setting up the app on a developer's
computer should still need nothing but Python.

## Decision

`DATABASE_URL` selects Postgres. Without it the app uses a SQLite file, and
`storage_problem()` in `backend/app.py` refuses to do so on Vercel, or on
Railway outside a volume. The API then answers 503 rather than accept data it
would lose. `init_db()` creates the tables on both databases, and queries are
written once, for both.

## Consequences

- Production needs a hosted Postgres database before it can store anything.
  The steps are in the README, under "Database".
- Every query has to work on both databases, so CI runs the API tests on both.
- There is no migration tool. `init_db()` only adds what is missing; any other
  schema change needs its own plan.
- Vercel previews without a database show the page but cannot store data.

## Alternatives considered

- **SQLite on a Railway volume only.** Still works, but does not cover Vercel.
- **Postgres everywhere, also locally.** One kind of SQL, but every developer
  would have to install and run a database first.
