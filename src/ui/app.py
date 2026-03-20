"""
Punto de Entrada Principal de Streamlit para TrustScore.
Configuración general de la UI y la navegación lateral.
"""

import streamlit as st

st.set_page_config(
    page_title="TrustScore | Riesgo Crediticio B2B",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🛡️ TrustScore - Sistema de Inteligencia Crediticia")
st.markdown("""
Bienvenido al portal B2B de evaluación de riesgo para instituciones financieras bolivianas.

Utiliza el menú lateral para navegar por las 10 herramientas analíticas del sistema:

**🎯 Núcleo de Decisión**
1. 📝 **Evaluación Híbrida:** Sube boletas PDF y procesa nuevas solicitudes con el pipeline dual.
2. 🛡️ **Auditoría y Riesgo:** Tableros gerenciales sobre la distribución del portafolio.
3. ⚙️ **Monitor de Sistema:** Latencia de LLMs y salud de la infraestructura backend.

**🧠 Inteligencia y Explicabilidad**
4. 🔍 **Explicabilidad LLM:** Radiografía detallada del razonamiento del modelo y extracción de datos.
5. 🎛️ **Simulador What-If:** Evalúa cambios en los montos de préstamo sin re-procesar documentos.
6. 🚨 **Detector de Fraude:** Alertas tempranas de patrones anómalos y ataques coordinados.
7. 🏢 **Inteligencia B2B:** Análisis histórico y de riesgo agregado por empleador.

**🗄️ Gestión y Pruebas**
8. 📄 **Centro de Reportes:** Historial tabular completo y descargas de expedientes PDF.
9. 🧪 **Generador Sintético:** Creación de boletas de pago de prueba (Mock PDFs).
10. 🔌 **API REST (Swagger):** Integración programática para sistemas bancarios externos.

> _Powered by XGBoost & LangGraph (Gemini/Llama3)_
""")

# Información técnica de fondo para dar la apariencia "Enterprise"
st.sidebar.caption("TrustScore Core v1.0.0")
st.sidebar.caption("Backend: FastAPI | DB: SQLite")
st.sidebar.caption("LLM Engine: Gemini 2.0 Flash / Llama 3.3 70B")
