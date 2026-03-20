"""
Generador de boletas de pago bolivianas sintéticas en formato PDF.
Produce documentos realistas para testing del pipeline TrustScore.

Uso:
    python scripts/generate_boleta.py --output data/raw/boleta_test.pdf
    python scripts/generate_boleta.py --name "María Flores Choque" --salary 4850 --employer "ENTEL Bolivia"
"""

import argparse
from pathlib import Path
from datetime import date

from fpdf import FPDF


class BoletaPDF(FPDF):
    """Clase PDF con layout de boleta boliviana estándar."""

    def header(self):
        pass  # Header personalizado en el método de generación

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, "Documento generado electronicamente - Valido sin firma", align="C")


def generate_boleta(
    output_path: Path,
    full_name: str = "Juan Carlos Pérez Mamani",
    employer_name: str = "Coca-Cola Bolivia S.A.",
    job_title: str = "Técnico de Distribución",
    ci: str = "7654321",
    periodo: str | None = None,
    haber_basico: float = 4_000.0,
    bono_antiguedad_pct: float = 0.05,
    bono_produccion: float = 300.0,
) -> dict:
    """
    Genera una boleta de pago boliviana sintética en PDF.

    Calcula automáticamente los descuentos según las tasas vigentes en Bolivia:
    - AFP: 12.71% sobre el total ganado
    - RC-IVA: ~13% sobre el total imponible (simplificado)

    Args:
        output_path: Ruta de salida del archivo PDF.
        full_name: Nombre completo del empleado.
        employer_name: Razón social del empleador.
        job_title: Cargo del empleado.
        ci: Número de carnet de identidad.
        periodo: Mes y año de la boleta (ej: "Febrero 2025"). Default: mes actual.
        haber_basico: Salario base en Bolivianos.
        bono_antiguedad_pct: Porcentaje de bono por antigüedad (ej: 0.05 = 5%).
        bono_produccion: Bono de producción fijo en Bolivianos.

    Returns:
        Dict con los montos calculados: haber_basico, total_ganado, afp,
        rc_iva, liquido_pagable.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if periodo is None:
        hoy = date.today()
        meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
                 "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
        periodo = f"{meses[hoy.month - 1]} {hoy.year}"

    # ── Cálculos según normativa boliviana ─────────────────────────────────────
    bono_antiguedad = haber_basico * bono_antiguedad_pct
    total_ganado = haber_basico + bono_antiguedad + bono_produccion

    afp = round(total_ganado * 0.1271, 2)       # AFP: 12.71%
    rc_iva = round(total_ganado * 0.013, 2)     # RC-IVA simplificado
    total_descuentos = afp + rc_iva
    liquido_pagable = round(total_ganado - total_descuentos, 2)

    # ── Generar PDF ────────────────────────────────────────────────────────────
    pdf = BoletaPDF()
    pdf.add_page()
    pdf.set_margins(20, 20, 20)

    # ── Encabezado empresa ─────────────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(30, 80, 150)
    pdf.cell(0, 8, employer_name.upper(), align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 5, "Número de Identificación Tributaria (NIT): 1023456789", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 5, "Av. Arce N° 2631, La Paz, Bolivia", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)
    pdf.set_draw_color(30, 80, 150)
    pdf.set_line_width(0.8)
    pdf.line(20, pdf.get_y(), 190, pdf.get_y())
    pdf.ln(4)

    # ── Título ─────────────────────────────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(30, 80, 150)
    pdf.cell(0, 8, f"BOLETA DE PAGO - {periodo.upper()}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # ── Datos del empleado ─────────────────────────────────────────────────────
    pdf.set_fill_color(235, 242, 255)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(0, 8, "  DATOS DEL EMPLEADO", fill=True, new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 9)
    col_w = 85

    pdf.cell(col_w, 6, f"  Nombre completo:  {full_name}")
    pdf.cell(col_w, 6, f"  Carnet de Identidad:  {ci}", new_x="LMARGIN", new_y="NEXT")

    pdf.cell(col_w, 6, f"  Cargo:  {job_title}")
    pdf.cell(col_w, 6, f"  Periodo:  {periodo}", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)

    # ── Tabla de haberes ───────────────────────────────────────────────────────
    col_desc = 120
    col_monto = 50

    # Header haberes
    pdf.set_fill_color(30, 80, 150)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(col_desc, 7, "  HABERES", fill=True)
    pdf.cell(col_monto, 7, "IMPORTE (Bs.)", fill=True, align="R", new_x="LMARGIN", new_y="NEXT")

    # Filas haberes
    rows_haberes = [
        ("  Haber Basico", f"{haber_basico:,.2f}"),
        (f"  Bono de Antiguedad ({bono_antiguedad_pct*100:.0f} pct)", f"{bono_antiguedad:,.2f}"),
        ("  Bono de Produccion", f"{bono_produccion:,.2f}"),
    ]
    pdf.set_text_color(30, 30, 30)
    for i, (desc, monto) in enumerate(rows_haberes):
        fill = i % 2 == 0
        pdf.set_fill_color(248, 248, 248) if fill else pdf.set_fill_color(255, 255, 255)
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(col_desc, 6, desc, fill=fill)
        pdf.cell(col_monto, 6, f"  {monto}", fill=fill, align="R", new_x="LMARGIN", new_y="NEXT")

    # Total ganado
    pdf.set_fill_color(220, 235, 255)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(col_desc, 7, "  TOTAL GANADO", fill=True)
    pdf.cell(col_monto, 7, f"  {total_ganado:,.2f}", fill=True, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)

    # ── Tabla de descuentos ────────────────────────────────────────────────────
    pdf.set_fill_color(200, 30, 30)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(col_desc, 7, "  DESCUENTOS", fill=True)
    pdf.cell(col_monto, 7, "IMPORTE (Bs.)", fill=True, align="R", new_x="LMARGIN", new_y="NEXT")

    rows_desc = [
        ("  AFP (Aporte Previsional 12.71 pct)", f"{afp:,.2f}"),
        ("  RC-IVA (Regimen Complementario)", f"{rc_iva:,.2f}"),
    ]
    pdf.set_text_color(30, 30, 30)
    for i, (desc, monto) in enumerate(rows_desc):
        fill = i % 2 == 0
        pdf.set_fill_color(255, 245, 245) if fill else pdf.set_fill_color(255, 255, 255)
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(col_desc, 6, desc, fill=fill)
        pdf.cell(col_monto, 6, f"  {monto}", fill=fill, align="R", new_x="LMARGIN", new_y="NEXT")

    # Total descuentos
    pdf.set_fill_color(255, 210, 210)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(col_desc, 7, "  TOTAL DESCUENTOS", fill=True)
    pdf.cell(col_monto, 7, f"  {total_descuentos:,.2f}", fill=True, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(5)

    # ── Líquido Pagable (el campo clave para TrustScore) ──────────────────────
    pdf.set_fill_color(20, 140, 60)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(col_desc, 9, "  LIQUIDO PAGABLE", fill=True)
    pdf.cell(col_monto, 9, f"  Bs. {liquido_pagable:,.2f}", fill=True, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(8)

    # ── Firma ──────────────────────────────────────────────────────────────────
    pdf.set_text_color(80, 80, 80)
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(90, 5, "_" * 35, align="C")
    pdf.cell(90, 5, "_" * 35, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(90, 5, "Recursos Humanos", align="C")
    pdf.cell(90, 5, "Empleado", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.output(str(output_path))

    return {
        "full_name": full_name,
        "employer_name": employer_name,
        "periodo": periodo,
        "haber_basico": haber_basico,
        "bono_antiguedad": round(bono_antiguedad, 2),
        "bono_produccion": bono_produccion,
        "total_ganado": round(total_ganado, 2),
        "afp": afp,
        "rc_iva": rc_iva,
        "total_descuentos": round(total_descuentos, 2),
        "liquido_pagable": liquido_pagable,
        "output_path": str(output_path),
    }


def main() -> None:
    """CLI para generar boletas de prueba."""
    parser = argparse.ArgumentParser(description="Genera boletas bolivianas sintéticas en PDF.")
    parser.add_argument("--output", type=Path, default=Path("data/raw/boleta_test.pdf"))
    parser.add_argument("--name", type=str, default="Juan Carlos Pérez Mamani")
    parser.add_argument("--employer", type=str, default="Coca-Cola Bolivia S.A.")
    parser.add_argument("--job", type=str, default="Técnico de Distribución")
    parser.add_argument("--ci", type=str, default="7654321")
    parser.add_argument("--salary", type=float, default=4_000.0, help="Haber básico (sin bonos)")
    parser.add_argument("--antiguedad", type=float, default=0.05, help="Pct bono antiguedad (0.05 = 5pct)")
    parser.add_argument("--produccion", type=float, default=300.0, help="Bono de producción (Bs)")
    args = parser.parse_args()

    result = generate_boleta(
        output_path=args.output,
        full_name=args.name,
        employer_name=args.employer,
        job_title=args.job,
        ci=args.ci,
        haber_basico=args.salary,
        bono_antiguedad_pct=args.antiguedad,
        bono_produccion=args.produccion,
    )

    print(f"✓ Boleta generada: {result['output_path']}")
    print(f"  Empleado:        {result['full_name']}")
    print(f"  Empresa:         {result['employer_name']}")
    print(f"  Haber Básico:    Bs. {result['haber_basico']:,.2f}")
    print(f"  Total Ganado:    Bs. {result['total_ganado']:,.2f}")
    print(f"  AFP:             Bs. {result['afp']:,.2f}")
    print(f"  RC-IVA:          Bs. {result['rc_iva']:,.2f}")
    print(f"  LÍQUIDO PAGABLE: Bs. {result['liquido_pagable']:,.2f}  ← TrustScore usa este")


if __name__ == "__main__":
    main()
