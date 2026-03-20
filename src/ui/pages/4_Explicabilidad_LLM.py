"""
Página 4: 🔍 Explicabilidad LLM
Muestra el razonamiento detrás de la última evaluación y permite depurar la extracción.
"""

import streamlit as st
import json

st.set_page_config(page_title="Explicabilidad LLM | TrustScore", page_icon="🔍", layout="wide")

st.title("🔍 Explicabilidad del Modelo de Lenguaje")
st.markdown("Auditoría técnica del razonamiento paso a paso ejecutado por Gemini / Llama 3 para la extracción de datos y validación matemática.")

# Usamos st.session_state para compartir la última evaluación procesada desde 1_Evaluacion.py
if "last_evaluation" not in st.session_state or st.session_state.last_evaluation is None:
    st.info("No hay datos de evaluación recientes. Por favor, procesa una solicitud en la pestaña de **📝 Evaluación Híbrida** primero.")
else:
    result = st.session_state.last_evaluation
    
    st.subheader(f"Radiografía de la Solicitud: {result.get('full_name', 'Desconocido')}")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🧠 Razonamiento del Agente")
        st.caption("Salida raw del LLM explicando su validación matemática de las retenciones AFP y RC-IVA.")
        st.info(result.get("reasoning_es", "No se proporcionó razonamiento estructurado."))
        
        confidence = float(result.get("confidence_score", 0.0))
        st.metric("Puntaje de Confianza de Extracción", f"{confidence * 100:.1f}%")
        
    with col2:
        st.markdown("### ⚠️ Discrepancias Detectadas")
        discrepancies = result.get("discrepancies", [])
        if discrepancies:
            for d in discrepancies:
                st.error(f"❌ {d}")
        else:
            st.success("✅ El LLM no encontró discrepancias matemáticas o lógicas en el documento.")
            
        st.markdown("### 📦 Payload (JSON)")
        with st.expander("Ver respuesta completa del API"):
            st.json(result)

st.divider()
st.caption("Esta vista garantiza que el sistema no opere como una 'caja negra', un requisito indispensable para reguladores financieros.")
