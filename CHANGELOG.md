# Changelog

Every change a user or operator could notice, newest first, grouped by
release date because the app has no version numbers. Add new entries under
`[Unreleased]`: Added, Changed, Deprecated, Removed, Fixed or Security.
Earlier changes are in the git history.

## [Unreleased]

### Changed

- On a wide screen the log-in form sits beside the headline. A button that cannot be used
  yet is grey instead of faded.
- New design for every screen: the day's calories and their split over
  protein, carbs and fat come first, the menu sits at the bottom of a phone,
  and there is a dark version. Pinch zoom works.
- Saving a meal no longer reloads the page.
- Runs on Flask 3.1 and Werkzeug 3.1.
- Data is kept in Postgres. `DATABASE_URL` is required on Vercel; see
  "Database" in the README.

### Removed

- The "USDA" badge on search results. It also showed on the built-in sample
  foods that are used when USDA does not answer.

### Fixed

- Foods with a decimal value, such as 3.6 g fat, can be saved from search.
  Values are rounded to whole numbers.
- A failed food search says so instead of "No results found", and a slow
  answer no longer replaces a newer one.

### Added

- Rules, skills and documents for AI coding assistants, from
  agentic-scaffold 2.1.0. They start at `SKILLS.md`.
