"""
Definición y compilación del Grafo LangGraph para TrustScore.

Flujo del grafo (Fase 2B):
    START
      └─► validate_consistency  (LLM: cruza formulario vs PDF)
              ├─► [error]   END
              └─► [ok]  ──► predict_risk  (XGBoost: score de incumplimiento)
                                  └─► END  (con risk_score o None si no hay modelo)
"""

from langgraph.graph import StateGraph, END

from .state import TrustScoreState
from .nodes import node_validate_consistency, node_predict_risk


# ── Funciones de enrutamiento ──────────────────────────────────────────────────

def _route_after_validation(state: TrustScoreState) -> str:
    """
    Enruta tras node_validate_consistency.

    Si el nodo registró un error crítico (excepción capturada), termina el grafo.
    Si la validación fue exitosa (incluso REJECTED), pasa al predictor XGBoost.

    Args:
        state: Estado actual tras ejecutar validate_consistency.

    Returns:
        "end_with_error" si hay error | "predict_risk" en caso contrario.
    """
    if state.get("error") is not None:
        return "end_with_error"
    return "predict_risk"


# ── Construcción del grafo ─────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    """
    Construye el grafo de estados de TrustScore con pipeline LLM + XGBoost.

    Returns:
        StateGraph compilado listo para invocar con .compile().
    """
    graph = StateGraph(TrustScoreState)

    # ── Nodos ──────────────────────────────────────────────────────────────────
    graph.add_node("validate_consistency", node_validate_consistency)
    graph.add_node("predict_risk", node_predict_risk)

    # Nodo terminal de error (sin operación — destino del router de fallo)
    graph.add_node("end_with_error", lambda state: state)

    # ── Edges ──────────────────────────────────────────────────────────────────
    graph.set_entry_point("validate_consistency")

    # Después de validación: error → terminar | ok → predecir
    graph.add_conditional_edges(
        "validate_consistency",
        _route_after_validation,
        {
            "end_with_error": "end_with_error",
            "predict_risk": "predict_risk",
        },
    )

    # predict_risk siempre termina (el nodo maneja sus propios errores)
    graph.add_edge("predict_risk", END)
    graph.add_edge("end_with_error", END)

    return graph


# Instancia global compilada — importar esta variable, no build_graph()
app = build_graph().compile()
