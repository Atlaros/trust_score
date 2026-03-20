"""
Nodos del Grafo LangGraph para TrustScore.
Cada función representa un nodo que procesa y transforma el estado.
"""

import json
from pathlib import Path
from typing import Any

from langchain_core.messages import SystemMessage, HumanMessage
import time

from ..config import get_llm
from .state import TrustScoreState
from ..utils.logger import get_logger

logger = get_logger(__name__)


# --- Helper Functions ---

def load_prompt(filename: str) -> str:
    """
    Carga un prompt desde el directorio de prompts.
    
    Args:
        filename: Nombre del archivo (ej: "risk_validator.md")
    
    Returns:
        Contenido del archivo como string.
    """
    prompts_dir = Path(__file__).parent / "prompts"
    prompt_path = prompts_dir / filename
    
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt no encontrado: {prompt_path}")
    
    return prompt_path.read_text(encoding="utf-8")


def _parse_json_response(content: str) -> dict:
    """
    Parsea la respuesta JSON del LLM, manejando casos edge.
    
    Args:
        content: String con JSON (puede tener markdown backticks)
    
    Returns:
        Diccionario parseado.
    """
    # Limpiar posibles backticks de markdown
    cleaned = content.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    if cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    
    return json.loads(cleaned.strip())


# --- Node Functions ---

def node_validate_consistency(state: TrustScoreState) -> dict[str, Any]:
    """
    Nodo Validador: Cruza datos de la solicitud con documentos PDF.
    
    Proceso:
    1. Carga el prompt del Risk Validator
    2. Construye el mensaje con los datos del estado
    3. Invoca el LLM (Groq/Llama3)
    4. Parsea el JSON y actualiza el estado
    
    Args:
        state: Estado actual del grafo.
    
    Returns:
        Diccionario con campos a actualizar en el estado.
    """
    try:
        start_time = time.perf_counter()
        applicant = state["application_data"].get("full_name", "Unknown")
        logger.info("node_validate_consistency_start", applicant=applicant)
        
        # 1. Cargar prompt del sistema
        system_prompt = load_prompt("risk_validator.md")
        
        # 2. Construir mensaje del usuario con los datos
        user_data = {
            "application_data": state["application_data"],
            "document_text": state["document_text"],
        }
        user_message = f"""
## Application Data (JSON from Web Form):
```json
{json.dumps(user_data["application_data"], indent=2, ensure_ascii=False)}
```

## Document Text (Extracted from PDF):
```
{user_data["document_text"]}
```

Please analyze and respond with the JSON validation result.
"""
        
        # 3. Invocar el LLM
        llm = get_llm()
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message),
        ]
        
        response = llm.invoke(messages)
        
        # 4. Parsear respuesta JSON
        result = _parse_json_response(response.content)
        
        logger.info(
            "node_validate_consistency_success",
            status=result.get("validation_status"),
            confidence=result.get("confidence_score")
        )
        
        end_time = time.perf_counter()
        latency = end_time - start_time
        latency_metrics = state.get("latency_metrics", {})
        latency_metrics["llm_validation"] = latency

        # 5. Fusionar datos extraídos si faltaban en la solicitud original
        app_data = state["application_data"].copy()
        if result.get("extracted_name") and app_data.get("full_name", "Unknown") == "Unknown":
            app_data["full_name"] = result["extracted_name"]
            
        if result.get("extracted_salary") and not app_data.get("declared_salary"):
            app_data["declared_salary"] = float(result["extracted_salary"])
            
        if result.get("extracted_employer") and not app_data.get("employer_name"):
            app_data["employer_name"] = result["extracted_employer"]

        return {
            "application_data": app_data,
            "validation_status": result.get("validation_status", "MANUAL_REVIEW"),
            "confidence_score": result.get("confidence_score", 0.0),
            "discrepancies": result.get("discrepancies", []),
            "reasoning_es": result.get("reasoning_es", "Sin explicación disponible."),
            "latency_metrics": latency_metrics,
            "error": None,
        }
        
    except FileNotFoundError as e:
        logger.error("node_validate_consistency_system_prompt_missing", error=str(e))
        return {
            "validation_status": "MANUAL_REVIEW",
            "confidence_score": 0.0,
            "discrepancies": [],
            "reasoning_es": f"Error de configuración: {str(e)}",
            "error": str(e),
        }
    except json.JSONDecodeError as e:
        logger.error("node_validate_consistency_json_error", error=str(e))
        return {
            "validation_status": "MANUAL_REVIEW",
            "confidence_score": 0.0,
            "discrepancies": [],
            "reasoning_es": "El LLM no retornó un JSON válido. Requiere revisión manual.",
            "error": f"JSON parse error: {str(e)}",
        }
    except Exception as e:
        return {
            "validation_status": "MANUAL_REVIEW",
            "confidence_score": 0.0,
            "discrepancies": [],
            "reasoning_es": f"Error inesperado: {str(e)}",
            "error": str(e),
        }


def node_predict_risk(state: TrustScoreState) -> dict[str, Any]:
    """
    Nodo Predictor: Calcula el puntaje de riesgo crediticio con XGBoost.

    Proceso:
    1. Localiza el modelo serializado en data/models/risk_model.joblib
    2. Si el modelo no existe, retorna risk_score=None sin error (skip gracioso)
    3. Extrae features del estado (declared_salary, loan_amount, debt_to_income_ratio)
    4. Predice probabilidad de incumplimiento y reconcilia con el resultado del LLM:
       - Si LLM=APPROVED y XGBoost=REJECTED → escala a MANUAL_REVIEW
       - Si LLM=APPROVED y XGBoost=MANUAL_REVIEW → escala a MANUAL_REVIEW
       - Los REJECTED del LLM no son sobreescritos por el modelo

    Args:
        state: Estado actual del grafo tras node_validate_consistency.

    Returns:
        Diccionario con risk_score, model_version y validation_status actualizado.
    """
    from pathlib import Path as _Path

    from ..ml.predictor import build_features, load_model, predict_risk
    from ..domain.rules import risk_score_to_status

    # Ubicación canónica del modelo
    model_path = _Path(__file__).parent.parent.parent / "data" / "models" / "risk_model.joblib"

    # ── Skip gracioso: si no hay modelo, el grafo continúa sin score ──────────
    if not model_path.exists():
        logger.warning("node_predict_risk_model_not_found", path=str(model_path))
        return {
            "risk_score": None,
            "model_version": None,
        }

    try:
        start_time = time.perf_counter()
        logger.info("node_predict_risk_start")
        # 1. Cargar modelo desde disco
        model = load_model(model_path)

        # 2. Extraer features del estado
        features = build_features(state)

        # 3. Predecir probabilidad de incumplimiento
        risk_score = predict_risk(model, features)
        ml_status = risk_score_to_status(risk_score)

        # 4. Reconciliar decisión LLM vs XGBoost
        current_status = state.get("validation_status")
        if current_status == "APPROVED" and ml_status in ("REJECTED", "MANUAL_REVIEW"):
            # Discrepancia: LLM optimista, XGBoost ve riesgo → revisar
            final_status = "MANUAL_REVIEW"
        else:
            # REJECTED del LLM no se sobreescribe; MANUAL_REVIEW se mantiene
            final_status = current_status

        logger.info(
            "node_predict_risk_success",
            risk_score=round(risk_score, 4),
            ml_status=ml_status,
            final_status=final_status
        )

        end_time = time.perf_counter()
        latency = end_time - start_time
        latency_metrics = state.get("latency_metrics", {})
        latency_metrics["ml_prediction"] = latency

        return {
            "risk_score": round(risk_score, 4),
            "model_version": model_path.name,
            "validation_status": final_status,
            "latency_metrics": latency_metrics,
            "error": None,
        }

    except ValueError as e:
        # Features faltantes → skip gracioso, no romper el grafo
        logger.warning("node_predict_risk_missing_features", error=str(e))
        return {
            "risk_score": None,
            "model_version": None,
            "error": f"Predictor (features faltantes): {str(e)}",
        }
    except Exception as e:
        return {
            "risk_score": None,
            "model_version": None,
            "error": f"Predictor error inesperado: {str(e)}",
        }
