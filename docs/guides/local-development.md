# Local development

The day-to-day loop for working on FoodTracker Pro. First-time setup is in
the [README](../../README.md#setup).

## The loop

1. Update the default branch and create a branch from it.
2. Run the project:

   ```bash
   (cd backend && python app.py)
   ```

3. Write the test, then the change (rule TG-01).
4. Run the gates before you commit:

   ```bash
   (cd backend && pytest tests/ --cov=. --cov-report=html)
   flake8 backend/app.py --select=E9,F63,F7,F82 --show-source --statistics
   python3 .skills/scripts/validate.py
   ```

5. Submit as [CONTRIBUTING.md](../../CONTRIBUTING.md) describes.

## Running tests

```bash
cd backend
pytest tests/                     # everything
pytest tests/ -k friend           # tests whose name matches
```

To run the Postgres half as well, start a local Postgres, create a database
named `foodtracker_test`, and set `TEST_DATABASE_URL` as the README's "Tests
and lint" section shows. The tests drop its tables. The coverage report is in
`backend/htmlcov/`.

## Local database

The app creates `backend/foodtracker.db` by itself. To start again with an
empty one, stop the app and delete that file.

Never set `DATABASE_URL` to a shared or production database on your own
computer.

Schema changes follow the `database-migration` skill listed in
[SKILLS.md](../../SKILLS.md).

## Calling outside services

Food search calls the USDA API with `DEMO_KEY` unless `USDA_API_KEY` is set.
Without a connection it answers from the built-in list.

## Debugging

Requests and errors print in the terminal that runs the app. Set
`FLASK_DEBUG=1` for tracebacks in the browser, on your own computer only.

For a failure you cannot explain, use the
[bug-analysis](../../.skills/prompts/bug-analysis.prompt.md) prompt.

## Working with an AI assistant

- The assistant's entry point is [SKILLS.md](../../SKILLS.md). It reads the
  same rules you do.
- After changing anything under `.skills/`, copy it to the assistants'
  folders and check the result:

  ```bash
  python3 .skills/scripts/sync.py
  python3 .skills/scripts/validate.py
  ```

- When you stop with work unfinished, leave a handoff in
  [docs/runbooks/handoffs/](../runbooks/handoffs/README.md) so the next
  session can pick it up.
