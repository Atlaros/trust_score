"""
Punto de entrada CLI para TrustScore.

Uso:
    python main.py --pdf data/raw/boleta.pdf --salary 5000 --loan 30000 --name "Juan Pérez"

Argumentos:
    --pdf     Ruta al archivo PDF de la boleta de pago
    --salary  Salario declarado en el formulario (en Bolivianos)
    --loan    Monto del préstamo solicitado (en Bolivianos)
    --name    Nombre completo del solicitante
    --employer Nombre del empleador (opcional)
"""

import argparse
import json
import sys
from pathlib import Path

from src.utils.logger import get_logger

logger = get_logger(__name__)


def build_args() -> argparse.Namespace:
    """
    Define y parsea los argumentos de línea de comando.

    Returns:
        Namespace con los argumentos parseados.
    """
    parser = argparse.ArgumentParser(
        prog="trust_score",
        description="TrustScore — Evaluación de riesgo crediticio para boletas bolivianas.",
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        required=True,
        help="Ruta al archivo PDF de la boleta de pago.",
    )
    parser.add_argument(
        "--salary",
        type=float,
        required=True,
        help="Salario mensual declarado por el solicitante (en Bolivianos).",
    )
    parser.add_argument(
        "--name",
        type=str,
        required=True,
        help='Nombre completo del solicitante (ej: "Juan Pérez").',
    )
    parser.add_argument(
        "--employer",
        type=str,
        default=None,
        help="Nombre del empleador (opcional).",
    )
    parser.add_argument(
        "--loan",
        type=float,
        default=None,
        help="Monto del préstamo solicitado (en Bolivianos). Requerido para el score XGBoost.",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("data/trust_score.db"),
        help="Ruta a la base de datos SQLite donde se persisten los resultados.",
    )
    return parser.parse_args()


def main() -> None:
    """
    Ejecuta el pipeline completo de evaluación de crédito.

    Pasos:
    1. Parsear argumentos CLI
    2. Extraer texto del PDF
    3. Construir estado inicial de TrustScoreState
    4. Invocar el grafo LangGraph compilado
    5. Imprimir resultado como JSON en stdout

    Sale con código 0 en éxito, código 1 en error crítico.
    """
    args = build_args()

    # Lazy imports para evitar tiempos de carga innecesarios si se pide --help
    from src.tools.pdf_parser import parse_pdf, pdf_to_base64
    from src.agents.graph import app
    from src.persistence.repository import init_db, save_result

    # ── 0. Inicializar base de datos ────────────────────────────────────────────────────
    db_path = args.db
    init_db(db_path)

    # ── 1. Extraer texto del PDF ───────────────────────────────────────────────
    pdf_path = args.pdf
    if not pdf_path.exists():
        logger.error("file_not_found", pdf_path=str(pdf_path))
        sys.exit(1)

    document_text = parse_pdf(pdf_path)
    document_b64 = pdf_to_base64(pdf_path)

    # ── 2. Construir estado inicial ────────────────────────────────────────────────────
    initial_state = {
        "application_data": {
            "full_name": args.name,
            "declared_salary": args.salary,
            "loan_amount": args.loan,   # None si no se pasa --loan (skip XGBoost)
            "employer_name": args.employer,
        },
        "document_text": document_text,
        "document_b64": document_b64,
        # Campos de resultado — se inicializan vacíos
        "validation_status": None,
        "confidence_score": None,
        "discrepancies": None,
        "reasoning_es": None,
        "risk_score": None,
        "model_version": None,
        "error": None,
    }

    # ── 3. Ejecutar grafo ────────────────────────────────────────────────────
    try:
        final_state = app.invoke(initial_state)
    except Exception as e:
        logger.exception("graph_execution_failed", error=str(e))
        sys.exit(1)

    # ── 4. Imprimir resultado ────────────────────────────────────────────────────
    output = {
        "applicant": args.name,
        "declared_salary_bs": args.salary,
        "loan_amount_bs": args.loan,
        "pdf_file": str(pdf_path),
        "validation_status": final_state.get("validation_status"),
        "confidence_score": final_state.get("confidence_score"),
        "risk_score": final_state.get("risk_score"),
        "model_version": final_state.get("model_version"),
        "discrepancies": final_state.get("discrepancies", []),
        "reasoning_es": final_state.get("reasoning_es"),
        "error": final_state.get("error"),
    }

    print(json.dumps(output, indent=2, ensure_ascii=False))

    # ── 5. Persistir resultado en SQLite ───────────────────────────────────────────
    try:
        application_id = save_result(db_path, final_state)
        logger.info("evaluation_persisted", application_id=application_id, db_path=str(db_path))
    except Exception as e:
        # Fallo de persistencia no interrumpe la respuesta ya impresa
        logger.warning("persistence_failed", error=str(e))


if __name__ == "__main__":
    main()
