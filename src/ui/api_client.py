"""
Cliente API para la UI de Streamlit de TrustScore.
Encapsula las llamadas HTTP al backend FastAPI.
"""

import httpx
from typing import Any, Dict

# Configuración básica (podría ir a un .env visual en el futuro)
API_BASE_URL = "http://localhost:8000"


class TrustScoreAPI:
    """Cliente sincrónico simplificado para consumo en Streamlit."""

    @staticmethod
    def evaluate_application(full_name: str | None, declared_salary: float | None, loan_amount: float, employer_name: str | None, file_bytes: bytes, file_name: str) -> Dict[str, Any]:
        """Envía una solicitud de evaluación con el PDF adjunto."""
        url = f"{API_BASE_URL}/applications/evaluate"
        
        # httpx requiere una tupla (filename, file_content, content_type) para subidas
        files = {
            "pdf_file": (file_name, file_bytes, "application/pdf")
        }
        
        data = {
            "loan_amount": str(loan_amount)
        }
        
        if full_name:
            data["full_name"] = full_name
        if declared_salary is not None:
            data["declared_salary"] = str(declared_salary)
        if employer_name:
            data["employer_name"] = employer_name
            
        response = httpx.post(url, data=data, files=files, timeout=60.0)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def get_global_metrics() -> Dict[str, Any]:
        """Obtiene métricas globales del dashboard."""
        url = f"{API_BASE_URL}/analytics/metrics"
        response = httpx.get(url, timeout=10.0)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def get_employer_history(employer_name: str) -> Dict[str, Any]:
        """Obtiene la inteligencia y contexto de un empleador."""
        url = f"{API_BASE_URL}/analytics/employer/{employer_name}"
        response = httpx.get(url, timeout=10.0)
        if response.status_code == 404:
            return {"count": 0, "history": []}
        response.raise_for_status()
        return response.json()

    @staticmethod
    def get_anomalies(threshold: int = 3) -> list[Dict[str, Any]]:
        """Obtiene las alertas del sistema antifraude según el umbral."""
        url = f"{API_BASE_URL}/analytics/anomalies?threshold={threshold}"
        response = httpx.get(url, timeout=10.0)
        response.raise_for_status()
        return response.json()
