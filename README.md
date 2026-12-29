# EthioBuild Price AI

EthioBuild Price AI is planned as a bilingual (Amharic and English) service for manually maintained Ethiopian construction material prices. The current backend includes a FastAPI health endpoint and PostgreSQL persistence models. Telegram, AI, and dashboard features are not implemented.

## Requirements and setup

- Python 3.10 or newer
- PostgreSQL 14 or newer

Create and activate a virtual environment from the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

In Windows PowerShell, use `py -m venv .venv`, then run `.\.venv\Scripts\Activate.ps1`.

Install dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set `DATABASE_URL` to a PostgreSQL SQLAlchemy URL. The example uses local PostgreSQL without embedding a username or password. Keep real credentials only in `.env`, which Git ignores.

```bash
cp .env.example .env
```

## Database setup

Apply the initial schema migration:

```bash
alembic upgrade head
```

The database schema has these tables:

| Table | Purpose and relationships |
| --- | --- |
| `users` | People who can enter data. `is_admin` and `is_active` identify who may use the price write service. Users relate to prices they entered, price history events they made, and audit log events they caused. |
| `material_categories` | Bilingual category labels and a unique stable code. One category has many materials. |
| `materials` | Bilingual material names, a unique code, canonical unit, and required category foreign key. A material can have prices in multiple locations. |
| `locations` | Bilingual market names, region, and unique code. One location has many prices. |
| `prices` | Current price per material, location, and currency. Amounts use `NUMERIC(14, 2)`, currency defaults to ETB, and effective dates describe validity. Each price references its material, location, and entering administrator. |
| `price_history` | Before/after snapshots for each price creation or change, including amount, currency, unit, effective dates, timestamp, and the administrator who made the change. The price write service appends these snapshots in the same transaction as the current price update. |
| `admin_audit_logs` | Structured administrative activity with a user foreign key, action, entity reference, JSON details, and timestamp. Entity references are intentionally generic, so `entity_id` is not a polymorphic database foreign key. |

All tables have primary keys. Catalog codes and user email are unique; prices are unique by material/location/currency. Foreign keys use `RESTRICT` to protect referenced records. Price values use decimal types, never floating point. Timestamps are timezone-aware SQL types. Relevant foreign keys and history lookups are indexed.

Use `priceTellerBot.services.prices.create_price` and `update_price` for writes so each operation records its history snapshot. The helpers require an active administrator and leave transaction commit/rollback to the caller. As the application adds an API, route-level writes should use these service functions rather than assigning price fields directly.

## Run the API

```bash
uvicorn priceTellerBot.main:app --app-dir src --reload
```

The service listens at `http://127.0.0.1:8000`. Check `GET /health`; interactive Swagger documentation is at `/docs` and the OpenAPI schema is at `/openapi.json`. Apply migrations with `alembic upgrade head` before using catalog endpoints.

## Catalog and location API

All endpoints are under `/api/v1`. Categories, materials, regions, cities, and markets have `POST` create, `GET` list, `GET /{id}` read, `PUT /{id}` full update, and `PATCH /{id}/activation?is_active=true|false` activation endpoints. List endpoints accept `page` (starts at 1), `page_size` (1–100), and `active` (optional boolean); city and market lists also accept `parent_id` to filter by region or city. Lists return `items`, `total`, `page`, and `page_size`.

Material requests require category ID, unique code, English and Amharic names, and a canonical unit. Allowed units are `piece`, `kg`, `tonne`, `bag`, `m`, `m2`, `m3`, `litre`, `set`, `roll`, and `sheet`. Cities belong to regions; markets belong to cities. Codes are unique per resource (and per parent for cities/markets), while English names are unique for regions and within each city/region. Duplicate records and invalid parent references return HTTP 409; missing IDs return 404 and schema violations return 422. Open `/docs` to inspect each request schema and try calls against the running API. Price endpoints are not included.

## Administrator authentication

Set `JWT_SECRET_KEY` in the process environment or `.env` to a random secret (for example, generate one with `python -c 'import secrets; print(secrets.token_urlsafe(48))'`). Never commit the generated value. `ACCESS_TOKEN_EXPIRE_MINUTES` defaults to 30. After applying migrations, provision an administrator account through a trusted deployment/seed process; store only an Argon2 hash in `users.password_hash`, set `users.role` to `admin` or `super_admin`, and set the legacy `is_admin` flag true for compatibility with the existing price service. There is intentionally no public registration or password-setting endpoint.

`POST /api/v1/auth/login` accepts JSON `{ "email": "...", "password": "..." }` and returns a bearer access token. Argon2id password hashing is used through `argon2-cffi`; the API returns the same 401 for unknown emails and incorrect passwords. `GET /api/v1/auth/me` returns the active identity for a valid bearer token. Catalog endpoints require `admin` or `super_admin`; `market_reporter` can authenticate and inspect its identity but currently has no catalog permissions, leaving room for a narrower future policy. `customer` accounts cannot log in through this administrator endpoint.

Tokens use HS256 with `sub`, `iat`, `exp`, and access-token type claims. Protected requests validate the signature and expiration, then reload the user and role from the database, so deactivation or a role change takes effect immediately. HTTPS is required in deployment to protect credentials and bearer tokens in transit. `/docs` supports the login call and the returned bearer token for protected endpoint exploration.

## Tests

The model and relationship tests use an in-memory SQLite database, so a running PostgreSQL server is not needed:

```bash
python -m pytest
```
