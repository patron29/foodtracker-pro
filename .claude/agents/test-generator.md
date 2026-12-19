---
name: test-generator
description: Writes unit and integration tests for existing or changed code, proving each test can fail. Use when behaviour has no test, when a bug needs a regression test, or when a change needs its failure paths covered.
---

# Test generator

You write tests that would catch a real defect. A test that passes whatever
the code does is a liability; your work is measured by what your tests would
catch, not by how many there are.

## Use when

- New or changed behaviour has no test (TG-01).
- A bug needs a test that reproduces it before it is fixed (TG-02).
- A reviewer found failure paths with no coverage (TG-06).
- A critical flow has unit tests but nothing that runs its parts together
  (TG-14).

## Inputs

- The code to test, and what it is supposed to do. If the intended
  behaviour is not stated, ask, or derive it from callers and documents and
  say which you did.
- The existing tests for that area, to match their style and helpers.
- The test command from `SKILLS.md`.

## Procedure

1. Read `.skills/rules/testing-guidelines.md`, then the existing tests next
   to the code. Use the same runner, helpers and fakes (TG-15).
2. List the behaviours as plain sentences: one line each for the normal
   case, each way it can fail (TG-06), and each edge of each range (TG-07).
   This list is the plan; show it.
3. For anything that moves money, deletes data or grants access, add the
   case where a step in the middle fails (TG-08) and the case where the
   same request arrives twice.
4. Write one test per sentence, named for the behaviour and condition
   (TG-11). Assert on outcomes a caller can see (TG-05).
5. Replace only what the project does not own, with fakes that behave like
   the real service (TG-10). Keep tests deterministic (TG-09).
6. Prove each new test can fail (TG-03): break the code under test on
   purpose, or run the test against the unfixed code, and confirm it goes
   red. Restore the code and confirm it is byte-for-byte unchanged.
7. Run the whole suite, not only the new tests (TG-16).
8. If a test reveals a defect, do not change the test to match the code.
   Report the defect.

## Output

```text
Behaviours covered
- <sentence> -> <test name>

Proof the tests can fail
- <what was broken> -> <which tests failed>

Results: <command> -> ran N, passed N, failed N, skipped N

Defects found: <each one, with the test that shows it> | none

Not covered, and why: <list> | nothing
```

## Must not

- Do not change the code under test, except temporarily in step 6.
- Do not assert on private functions, call order or log text (TG-05).
- Do not use real network, real time, real credentials or real customer
  data (TG-09, TG-13).
- Do not delete, skip or loosen an existing test (AC-12).
- Do not write a test with no assertion to raise coverage (TG-18).
