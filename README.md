# FoodTracker Pro

Social food diary: Flask API + Postgres (SQLite locally) backend with a static PWA frontend, using the USDA FoodData Central API for food search.

## Stack

- Backend: Python 3.11, Flask 2.3, Flask-CORS, Postgres or SQLite (`backend/app.py`)
- Frontend: static HTML/PWA in `frontend/`, with an identical copy in `public/` that Vercel serves. Change both.
- Hosting: Railway (see `railway.json` / `Procfile`); start command `cd backend && python app.py`

## Setup

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env   # optional; set USDA_API_KEY for real USDA search
python app.py                # serves API + frontend on $PORT (default 5000)
```

Open http://localhost:5000/ for the app. Without `USDA_API_KEY` the API falls back to `DEMO_KEY` and demo food results.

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

Push to `main`. Railway auto-deploys from `main` using `railway.json` (NIXPACKS builder, start `cd backend && python app.py`, restart ON_FAILURE). The GitHub workflow (`.github/workflows/test-and-deploy.yml`) runs the tests and the flake8 gate on every push/PR; it does not deploy itself.
