# FoodTracker Pro

Social food diary: Flask API + Postgres (SQLite locally) backend with a static PWA frontend, using the USDA FoodData Central API for food search.

## Stack

- Backend: Python 3.11, Flask 3.1, Flask-CORS, Postgres or SQLite (`backend/app.py`)
- Frontend: static HTML/PWA in `frontend/`, with an identical copy in `public/` that Vercel serves. Change both.
- Hosting: Vercel (root `app.py`) and Railway (`railway.json`, `Procfile`); see [deployment](docs/runbooks/deployment.md)

## Setup

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py                # serves API + frontend on $PORT (default 5000)
```

Open http://localhost:5000/ for the app. It reads settings from the environment, not from a `.env` file; to set one, run for example `USDA_API_KEY=... python app.py`. Without `USDA_API_KEY` the API falls back to `DEMO_KEY` and demo food results.

## Environment variables

See `.env.example` (names only): `DATABASE_URL`, `DATABASE_PATH`, `ALLOWED_ORIGINS`, `USDA_API_KEY`, `PORT`, `FLASK_DEBUG`. Never commit a real `.env`.

## Database

With `DATABASE_URL` set the app uses that Postgres database and creates its tables on the first API call. Without it the app uses a local SQLite file, which is fine on your own computer.

Hosts delete local files, so in production the app refuses to run on one: on Vercel without `DATABASE_URL` the page loads but every API call answers 503 "cannot save data yet", and on Railway without `DATABASE_URL` (or a volume holding `DATABASE_PATH`) it stops at start-up. The log gives the reason.

### Create the database (Vercel)

1. Open the project on vercel.com and choose **Storage**, then **Create Database**.
2. Pick **Neon** (Postgres), a region near the project's functions, and the free plan if it suits you.
3. Connect it to this project. Select **Production** only, and leave the variable prefix empty so the variable is called exactly `DATABASE_URL`. Preview deployments then answer 503 instead of touching real data.
4. Check **Settings > Environment Variables**: `DATABASE_URL` should be listed for Production.
5. Redeploy (**Deployments > ... > Redeploy**, or merge a change). Variables only reach new deployments.
6. Register an account, log a meal, redeploy once more, and check the meal is still there.

Any other Postgres works too: add its connection string as `DATABASE_URL`, using the pooled address if there is one. On Supabase, also turn on row level security for the tables or disable its Data API, because it publishes the `public` schema by default.

## Tests and lint

```bash
cd backend
pytest tests/ --cov=. --cov-report=html      # SQLite, in a temporary folder
TEST_DATABASE_URL=postgresql://postgres@localhost:5432/foodtracker_test pytest tests/   # also Postgres; its tables are dropped
pip install flake8 && flake8 app.py --select=E9,F63,F7,F82 --show-source --statistics
```

## Deploy

Pushing to `main` deploys. How, how to check it and how to go back: [docs/runbooks/deployment.md](docs/runbooks/deployment.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). AI coding assistants start at [SKILLS.md](SKILLS.md), which lists the commands, rules and documents; `python3 .skills/scripts/validate.py` checks that system.
