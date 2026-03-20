"""
Configuración central para TrustScore.
Carga variables de entorno y configura el LLM con fallback.
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

# --- Logger ---
logger = logging.getLogger(__name__)

# --- API Keys ---
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# --- Paths ---
PROJECT_ROOT = Path(__file__).parent.parent  # trust_score/
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = DATA_DIR / "models"
PROMPTS_DIR = Path(__file__).parent / "agents" / "prompts"
DB_PATH = DATA_DIR / "trust_score.db"         # Base de datos compartida CLI + API

# --- LLM Config ---
GEMINI_MODEL = "gemini-2.0-flash"      # Modelo primario
GROQ_MODEL = "llama-3.3-70b-versatile"  # Modelo de fallback
LLM_TEMPERATURE = 0.0  # Determinístico para validación


def get_llm():
    """
    Retorna instancia configurada del LLM con fallback automático en tiempo de invocación.

    Usa LangChain `with_fallbacks()` para encadenar Gemini → Groq, de modo que
    cualquier error en runtime (quota 429, timeout, etc.) automáticamente dispara
    el fallback sin necesidad de manejo manual en cada nodo.

    Orden de prioridad:
    1. Gemini 2.0 Flash (si GOOGLE_API_KEY está disponible)
    2. Groq/Llama3.3 (fallback runtime si Gemini falla)

    Returns:
        Instancia del LLM configurado (con fallback encadenado si aplica).

    Raises:
        ValueError: Si ninguna API key está configurada.
    """
    primary_llm = None
    fallback_llm = None

    # 1. Construir LLM primario: Gemini
    if GOOGLE_API_KEY:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            primary_llm = ChatGoogleGenerativeAI(
                model=GEMINI_MODEL,
                temperature=LLM_TEMPERATURE,
                google_api_key=GOOGLE_API_KEY,
            )
            logger.info(f"✓ LLM primario configurado: Gemini ({GEMINI_MODEL})")
        except Exception as e:
            logger.warning(f"⚠ No se pudo inicializar Gemini: {e}")

    # 2. Construir LLM de fallback: Groq
    if GROQ_API_KEY:
        try:
            from langchain_groq import ChatGroq
            fallback_llm = ChatGroq(
                model=GROQ_MODEL,
                temperature=LLM_TEMPERATURE,
                api_key=GROQ_API_KEY,
            )
            logger.info(f"✓ LLM fallback configurado: Groq ({GROQ_MODEL})")
        except Exception as e:
            logger.warning(f"⚠ No se pudo inicializar Groq: {e}")

    # 3. Encadenar con with_fallbacks() para cobertura en tiempo de invocación
    if primary_llm and fallback_llm:
        # Gemini → Groq: si Gemini lanza cualquier excepción en .invoke(), usa Groq
        logger.info("✓ Fallback en runtime activo: Gemini → Groq")
        return primary_llm.with_fallbacks([fallback_llm])
    elif primary_llm:
        logger.warning("⚠ Solo Gemini disponible (sin fallback)")
        return primary_llm
    elif fallback_llm:
        logger.info("✓ Usando solo Groq (sin Gemini configurado)")
        return fallback_llm
    else:
        raise ValueError(
            "No hay API keys configuradas. "
            "Configura GOOGLE_API_KEY o GROQ_API_KEY en .env"
        )

