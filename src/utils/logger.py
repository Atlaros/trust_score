"""
Configuración centralizada de logging con structlog para TrustScore.

Sigue las directrices de observabilidad de GEMINI.md:
- JSON estructurado en producción / formateado bonito en desarrollo.
- Prohibición de print() en código en producción.
"""

import logging
import os
import sys

import structlog

def setup_logging():
    """
    Configura structlog como el logger principal.
    Si estamos en desarrollo (por defecto), la salida es por consola formateada.
    Si está configurado ENVIRONMENT=production, será JSON puro.
    """
    env = os.getenv("ENVIRONMENT", "development")
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()

    # Prevenir configuración doble
    if structlog.is_configured():
        return

    # Nivel base logging estandar
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level, logging.INFO),
    )

    processors = [
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    if env == "production":
        # Formato JSON para Datadog/ELK/CloudWatch
        processors.append(structlog.processors.JSONRenderer())
    else:
        # Formato coloreado para consola de humanos
        processors.append(structlog.dev.ConsoleRenderer(colors=True))

    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

def get_logger(name: str | None = None) -> structlog.BoundLogger:
    """Obtiene una instancia de structlog configurada."""
    # Aseguramos de que el setup global esté hecho
    setup_logging()
    return structlog.get_logger(name)
