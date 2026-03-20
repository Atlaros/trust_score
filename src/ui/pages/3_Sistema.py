"""
Página 3: ⚙️ Monitor de Sistema
Métricas técnicas, latencia de grafos LangGraph y estado de infraestructura.
"""

import streamlit as st
import pandas as pd
import plotly.express as px

from src.ui.api_client import TrustScoreAPI

st.set_page_config(page_title="Monitor de Sistema | TrustScore", page_icon="⚙️", layout="wide")

st.title("⚙️ Monitor de Sistema e Infraestructura")
st.markdown("Visualización de latencias de los nodos LangGraph, telemetría de LLMs y cuotas API de Google/Groq.")

try:
    dashboard_data = TrustScoreAPI.get_global_metrics()
    metrics = dashboard_data.get("metrics", {})
    history = dashboard_data.get("recent_history", [])
    p90 = dashboard_data.get("p90_latency_llm", 0.0)
    
    st.subheader("Métricas de Rendimiento del Pipeline")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        avg_llm = metrics.get('avg_latency_llm', 0)
        st.metric(
            label="Latencia Promedio LLM (Nodo 1)", 
            value=f"{avg_llm:.2f} s" if avg_llm else "N/A",
            help="Tiempo promedio en procesar la validación y extracción mediante Gemini/Groq."
        )
    with col2:
        avg_ml = metrics.get('avg_latency_ml', 0)
        st.metric(
            label="Latencia Promedio XGBoost (Nodo 2)", 
            value=f"{avg_ml*1000:.2f} ms" if avg_ml else "N/A",
            help="Tiempo promedio de la inferencia del modelo predictivo tablar en disco."
        )
    with col3:
        st.metric(
            label="Latencia P90 (LLM)", 
            value=f"{p90:.2f} s",
            delta=f"{(avg_llm - p90):.2f} s" if avg_llm is not None else None, delta_color="inverse",
            help="El 90% de las evaluaciones de lenguaje natural ocurren por debajo de este tiempo límite."
        )
        
    st.divider()

    st.subheader("Cascada de Latencia de las Últimas Peticiones")
    if history:
        df = pd.DataFrame(history)
        df = df.dropna(subset=['latency_llm', 'latency_ml'])
        
        if not df.empty:
            # Melt para visualizar latencias comparadas
            df_lat = df[['id', 'latency_llm', 'latency_ml']].tail(20)
            df_lat_melt = pd.melt(df_lat, id_vars=['id'], value_vars=['latency_llm', 'latency_ml'], 
                                  var_name='Componente', value_name='Latencia (s)')
            
            df_lat_melt['Componente'] = df_lat_melt['Componente'].map({
                'latency_llm': '1. Extracción & Validación (LLM)',
                'latency_ml': '2. Scores de Riesgo (XGBoost)'
            })

            fig = px.bar(
                df_lat_melt, 
                x='id', 
                y='Latencia (s)', 
                color='Componente',
                title='Latencia Acumulada por Evaluación (Top 20)',
                color_discrete_map={
                    '1. Extracción & Validación (LLM)': '#3498db',
                    '2. Scores de Riesgo (XGBoost)': '#e74c3c'
                }
            )
            st.plotly_chart(fig, use_container_width=True)
            
            st.info("💡 **Nota para el equipo AI:** El pipeline de XGBoost toma fraciones de milisegundo por naturaleza síncrona en C++, la latencia real proviene siempre de la ventana de contexto enviada al LLM.")
        else:
            st.caption("No existen trazas de rendimiento disponibles.")
            
    st.divider()
    st.subheader("Estado de Infraestructura y Fallbacks")
    
    st.markdown("""
    **Configuración Activa de LangGraph:**
    *   **Orquestador:** LangGraph TypedDict State
    *   **LLM Principal:** Google Gemini 2.0 Flash (`google-genai`)
    *   **LLM Fallback:** Llama 3.3 70B via Groq
    *   **Modelo ML:** XGBoost (`data/models/risk_model_latest.joblib`)
    *   **Base de Datos:** SQLite FTS5 Local
    """)

except Exception as e:
    st.error(f"Monitor no disponible. El servidor API podría estar caído: {e}")
