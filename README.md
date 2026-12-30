# FoodTracker Pro

Social food diary: Flask API + SQLite backend with a static PWA frontend, using the USDA FoodData Central API for food search.

## Stack

- Backend: Python 3.11, Flask 3.1, SQLite (`backend/app.py`)
- Frontend: static HTML/PWA in `frontend/` (served by Flask in production)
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

See `.env.example` (names only): `USDA_API_KEY`, `PORT`, `FLASK_DEBUG`. Never commit a real `.env`.

## Accounts and privacy

- A diary is shared only after the other person accepts a friend request.
- Ten wrong passwords for one name block that address for 15 minutes.
- An account is deleted from the Friends screen, with its password.
- `frontend/privacy.html` says what is kept. Change it together with the code.
- `frontend/` and `public/` hold the same files: Flask serves the first, Vercel
  the second. Copy a change to both; a test compares them.
- On Vercel the database is a temporary file. Accounts and diaries are lost when
  Vercel replaces the server.

## Tests and lint

```bash
cd backend
pytest tests/ --cov=. --cov-report=html
pip install flake8 && flake8 app.py --select=E9,F63,F7,F82 --show-source --statistics
```

## Deploy

Push to `main`. Railway auto-deploys from `main` using `railway.json` (NIXPACKS builder, start `cd backend && python app.py`, restart ON_FAILURE). The GitHub workflow (`.github/workflows/test-and-deploy.yml`) runs the tests and the flake8 gate on every push/PR; it does not deploy itself.
