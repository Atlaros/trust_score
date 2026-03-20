"""
Configuración de pytest para TrustScore.
Agrega la raíz del proyecto al PYTHONPATH para que los imports `from src.*` funcionen.
"""

import sys
from pathlib import Path

# Agregar la raíz del proyecto al path para que pytest encuentre el paquete src
sys.path.insert(0, str(Path(__file__).parent))
