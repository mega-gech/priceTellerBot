"""FastAPI application entry point."""

from fastapi import FastAPI

app = FastAPI(
    title="EthioBuild Price AI API",
    description="Backend API for the EthioBuild Price AI construction materials service.",
    version="0.1.0",
)


@app.get("/health", tags=["system"], summary="Check API health")
def health_check() -> dict[str, str]:
    """Return a lightweight status response for deployment checks."""
    return {"status": "ok"}
