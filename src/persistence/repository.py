"""
Repositorio SQLite para TrustScore — Persistencia de resultados de evaluación.
Almacena y recupera resultados del pipeline de evaluación crediticia.
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from ..agents.state import TrustScoreState


# ── Schema SQL ─────────────────────────────────────────────────────────────────

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS applications (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp         TEXT    NOT NULL,
    applicant_name    TEXT    NOT NULL,
    declared_salary   REAL    NOT NULL,
    employer_name     TEXT,
    validation_status TEXT,
    confidence_score  REAL,
    risk_score        REAL,
    reasoning_es      TEXT,
    discrepancies     TEXT,
    latency_llm       REAL,
    latency_ml        REAL,
    error             TEXT
)
"""

_INSERT_SQL = """
INSERT INTO applications (
    timestamp, applicant_name, declared_salary, employer_name,
    validation_status, confidence_score, risk_score,
    reasoning_es, discrepancies, latency_llm, latency_ml, error
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

_SELECT_BY_ID_SQL = """
SELECT id, timestamp, applicant_name, declared_salary, employer_name,
       validation_status, confidence_score, risk_score,
       reasoning_es, discrepancies, latency_llm, latency_ml, error
FROM applications
WHERE id = ?
"""


def init_db(db_path: Path) -> None:
    """
    Inicializa la base de datos SQLite creando la tabla applications si no existe.

    Es idempotente: puede llamarse múltiples veces sin efectos secundarios.

    Args:
        db_path: Ruta al archivo de base de datos SQLite (se crea si no existe).
    """
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(str(db_path)) as conn:
        conn.execute(_CREATE_TABLE_SQL)
        conn.commit()


def save_result(db_path: Path, state: TrustScoreState) -> int:
    """
    Persiste el resultado de una evaluación de crédito en la base de datos.
    """
    db_path = Path(db_path)
    app_data = state.get("application_data", {})

    timestamp = datetime.now(timezone.utc).isoformat()
    applicant_name = app_data.get("full_name") or "Desconocido"
    declared_salary = float(app_data.get("declared_salary") or 0.0)

    # discrepancies es una lista — serializar como string separado por "; "
    discrepancies = state.get("discrepancies") or []
    discrepancies_str = "; ".join(discrepancies) if discrepancies else None

    employer_name = app_data.get("employer_name")
    
    latency_metrics = state.get("latency_metrics", {})
    latency_llm = latency_metrics.get("llm_validation")
    latency_ml = latency_metrics.get("ml_prediction")

    params = (
        timestamp,
        applicant_name,
        declared_salary,
        employer_name,
        state.get("validation_status"),
        state.get("confidence_score"),
        state.get("risk_score"),
        state.get("reasoning_es"),
        discrepancies_str,
        latency_llm,
        latency_ml,
        state.get("error"),
    )

    with sqlite3.connect(str(db_path)) as conn:
        cursor = conn.execute(_INSERT_SQL, params)
        conn.commit()
        return cursor.lastrowid  # type: ignore[return-value]


def get_result(db_path: Path, application_id: int) -> Optional[dict]:
    """
    Recupera un resultado de evaluación por su ID.
    """
    db_path = Path(db_path)

    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(_SELECT_BY_ID_SQL, (application_id,))
        row = cursor.fetchone()

    if row is None:
        return None

    result = dict(row)

    # Deserializar discrepancies de vuelta a lista
    if result.get("discrepancies"):
        result["discrepancies"] = result["discrepancies"].split("; ")
    else:
        result["discrepancies"] = []

    return result


# ── Endpoints/Consultas de Analíticas ──────────────────────────────────────────

def get_employer_history(db_path: Path, employer_name: str) -> dict:
    """
    Recupera el historial de evaluaciones para un empleador específico (Idea #9).

    Usa búsqueda parcial (LIKE) para que coincidan nombres aproximados.

    Args:
        db_path: Ruta al archivo SQLite.
        employer_name: Nombre (o fragmento) del empleador.

    Returns:
        Diccionario con métricas agregadas y el historial detallado.
    """
    db_path = Path(db_path)
    empty = {
        "total_applications": 0,
        "count": 0,
        "avg_salary": 0.0,
        "min_salary": 0.0,
        "max_salary": 0.0,
        "avg_risk_score": 0.0,
        "approval_rate": 0.0,
        "total_approved": 0,
        "total_rejected": 0,
        "total_manual": 0,
        "history": [],
    }
    if not employer_name:
        return empty

    # LIKE para coincidencia parcial (ej: "YPFB" encuentra "YPFB Bolivia")
    pattern = f"%{employer_name}%"

    query = """
    SELECT id, timestamp, declared_salary, validation_status, risk_score,
           applicant_name
    FROM applications
    WHERE employer_name LIKE ?
    ORDER BY timestamp DESC
    """

    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(query, (pattern,))
        rows = cursor.fetchall()

    if not rows:
        return empty

    history = [dict(r) for r in rows]
    salaries = [r["declared_salary"] for r in history if r["declared_salary"] is not None]
    risk_scores = [r["risk_score"] for r in history if r["risk_score"] is not None]

    total = len(history)
    total_approved = sum(1 for r in history if r["validation_status"] == "APPROVED")
    total_rejected = sum(1 for r in history if r["validation_status"] == "REJECTED")
    total_manual = sum(1 for r in history if r["validation_status"] == "MANUAL_REVIEW")

    return {
        "total_applications": total,
        "count": total,
        "avg_salary": sum(salaries) / len(salaries) if salaries else 0.0,
        "min_salary": min(salaries) if salaries else 0.0,
        "max_salary": max(salaries) if salaries else 0.0,
        "avg_risk_score": sum(risk_scores) / len(risk_scores) if risk_scores else 0.0,
        "approval_rate": total_approved / total if total > 0 else 0.0,
        "total_approved": total_approved,
        "total_rejected": total_rejected,
        "total_manual": total_manual,
        "history": history,
    }


def get_global_metrics(db_path: Path) -> dict:
    """
    Calcula métricas globales para el dashboard (Idea #10).
    """
    db_path = Path(db_path)
    
    query = """
    SELECT 
        COUNT(*) as total,
        SUM(CASE WHEN validation_status = 'APPROVED' THEN 1 ELSE 0 END) as approved,
        SUM(CASE WHEN validation_status = 'REJECTED' THEN 1 ELSE 0 END) as rejected,
        SUM(CASE WHEN validation_status = 'MANUAL_REVIEW' THEN 1 ELSE 0 END) as manual_review,
        AVG(latency_llm) as avg_latency_llm,
        AVG(latency_ml) as avg_latency_ml
    FROM applications
    """
    
    query_history = """
    SELECT id, timestamp, applicant_name, employer_name, declared_salary, validation_status, risk_score, latency_llm, latency_ml
    FROM applications
    ORDER BY timestamp DESC
    LIMIT 100
    """
    
    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        metrics_row = conn.execute(query).fetchone()
        history_rows = conn.execute(query_history).fetchall()
        
    metrics = dict(metrics_row) if metrics_row else {}
    history = [dict(r) for r in history_rows]
    
    # Calculate Latency Distribution
    llm_latencies = [r["latency_llm"] for r in history if r.get("latency_llm") is not None]
    
    return {
        "metrics": metrics,
        "recent_history": history,
        "p90_latency_llm": sorted(llm_latencies)[int(len(llm_latencies)*0.9)] if llm_latencies else 0.0
    }

def get_anomalous_patterns(db_path: Path, threshold: int = 3) -> list:
    """
    Busca patrones de fraude coordinado (Idea #5).
    Ejemplo: Mismo empleador con más de `threshold` solicitudes en 7 días.
    """
    db_path = Path(db_path)
    
    query = """
    SELECT employer_name, COUNT(*) as count, AVG(declared_salary) as avg_salary
    FROM applications
    WHERE employer_name IS NOT NULL AND timestamp >= date('now', '-7 days')
    GROUP BY employer_name
    HAVING count > ?
    """
    
    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(query, (threshold,)).fetchall()
        
    return [dict(r) for r in rows]
