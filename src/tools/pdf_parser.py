"""
Extractor de texto de documentos PDF para TrustScore.
Convierte archivos PDF (p.ej., boletas de pago bolivianas) a texto plano.
"""

import base64
from pathlib import Path

import pypdf


def parse_pdf(file_path: str | Path) -> str:
    """
    Extrae el texto completo de un archivo PDF.

    Lee todas las páginas del documento y las concatena con saltos de línea.
    Si el archivo no existe, no es un PDF válido, o el texto extraído está vacío,
    retorna la cadena centinela "UNREADABLE_DOCUMENT" para que el nodo LangGraph
    pueda gestionar el error a través del estado en lugar de una excepción.

    Args:
        file_path: Ruta al archivo PDF. Acepta str o Path.

    Returns:
        Texto extraído de todas las páginas, o "UNREADABLE_DOCUMENT" si falla.
    """
    path = Path(file_path)

    try:
        if not path.exists():
            return "UNREADABLE_DOCUMENT"

        reader = pypdf.PdfReader(str(path))

        if len(reader.pages) == 0:
            return "UNREADABLE_DOCUMENT"

        pages_text: list[str] = []
        for page in reader.pages:
            page_text = page.extract_text() or ""
            pages_text.append(page_text)

        full_text = "\n".join(pages_text).strip()

        if not full_text:
            return "UNREADABLE_DOCUMENT"

        return full_text

    except Exception:
        # No propagar excepciones — el nodo LangGraph gestiona el error via estado
        return "UNREADABLE_DOCUMENT"


def pdf_to_base64(file_path: str | Path) -> str | None:
    """
    Convierte un PDF a Base64 para transporte hasta el nodo LLM.

    Retorna None si el archivo no existe o si ocurre cualquier error.
    """
    path = Path(file_path)
    try:
        if not path.exists() or not path.is_file():
            return None
        raw = path.read_bytes()
        if not raw:
            return None
        return base64.b64encode(raw).decode("utf-8")
    except Exception:
        return None
