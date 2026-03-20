"""
Predictor de riesgo crediticio para TrustScore.
Encapsula la carga del modelo XGBoost y la predicción de probabilidad de incumplimiento.
"""

from pathlib import Path
from typing import Any

import joblib

from ..agents.state import TrustScoreState


def load_model(model_path: Path) -> Any:
    """
    Carga un modelo XGBoost serializado desde disco.

    Args:
        model_path: Ruta al archivo .joblib del modelo serializado.

    Returns:
        Modelo XGBoost cargado y listo para predicción.

    Raises:
        FileNotFoundError: Si el archivo de modelo no existe.
        ValueError: Si el archivo no es un modelo válido de joblib.
    """
    model_path = Path(model_path)
    if not model_path.exists():
        raise FileNotFoundError(f"Modelo no encontrado: {model_path}")

    try:
        model = joblib.load(model_path)
    except Exception as e:
        raise ValueError(f"No se pudo cargar el modelo desde {model_path}: {e}") from e

    return model


def build_features(state: TrustScoreState) -> dict[str, float]:
    """
    Extrae y valida las features requeridas por el modelo desde el estado del grafo.

    Las features son:
    - declared_salary: Salario declarado en el formulario (Bs)
    - loan_amount: Monto del préstamo solicitado (Bs)
    - debt_to_income_ratio: Cuota / ingreso neto

    Args:
        state: Estado actual del grafo con application_data y validación.

    Returns:
        Dict con las features numéricas listas para el modelo.

    Raises:
        ValueError: Si algún campo requerido falta o no es numérico.
    """
    app_data = state.get("application_data", {})

    declared_salary = app_data.get("declared_salary")
    loan_amount = app_data.get("loan_amount")

    missing_fields: list[str] = []
    if declared_salary is None:
        missing_fields.append("declared_salary")
    if loan_amount is None:
        missing_fields.append("loan_amount")

    if missing_fields:
        raise ValueError(
            f"Campos requeridos faltantes en application_data: {missing_fields}. "
            "El formulario debe incluir 'declared_salary' y 'loan_amount'."
        )

    # Calcular cuota mensual asumiendo plazo estándar de 24 meses
    # IMPORTANTE: debe alinearse con la fórmula usada en trainer.py durante el entrenamiento
    monthly_payment = float(loan_amount) / 24.0
    declared_salary_f = float(declared_salary)
    debt_to_income_ratio = monthly_payment / declared_salary_f if declared_salary_f > 0 else 1.0

    return {
        "declared_salary": declared_salary_f,
        "loan_amount": float(loan_amount),
        "debt_to_income_ratio": debt_to_income_ratio,
    }


def predict_risk(model: Any, features: dict[str, float]) -> float:
    """
    Predice la probabilidad de incumplimiento crediticio para un solicitante.

    Args:
        model: Modelo XGBoost cargado con load_model().
        features: Dict con las features extraídas por build_features().

    Returns:
        Probabilidad de incumplimiento como float entre 0.0 y 1.0.
        Valores cercanos a 1.0 indican mayor riesgo de impago.
    """
    import numpy as np

    feature_order = ["declared_salary", "loan_amount", "debt_to_income_ratio"]
    feature_vector = np.array([[features[f] for f in feature_order]])

    # predict_proba retorna [[prob_clase_0, prob_clase_1]]
    # Clase 1 = incumplimiento
    proba = model.predict_proba(feature_vector)
    return float(proba[0][1])
