"""
Normalizador de boletas de pago bolivianas para TrustScore.
Contiene herramientas de extracción y validación de campos de boletas.
"""

import re
import unicodedata
from typing import Any


class PayslipNormalizer:
    """
    Utilidades estáticas para procesar boletas de pago bolivianas.

    Maneja la extracción de salarios, normalización de nombres y
    verificación de legibilidad de documentos extraídos por OCR o pypdf.
    """

    # Etiquetas de campos monetarios relevantes en boletas bolivianas
    _SALARY_LABELS: list[str] = [
        "Líquido Pagable",
        "Liquido Pagable",
        "Neto a Pagar",
        "Total Líquido",
        "Total Liquido",
        "Total Ganado",
        "Haber Básico",
        "Haber Basico",
    ]

    # Patrón para montos monetarios: 1.000,00 | 1000.00 | 1,000.00 | 4850
    _AMOUNT_PATTERN = re.compile(
        r"(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)"
    )

    @staticmethod
    def normalize_name(name: str) -> str:
        """
        Normaliza un nombre propio eliminando espacios extra y convirtiendo a title case.

        Maneja acentos y caracteres especiales del español correctamente.
        No altera el orden de las palabras (nombre, apellido paterno, materno).

        Args:
            name: Nombre completo tal como viene del formulario o documento.

        Returns:
            Nombre normalizado en title case con un solo espacio entre palabras.
        """
        if not name:
            return ""

        # Eliminar espacios múltiples y de extremos
        normalized = " ".join(name.strip().split())

        # Convertir a title case respetando acentos
        return normalized.title()

    @staticmethod
    def strip_accents(text: str) -> str:
        """
        Elimina las tildes/acentos de un texto para comparación flexible.

        Args:
            text: Texto con posibles caracteres acentuados.

        Returns:
            Texto sin acentos, en minúsculas.
        """
        normalized = unicodedata.normalize("NFD", text)
        without_accents = "".join(
            char for char in normalized
            if unicodedata.category(char) != "Mn"
        )
        return without_accents.lower()

    @classmethod
    def extract_salary_mentions(cls, text: str) -> list[dict[str, Any]]:
        """
        Busca y extrae todos los montos monetarios asociados a campos salariales.

        Busca las etiquetas conocidas de boletas bolivianas y extrae el monto
        numérico más cercano a la derecha o debajo de cada etiqueta.

        Args:
            text: Texto completo extraído del PDF de la boleta.

        Returns:
            Lista de dicts con estructura {"label": str, "amount": float}.
            La lista puede estar vacía si no se encuentran campos reconocibles.
        """
        results: list[dict[str, Any]] = []

        for label in cls._SALARY_LABELS:
            # Escapar el label para uso seguro en regex
            escaped_label = re.escape(label)

            # Buscar el label y capturar los siguientes 60 chars para extraer el monto
            pattern = re.compile(
                rf"{escaped_label}\s*[:\-]?\s*Bs\.?\s*(.{{0,60}})",
                re.IGNORECASE,
            )
            matches = pattern.findall(text)

            for match in matches:
                amounts = cls._AMOUNT_PATTERN.findall(match)
                if amounts:
                    raw_amount = amounts[0]
                    try:
                        # Normalizar formato: quitar separadores de miles y usar punto decimal
                        clean = raw_amount.replace(".", "").replace(",", ".")
                        amount = float(clean)
                        results.append({"label": label, "amount": amount})
                    except ValueError:
                        continue

        # Deduplicar por label (quedarse con la primera ocurrencia)
        seen: set[str] = set()
        unique_results: list[dict[str, Any]] = []
        for item in results:
            if item["label"] not in seen:
                seen.add(item["label"])
                unique_results.append(item)

        return unique_results

    @staticmethod
    def is_document_readable(text: str) -> bool:
        """
        Determina si el texto extraído del documento es suficientemente legible.

        Un documento se considera ilegible si:
        - El texto está vacío o es None
        - Tiene menos de 50 caracteres (insuficiente para extraer campos)
        - Es la cadena centinela "UNREADABLE_DOCUMENT"

        Args:
            text: Texto extraído del PDF.

        Returns:
            True si el documento parece legible, False en caso contrario.
        """
        if not text:
            return False
        if text.strip() == "UNREADABLE_DOCUMENT":
            return False
        if len(text.strip()) < 50:
            return False
        return True
