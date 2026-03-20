"""
Router de analíticas para el dashboard B2B de TrustScore.

Endpoints:
    GET /analytics/metrics            — Métricas globales e historial
    GET /analytics/employer/{name}    — Historial específico por empleador
    GET /analytics/anomalies          — Patrones sospechosos de fraude
"""

from fastapi import APIRouter, HTTPException, status
from typing import Any

from ...persistence.repository import get_global_metrics, get_employer_history, get_anomalous_patterns
from ...config import DB_PATH

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get(
    "/metrics",
    status_code=status.HTTP_200_OK,
    summary="Obtener métricas globales",
    description="Recupera las métricas generales de aprobación, rechazo y latencia para el dashboard gerencial."
)
async def get_metrics() -> dict[str, Any]:
    """Endpoint para obtener métricas globales de toda la operación."""
    try:
        data = get_global_metrics(DB_PATH)
        return data
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obteniendo métricas: {str(e)}"
        )


@router.get(
    "/employer/{employer_name}",
    status_code=status.HTTP_200_OK,
    summary="Obtener historial de empleador",
    description="Recupera todas las evaluaciones pasadas para un empleador específico para la inteligencia de contexto."
)
async def get_employer(employer_name: str) -> dict[str, Any]:
    """Endpoint para obtener el historial perfilado de un empleador."""
    try:
        data = get_employer_history(DB_PATH, employer_name)
        return data
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obteniendo historial de empleador: {str(e)}"
        )


@router.get(
    "/anomalies",
    status_code=status.HTTP_200_OK,
    summary="Detectar patrones anómalos",
    description="Identifica patrones que podrían indicar fraude coordinado."
)
async def get_anomalies(threshold: int = 3) -> list[dict[str, Any]]:
    """Endpoint de alertas tempranas de fraude."""
    try:
        data = get_anomalous_patterns(DB_PATH, threshold=threshold)
        return data
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error detectando anomalías: {str(e)}"
        )
