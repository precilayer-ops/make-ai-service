import logging
import os
from contextlib import asynccontextmanager
from typing import List
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from config import settings
from core.db import db_manager
from core.gemini_client import gemini_manager
from core.llm_router import llm_router
from api.v1.router import api_v1_router

logging.basicConfig(
    level=settings.LOG_LEVEL.upper(),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("make_ai_service")

PRODUCTION_ORIGINS = [
    "https://precilayer.com",
    "https://www.precilayer.com",
    "https://app.precilayer.com",
    "https://ndcs.com",
    "https://www.ndcs.com",
    "https://app.ndcs.com",
]

DEV_ONLY_ORIGINS = [
    "http://localhost:5000",
    "http://localhost:3000",
    "http://localhost:4006",
    "http://localhost:4007",
    "http://127.0.0.1:5000",
    "http://127.0.0.1:3000",
]


def is_development_env() -> bool:
    return (settings.ENVIRONMENT or "").strip().lower() == "development"


def get_allowed_origins() -> List[str]:
    """Build CORS origin allowlist based on active environment and optional ALLOWED_ORIGINS override."""
    origins = list(PRODUCTION_ORIGINS)
    if is_development_env():
        origins.extend(DEV_ONLY_ORIGINS)
    if settings.ALLOWED_ORIGINS:
        for custom in settings.ALLOWED_ORIGINS.split(","):
            cleaned = custom.strip()
            if cleaned and cleaned != "*":
                origins.append(cleaned)
    return list(dict.fromkeys(origins))


def validate_security_config() -> None:
    """Validate critical security secrets on startup; fail closed outside development."""
    secret = (settings.JWT_KEY or "").strip()
    if not secret:
        msg = "JWT_KEY is empty. Refusing unauthenticated startup outside development."
        if not is_development_env():
            raise RuntimeError(msg)
        logger.warning(msg)
    elif len(secret.encode("utf-8")) < 32:
        logger.warning(
            "JWT_KEY is %d bytes (<32 bytes recommended by RFC 7518 for HS256). Rotate to >=32 random bytes before production.",
            len(secret.encode("utf-8")),
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    validate_security_config()
    # Startup: Connect to MongoDB
    logger.info(f"Starting Make AI Service for instance: {settings.INSTANCE_NAME} (Port {settings.PORT})")
    await db_manager.connect()
    yield
    # Shutdown: Disconnect MongoDB
    logger.info("Shutting down Make AI Service...")
    await db_manager.disconnect()

app = FastAPI(
    title=f"Make AI Service ({settings.INSTANCE_NAME})",
    description="Backend microservice for 3D CAD Costing, 2D PDF Blueprint Intelligence, and Business Q&A.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if is_development_env() else None,
    redoc_url="/redoc" if is_development_env() else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Mount API v1 routes (/api/v1/ai/...)
app.include_router(api_v1_router)

# Local disk static uploads are only mounted in development; production uses S3 presigned URLs.
if is_development_env():
    UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

@app.get("/health")
async def health_check():
    """Health check endpoint reporting connectivity to DBs and AI client."""
    erp_connected = db_manager.erp_db is not None
    sc_connected = db_manager.sc_db is not None
    mes_connected = db_manager.mes_db is not None
    gemini_ready = gemini_manager.client is not None

    return {
        "status": "healthy",
        "instance": settings.INSTANCE_NAME,
        "environment": settings.ENVIRONMENT,
        "port": settings.PORT,
        "services": {
            "erp_database": "connected" if erp_connected else "disconnected",
            "sc_database": "connected" if sc_connected else "disconnected",
            "mes_database": "connected" if mes_connected else "disconnected",
            "bedrock_api": "configured" if llm_router.is_bedrock_configured() else "credentials_not_set",
            "bedrock_region": settings.BEDROCK_AWS_REGION,
            "gemini_api": "ready" if gemini_ready else "key_missing_or_uninitialized",
            "quaoar_url": settings.QUAOAR_URL
        }
    }

@app.get("/")
async def root():
    return {
        "service": "Make AI Service",
        "instance": settings.INSTANCE_NAME,
        "docs": "/docs",
        "health": "/health",
        "endpoints": {
            "chat": "/api/v1/ai/chat",
            "chat_stream": "/api/v1/ai/chat/stream",
            "chat_stream_test": "/api/v1/ai/chat/stream/test"
        }
    }

if __name__ == "__main__":
    import uvicorn
    # Use `node run.js` / `dev_reloader.py` for dev hot-reload; Uvicorn's built-in
    # `reload=True` emits console-wide CTRL_C_EVENT on Windows and is unsafe under PM2.
    uvicorn.run("server:app", host=settings.HOST, port=settings.PORT, reload=False)
