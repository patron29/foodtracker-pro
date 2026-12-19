# Changelog

Every change a user or operator could notice, newest first, grouped by
release date because the app has no version numbers. Add new entries under
`[Unreleased]`: Added, Changed, Deprecated, Removed, Fixed or Security.
Earlier changes are in the git history.

## [Unreleased]

### Changed

- Runs on Flask 3.1 and Werkzeug 3.1.
- Data is kept in Postgres. `DATABASE_URL` is required on Vercel; see
  "Database" in the README.

### Added

- Rules, skills and documents for AI coding assistants, from
  agentic-scaffold 2.1.0. They start at `SKILLS.md`.
