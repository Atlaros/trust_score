"""
Componentes visuales reutilizables para Streamlit.
Evita la duplicación de código de UI entre las diferentes páginas.
"""

import streamlit as st
import pandas as pd
from typing import Dict, Any

def render_status_badge(status: str) -> None:
    """Renderiza el tag visual grande de la Decisión Final."""
    if status == "APPROVED":
        st.success("## ✨ APROBADO")
        st.markdown("**Bajo riesgo detectado.** La solicitud cumple los requisitos financieros y de consistencia.")
    elif status == "REJECTED":
        st.error("## ❌ RECHAZADO")
        st.markdown("**Alto Riesgo o Fraude Detectado.** La solicitud no debe proceder bajo los parámetros actuales.")
    elif status == "SUSPICIOUS":
        st.warning("## 🟡 SOSPECHOSO")
        st.markdown("**Posible Inconsistencia.** Riesgo financiero aceptable, pero hay anomalías graves en la boleta.")
    else:
        st.info("## 🕵️‍♂️ REVISIÓN MANUAL")
        st.markdown("**Se requiere intervención del oficial de crédito.** El sistema detectó riesgo límite o datos complejos.")

def render_confidence_semaphore(confidence: float, valid_name: bool, valid_employer: bool, discrepancies: list) -> None:
    """Renderiza la Idea #7: Semáforo de Confianza del Documento."""
    st.subheader("Semáforo de Confianza")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if confidence > 0.8:
            st.success("📄 Legibilidad Alta")
        elif confidence > 0.4:
            st.warning("📄 Legibilidad Media")
        else:
            st.error("📄 Ilegible/Roto")
            
    with col2:
        if valid_name:
            st.success("👤 Nombre Coincide")
        else:
            st.warning("👤 Sin Match Nombre")
            
    with col3:
        if valid_employer:
            st.success("🏢 Empleador Verificado")
        else:
            st.warning("🏢 Sin Match Empleador")
            
    with col4:
        if not discrepancies:
            st.success("💰 Montos Cuadran")
        else:
            st.error("💰 Discrepancia Salarial")


def render_employer_context(employer_info: Dict[str, Any], requested_salary: float) -> None:
    """Renderiza la Idea #9: Inteligencia Institucional del Empleador."""
    
    if employer_info["count"] > 0:
        st.info(f"🏢 **Contexto Institucional:** Este sistema ya ha evaluado a **{employer_info['count']}** empleados de esta misma empresa.")
        
        avg = employer_info['avg_salary']
        mini = employer_info['min_salary']
        maxi = employer_info['max_salary']
        
        st.caption(f"Salario Promedio: Bs. {avg:,.2f} | Rango: Bs. {mini:,.2f} - Bs. {maxi:,.2f}")
        
        if mini * 0.8 <= requested_salary <= maxi * 1.2:
            st.success("El salario declarado está dentro del rango histórico esperado para esta empresa.")
        else:
            st.warning("El salario declarado se desvía drásticamente del rango histórico de otros empleados en la misma empresa.")
    else:
        st.caption("🏢 No hay historial previo para este empleador. Primera evaluación.")
