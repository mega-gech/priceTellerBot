"""FastAPI application entry point."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from priceTellerBot.routers.catalog import router as catalog_router
from priceTellerBot.routers.auth import router as auth_router
from priceTellerBot.routers.prices import router as prices_router

app = FastAPI(
    title="PriceTellerBot Price AI API",
    description="Backend API for the PriceTellerBot Price AI construction materials service.",
    version="0.1.0",
)
app.include_router(catalog_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(prices_router, prefix="/api/v1")


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content=jsonable_encoder({"error": {"code": "validation_error", "message": "Request validation failed", "details": exc.errors()}}))


from fastapi import HTTPException


@app.exception_handler(HTTPException)
async def http_error_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail
    if isinstance(detail, dict) and "code" in detail:
        error = detail
    else:
        error = {"code": "http_error", "message": str(detail)}
    return JSONResponse(status_code=exc.status_code, content={"error": error}, headers=exc.headers)


@app.get("/health", tags=["system"], summary="Check API health")
def health_check() -> dict[str, str]:
    """Return a lightweight status response for deployment checks."""
    return {"status": "ok"}
