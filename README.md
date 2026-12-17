# py-shortener

A small URL shortener built with FastAPI, SQLAlchemy, and PostgreSQL. It started
as a learning project and now covers the full flow: accounts, short links,
public redirects, and basic click analytics.

There is no frontend here. The project is an API, and the interactive docs at
`/docs` are the easiest way to try it.

## What it does

- Register and log in with email and password.
- Get a short access token, with refresh tokens handled through cookies.
- Create, list, update, and delete short links.
- Search and sort your links, and filter them by active/expired status.
- Redirect `GET /{short_code}` to the original URL.
- Record each redirect with its referrer and user agent.
- View total clicks and the click history for a link.

## Stack

- **FastAPI** for the HTTP API and OpenAPI docs
- **Pydantic** for request/response validation
- **SQLAlchemy 2.x** with the async API
- **PostgreSQL** and **asyncpg**
- **Alembic** for migrations
- **uv** for dependency management
- **pwdlib[argon2]** for password hashing
- **PyJWT** for access tokens

More detail on how the code is organised is in [architecture.md](architecture.md).
Notes on the libraries are in [tools.md](tools.md).

## Running locally

You need Python 3.15, [uv](https://docs.astral.sh/uv/), and Docker (for the
Postgres container).

```bash
# Install dependencies
uv sync

# Start the development database
docker compose up -d postgres

# Create your local environment file
cp .env.example .env
```

Fill in `.env`. A working local setup looks like this:

```dotenv
APP_PORT=9000
APP_BASE_URL=http://localhost:9000
APP_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5433/shortener
APP_ENV=DEV
APP_JWT_ALGO=HS256
APP_JWT_SECRET=replace-this-with-a-long-random-string
APP_ACCESS_TOKEN_EXPIRE_MINUTES=15
APP_REFRESH_TOKEN_EXPIRE_DAYS=7
APP_REFRESH_GRACE_SECONDS=10
APP_REFRESH_DETECTION_MINUTES=10
APP_CORS_ORIGINS=http://localhost:3000
APP_COOKIE_SAMESITE=lax
APP_COOKIE_DOMAIN=
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=shortener
```

The Compose file publishes Postgres on port `5433`, which is why the local
database URL uses that port instead of `5432`. Inside Compose, the API connects
to `postgres:5432` over the Compose network instead.

Apply the migrations and start the server:

```bash
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 9000
```

Then open:

- API docs: <http://localhost:9000/docs>
- ReDoc: <http://localhost:9000/redoc>
- Health check: <http://localhost:9000/health>

`APP_ENV=DEV` also turns on SQLAlchemy SQL logging, which is useful while
learning but noisy in production.

## Running with Docker Compose

To run both Postgres and the API in containers, fill in `.env` and run:

```bash
docker compose up --build
```

The app service waits for Postgres to pass its healthcheck, then runs
`alembic upgrade head` from the container entrypoint before starting Uvicorn.
The API is available at <http://localhost:9000>, and Postgres is still published
on host port `5433`.

Compose builds `APP_DATABASE_URL` from the `POSTGRES_*` variables and points it
at the `postgres` service, overriding the `localhost` URL from `.env`.
`POSTGRES_PASSWORD` is required — Compose stops with an error if it is missing.

Stop the stack with:

```bash
docker compose down
```

Use `docker compose down -v` if you want to remove the local database volume and
start from a fresh database.

## Environment variables

The FastAPI app reads the `APP_*` variables from `.env` or the process
environment. The `POSTGRES_*` variables are read by Docker Compose and are used
for the Postgres container and the container's database URL.

| Variable | Purpose | Example |
| --- | --- | --- |
| `APP_PORT` | Port used when running the app directly | `9000` |
| `APP_BASE_URL` | Public base URL used to build short links | `http://localhost:9000` |
| `APP_DATABASE_URL` | Async SQLAlchemy database URL | `postgresql+asyncpg://postgres:postgres@localhost:5433/shortener` |
| `APP_ENV` | `DEV` or `PROD` | `DEV` |
| `APP_JWT_ALGO` | JWT algorithm; currently only `HS256` | `HS256` |
| `APP_JWT_SECRET` | Secret used to sign access tokens | a long random string |
| `APP_ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `15` |
| `APP_REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime | `7` |
| `APP_REFRESH_GRACE_SECONDS` | Grace period for refresh rotation retries | `10` |
| `APP_REFRESH_DETECTION_MINUTES` | Window used to detect refresh token reuse | `10` |
| `APP_CORS_ORIGINS` | Comma-separated list or JSON array of allowed origins | `http://localhost:3000` |
| `APP_COOKIE_SAMESITE` | Cookie `SameSite` value: `lax`, `strict`, or `none` | `lax` |
| `APP_COOKIE_DOMAIN` | Optional cookie domain; leave empty for localhost | empty |
| `POSTGRES_USER` | Compose only: Postgres username | `postgres` |
| `POSTGRES_PASSWORD` | Compose only: Postgres password; required by Compose | `postgres` for local dev |
| `POSTGRES_DB` | Compose only: Postgres database name | `shortener` |

`APP_COOKIE_SAMESITE=none` also forces `Secure` cookies, so it only works over
HTTPS (or localhost in some browsers).

`POSTGRES_PASSWORD` is embedded in the database URL Compose builds for the app.
For local development `postgres` is fine; use a URL-safe value or URL-encode it
if you replace it with something containing special characters.

## API overview

Every JSON response uses the same envelope:

```json
{
  "success": true,
  "message": "link created successfully",
  "data": {}
}
```

Errors set `success` to `false`. Validation errors put a list of
`{ "field": "...", "reason": "..." }` objects in `data`.

### Auth

| Method | Path | Auth | Notes |
| --- | --- | --- | --- |
| `POST` | `/auth/register` | No | Creates a user, sets auth cookies, returns an access token |
| `POST` | `/auth/login` | No | Returns an access token and sets auth cookies |
| `POST` | `/auth/refresh` | Refresh cookie + CSRF | Rotates the refresh token and returns a new access token |
| `GET` | `/auth/me` | Bearer token | Returns the current user |
| `POST` | `/auth/logout` | Refresh cookie + CSRF | Revokes the refresh session and clears cookies |

Protected routes expect:

```http
Authorization: Bearer <access_token>
```

`POST /auth/refresh` and `POST /auth/logout` also require the `X-CSRF-Token`
header to match the readable `csrf_token` cookie. The refresh token itself is
stored in an `HttpOnly` cookie named `refresh_token`.

### Links

| Method | Path | Auth | Notes |
| --- | --- | --- | --- |
| `POST` | `/links` | Bearer | Create a short link from `original_url` |
| `GET` | `/links` | Bearer | List your links with search, sorting, and pagination |
| `GET` | `/links/{link_id}` | Bearer | Get one of your links |
| `PATCH` | `/links/{link_id}` | Bearer | Update `original_url`, `is_active`, or `expires_at` |
| `DELETE` | `/links/{link_id}` | Bearer | Permanently delete a link |

`GET /links` accepts these query parameters:

| Parameter | Default | Notes |
| --- | --- | --- |
| `search` | empty | Matches short code or original URL |
| `sort_by` | `created_at` | `short_code`, `original_url`, or `created_at` |
| `sort_order` | `asc` | `asc` or `desc` |
| `limit` | `10` | 1 to 100 |
| `page` | `1` | 1 or greater |
| `is_active` | `true` | Filter by active status |
| `expired` | unset | `true`, `false`, or omit for both |

Updates are partial. At least one field must be sent, `original_url` and
`is_active` cannot be `null`, and `expires_at` can be set to `null` to remove an
expiry.

### Analytics

| Method | Path | Auth | Notes |
| --- | --- | --- | --- |
| `GET` | `/analytics/{link_id}` | Bearer | Total clicks plus first/last click timestamps |
| `GET` | `/analytics/{link_id}/clicks` | Bearer | Paginated click history |

The clicks endpoint accepts `page` and `limit`. Click rows include `referrer`
and `user_agent`, both of which are optional because clients do not always send
those headers.

### Public redirect

| Method | Path | Auth | Notes |
| --- | --- | --- | --- |
| `GET` | `/{short_code}` | No | Returns `307` with a `Location` header, or `404` |

A click is recorded before the redirect is returned. Missing, inactive, and
expired links all return `404` with `data.reason = "link_not_found"` so the
response does not reveal which case it was.

The public route is registered last in `app/main.py`. That matters because
`/{short_code}` is a single-segment catch-all and would otherwise swallow `/`,
`/health`, and `/health/db`.

## Project layout

```text
app/
├── main.py                  # App setup, middleware, exception handlers, routers
├── migrations/              # Alembic configuration and migration versions
├── internal/
│   ├── core/                # Config, database, errors, cookies, middleware
│   └── modules/
│       ├── auth/            # Users, sessions, JWT and refresh cookies
│       ├── links/           # Link CRUD and the public redirect
│       └── analytics/       # Click recording and stats
└── shared/                  # Shared dependencies and token helpers
```

The full breakdown is in [architecture.md](architecture.md).
