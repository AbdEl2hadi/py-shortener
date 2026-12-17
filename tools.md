# Tools

These are the libraries and tools used in the project, and what each one is
doing here.

## API and validation

**FastAPI** handles routing, dependency injection, request parsing, and the
automatic OpenAPI docs at `/docs` and `/redoc`. The project uses the
`fastapi[standard]` install, which also brings in the FastAPI CLI and Uvicorn.

**Pydantic** defines the request and response schemas. It validates incoming
JSON, query parameters, and path values, and it serialises outgoing responses.
The `HttpUrl`, `EmailStr`, `AwareDatetime`, and `Field` types do most of the
validation work.

**pydantic-settings** loads configuration from `.env` or real environment
variables. Every setting uses the `APP_` prefix, so `APP_PORT` maps to
`settings.PORT`. Missing required values such as `APP_DATABASE_URL` fail at
startup instead of much later.

## Database

**PostgreSQL** is the database. The development instance runs in Docker and is
published on port `5433` so it does not collide with a local Postgres on `5432`.

**SQLAlchemy 2.x** is used through its async API. The ORM models live in each
module's `models.py`, the queries live in `repo.py`, and sessions are created
per request by the `DB` dependency. Services own the transaction boundaries.

**asyncpg** is the driver underneath SQLAlchemy's async engine. The database URL
uses the `postgresql+asyncpg://` scheme.

**Alembic** manages schema changes. The migration environment is configured for
async SQLAlchemy and imports all model modules so autogenerate can see them. The
database URL is taken from the app settings rather than from `alembic.ini`.

**uv** manages dependencies, the virtual environment, and the lockfile. It
replaces the usual `pip` + `venv` workflow, and `uv.lock` keeps installs
reproducible.

## Authentication and security

**pwdlib[argon2]** hashes passwords with Argon2. The raw password is never
stored.

**PyJWT** creates and verifies the short-lived access tokens. The JWT contains
the user ID in `sub`, an expiry, and is signed with `APP_JWT_SECRET`.

Refresh tokens are random URL-safe strings. Only their SHA-256 hashes are stored
in the `sessions` table. The raw refresh token lives in an `HttpOnly` cookie,
and a separate CSRF cookie plus the `X-CSRF-Token` header protect the refresh
and logout endpoints.

## Development and testing

**Docker Compose** runs the development Postgres container and the API
container. You can also start only Postgres (`docker compose up -d postgres`)
and run the API locally with Uvicorn while working on the project.

**pytest** and **pytest-asyncio** are installed as development dependencies for
future automated tests. There is no test suite in the repository yet.
