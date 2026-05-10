from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from contextlib import asynccontextmanager
import logging

logger = logging.getLogger(__name__)

# ── Lifespan — startup/shutdown (replaces @app.on_event) ──
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: runs before first request
    logger.info("Starting up")
    await db.connect()
    await redis.ping()
    yield                         # app runs here
    # Shutdown: runs after last request completes
    logger.info("Shutting down")
    await db.disconnect()

app = FastAPI(
    title="Vaultryn API",
    version="2.0.0",
    description="Safety platform API",
    docs_url="/docs",          # Swagger UI (disable in prod: docs_url=None)
    redoc_url="/redoc",        # ReDoc alternative
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# ── Middleware — order matters (applied in reverse) ────────
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["vaultryn.com", "*.vaultryn.com"])
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.vaultryn.com"],
    allow_credentials=True,
    allow_methods=["GET","POST","PUT","PATCH","DELETE"],
    allow_headers=["*"],
)