# Architecture

This is a single FastAPI application backed by PostgreSQL. The code is split by
feature rather than by technical layer: each module owns its routes, schemas,
service, repository, and models. Shared concerns live in `app/internal/core`
and `app/shared`.

`__init__.py` files are omitted from the tree below.

```text
app/
├── main.py
├── migrations/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 7289dfc74667_create_users_session_links_and_click_.py
├── internal/
│   ├── core/
│   │   ├── config.py          # Pydantic settings loaded from APP_* env vars
│   │   ├── db.py              # Async engine, session factory, declarative Base
│   │   ├── exceptions.py      # AppError types and exception handlers
│   │   ├── middleware.py      # Request ID and process-time headers
│   │   ├── responses.py       # Response envelope, cookies, error response docs
│   │   └── security.py        # Password hashing and CSRF helpers
│   ├── modules/
│   │   ├── auth/
│   │   │   ├── deps.py
│   │   │   ├── models.py
│   │   │   ├── repo.py
│   │   │   ├── service.py
│   │   │   └── v1/
│   │   │       ├── router.py
│   │   │       └── schemas.py
│   │   ├── links/
│   │   │   ├── deps.py
│   │   │   ├── models.py
│   │   │   ├── repo.py
│   │   │   ├── service.py
│   │   │   └── v1/
│   │   │       ├── public_router.py
│   │   │       ├── router.py
│   │   │       └── schemas.py
│   │   └── analytics/
│   │       ├── deps.py
│   │       ├── models.py
│   │       ├── repo.py
│   │       ├── service.py
│   │       └── v1/
│   │           ├── router.py
│   │           └── schemas.py
│   └── shared/
│       ├── deps.py             # DB, access-token user dependencies
│       └── token.py            # JWT and refresh-token helpers
└── ...
```

## Request lifecycle

1. `RequestContextMiddleware` reads or creates `X-Request-ID`, stores it on
   `request.state`, times the request, and adds `X-Request-ID` and
   `X-Process-Time-Ms` to the response.
2. FastAPI resolves the route dependencies. `DB` opens an `AsyncSession` for
   the request; module dependencies build the repository and service around
   that session.
3. The service performs the business logic and owns the transaction boundary.
   Repositories only build and execute queries.
4. Domain exceptions (`NotFoundError`, `ConflictError`, and so on) are caught
   by the handlers in `core/exceptions.py` and converted to the standard error
   envelope.
5. Responses are wrapped in `ResponseModel[T]`:

   ```json
   { "success": true, "message": "...", "data": {} }
   ```

   Errors use `success: false` and may include a machine-readable `reason` in
   `data`.

## Layer responsibilities

| Layer | Responsibility |
| --- | --- |
| `v1/router.py` | HTTP methods, paths, status codes, response models, OpenAPI docs |
| `v1/schemas.py` | Pydantic request and response models, validation rules |
| `deps.py` | Wires the database session into repositories and services |
| `service.py` | Business rules, ownership checks, transaction boundaries |
| `repo.py` | SQLAlchemy queries and inserts |
| `models.py` | ORM tables and relationships |

The service layer is where a transaction begins and ends, using
`async with repo._session.begin()`. This keeps transaction handling out of the
routers and out of the individual query methods.

One consequence is visible in the public redirect flow: `resolve_link()` reads
the link and closes its transaction before `record_click()` starts a new one.
If both operations shared an already-open transaction, SQLAlchemy would raise
`InvalidRequestError: A transaction is already begun on this Session`.

## Modules

### Auth

- `users` stores the account, hashed password, active flag, and creation time.
- `sessions` stores hashed refresh tokens, expiry, and revocation time. Raw
  refresh tokens are never stored.
- Access tokens are short-lived JWTs signed with `APP_JWT_SECRET`. Protected
  routes use `UserIdDep`, which validates the token and does a cheap
  `is_user_active` lookup. `UserDep` loads the full user when a route needs it
  (currently `GET /auth/me`).
- Login and registration set two cookies: `refresh_token` (`HttpOnly`) and
  `csrf_token` (readable by JavaScript). Refresh and logout require the
  `X-CSRF-Token` header to match the CSRF cookie.
- Refresh tokens are rotated on every use. If an already-rotated token is used
  again outside the grace window, the user's refresh sessions are revoked. A
  retry inside `APP_REFRESH_GRACE_SECONDS` returns a conflict instead, which
  avoids punishing two tabs refreshing at the same time.

### Links

- `links` stores the owner, unique short code, original URL, active flag,
  creation time, and optional expiry.
- Short codes are generated with `secrets.choice` from letters and digits.
  Creation retries a few times on collision and then raises a conflict.
- All authenticated link queries include `user_id`, so one user cannot read or
  modify another user's links.
- `GET /links` supports search, sorting, pagination, active filtering, and
  expiry filtering. The `expired` filter is optional: unset means both, `true`
  means expired only, and `false` means unexpired only.
- `PATCH /links/{link_id}` uses `model_dump(exclude_unset=True)` so only fields
  actually sent are updated. `expires_at` can be cleared with `null`.
- Links are hard-deleted. Click events are removed by the database through
  `ON DELETE CASCADE`.
- The public redirect lives in `v1/public_router.py`. It has no auth, resolves
  the code, records a click with the `Referer` and `User-Agent` headers, and
  returns a `307` redirect. Missing, inactive, and expired links all return the
  same `404 link_not_found` response.

### Analytics

- `click_events` stores `link_id`, `clicked_at`, `referrer`, and `user_agent`.
- Clicks are only created by the public redirect. There is no public endpoint
  for inserting them.
- The stats query uses a `LEFT OUTER JOIN` from `links` to `click_events` and
  `count(ClickEvent.id)`, so a link with zero clicks still returns a row. The
  same query checks ownership, which means a missing link and someone else's
  link both produce the same `404`.
- Click history is paginated and ordered by newest first.

## Database and migrations

The initial Alembic migration creates `users`, `sessions`, `links`, and
`click_events`, including indexes and foreign keys. `app/migrations/env.py`
imports all model modules and takes the database URL from `settings`, so the
same migration command works locally and in a container as long as `APP_*`
environment variables are present.

```bash
uv run alembic upgrade head
```

The engine is created once in `core/db.py` with `pool_pre_ping=True`, and the
session factory uses `expire_on_commit=False` so ORM objects can still be read
after a commit. `main.py` disposes the engine during shutdown.

## Error handling and API docs

`core/responses.py` defines the success envelope, the generic `ErrorResponse`,
and `ValidationErrorResponse`. Reusable response sets (`AUTH_ERROR_RESPONSES`,
`NOT_FOUND_RESPONSES`, `VALIDATION_ERROR_RESPONSES`, and others) are attached
to the routes where those errors can actually happen. This keeps Swagger from
showing `404 Link not found` on `/health` and makes the documented `422` shape
match the custom validation handler instead of FastAPI's default
`HTTPValidationError`.

## Route order

`app/main.py` registers routers in this order:

1. Auth, links, and analytics
2. `/`, `/health`, `/health/db`
3. The public `/{short_code}` router

The public router must stay last. `/{short_code}` matches any single path
segment, so registering it earlier would intercept the health and root routes.
