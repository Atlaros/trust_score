"""
Entrenamiento del modelo XGBoost para TrustScore.
Genera datos sintéticos bolivianos y entrena un clasificador de riesgo crediticio.

Ejecutar directamente:
    python -m src.ml.trainer --output data/models/risk_model.joblib
"""

import argparse
import random
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

from ..utils.logger import get_logger

logger = get_logger(__name__)


# ── Semillas para reproducibilidad ────────────────────────────────────────────
RANDOM_SEED: int = 42
np.random.seed(RANDOM_SEED)
random.seed(RANDOM_SEED)


def generate_synthetic_data(n_samples: int = 1000) -> pd.DataFrame:
    """
    Genera un dataset sintético representativo del mercado crediticio boliviano.

    Los montos están en Bolivianos (BOB). Las distribuciones están calibradas
    con rangos realistas del mercado laboral boliviano (salario mínimo 2024: Bs 2.362).

    Reglas de incumplimiento codificadas:
    - debt_to_income_ratio > 0.5 → alta probabilidad de default
    - declared_salary < 3.000 Bs → mayor riesgo
    - loan_amount > 5x salary → muy alto riesgo

    Args:
        n_samples: Número de muestras a generar.

    Returns:
        DataFrame con columnas: declared_salary, loan_amount,
        debt_to_income_ratio, default (target binario).
    """
    rng = np.random.default_rng(RANDOM_SEED)

    # Salarios: distribución log-normal centrada en Bs 5.000 (trabajador medio)
    declared_salary = rng.lognormal(mean=8.5, sigma=0.5, size=n_samples)
    declared_salary = np.clip(declared_salary, 2_362, 50_000)  # [mínimo, máximo]

    # Montos de préstamo: entre 1 y 24 meses de salario
    loan_multiplier = rng.uniform(1, 24, size=n_samples)
    loan_amount = declared_salary * loan_multiplier

    # Ratio deuda/ingreso (asumiendo cuota = loan_amount / 24)
    monthly_payment = loan_amount / 24
    debt_to_income_ratio = monthly_payment / declared_salary

    # ── Target: incumplimiento (1 = default, 0 = paga) ──────────────────────
    default_prob = (
        0.05  # base
        + 0.40 * (debt_to_income_ratio > 0.50)
        + 0.20 * (declared_salary < 3_000)
        + 0.25 * (loan_multiplier > 12)
        - 0.10 * (declared_salary > 10_000)
    )
    default_prob = np.clip(default_prob, 0.0, 0.95)
    default = rng.binomial(1, default_prob)

    return pd.DataFrame(
        {
            "declared_salary": declared_salary.round(2),
            "loan_amount": loan_amount.round(2),
            "debt_to_income_ratio": debt_to_income_ratio.round(4),
            "default": default.astype(int),
        }
    )


def train_model(df: pd.DataFrame, model_path: Path) -> dict[str, Any]:
    """
    Entrena un clasificador XGBoost sobre el dataset proporcionado y lo persiste.

    Usa train/test split 80/20 estratificado. Las métricas de evaluación
    (AUC-ROC y classification report) se retornan para logging.

    Args:
        df: DataFrame con columnas declared_salary, loan_amount,
            debt_to_income_ratio y default (target).
        model_path: Ruta donde se guardará el modelo serializado (.joblib).

    Returns:
        Dict con métricas: {"auc_roc": float, "report": str, "n_train": int, "n_test": int}
    """
    feature_cols = ["declared_salary", "loan_amount", "debt_to_income_ratio"]
    X = df[feature_cols]
    y = df["default"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.2,
        random_state=RANDOM_SEED,
        stratify=y,
    )

    model = XGBClassifier(
        n_estimators=100,
        max_depth=4,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        use_label_encoder=False,
        eval_metric="logloss",
        random_state=RANDOM_SEED,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    # ── Evaluación ─────────────────────────────────────────────────────────
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, y_proba)
    report = classification_report(y_test, y_pred, target_names=["paga", "default"])

    # ── Persistencia ────────────────────────────────────────────────────────
    model_path = Path(model_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)

    return {
        "auc_roc": round(auc, 4),
        "report": report,
        "n_train": len(X_train),
        "n_test": len(X_test),
        "model_path": str(model_path),
    }


def main() -> None:
    """Punto de entrada CLI para entrenar el modelo."""
    parser = argparse.ArgumentParser(
        description="Entrena el modelo XGBoost de riesgo crediticio de TrustScore."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/models/risk_model.joblib"),
        help="Ruta de salida para el modelo serializado.",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=1000,
        help="Número de muestras sintéticas a generar.",
    )
    args = parser.parse_args()

    logger.info("generating_synthetic_data", samples=args.samples)
    df = generate_synthetic_data(n_samples=args.samples)
    logger.info("synthetic_data_generated", default_rate=df['default'].mean())

    logger.info("training_xgboost_model")
    metrics = train_model(df, args.output)

    logger.info(
        "model_trained_successfully",
        model_path=str(metrics['model_path']),
        n_train=metrics['n_train'],
        n_test=metrics['n_test'],
        auc_roc=metrics['auc_roc']
    )
    # El reporte es multilinea, mejor como info suelto o print 
    print(f"\nReporte de clasificación:\n{metrics['report']}")


if __name__ == "__main__":
    main()
