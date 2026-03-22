import sys
import os

# Ensure modules path is always available regardless of PYTHONPATH env
sys.path.insert(0, "/app/modules")
sys.path.insert(0, "/app")

import structlog
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

# Configure basic logging FIRST before any other imports
import logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
log = logging.getLogger(__name__)
log.info("Starting Real Estate AI Platform...")

from app.core.config import settings
from app.db.session import engine, Base
from app.db.seed import seed_initial_data
from app.api.v1.router import api_router

log.info(f"DB URL type: {'sqlite' if 'sqlite' in (os.environ.get('DATABASE_URL','')) or not os.environ.get('DATABASE_URL') else 'postgresql'}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("Creating database tables...")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        log.info("Tables created OK")
    except Exception as e:
        log.error(f"DB table creation failed: {e}")
        raise

    log.info("Seeding admin user...")
    try:
        await seed_initial_data()
        log.info("Seed complete")
    except Exception as e:
        log.error(f"Seed failed: {e}")

    log.info("App ready!")
    yield
    await engine.dispose()


app = FastAPI(
    title="Real Estate AI Platform",
    description="AI-powered real estate — Hyderabad · Bangalore · Tirupati",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": exc.errors()})

@app.exception_handler(Exception)
async def global_handler(request: Request, exc: Exception):
    log.error(f"Unhandled error: {exc} path={request.url}")
    return JSONResponse(status_code=500, content={"message": "Internal server error"})

app.include_router(api_router, prefix="/api/v1")

@app.get("/health")
async def health():
    return {"status": "healthy", "version": "2.0.0"}

@app.get("/")
async def root():
    return {
        "app": "Real Estate AI Platform",
        "version": "2.0.0",
        "docs": "/api/docs",
        "health": "/health",
    }
