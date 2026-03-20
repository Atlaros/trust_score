"""
Página 2: 🛡️ Auditoría y Riesgo
Vista gerencial de TrustScore con métricas y alertas tempranas.
"""

import streamlit as st
import pandas as pd
import plotly.express as px

from src.ui.api_client import TrustScoreAPI

st.set_page_config(page_title="Auditoría y Riesgo | TrustScore", page_icon="🛡️", layout="wide")

st.title("🛡️ Panel de Auditoría y Riesgo")
st.markdown("Vista gerencial del portafolio, distribución de decisiones y sistema de alertas antifraude.")

# 1. Alertas de Fraude Coordinado
st.subheader("🚨 Alertas Tempranas del Sistema")
try:
    anomalies = TrustScoreAPI.get_anomalies()
    if not anomalies:
        st.success("No se detectaron patrones anómalos de fraude coordinado en los últimos 7 días.")
    else:
        for anomaly in anomalies:
            st.error(
                f"**ALERTA DE PATRON:** Múltiples solicitudes sospechosas desde **{anomaly['employer_name']}** "
                f"({anomaly['count']} solicitudes en 7 días con un salario promedio de Bs. {anomaly['avg_salary']:,.2f})."
            )
except Exception as e:
    st.warning("El módulo de detección de anomalías está temporalmente fuera de línea.")

st.divider()

# 2. Métricas Globales
try:
    dashboard_data = TrustScoreAPI.get_global_metrics()
    metrics = dashboard_data.get("metrics", {})
    history = dashboard_data.get("recent_history", [])
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Solicitudes", metrics.get("total", 0))
    with col2:
        st.metric("Aprobaciones Automáticas", metrics.get("approved", 0))
    with col3:
        st.metric("Rechazos Automáticos", metrics.get("rejected", 0))
    with col4:
        st.metric("Revisiones Manuales", metrics.get("manual_review", 0))
        
    st.divider()
    
    # 3. Gráficos Analíticos
    if history:
        df = pd.DataFrame(history)
        
        colA, colB = st.columns(2)
        
        with colA:
            st.subheader("Distribución de Decisiones")
            
            # Mapear estados técnicos a descripciones de negocio
            estado_map = {
                'APPROVED': 'Aprobación Automática',
                'REJECTED': 'Rechazo Automático',
                'MANUAL_REVIEW': 'Revisión Manual',
                'SUSPICIOUS': 'Alerta Fraude'
            }
            df['Decisión'] = df['validation_status'].map(estado_map)
            
            fig_pie = px.pie(
                df, names='Decisión', 
                color='Decisión',
                color_discrete_map={
                    'Aprobación Automática': 'green',
                    'Rechazo Automático': 'red',
                    'Revisión Manual': 'orange',
                    'Alerta Fraude': 'yellow'
                },
                hole=0.4
            )
            st.plotly_chart(fig_pie, use_container_width=True)
            
        with colB:
            st.subheader("Distribución de Riesgo (XGBoost)")
            # Asumir que risk_score existe y es float
            df_risk = df.dropna(subset=['risk_score'])
            if not df_risk.empty:
                fig_hist = px.histogram(
                    df_risk, x="risk_score", 
                    nbins=20, 
                    color_discrete_sequence=['#2ecc71']
                )
                fig_hist.update_layout(xaxis_title="Score de Riesgo (0.0 a 1.0)", yaxis_title="Frecuencia")
                st.plotly_chart(fig_hist, use_container_width=True)
            else:
                st.info("No hay suficientes datos de riesgo para mostrar la distribución.")

        # 4. Tabla de Historial Reciente
        st.subheader("Historial Reciente (Últimas 100)")
        df_display = df[['timestamp', 'applicant_name', 'employer_name', 'declared_salary', 'validation_status', 'risk_score']]
        # Formatear
        df_display['timestamp'] = pd.to_datetime(df_display['timestamp']).dt.strftime('%Y-%m-%d %H:%M')
        st.dataframe(df_display, use_container_width=True, hide_index=True)

    else:
        st.info("No hay evaluaciones históricas en el sistema.")

except Exception as e:
    st.error(f"Error cargando métricas: {e}")
