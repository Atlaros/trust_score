"""
Tests para el agente TrustScore.
Cubre: pdf_parser, PayslipNormalizer, rules y utilidades de nodes.py.
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# ── pdf_parser ──────────────────────────────────────────────────────────────


class TestParsePdf:
    """Tests para src/tools/pdf_parser.py :: parse_pdf()"""

    def test_archivo_inexistente_retorna_centinela(self, tmp_path: Path) -> None:
        from src.tools.pdf_parser import parse_pdf

        resultado = parse_pdf(tmp_path / "no_existe.pdf")
        assert resultado == "UNREADABLE_DOCUMENT"

    def test_path_como_string(self, tmp_path: Path) -> None:
        """Debe aceptar str además de Path."""
        from src.tools.pdf_parser import parse_pdf

        resultado = parse_pdf(str(tmp_path / "no_existe.pdf"))
        assert resultado == "UNREADABLE_DOCUMENT"

    def test_nunca_lanza_excepcion(self, tmp_path: Path) -> None:
        """parse_pdf() nunca debe propagar excepciones — el nodo gestiona el error."""
        from src.tools.pdf_parser import parse_pdf

        # Un archivo que no es PDF válido
        fake_pdf = tmp_path / "corrupto.pdf"
        fake_pdf.write_bytes(b"esto no es un pdf valido")

        resultado = parse_pdf(fake_pdf)
        # No debe lanzar — debe retornar el centinela
        assert resultado == "UNREADABLE_DOCUMENT"


# ── PayslipNormalizer ────────────────────────────────────────────────────────


class TestPayslipNormalizer:
    """Tests para src/domain/payslip.py :: PayslipNormalizer"""

    def test_normalize_name_title_case(self) -> None:
        from src.domain.payslip import PayslipNormalizer

        assert PayslipNormalizer.normalize_name("JUAN CARLOS PÉREZ MAMANI") == "Juan Carlos Pérez Mamani"

    def test_normalize_name_espacios_multiples(self) -> None:
        from src.domain.payslip import PayslipNormalizer

        assert PayslipNormalizer.normalize_name("  juan   pérez  ") == "Juan Pérez"

    def test_normalize_name_vacio(self) -> None:
        from src.domain.payslip import PayslipNormalizer

        assert PayslipNormalizer.normalize_name("") == ""

    def test_strip_accents(self) -> None:
        from src.domain.payslip import PayslipNormalizer

        assert PayslipNormalizer.strip_accents("Pérez Mamani") == "perez mamani"

    def test_is_document_readable_cadena_larga(self) -> None:
        from src.domain.payslip import PayslipNormalizer

        texto_largo = "a" * 100
        assert PayslipNormalizer.is_document_readable(texto_largo) is True

    def test_is_document_readable_vacio(self) -> None:
        from src.domain.payslip import PayslipNormalizer

        assert PayslipNormalizer.is_document_readable("") is False

    def test_is_document_readable_centinela(self) -> None:
        from src.domain.payslip import PayslipNormalizer

        assert PayslipNormalizer.is_document_readable("UNREADABLE_DOCUMENT") is False

    def test_is_document_readable_muy_corto(self) -> None:
        from src.domain.payslip import PayslipNormalizer

        assert PayslipNormalizer.is_document_readable("abc") is False

    def test_extract_salary_mentions_con_liquido_pagable(self) -> None:
        from src.domain.payslip import PayslipNormalizer

        texto = "Líquido Pagable Bs. 4,850.00 AFP Bs. 612.50"
        resultados = PayslipNormalizer.extract_salary_mentions(texto)

        labels = [r["label"] for r in resultados]
        assert "Líquido Pagable" in labels

    def test_extract_salary_mentions_sin_datos_retorna_lista_vacia(self) -> None:
        from src.domain.payslip import PayslipNormalizer

        texto = "Este documento no contiene campos conocidos."
        resultados = PayslipNormalizer.extract_salary_mentions(texto)
        assert resultados == []


# ── Reglas de negocio ────────────────────────────────────────────────────────


class TestSalaryDiscrepancyLevel:
    """Tests para src/domain/rules.py :: salary_discrepancy_level()"""

    def test_ok_dentro_del_margen(self) -> None:
        from src.domain.rules import salary_discrepancy_level

        # 2% de diferencia → OK
        assert salary_discrepancy_level(4_900, 5_000) == "OK"

    def test_suspicious_entre_5_y_15_pct(self) -> None:
        from src.domain.rules import salary_discrepancy_level

        # ~10% de diferencia → SUSPICIOUS
        assert salary_discrepancy_level(4_500, 5_000) == "SUSPICIOUS"

    def test_critical_mayorde_15_pct(self) -> None:
        from src.domain.rules import salary_discrepancy_level

        # 40% de diferencia → CRITICAL
        assert salary_discrepancy_level(3_000, 5_000) == "CRITICAL"

    def test_exactamente_en_el_umbral_5_pct(self) -> None:
        from src.domain.rules import salary_discrepancy_level

        # Exactamente 5% → OK (umbral inclusivo)
        assert salary_discrepancy_level(4_750, 5_000) == "OK"

    def test_division_por_cero_lanza_валueerror(self) -> None:
        from src.domain.rules import salary_discrepancy_level

        with pytest.raises(ValueError):
            salary_discrepancy_level(5_000, 0)


class TestRiskScoreToStatus:
    """Tests para src/domain/rules.py :: risk_score_to_status()"""

    def test_bajo_riesgo_aprobado(self) -> None:
        from src.domain.rules import risk_score_to_status

        assert risk_score_to_status(0.10) == "APPROVED"

    def test_riesgo_medio_manual_review(self) -> None:
        from src.domain.rules import risk_score_to_status

        assert risk_score_to_status(0.50) == "MANUAL_REVIEW"

    def test_alto_riesgo_rechazado(self) -> None:
        from src.domain.rules import risk_score_to_status

        assert risk_score_to_status(0.80) == "REJECTED"


# ── Utilidades de nodes.py ───────────────────────────────────────────────────


class TestParseJsonResponse:
    """Tests para src/agents/nodes.py :: _parse_json_response()"""

    def test_json_limpio(self) -> None:
        from src.agents.nodes import _parse_json_response

        raw = '{"validation_status": "APPROVED", "confidence_score": 0.92}'
        result = _parse_json_response(raw)
        assert result["validation_status"] == "APPROVED"
        assert result["confidence_score"] == 0.92

    def test_json_con_backticks_markdown(self) -> None:
        from src.agents.nodes import _parse_json_response

        raw = '```json\n{"validation_status": "REJECTED"}\n```'
        result = _parse_json_response(raw)
        assert result["validation_status"] == "REJECTED"

    def test_json_invalido_lanza_excepcion(self) -> None:
        from src.agents.nodes import _parse_json_response

        with pytest.raises(json.JSONDecodeError):
            _parse_json_response("esto no es json")


# ── Predictor XGBoost (Fase 2B) ───────────────────────────────────────────────


class TestBuildFeatures:
    """Tests para src/ml/predictor.py :: build_features()"""

    def _make_state(self, salary: float, loan: float | None) -> dict:
        return {
            "application_data": {
                "full_name": "Juan Pérez",
                "declared_salary": salary,
                "loan_amount": loan,
            },
            "document_text": "...",
            "validation_status": "APPROVED",
            "confidence_score": 0.9,
            "discrepancies": [],
            "reasoning_es": "OK",
            "risk_score": None,
            "model_version": None,
            "error": None,
        }

    def test_features_completas_retorna_dict(self) -> None:
        from src.ml.predictor import build_features

        state = self._make_state(salary=5000, loan=30000)
        features = build_features(state)  # type: ignore[arg-type]

        assert "declared_salary" in features
        assert "loan_amount" in features
        assert "debt_to_income_ratio" in features
        assert features["declared_salary"] == 5000.0
        assert features["loan_amount"] == 30000.0

    def test_debt_to_income_calculado_correctamente(self) -> None:
        from src.ml.predictor import build_features

        # salary=5000, loan=30000 → cuota/mes = 30000/24 = 1250 → DTI = 1250/5000 = 0.25
        state = self._make_state(salary=5000, loan=30000)
        features = build_features(state)  # type: ignore[arg-type]

        expected_dti = (30000 / 24) / 5000
        assert abs(features["debt_to_income_ratio"] - expected_dti) < 0.001

    def test_loan_amount_none_lanza_error(self) -> None:
        """Si no se pasa --loan, build_features debe lanzar ValueError."""
        from src.ml.predictor import build_features

        state = self._make_state(salary=5000, loan=None)
        with pytest.raises(ValueError, match="loan_amount"):
            build_features(state)  # type: ignore[arg-type]

    def test_salary_cero_evita_division(self) -> None:
        """Con salary=0, el DTI debe ser 1.0 (máximo riesgo) sin ZeroDivisionError."""
        from src.ml.predictor import build_features

        state = self._make_state(salary=0, loan=10000)
        features = build_features(state)  # type: ignore[arg-type]
        assert features["debt_to_income_ratio"] == 1.0


class TestPredictRisk:
    """Tests para src/ml/predictor.py :: predict_risk() con modelo mock."""

    def test_retorna_float_entre_0_y_1(self) -> None:
        from unittest.mock import MagicMock
        import numpy as np
        from src.ml.predictor import predict_risk

        model_mock = MagicMock()
        model_mock.predict_proba.return_value = np.array([[0.3, 0.7]])

        features = {"declared_salary": 5000.0, "loan_amount": 30000.0, "debt_to_income_ratio": 0.25}
        result = predict_risk(model_mock, features)

        assert 0.0 <= result <= 1.0
        assert result == pytest.approx(0.7)

    def test_usa_clase_1_como_probabilidad_default(self) -> None:
        """predict_risk debe retornar predict_proba[:, 1] — probabilidad de default."""
        from unittest.mock import MagicMock
        import numpy as np
        from src.ml.predictor import predict_risk

        model_mock = MagicMock()
        model_mock.predict_proba.return_value = np.array([[0.8, 0.2]])

        features = {"declared_salary": 5000.0, "loan_amount": 10000.0, "debt_to_income_ratio": 0.1}
        result = predict_risk(model_mock, features)

        assert result == pytest.approx(0.2)
