"""
Página 7: 🏢 Inteligencia Empleador (B2B)
Buscador específico para analizar el riesgo agregado por empresa empleadora.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from src.ui.api_client import TrustScoreAPI

st.set_page_config(page_title="Inteligencia B2B | TrustScore", page_icon="🏢", layout="wide")

st.title("🏢 Inteligencia y Contexto del Empleador")
st.markdown("Buscador de historial crediticio agregado por empresa empleadora (B2B Risk Management).")

st.info("💡 **Feature #8:** TrustScore consolida las evaluaciones de todos los solicitantes bajo el mismo empleador para revelar la salud financiera de la empresa matriz y sus rangos salariales reales declarados.")

# Buscador B2B
search = st.text_input("Buscador B2B", placeholder="Introducir Razón Social (Ej: YPFB, Coca-Cola Bolivia, ENTEL)")

if search:
    with st.spinner("Consultando grafo de empleadores..."):
        try:
            history = TrustScoreAPI.get_employer_history(search)
            
            if not history or history.get('total_applications', 0) == 0:
                st.warning(f"No hay registros previos en nuestra base para los empleados de: **{search}**")
            else:
                st.success(f"Contexto recuperado para: **{search}**")
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Empleados Evaluados", history.get("total_applications", 0))
                with col2:
                    st.metric("Tasa de Aprobación Mútua", f"{history.get('approval_rate', 0.0):.1%}")
                with col3:
                    st.metric("Salario Prom. Declarado", f"Bs. {history.get('avg_salary', 0):,.2f}")
                with col4:
                    st.metric("Riesgo Promedio (Empleados)", f"{history.get('avg_risk_score', 0):.2f}")
                
                st.write("---")
                # Gráfico
                df_dist = pd.DataFrame(
                    [
                        {"Decisión": "Aprobados", "Valor": history.get('total_approved', 0)},
                        {"Decisión": "Rechazados", "Valor": history.get('total_rejected', 0)},
                        {"Decisión": "Revisión Manual", "Valor": history.get('total_manual', 0)}
                    ]
                )
                
                fig = px.bar(
                    df_dist, 
                    x="Valor", 
                    y="Decisión", 
                    orientation='h',
                    color="Decisión",
                    color_discrete_map={
                        "Aprobados": "green",
                        "Rechazados": "red",
                        "Revisión Manual": "orange"
                    },
                    title=f"Distribución Crediticia del Portfolio: {search}"
                )
                st.plotly_chart(fig, use_container_width=True)

        except Exception as e:
            st.error(f"Error técnico conectando al repositorio: {e}")
else:
    st.write("Introduzca el nombre de una empresa registrada para recuperar su analítica.")
