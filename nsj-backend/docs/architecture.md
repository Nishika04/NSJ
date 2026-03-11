# NSJ Backend Architecture

## Scope
This document describes the major building blocks, runtime flows, and data considerations for the Nitip Shah Jewels (NSJ) backend. It complements the high-level overview in `README.md` and the endpoint contract documented in `docs/api_accounts.md`.

## Runtime Overview
- **Framework**: Django 5.2.7 supplies the project skeleton, ORM, migrations, and admin site.
- **API Layer**: Function-based Django views produce JSON responses. Django REST Framework (DRF) serializers provide validation and nested write support without relying on viewsets.
- **Authentication**: Django sessions with rolling 30-day cookies secure browser clients. CSRF cookies are required for `POST`, `PATCH`, and `DELETE` calls issued from the frontend. Basic auth remains enabled for ad-hoc tooling during development.
- **Deployment Targets**: Development defaults to SQLite. Production should switch to PostgreSQL, HTTPS, and secure cookies. Environment overrides load from `.env` via `dotenv`.
- **Tooling**: uv manages the virtual environment and dependency graph. Ruff enforces formatting and lint, pytest powers the test suite, and Make targets wrap common flows.

## Module Breakdown
- **`core`**: Houses tenant-scoped masters (Company, Branch, Location) and global geography (Country, State, City). Provides foundational foreign keys consumed throughout the system.
- **`users`**: Custom UUID-based user model with role flags, admin configuration, and JSON auth endpoints (`login`, `logout`, `refresh`, `csrf`). Sessions are tied to a company context for scoping queries in other apps.
- **`accounts`**: Party master domain. Models include `Account` plus 1:1 relations for Contact, Bank, Tax, and Opening Balance data. Views expose list/detail CRUD and a master-data endpoint. Serializers encapsulate validation and nested persistence. Tests assert end-to-end behaviour, including alias normalisation for IDs (e.g., `stateId`, `state_id`).
- **`products`**: Catalogue of jewellery SKUs with metal attributes. Currently accessible via admin and ready for future API endpoints.
- **`rates`**: Daily metal pricing and party-specific overrides. Mirrors the admin needs today; future work will surface REST endpoints aligned with Accounts patterns.
- **`tests`**: Shared pytest helpers and cross-app integration tests. Accounts API tests live here rather than relying exclusively on per-app `tests.py` modules.

## Request Flow
1. **Authentication**: Clients fetch a CSRF cookie (`GET /api/auth/csrf`) and log in (`POST /api/auth/login`). Django sets `sessionid`, which browsers resend automatically when `credentials: 'include'` is set.
2. **Routing**: URLs map directly to view functions defined in each app’s `views.py`. The `accounts` URLs illustrate the standard style: `accounts_list`, `accounts_detail`, and `accounts_masters`.
3. **Validation**: Views call small helper functions to normalise payloads (e.g., coercing alias keys). Serializers validate business rules and perform nested writes within a transaction.
4. **Response Shaping**: Views use serializer output plus helper serializers (for branches, locations, etc.) to return deliberate JSON payloads tailored for the Next.js frontend.
5. **Error Handling**: Serializer errors bubble up as `400` responses with field-specific messages. Authentication failures return `401`; missing resources produce `404` scoped by company.

## Data & Tenancy
- Every tenant-owned table carries a `company` foreign key. Querysets filter by the authenticated user’s company to maintain isolation.
- Geographic masters are treated as global lookups but are cached client-side via the masters endpoint to reduce round trips.
- UUID primary keys keep IDs opaque to clients and travel cleanly between systems.

## Testing Strategy
- **Pytest + pytest-django**: All tests run through pytest, enabling fixtures and parametrisation. `tests/test_accounts_api.py` demonstrates the preferred pattern: API client fixture, payload builders, and response assertions.
- **Coverage**: `make coverage` enforces a run-before-commit discipline. Thresholds can be raised once additional modules add API coverage.
- **Future Work**: Add fixtures/factories for products and rates to accelerate upcoming API test cases.

## Extensibility Guidelines
- Keep new APIs function-based for consistency. Reuse DRF serializers or create new ones per endpoint to centralise validation.
- Add helper modules (`serializers.py`, `services.py`) within each app when logic grows beyond the view.
- When introducing new dependencies, update `pyproject.toml`, regenerate `uv.lock`, and document their purpose in `README.md`.
- Update `docs/api_<domain>.md` files as new endpoints are exposed.
