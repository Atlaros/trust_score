"""
Reglas de negocio del dominio boliviano para TrustScore.
Define umbrales y funciones de decisión para la evaluación de crédito.
"""

# ── Umbrales de comparación salarial ──────────────────────────────────────────

SALARY_TOLERANCE_PCT: float = 5.0   # Diferencia aceptable → APROBADO
SALARY_SUSPICIOUS_PCT: float = 15.0  # Diferencia sospechosa → MANUAL_REVIEW
# Diferencia > SALARY_SUSPICIOUS_PCT → RECHAZADO

# ── Tasas del sistema boliviano ────────────────────────────────────────────────

AFP_RATE: float = 0.1271  # Aporte AFP obligatorio (~12.71% del salario bruto)
RC_IVA_RATE: float = 0.13  # Retención RC-IVA sobre salario neto

# ── Umbrales de deuda/ingreso ──────────────────────────────────────────────────

MAX_DEBT_TO_INCOME_RATIO: float = 0.40  # Máximo 40% del ingreso neto en cuotas
RISK_SCORE_THRESHOLD_APPROVE: float = 0.35  # risk_score < 0.35 → APPROVED
RISK_SCORE_THRESHOLD_REJECT: float = 0.65   # risk_score > 0.65 → REJECTED
# 0.35 ≤ risk_score ≤ 0.65 → MANUAL_REVIEW


# ── Funciones de reglas ────────────────────────────────────────────────────────


def salary_discrepancy_level(declared_salary: float, document_salary: float) -> str:
    """
    Determina el nivel de discrepancia entre el salario declarado y el del documento.

    Aplica la matriz de decisión boliviana de TrustScore:
    - ≤ 5%  diferencia → "OK"
    - 5%-15% diferencia → "SUSPICIOUS"
    - >15%  diferencia → "CRITICAL"

    Args:
        declared_salary: Salario declarado por el solicitante en el formulario (Bs).
        document_salary: Líquido Pagable extraído de la boleta PDF (Bs).

    Returns:
        "OK" | "SUSPICIOUS" | "CRITICAL"

    Raises:
        ValueError: Si document_salary es cero (división por cero ineludible).
    """
    if document_salary == 0:
        raise ValueError("El salario del documento no puede ser cero.")

    difference_pct = abs(declared_salary - document_salary) / document_salary * 100.0

    if difference_pct <= SALARY_TOLERANCE_PCT:
        return "OK"
    elif difference_pct <= SALARY_SUSPICIOUS_PCT:
        return "SUSPICIOUS"
    else:
        return "CRITICAL"


def risk_score_to_status(risk_score: float) -> str:
    """
    Convierte el puntaje de riesgo XGBoost (0.0-1.0) en un estado de decisión.

    Args:
        risk_score: Probabilidad de incumplimiento predicha por el modelo (0.0-1.0).

    Returns:
        "APPROVED" | "MANUAL_REVIEW" | "REJECTED"
    """
    if risk_score < RISK_SCORE_THRESHOLD_APPROVE:
        return "APPROVED"
    elif risk_score > RISK_SCORE_THRESHOLD_REJECT:
        return "REJECTED"
    else:
        return "MANUAL_REVIEW"


def calculate_debt_to_income(monthly_payment: float, net_salary: float) -> float:
    """
    Calcula el ratio deuda/ingreso (DTI) del solicitante.

    Args:
        monthly_payment: Cuota mensual del préstamo solicitado (Bs).
        net_salary: Líquido Pagable del solicitante (Bs).

    Returns:
        Ratio DTI como decimal (ej: 0.35 = 35% del ingreso).
    """
    if net_salary == 0:
        return 1.0  # Sin ingresos → ratio máximo
    return monthly_payment / net_salary
