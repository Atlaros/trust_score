"""
Página 9: 🧪 Generador Sintético
Interfaz para crear Boletas de Pago sintéticas y generar escenarios extremos para QA.
"""

import streamlit as st
import sys
from pathlib import Path

# Añadimos la raíz al path para poder importar el script de generación
root_dir = Path(__file__).resolve().parents[3]
if str(root_dir) not in sys.path:
    sys.path.append(str(root_dir))
    
from scripts.generate_boleta import generate_boleta

st.set_page_config(page_title="Generador de Pruebas | TrustScore", page_icon="🧪", layout="wide")

st.title("🧪 Laboratorio Sintético de Documentos")
st.markdown("Genera PDFs de boletas de pago simulando condiciones extremas para probar la resiliencia del modelo.")

with st.expander("¿Para qué sirve esta herramienta?", expanded=True):
    st.info("Dado que los datos financieros son confidenciales, hemos creado este generador que computa matemática forense (AFP, RC-IVA) en tiempo real para generar réplicas visuales e impositivas exactas a una boleta oficial boliviana. Usa esto para generar casos de prueba.")

with st.form("mock_form"):
    st.subheader("Parámetros del Documento Sintético")
    
    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input("Nombre Empleado", "Jorge Vargas Salces")
        ci = st.text_input("Cédula de Identidad", "8765432 La Paz")
        emp = st.text_input("Razón Social", "Telecel Bolivia S.A. (Tigo)")
        job = st.text_input("Cargo", "Ingeniero NOC")
        
    with col2:
        period = st.text_input("Periodo (Mes/Año)", "Agosto 2025")
        salary = st.number_input("Haber Básico (Bs.)", 1000, 100000, 8500)
        bono1_pct = st.slider("Bono Antigüedad (%)", 0.0, 0.5, 0.1)
        bono2_fijo = st.number_input("Bono Producción Fijo (Bs.)", 0, 10000, 1200)
        
    st.write("---")
    submit = st.form_submit_button("🔨 Generar Boleta de Pago (.pdf)", type="primary")
    
if submit:
    with st.spinner("Compilando matemáticas impositivas y renderizando PDF..."):
        try:
            output_dir = Path("data/raw")
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file = output_dir / f"boleta_mock_{name.replace(' ', '_')}.pdf"
            
            # Ejecutamos el módulo que construye el PDF
            result = generate_boleta(
                output_path=output_file,
                full_name=name,
                employer_name=emp,
                job_title=job,
                ci=ci,
                periodo=period,
                haber_basico=salary,
                bono_antiguedad_pct=bono1_pct,
                bono_produccion=bono2_fijo
            )
            
            st.success(f"¡Boleta generada exitosamente en `{output_file}`!")
            
            # Mostramos un resumen de la matemática calculada en el PDF
            colA, colB, colC = st.columns(3)
            with colA:
                st.metric("Total Ganado Calculado", f"Bs. {result['total_ganado']:,.2f}")
            with colB:
                st.metric("Retenciones Legales", f"Bs. {result['total_descuentos']:,.2f}", help=f"AFP: {result['afp']} | RC-IVA: {result['rc_iva']}")
            with colC:
                st.metric("LÍQUIDO PAGABLE (Monto Real en Banco)", f"Bs. {result['liquido_pagable']:,.2f}")
                
            st.info("💡 **Consejo:** Descarga este archivo y súbelo en la pestaña **1. Evaluación Híbrida** para correr el pipeline de riesgo sobre él.")
            
            with open(output_file, "rb") as f:
                st.download_button("📥 Descargar Archivo PDF", f.read(), file_name=output_file.name, mime="application/pdf")
                
        except Exception as e:
            st.error(f"Error generando el documento: {str(e)}")
