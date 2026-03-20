"""
Página 6: 🚨 Detector de Fraude
Consola específica para las alertas de fraude y colusión.
"""

import streamlit as st
from src.ui.api_client import TrustScoreAPI

st.set_page_config(page_title="Detector de Fraude | TrustScore", page_icon="🚨", layout="wide")

st.title("🚨 Detector de Patrones Anómalos (Fraude)")
st.markdown("Sistema de alerta temprana para detectar ataques coordinados o anomalías agregadas por empleador.")

st.info("💡 **Feature #5:** TrustScore detecta si una misma empresa presenta un número inusual de solicitudes de crédito en un periodo corto, previniendo esquemas de fraude B2B coordinado.")
col1, col2 = st.columns(2)
with col2:
    st.markdown("### Configuración del Umbral")
    st.caption("Fija el número máximo de solicitudes permitidas por empresa en los últimos 7 días antes de detonar una alerta de fraude coordinado.")
    
    # Manejar estado en Streamlit
    if 'fraud_threshold' not in st.session_state:
        st.session_state.fraud_threshold = 3
        
    new_threshold = st.slider(
        "Límite de Solicitudes Normales (Sensibilidad)", 
        min_value=1, 
        max_value=20, 
        value=st.session_state.fraud_threshold,
        help="1 es extremadamente sensible, 20 permite alto volumen (corporaciones grandes)."
    )
    
    if st.button("Aplicar Política de Seguridad"):
        st.session_state.fraud_threshold = new_threshold
        st.success(f"Política actualizada: Alertando al superar {new_threshold} solicitudes semanales por empleador.")
        st.rerun()

# Recuperar Anomalías (Reubicado debajo de la UI de configuración para inyectar el umbral actual)
st.divider()
st.subheader("Bandeja de Entradas de Alertas Activas")

try:
    anomalies = TrustScoreAPI.get_anomalies(threshold=st.session_state.get('fraud_threshold', 3))
    
    if not anomalies:
        st.success(f"✅ El sistema se encuentra estable bajo el umbral actual (>{st.session_state.get('fraud_threshold', 3)}). No se han detectado clústeres anómalos.")
    else:
        for anomaly in anomalies:
            with st.container(border=True):
                colA, colB = st.columns([3, 1])
                with colA:
                    st.error(f"**ALERTA ACTIVA:** Volumen inusual desde `{anomaly.get('employer_name')}`")
                    st.write(f"- Solicitudes detectadas en la ventana: **{anomaly.get('count')} solicitudes**.")
                    st.write(f"- Promedio salarial declarado: **Bs. {anomaly.get('avg_salary', 0):,.2f}**.")
                    st.caption("Esta actividad representa una violación paramétrica de la política B2B predefinida.")
                with colB:
                    st.button("Congelar Empleador", key=f"btn_{anomaly.get('employer_name')}", type="primary")
                    
except Exception as e:
    st.warning(f"Error conectando al módulo ML Operations: {e}. Asegúrese de que FastAPI esté ejecutándose.")
