"""
Router de evaluaciones para la API TrustScore.

Endpoints:
    POST /evaluate        — Evalúa una solicitud de crédito con LLM + XGBoost
    GET  /applications/{id} — Recupera una evaluación histórica de la BD
"""

from pathlib import Path
from typing import Any

import os
import tempfile
from fastapi import APIRouter, HTTPException, status, UploadFile, File, Form

from ...agents.graph import app as langgraph_app
from ...agents.state import TrustScoreState
from ...persistence.repository import get_result, init_db, save_result
from ..schemas import ApplicationRecord, EvaluateResponse
from ...config import DB_PATH
from ...tools.pdf_parser import parse_pdf

router = APIRouter(prefix="/applications", tags=["evaluations"])


def _build_initial_state(
    full_name: str,
    declared_salary: float,
    loan_amount: float | None,
    employer_name: str | None,
    document_text: str
) -> dict[str, Any]:
    """
    Construye el estado inicial del grafo LangGraph desde request parameters.
    """
    return {
        "application_data": {
            "full_name": full_name,
            "declared_salary": declared_salary,
            "loan_amount": loan_amount,
            "employer_name": employer_name,
        },
        "document_text": document_text,
        "validation_status": None,
        "confidence_score": None,
        "discrepancies": None,
        "reasoning_es": None,
        "risk_score": None,
        "model_version": None,
        "error": None,
    }


@router.post(
    "/evaluate",
    response_model=EvaluateResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluar solicitud de crédito",
    description=(
        "Sube una boleta PDF y evalúa la solicitud de crédito con LLM y XGBoost. "
        "El resultado se persiste automáticamente en la base de datos."
    ),
)
async def evaluate(
    full_name: str | None = Form(None, description="Nombre completo del solicitante."),
    declared_salary: float | None = Form(None, description="Salario mensual declarado por el solicitante (Bs).", gt=0),
    loan_amount: float | None = Form(None, description="Monto del préstamo solicitado (en Bolivianos).", gt=0),
    employer_name: str | None = Form(None, description="Razón social del empleador (opcional)."),
    pdf_file: UploadFile = File(..., description="Documento PDF de la boleta de pago.")
) -> EvaluateResponse:
    """
    Evalúa una solicitud de crédito subiendo el PDF directamente.
    """
    # 1. Leer y extraer texto del PDF a un archivo temporal
    temp_pdf_path = None
    try:
        fd, temp_pdf_path = tempfile.mkstemp(suffix=".pdf")
        with os.fdopen(fd, "wb") as f:
            f.write(await pdf_file.read())
            
        document_text = parse_pdf(temp_pdf_path)
    finally:
        if temp_pdf_path and os.path.exists(temp_pdf_path):
            os.remove(temp_pdf_path)

    # 2. Construir estado inicial
    initial_state = _build_initial_state(
        full_name=full_name,
        declared_salary=declared_salary,
        loan_amount=loan_amount,
        employer_name=employer_name,
        document_text=document_text
    )

    # 2. Ejecutar grafo LangGraph (síncrono dentro de async — OK para invoke)
    try:
        final_state: TrustScoreState = langgraph_app.invoke(initial_state)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error crítico en el pipeline de evaluación: {str(e)}",
        )

    # 3. Persistir resultado en SQLite
    application_id: int | None = None
    try:
        init_db(DB_PATH)
        application_id = save_result(DB_PATH, final_state)
    except Exception:
        # Fallo de persistencia no interrumpe la respuesta
        pass

    # 4. Construir y retornar response
    app_data = final_state.get("application_data", {})
    return EvaluateResponse(
        application_id=application_id,
        applicant=app_data.get("full_name") or "Desconocido",
        declared_salary_bs=app_data.get("declared_salary") or 0.0,
        loan_amount_bs=app_data.get("loan_amount"),
        validation_status=final_state.get("validation_status"),
        confidence_score=final_state.get("confidence_score"),
        risk_score=final_state.get("risk_score"),
        model_version=final_state.get("model_version"),
        discrepancies=final_state.get("discrepancies") or [],
        reasoning_es=final_state.get("reasoning_es"),
        error=final_state.get("error"),
    )


@router.get(
    "/{application_id}",
    response_model=ApplicationRecord,
    status_code=status.HTTP_200_OK,
    summary="Obtener evaluación por ID",
    description="Recupera el registro histórico de una evaluación específica de la base de datos.",
)
async def get_application(application_id: int) -> ApplicationRecord:
    """
    Recupera una evaluación histórica por su ID.

    Args:
        application_id: ID entero de la evaluación (retornado por POST /evaluate).

    Returns:
        Registro completo de la evaluación con todos sus campos.

    Raises:
        HTTPException 404: Si no existe una evaluación con ese ID.
    """
    result = get_result(DB_PATH, application_id)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe una evaluación con ID {application_id}.",
        )

    return ApplicationRecord(**result)
