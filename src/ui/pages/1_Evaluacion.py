"""
Página Principal de Streamlit: 📝 Evaluación (Pestaña 1)
Aquí los Oficiales de Crédito suben la boleta PDF y corren el pipeline.
"""

import streamlit as st
import pandas as pd
from typing import Dict, Any

from src.ui.api_client import TrustScoreAPI
from src.ui.components import render_status_badge, render_confidence_semaphore, render_employer_context

st.set_page_config(page_title="Nueva Evaluación | TrustScore", page_icon="📝", layout="wide")
st.title("Nueva Evaluación de Crédito")
st.markdown("Suba la boleta de pago (PDF) y complete los datos del formulario para procesar la solicitud.")

# --- FORMULARIO DE INGRESO ---
tab1, tab2 = st.tabs(["📄 Extracción Inteligente (Solo PDF)", "✍️ Ingreso Completo (Manual)"])

with tab1:
    with st.form("evaluation_form_ai"):
        st.subheader("Subida de Boleta de Pago")
        st.markdown("Sube el PDF y deja que la IA extraiga el **Nombre**, **Salario** y **Empleador** automáticamente.")
        uploaded_file_ai = st.file_uploader("📥 Arrastre o suba la boleta (.pdf)", type=["pdf"], key="pdf_ai")
        loan_ai = st.number_input("Monto Préstamo Solicitado (Bs.)", min_value=100.0, step=1000.0, value=25000.0, key="loan_ai")
        submit_ai = st.form_submit_button("🚀 Procesar Documento con IA")

with tab2:
    with st.form("evaluation_form_manual"):
        st.subheader("Carga Manual de Datos")
        st.markdown("Complete los datos manualmente si desea forzar la comparación estricta contra el documento.")
        uploaded_file_manual = st.file_uploader("📥 Subir boleta de pago (.pdf)", type=["pdf"], key="pdf_manual")
        full_name = st.text_input("Nombre Completo del Solicitante", placeholder="Ej. María Flores")
        employer = st.text_input("Empresa/Empleador", placeholder="Ej. Coca-Cola Bolivia S.A.")
        
        col_m_1, col_m_2 = st.columns(2)
        with col_m_1:
            salary = st.number_input("Salario Declarado (Bs.)", min_value=0.0, step=100.0, value=5847.0)
        with col_m_2:
            loan_manual = st.number_input("Monto Préstamo Solicitado (Bs.)", min_value=0.0, step=1000.0, value=25000.0, key="loan_manual")
            
        submit_manual = st.form_submit_button("🚀 Ejecutar Validación Estricta")

# --- ACCIONES TRAS ENVIAR ---
if submit_ai or submit_manual:
    is_ai = submit_ai
    
    file_to_process = uploaded_file_ai if is_ai else uploaded_file_manual
    name_to_process = None if is_ai else full_name
    employer_to_process = None if is_ai else employer
    salary_to_process = None if is_ai else salary
    loan_to_process = loan_ai if is_ai else loan_manual
    
    if not file_to_process:
        st.error("Es obligatorio subir el documento PDF de la boleta de pago.")
    elif not is_ai and not name_to_process:
        st.error("En el modo de Ingreso Completo, el nombre es obligatorio.")
    else:
        with st.spinner("🧠 Procesando documento con LLM y evaluando riesgo XGBoost..."):
            try:
                # 1. Llamada a la API de evaluación
                # 1. Llamada a la API de evaluación
                result: Dict[str, Any] = TrustScoreAPI.evaluate_application(
                    full_name=name_to_process,
                    declared_salary=salary_to_process,
                    loan_amount=loan_to_process,
                    employer_name=employer_to_process,
                    file_bytes=file_to_process.getvalue(),
                    file_name=file_to_process.name
                )
                
                # Para la UI, recuperamos los valores extraídos por la IA si usamos el modo Inteligente
                final_name = result.get('applicant') or name_to_process or "Desconocido"
                final_salary = result.get('declared_salary_bs') or salary_to_process or 0.0
                final_employer = employer_to_process or result.get('employer_name') or "Desconocido"
                
                # 2. Obtener contexto de empresa histórico (Idea #9)
                employer_history = TrustScoreAPI.get_employer_history(final_employer) if final_employer != "Desconocido" else {"count": 0, "history": []}
                
                # Guardar evaluación en el estado global para uso de las otras pestañas
                st.session_state.last_evaluation = result
                st.session_state.last_evaluation['loan_amount_bs'] = loan_to_process
                st.session_state.last_evaluation['declared_salary_bs'] = final_salary
                
                # Renderizar UI de Resultados
                st.divider()
                st.header("📊 Resultado de la Evaluación")
                
                # Semáforo de Confianza
                status = result.get("validation_status", "MANUAL_REVIEW")
                confidence = float(result.get("confidence_score", 0.0))
                discrepancies = result.get("discrepancies", [])
                
                # Lógica superficial de confianza para UI
                render_status_badge(status)
                st.write("")
                render_confidence_semaphore(
                    confidence, 
                    valid_name=True, # Backend validation implicitly ok 
                    valid_employer=True, # Backend validation implicitly ok 
                    discrepancies=discrepancies
                )
                
                st.write("")
                render_employer_context(employer_history, salary)
                
                # Guardar en session state que la evaluación fue exitosa para mostrar los botones afuera
                st.session_state.evaluation_success = True
            
            except Exception as e:
                st.error(f"Falla de Conexión: No se pudo contactar al API. Detalle técnico: {e}")

# --- BOTONES DE NAVEGACIÓN (Fuera del flujo de submit del formulario) ---
if st.session_state.get("evaluation_success") and st.session_state.get("last_evaluation"):
    st.write("---")
    col_btn = st.columns(3)
    with col_btn[0]:
        if st.button("🔍 Ver Radiografía LLM Completa"):
            st.switch_page("pages/4_Explicabilidad_LLM.py")
    with col_btn[1]:
        if st.button("🎛️ Abrir Simulador de Políticas"):
            st.switch_page("pages/5_Simulador_What_If.py")
    with col_btn[2]:
        if st.button("🏢 Abrir Inteligencia Empleador"):
            st.switch_page("pages/7_Inteligencia_Empleador.py")

