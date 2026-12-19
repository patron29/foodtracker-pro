# Testing guidelines

What a change must prove before it is submitted, and how tests are written
here so that a green run means something.

## What every change needs

- **TG-01** — A change in behaviour ships with a test, in the same change,
  that fails without it.
- **TG-02** — A bug fix starts with a test that reproduces the bug. Watch it
  fail, then fix the code, then watch it pass.
- **TG-03** — Prove that a new test can fail. Run it against the old code,
  or break the new code on purpose, and confirm the test notices. A test
  that cannot fail is worse than no test.
- **TG-04** — Never delete, skip or weaken a test to get a green run (see
  AC-12). A skipped test carries, on the line beside it, the reason, who
  approved it and where it is tracked.

## What to test

- **TG-05** — Test behaviour through the interface callers use. Do not
  assert on private functions, internal call order or log lines.
- **TG-06** — Cover the ways it goes wrong, not only the way it goes right:
  invalid input, missing permission, not found, conflict, timeout, partial
  failure, and the same request arriving twice.
- **TG-07** — Test the edges of every range: empty, one, the maximum, one
  past the maximum; the first and last day; zero and negative amounts.
- **TG-08** — A change to anything that moves money, deletes data or grants
  access needs a test for the failure in the middle: what state is left when
  step two of three fails?

## How to write them

- **TG-09** — Tests are deterministic. No real network, no real clock, no
  randomness without a seed, no dependence on the order tests run in or on
  what another test left behind.
- **TG-10** — Replace only what you do not own: the network, time, payment
  and email providers. Prefer a small fake that behaves like the real thing
  over a mock that records calls. Whatever a fake returns must match what
  the real service returns, including its error shape.
- **TG-11** — Name a test for the behaviour and the condition: "declines the
  booking when the card hold has lapsed", not "test capture 3".
- **TG-12** — One reason to fail per test. Arrange, act, assert, in that
  order, with the assertion on the outcome that matters.
- **TG-13** — Test data is invented. Never real customer data, never a real
  credential, never production identifiers.

## Kinds of tests

- **TG-14** — A unit test exercises one module with its neighbours faked.
  An integration test runs real modules together across a whole flow.
  Critical flows have at least one integration test, because unit tests with
  canned answers cannot see how modules disagree.
- **TG-15** — Extend the existing test harness. Do not add a second
  framework, runner or style of fake without a decision record.

## Running and reporting

- **TG-16** — Run the whole suite before submitting, not only the tests you
  touched.
- **TG-17** — Report the real numbers: how many ran, passed, failed and were
  skipped. A failure that predates your change is named, not hidden (see
  AC-13).
- **TG-18** — Coverage is a floor, not a goal. Do not write tests that
  execute code without asserting anything in order to raise a number.

## This project's test setup

- **TG-19** — Backend tests are in `backend/tests/test_api.py`, run by pytest
  with no config file. New tests go there, in the same style.
- **TG-20** — The `client` fixture gives each test an empty throwaway database
  and runs it twice: on SQLite, and on Postgres when `TEST_DATABASE_URL`
  names a local database with "test" in its name. Its tables are dropped.
  Without the variable the Postgres half is skipped; say so in the report. CI
  always runs both.
- **TG-21** — Tests never use the database in `DATABASE_URL` and never call
  the USDA API; the `no_live_usda` fixture makes that call fail.
- **TG-22** — A changed route gets tests for success, for a missing or invalid
  token (401) and for bad input (400). Friend and feed routes also get one
  for someone who is not an accepted friend.
- **TG-23** — The page has no tests of its own. After changing it, run the app
  and use the changed screen, and call changed API routes directly.
