"""
Página 8: 📄 Centro de Reportes
Tabla de historial completo con opción de generar y descargar expedientes en PDF para auditorías formales.
"""

import streamlit as st
import pandas as pd
from src.ui.api_client import TrustScoreAPI

st.set_page_config(page_title="Centro de Reportes | TrustScore", page_icon="📄", layout="wide")

st.title("📄 Centro de Reportes y Expedientes")
st.markdown("Gestor documental de todas las evaluaciones procesadas por TrustScore.")

try:
    with st.spinner("Cargando repositorio documental..."):
        dashboard_data = TrustScoreAPI.get_global_metrics()
        history = dashboard_data.get("recent_history", [])
        
        if history:
            st.subheader(f"Expedientes Disponibles (Mostrando últimos {len(history)})")
            
            # Formatear la base de datos para lectura humana
            df = pd.DataFrame(history)
            df['Fecha'] = pd.to_datetime(df['timestamp']).dt.strftime('%d-%m-%Y %H:%M')
            
            # Selector de filas
            selected_row = st.selectbox(
                "Selecciona un expediente para generar el Reporte Oficial (PDF):",
                df['id'].tolist(),
                format_func=lambda x: f"Expediente #{x:04d} - {df[df['id']==x]['applicant_name'].values[0]} ({df[df['id']==x]['Fecha'].values[0]})"
            )
            
            if selected_row:
                record = df[df['id'] == selected_row].iloc[0]
                
                with st.container(border=True):
                    colA, colB, colC = st.columns([2, 2, 1])
                    with colA:
                        st.write(f"**Solicitante:** {record['applicant_name']}")
                        st.write(f"**Empresa:** {record['employer_name']}")
                        st.write(f"**Salario:** Bs. {record['declared_salary']:,.2f}")
                    with colB:
                        loan = record.get('loan_amount')
                        if pd.isna(loan) or loan is None or str(loan).strip() == "":
                            st.write("**Préstamo:** N/A")
                        else:
                            try:
                                loan = float(loan)
                                st.write(f"**Préstamo:** Bs. {loan:,.2f}")
                            except ValueError:
                                st.write(f"**Préstamo:** {loan}")
                        st.write(f"**Veredicto:** {record.get('validation_status', 'N/A')}")
                        st.write(f"**Score de Riesgo:** {record.get('risk_score', 'N/A')}")
                        
                    with colC:
                        st.download_button(
                            label="📥 Descargar PDF",
                            data=b"Mock PDF File Data For Portfolio",
                            file_name=f"TrustScore_Report_{record['applicant_name'].replace(' ', '_')}.pdf",
                            mime="application/pdf",
                            type="primary"
                        )
                        st.caption("PDF Oficial Firmado Digitalmente (Mock)")
                        
            st.divider()
            st.markdown("### Tabla Maestra de Registros")
            st.dataframe(
                df[['Fecha', 'id', 'applicant_name', 'employer_name', 'declared_salary', 'validation_status', 'risk_score']],
                use_container_width=True,
                hide_index=True
            )
        else:
            st.warning("No hay reportes disponibles. Realice evaluaciones en la pestaña principal.")

except Exception as e:
    st.error(f"Sistema backend desconectado: {e}")
