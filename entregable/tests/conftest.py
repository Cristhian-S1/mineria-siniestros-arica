"""Configuración de pytest para el proyecto.

Agrega la carpeta ``proyecto/`` al ``sys.path`` para poder importar el paquete
``siniestros`` sin instalarlo.
"""

import sys
from pathlib import Path

import pytest

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from siniestros import config  # noqa: E402


@pytest.fixture
def ruta_procesada():
    """Devuelve la ruta de un archivo de ``datos/procesados/`` o salta la prueba.

    ``datos/procesados/*.csv`` no se versiona (ver ``.gitignore``): en un clon
    nuevo no existe hasta ejecutar los notebooks 01 a 03.
    """

    def obtener(nombre):
        ruta = config.PROCESADOS / nombre
        if not ruta.exists():
            pytest.skip(
                f"falta datos/procesados/{nombre}: ejecuta los notebooks 01 a 03"
            )
        return ruta

    return obtener
