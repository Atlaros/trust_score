"""
Schemas Pydantic V2 para la API REST de TrustScore.

Define los modelos de request y response de todos los endpoints.
"""

from typing import Optional, List
from pydantic import BaseModel, Field


# ── Request Schema ─────────────────────────────────────────────────────────────


class EvaluateRequest(BaseModel):
    """
    Cuerpo del POST /evaluate.
    Datos del formulario de solicitud de crédito.
    """

    full_name: str = Field(
        ...,
        description="Nombre completo del solicitante.",
        examples=["Juan Carlos Pérez Mamani"],
        min_length=2,
    )
    declared_salary: float = Field(
        ...,
        description="Salario mensual declarado por el solicitante (en Bolivianos).",
        gt=0,
        examples=[5000.0],
    )
    loan_amount: Optional[float] = Field(
        default=None,
        description="Monto del préstamo solicitado (en Bolivianos). Opcional — activa el score XGBoost si se provee.",
        gt=0,
        examples=[25000.0],
    )
    employer_name: Optional[str] = Field(
        default=None,
        description="Razón social del empleador (opcional).",
        examples=["Coca-Cola Bolivia S.A."],
    )
    document_text: str = Field(
        ...,
        description="Texto extraído del PDF de la boleta de pago. Usar el endpoint POST /parse-pdf para obtenerlo.",
        min_length=10,
        examples=["HABER BASICO 4000.00\nLIQUIDO PAGABLE 3869.55"],
    )


# ── Response Schemas ───────────────────────────────────────────────────────────


class EvaluateResponse(BaseModel):
    """
    Respuesta del POST /evaluate.
    Resultado completo de la evaluación de riesgo crediticio.
    """

    application_id: Optional[int] = Field(
        default=None,
        description="ID de la evaluación persistida en la base de datos.",
    )
    applicant: str = Field(description="Nombre del solicitante.")
    declared_salary_bs: float = Field(description="Salario declarado en Bolivianos.")
    loan_amount_bs: Optional[float] = Field(
        default=None, description="Monto del préstamo en Bolivianos."
    )
    validation_status: Optional[str] = Field(
        default=None,
        description="Decisión del sistema: APPROVED | REJECTED | MANUAL_REVIEW.",
    )
    confidence_score: Optional[float] = Field(
        default=None,
        description="Nivel de confianza del LLM en la decisión (0.0 a 1.0).",
    )
    risk_score: Optional[float] = Field(
        default=None,
        description="Probabilidad de incumplimiento según XGBoost (0.0 = bajo riesgo, 1.0 = alto riesgo).",
    )
    model_version: Optional[str] = Field(
        default=None,
        description="Nombre del archivo del modelo XGBoost utilizado.",
    )
    discrepancies: List[str] = Field(
        default_factory=list,
        description="Lista de inconsistencias encontradas entre el formulario y el documento.",
    )
    reasoning_es: Optional[str] = Field(
        default=None, description="Explicación en español del resultado del LLM."
    )
    error: Optional[str] = Field(
        default=None,
        description="Mensaje de error si el pipeline tuvo fallos no críticos.",
    )


class ApplicationRecord(BaseModel):
    """
    Registro histórico de una evaluación recuperado de la base de datos.
    Respuesta del GET /applications/{id}.
    """

    id: int
    timestamp: str
    applicant_name: str
    declared_salary: float
    validation_status: Optional[str]
    confidence_score: Optional[float]
    risk_score: Optional[float]
    reasoning_es: Optional[str]
    discrepancies: List[str]
    error: Optional[str]


class HealthResponse(BaseModel):
    """Respuesta del GET /health."""

    status: str = Field(default="ok")
    version: str = Field(default="1.0.0")
    service: str = Field(default="TrustScore API")
