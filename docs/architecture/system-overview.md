# System overview

How FoodTracker Pro is built. How data moves is in
[data-flow.md](data-flow.md); the reasons are in the
[decision records](../adr/README.md).

## Components

| Component | Responsible for | Lives in |
|-----------|-----------------|----------|
| API | Accounts, diary, daily totals, friends, feed, food search | `backend/app.py`, routes under `/api/` |
| Page | The whole user interface, installable as a PWA | `frontend/`, copied to `public/` |
| Vercel entry | Loads `backend/app.py` under another module name, so the two `app.py` files do not collide | `app.py` |
| Database | Users, sessions, food entries, friendships, sign-in attempts | Tables created by `init_db()` in `backend/app.py` |

Outside the system: the browser, the USDA FoodData Central API (food search),
and the CDN the page loads React and Babel from.

Flask serves the page as well as the API when the app runs as one process,
locally and on Railway. On Vercel the files in `public/` are served instead.

## Environments

| Environment | Database |
|-------------|----------|
| Local | SQLite file `backend/foodtracker.db`, ignored by git |
| CI | Throwaway SQLite and Postgres 17 |
| Vercel preview | None: the page loads and the API answers 503 |
| Production | Postgres, through `DATABASE_URL` |

Variables are listed by name in `.env.example`.

## Known limits

- `init_db()` adds missing tables and indexes. It does not alter existing
  ones, and there is no migration tool.
- Lists are capped without paging: 50 entries in the feed and in a diary
  without a date, 10 users in a search.
