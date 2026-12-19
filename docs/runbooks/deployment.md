# Deployment

How FoodTracker Pro gets to production, how to check it arrived safely,
and how to take it back. Every command here can be copied and run as
written (rule DOC-11), and every step that changes something says how to
undo it (rule DOC-12).

Deploying is visible to users and needs the owner's go-ahead (rule AC-09).

## How a deployment happens

Pushing to `main` deploys. GitHub Actions only tests; it deploys nothing.

| Host | Configured in | Python |
|------|---------------|--------|
| Vercel, at <https://foodtracker-pro.vercel.app> | Root `app.py` and `requirements.txt`, files in `public/` | 3.12, `.python-version` |
| Railway | `railway.json`, `Procfile` | 3.11, `runtime.txt` |

Vercel also builds a preview for each pull request. There is no staging
environment.

TODO(owner): is the Railway deployment still used? If not, remove
`railway.json`, `Procfile` and `runtime.txt`, and the Python 3.11 job in CI.

## Before deploying

- [ ] Every gate in [SKILLS.md](../../SKILLS.md) passes on the commit being
      deployed.
- [ ] `CHANGELOG.md` has an entry for each change a user or operator could
      notice.
- [ ] New environment variables exist in the production environment. Their
      names are in `.env.example`.
- [ ] Database migrations are compatible with the version that is running
      now, and have been applied in the order the
      `database-migration` skill describes.
- [ ] You know which commit is in production now, so you can return to it.
- [ ] `DATABASE_URL` is set for Production. Without it the API answers 503.
      Creating the database is described in the [README](../../README.md#database).

## Deploying

1. Merge the pull request into `main`, with the owner's go-ahead.
2. Watch the deployment in the host's dashboard until it is ready.
3. Run the checks below.

## Checking the deployment

A deployment is not finished until it has been checked in place.

| Check | Expect |
|-------|--------|
| `curl -s https://foodtracker-pro.vercel.app/api/food` | `{"error":"Unauthorized"}`. "cannot save data yet" means there is no database |
| Open the site | The sign-in page loads |
| Sign in with a test account, log a meal, reload | The meal is still there |

## Rolling back

Roll back first, investigate second. A rollback returns the code to the
previous version; it does not undo a database migration or data that the
new version wrote.

1. On Vercel, open the project's previous production deployment and choose
   the option to roll back to it. On Railway, redeploy the previous one.
2. Run the checks above.
3. Revert the commit on `main` too, or the next push deploys the problem
   again.

On Postgres `init_db()` only adds tables and indexes, so going back needs no
database step. Versions from before `DATABASE_URL` existed do not use that
database: do not go back that far.

## Scheduled jobs

There are none.

## When a deployment goes wrong

Follow [incident-response.md](incident-response.md).
