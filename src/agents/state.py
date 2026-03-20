"""
Módulo que define el estado mantenido por el grafo LangGraph en TrustScore.
"""

from typing import Any, List, Optional, TypedDict


class TrustScoreState(TypedDict):
    """
    Estado que fluye a través del grafo de LangGraph.
    Contiene la información del solicitante, el texto del documento,
    los resultados de validación y la decisión final.
    """
    
    # Input
    application_data: dict[str, Any]
    document_text: str
    document_b64: str | None
    
    # Output LLM
    validation_status: str | None
    confidence_score: float | None
    discrepancies: list[str]
    reasoning_es: str | None
    
    # Output ML
    risk_score: float | None
    model_version: str | None
    
    # System Tracking
    latency_metrics: dict[str, float]
    
    # Errores
    error: str | None
