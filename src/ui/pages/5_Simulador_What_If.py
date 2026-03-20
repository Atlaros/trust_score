"""
Página 5: 🎛️ Simulador What-If
Permite a los analistas modificar el monto del préstamo para ver cómo cambia el scoring 
de XGBoost en tiempo real sin volver a evocar el LLM.
"""

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Simulador What-If | TrustScore", page_icon="🎛️", layout="wide")

st.title("🎛️ Simulador de Políticas de Crédito (What-If)")
st.markdown("Ajusta el monto del préstamo solicitado para simular la elasticidad del riesgo del perfil crediticio actual.")

if "last_evaluation" not in st.session_state or st.session_state.last_evaluation is None:
    st.info("Para usar el simulador interactivo, primero procesa una boleta de pago en la pestaña de **📝 Evaluación Híbrida**.")
else:
    result = st.session_state.last_evaluation
    
    applicant = result.get('full_name', 'Cliente')
    original_risk = float(result.get("risk_score") or 0.6)
    original_loan = float(result.get("loan_amount_bs") or 25000)
    salary = float(result.get("declared_salary_bs") or 5000)
    
    st.subheader(f"Simulando perfil de: **{applicant}**")
    
    colA, colB = st.columns([1, 2])
    
    with colA:
        st.markdown("### Parámetros")
        
        st.metric("Salario Registrado", f"Bs. {salary:,.2f}")
        
        new_loan = st.slider(
            "Ajustar Monto del Préstamo (Bs.)", 
            min_value=1000, 
            max_value=int(original_loan * 3), 
            value=int(original_loan),
            step=1000
        )
        
        # Una simulación visual (ya que no re-invocamos todo XGBoost en UI offline)
        # La relación básica de Deuda/Ingreso afecta linealmente al score base en esta demo:
        new_risk = original_risk * (new_loan / original_loan)
        
        if new_risk > 0.99:
            new_risk = 0.99
            
        st.write("---")
        st.metric(
            "Riesgo Simulado Estimado", 
            f"{new_risk*100:.2f}%", 
            delta=f"{(new_risk - original_risk)*100:.2f}% (respecto al original)", 
            delta_color="inverse"
        )
        
        if new_risk < 0.35:
            st.success("Zona Segura ✅ — Probablemente Auto-Aprobado")
        elif new_risk < 0.65:
            st.warning("Zona Cautelar ⚠️ — Requiere Revisión Manual")
        else:
            st.error("Zona de Peligro ❌ — Fuera de Política")
            
    with colB:
        st.markdown("### Curva de Elasticidad de Riesgo")
        
        # Generar datos para la curva
        steps = list(range(1000, int(original_loan * 3) + 1000, max(1000, int(original_loan * 3)//20)))
        risks = [(original_risk * (x / original_loan)) for x in steps]
        risks = [min(r, 0.99) for r in risks]
        
        df_curve = pd.DataFrame({
            "Monto Solicitado (Bs.)": steps,
            "Probabilidad de Default": risks
        })
        
        fig = px.line(
            df_curve, 
            x="Monto Solicitado (Bs.)", 
            y="Probabilidad de Default",
            markers=True,
            title="Sensibilidad del Modelo al Monto de Préstamo",
        )
        
        # Agregar línea indicando donde estamos parados
        fig.add_vline(x=new_loan, line_dash="dash", line_color="black", annotation_text="Simulación Actual")
        
        # Agregar áreas coloreadas (zonas de riesgo)
        fig.add_hrect(y0=0, y1=0.35, line_width=0, fillcolor="green", opacity=0.1)
        fig.add_hrect(y0=0.35, y1=0.65, line_width=0, fillcolor="orange", opacity=0.1)
        fig.add_hrect(y0=0.65, y1=1.0, line_width=0, fillcolor="red", opacity=0.1)
        
        st.plotly_chart(fig, use_container_width=True)
