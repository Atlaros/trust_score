"""
Página 10: 🔌 Documentación API (Swagger)
Muestra un Iframe con el ecosistema de la API REST que corre de fondo.
"""

import streamlit as st
import requests

st.set_page_config(page_title="API Docs | TrustScore", page_icon="🔌", layout="wide")

st.title("🔌 Documentación Integración API")
st.markdown("TrustScore está diseñado con una arquitectura **API-First (FastAPI)**. Todo lo que ocurre en esta UI interfaz se ejecuta mediante llamadas asíncronas estándar que pueden ser integradas directamente en el Core Bancario o CRM corporativo de la institución financiera.")

st.info("💡 **Feature #10:** Doble interfaz. Usa la interfaz de usuario Streamlit para analistas o integra directamente el motor de decisión LLM a nivel código usando los endpoints expuestos a continuación.")

# Evaluamos si la API local responde para mostrar el iFrame
try:
    health = requests.get("http://127.0.0.1:8000/health", timeout=2)
    if health.status_code == 200:
        st.success("✅ Servidor Backend MLOps e Interfaz REST están Activos.")
        st.components.v1.iframe("http://127.0.0.1:8000/docs", height=800, scrolling=True)
    else:
        st.warning("El servidor no devolvió 200 OK.")
except Exception:
    st.error("❌ El servidor backend (FastAPI) no está respondiendo en el puerto 8000. Por favor, asegúrate de que Uvicorn esté en ejecución.")
    st.code("source .venv/bin/activate && uvicorn src.api.main:app --reload --port 8000", language="bash")
    
    st.markdown("### Endpoints Disponibles (Ejemplo)")
    st.json({
        "POST /applications/evaluate": "Recibe FormData con PDF y metadatos. Retorna veredicto LLM + XGBoost.",
        "GET /applications/{id}": "Recupera el historial de una evaluación específica.",
        "GET /analytics/employer/{name}": "Grafos de empleador específico.",
        "GET /analytics/anomalies": "Alerta sobre vectores de fraude."
    })
