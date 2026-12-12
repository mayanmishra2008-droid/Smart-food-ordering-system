"""SmartBite FastAPI application entrypoint serving REST API + static frontend."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from backend.config import get_settings
from backend.database import SessionLocal
from backend.routes import (
    admin_routes,
    auth_routes,
    cart_routes,
    catalog_routes,
    delivery_routes,
    order_routes,
)
from backend.schemas import api_err, api_ok
from backend.seed import ensure_tables_and_seed
from backend.services.dsa_engine import dsa_engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("smartbite")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize DB tables, seed Haldwani dataset & env admin, and hydrate DSA structures."""
    db = SessionLocal()
    try:
        ensure_tables_and_seed(db)
        dsa_engine.hydrate(db)
        logger.info("SmartBite initialized: %d dishes, %d restaurants.", len(dsa_engine.food_list), len(dsa_engine.restaurant_list))
    finally:
        db.close()
    yield


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=api_err(f"HTTP_{exc.status_code}", str(exc.detail)),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(x) for x in first.get("loc", []) if x != "body")
    msg = first.get("msg", "Invalid request input.")
    detail = f"{field}: {msg}" if field else msg
    return JSONResponse(
        status_code=422,
        content=api_err("VALIDATION_ERROR", detail),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception):
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content=api_err("INTERNAL_ERROR", "An unexpected server error occurred."),
    )


@app.get("/health", tags=["Health"])
def health_check():
    """Verify service and database health."""
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return api_ok(
            {
                "status": "healthy",
                "service": "SmartBite",
                "database": "connected",
                "dishes_loaded": len(dsa_engine.food_list),
                "graph_nodes": len(dsa_engine.graph.nodes),
            }
        )
    except Exception as exc:
        logger.error("Health check DB error: %s", exc)
        return JSONResponse(
            status_code=503,
            content=api_err("DB_UNAVAILABLE", "Database connection failed."),
        )
    finally:
        db.close()


# Register API Routers
app.include_router(auth_routes.router)
app.include_router(catalog_routes.router)
app.include_router(cart_routes.router)
app.include_router(order_routes.router)
app.include_router(delivery_routes.router)
app.include_router(admin_routes.router)

# Serve Frontend StaticFiles from same origin (must be mounted last)
FRONTEND_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
