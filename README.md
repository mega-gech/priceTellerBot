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

Price records also have a `market_id` link to the normalized market hierarchy. Existing `location_id` records remain required for compatibility; new API records require an active `market_id`, which enables city and market filtering. Older rows may have no market link. Telegram profiles are stored in `telegram_user_profiles`. Run all migrations, including `20270101_0004` and `20270101_0005`, before using the price API and bot.

## Run the API

```bash
uvicorn priceTellerBot.main:app --app-dir src --reload
```

The service listens at `http://127.0.0.1:8000`. Check `GET /health`; interactive Swagger documentation is at `/docs` and the OpenAPI schema is at `/openapi.json`. Apply migrations with `alembic upgrade head` before using catalog endpoints.

## Catalog and location API

All endpoints are under `/api/v1`. Categories, materials, regions, cities, and markets have `POST` create, `GET` list, `GET /{id}` read, `PUT /{id}` full update, and `PATCH /{id}/activation?is_active=true|false` activation endpoints. List endpoints accept `page` (starts at 1), `page_size` (1–100), and `active` (optional boolean); city and market lists also accept `parent_id` to filter by region or city. Lists return `items`, `total`, `page`, and `page_size`.

Material requests require category ID, unique code, English and Amharic names, and a canonical unit. Allowed units are `piece`, `kg`, `tonne`, `bag`, `m`, `m2`, `m3`, `litre`, `set`, `roll`, and `sheet`. Cities belong to regions; markets belong to cities. Codes are unique per resource (and per parent for cities/markets), while English names are unique for regions and within each city/region. Duplicate records and invalid parent references return HTTP 409; missing IDs return 404 and schema violations return 422. Open `/docs` to inspect each request schema and try calls against the running API.

## Administrator authentication

Set `JWT_SECRET_KEY` in the process environment or `.env` to a random secret (for example, generate one with `python -c 'import secrets; print(secrets.token_urlsafe(48))'`). Never commit the generated value. `ACCESS_TOKEN_EXPIRE_MINUTES` defaults to 30. After applying migrations, provision an administrator account through a trusted deployment/seed process; store only an Argon2 hash in `users.password_hash`, set `users.role` to `admin` or `super_admin`, and set the legacy `is_admin` flag true for compatibility with the existing price service. There is intentionally no public registration or password-setting endpoint.

`POST /api/v1/auth/login` accepts JSON `{ "email": "...", "password": "..." }` and returns a bearer access token. Argon2id password hashing is used through `argon2-cffi`; the API returns the same 401 for unknown emails and incorrect passwords. `GET /api/v1/auth/me` returns the active identity for a valid bearer token. Catalog endpoints require `admin` or `super_admin`; `market_reporter` can authenticate and inspect its identity but currently has no catalog permissions. Customers can log in to read prices, but cannot write prices.

Tokens use HS256 with `sub`, `iat`, `exp`, and access-token type claims. Protected requests validate the signature and expiration, then reload the user and role from the database, so deactivation or a role change takes effect immediately. HTTPS is required in deployment to protect credentials and bearer tokens in transit. `/docs` supports the login call and the returned bearer token for protected endpoint exploration.

## Price management API

All endpoints below require a bearer token. `GET` routes allow active customers, market reporters, admins, and super admins. `POST` and `PUT` require admin or super_admin. Money is stored and returned as `NUMERIC(14,2)` / JSON decimal strings.

| Method and path | Access | Behavior |
| --- | --- | --- |
| `POST /api/v1/prices` | admin | Create with material, required legacy location and active market, amount, currency, canonical unit, and `effective_date`; adds an initial history event. |
| `GET /api/v1/prices` | authenticated | List with `page`, `page_size` (max 100), material and city name or ID, `location_id`, `market_id`, `unit`, `effective_from`, and `effective_to` filters. |
| `GET /api/v1/prices/{price_id}` | authenticated | Read one price. |
| `PUT /api/v1/prices/{price_id}` | admin | Update amount and effective date, optionally currency, unit, and market; records old/new values and the responsible admin. |
| `GET /api/v1/prices/{price_id}/history` | authenticated | Paginated creation and update history with actor, old/new values, note, and `recorded_at`. |

List and history responses include `items`, `total`, `page`, and `page_size`; page size is limited to 100. Price `effective_date` says when the quote applies. `created_at` says when it was stored; `updated_at` says when its current row last changed. History events have a separate `recorded_at`. A price is stale when `effective_date` is more than 30 days before current UTC time; responses include a `stale` boolean. Stale prices remain visible with that flag so customers know the quote needs refresh.

Writes require an active material, an existing `location_id`, and a unit equal to the material's canonical unit. Supplied `market_id` must identify an active market. Invalid references or unit mismatch return 422; duplicate material/location/currency combinations return 409; unknown price IDs return 404. Authentication failures return 401 and insufficient role returns 403. Request and response schemas are visible at `/docs`.

## Telegram bot

The aiogram 3.x bot calls the price API through a reusable async HTTP client. It only reads prices; it does not contain pricing rules. Its dedicated backend account should have the `customer` role. The client signs in with `PRICE_API_EMAIL` and `PRICE_API_PASSWORD`, keeps the short-lived backend access token in memory, and renews it after a 401 response. Telegram IDs and `en`/`am` preferences are persisted in `telegram_user_profiles`.

Create a bot with Telegram's BotFather:

1. Open Telegram and start a chat with the verified `@BotFather` account.
2. Send `/newbot`, then follow the prompts for a display name and a unique username ending in `bot`.
3. Copy the token BotFather returns into the untracked `.env` as `TELEGRAM_BOT_TOKEN`. Treat it as a password; do not paste it into source files, issues, or logs. If it is exposed, revoke it with BotFather and replace it.
4. Set `PRICE_API_EMAIL` and `PRICE_API_PASSWORD` to the dedicated customer account, then apply database migrations.

For local development, run the FastAPI backend and then start polling:

```bash
TELEGRAM_BOT_MODE=polling PYTHONPATH=src .venv/bin/python -m priceTellerBot.telegram_bot
```

The bot implements `/start`, `/help`, `/language`, `/price`, and `/prices`, plus keyboard buttons. Price search accepts a material name and optional city separated by `|`, such as `cement | Addis Ababa`. Search filtering and stale flags come from the backend API.

For production, set `TELEGRAM_BOT_MODE=webhook`, a public HTTPS `TELEGRAM_WEBHOOK_URL` ending in `/telegram/webhook`, and a random `TELEGRAM_WEBHOOK_SECRET`. Point the webhook URL to this process, or configure a reverse proxy to forward that path to `TELEGRAM_WEBHOOK_HOST` and `TELEGRAM_WEBHOOK_PORT` (defaults `0.0.0.0:8081`). The webhook server validates Telegram's secret-token header. Keep both Telegram credentials in environment variables or an approved secret store.

## Tests

The model and relationship tests use an in-memory SQLite database, so a running PostgreSQL server is not needed:

```bash
python -m pytest
```
