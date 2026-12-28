# EthioBuild Price AI

EthioBuild Price AI is planned as a bilingual (Amharic and English) Telegram service for manually maintained Ethiopian construction material prices. This repository currently contains only the initial FastAPI backend foundation: an API health check and interactive API documentation. Telegram workflows, price management, AI responses, persistence, and the admin dashboard are not implemented yet.

## Requirements

- Python 3.10 or newer
- `venv` support in the Python installation

## Set up the Python environment

From the repository root, create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell, activate it with:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the declared backend dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` when local configuration is needed. The current health-only app does not read environment variables, so no credentials are required to run it. Keep real secrets in `.env`; it is ignored by Git.

## Run the API

From the repository root with the virtual environment active:

```bash
uvicorn ethiobuild_price_ai.main:app --app-dir src --reload
```

The API listens at `http://127.0.0.1:8000` by default.

## Check health and API documentation

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{"status":"ok"}
```

Interactive Swagger documentation is available at `http://127.0.0.1:8000/docs`. The OpenAPI schema is available at `http://127.0.0.1:8000/openapi.json`.
