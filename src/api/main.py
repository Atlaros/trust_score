"""
Aplicación principal FastAPI para TrustScore.

Punto de entrada para el servidor de la API REST.

Arranque en desarrollo:
    uvicorn src.api.main:app --reload --port 8000

Docs interactivas:
    http://localhost:8000/docs
    http://localhost:8000/redoc
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..config import DB_PATH
from ..persistence.repository import init_db
from .routers import evaluate, analytics
from .schemas import HealthResponse


# ── Lifespan: inicializa recursos al arrancar la app ───────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Inicializa la BD SQLite al arrancar y libera recursos al cerrar."""
    init_db(DB_PATH)
    yield
    # cleanup opcional (SQLite no requiere cierre explícito)


# ── Instancia de la aplicación ─────────────────────────────────────────────────

app = FastAPI(
    title="TrustScore API",
    description=(
        "API REST para la evaluación automatizada de riesgo crediticio "
        "en el contexto de boletas de pago bolivianas. "
        "Combina validación LLM (Gemini/Groq) con predicción XGBoost."
    ),
    version="1.0.0",
    lifespan=lifespan,
    contact={
        "name": "Diego Silvestre Borges Salces",
        "email": "dev@trustscore.bo",
    },
    license_info={"name": "MIT"},
)

# ── Middleware ─────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configurar con dominios específicos en producción
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ────────────────────────────────────────────────────────────────────

app.include_router(evaluate.router)
app.include_router(analytics.router)


# ── Endpoints base ─────────────────────────────────────────────────────────────

@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["system"],
    summary="Health check",
    description="Verifica que el servicio esté activo y operativo.",
)
async def health() -> HealthResponse:
    """Endpoint de salud — requerido por GEMINI.md."""
    return HealthResponse(status="ok", version="1.0.0", service="TrustScore API")


@app.get("/", include_in_schema=False)
async def root() -> dict:
    """Redirect informativo a la documentación."""
    return {
        "service": "TrustScore API",
        "docs": "/docs",
        "health": "/health",
        "version": "1.0.0",
    }
