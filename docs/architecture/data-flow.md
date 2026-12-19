# Data flow

What the app holds, where it comes from and who can see it. Read this before
changing anything that stores, shares or deletes data. The parts named here
are described in [system-overview.md](system-overview.md).

## Sharing a diary

1. One person finds another with `GET /api/users/search` and asks with
   `POST /api/friends`. A `friendships` row is created with `accepted_at`
   empty. Nothing is shared.
2. The other sees the request in `GET /api/friends/requests` and accepts it,
   or asks back, which counts as a yes. `accepted_at` is set.
3. Both can now read each other's entries, in `GET /api/friends/<id>/food` and
   `GET /api/feed`.
4. `DELETE /api/friends/<id>` by either one declines, withdraws or ends it.

## What data we hold

| Data | Table | Who can read it |
|------|-------|-----------------|
| Username | `users` | Any signed-in user, through search |
| Password | `users`, as a salted hash | Nobody |
| Session token | `tokens` | Its owner; also kept in the browser's `localStorage` |
| Meals, nutrition and notes | `food_entries` | The owner and accepted friends |
| Who asked and who accepted | `friendships` | The two people |
| Sign-in attempts | `auth_attempts`, names and addresses hashed | Nobody; each is deleted after 15 minutes, at the next attempt |

What people type into food search is sent to the USDA API, without saying who
typed it.

## Trust boundaries

| Boundary | Checked how |
|----------|-------------|
| Browser to API | Type, length and range of every field; the token on every route but register and login; attempts limited on those two |
| USDA API to search | Five-second timeout; any failure answers with the built-in list |
