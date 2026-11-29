"""Configuración de pytest para el proyecto.

Agrega la carpeta ``proyecto/`` al ``sys.path`` para poder importar el paquete
``siniestros`` sin instalarlo.
"""

import sys
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))
