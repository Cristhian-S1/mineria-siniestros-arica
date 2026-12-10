"""Configuración de pytest para la experimentación.

Agrega ``proyecto/`` (paquete ``siniestros``) y ``experimentacion/`` (paquete
``exp``) al ``sys.path``. Las pruebas que necesitan los crudos o la vista de
clasificación se saltan si esos archivos no existen, como en ``tests/``.
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

CARPETA_EXPERIMENTACION = Path(__file__).resolve().parent.parent
RAIZ_PROYECTO = CARPETA_EXPERIMENTACION.parent
for carpeta in (RAIZ_PROYECTO, CARPETA_EXPERIMENTACION):
    if str(carpeta) not in sys.path:
        sys.path.insert(0, str(carpeta))

from siniestros import config  # noqa: E402

CRUDOS = RAIZ_PROYECTO / "datos" / "crudos"
RUTA_SINIESTROS = CRUDOS / "siniestros_nacional_2020_2025.csv"
RUTA_PERSONAS = CRUDOS / "personas_vehiculos_2020_2024.csv"
RUTA_VISTA = config.PROCESADOS / "vista_clasificacion.csv"


def _exigir(ruta: Path, instruccion: str) -> Path:
    """Devuelve ``ruta`` o salta la prueba si el archivo no existe."""
    if not ruta.exists():
        pytest.skip(f"falta {ruta.name}: {instruccion}")
    return ruta


@pytest.fixture(scope="session")
def vista_arica() -> pd.DataFrame:
    """Vista de clasificación de Arica que generan los notebooks 01 a 03."""
    ruta = _exigir(RUTA_VISTA, "ejecuta los notebooks 01 a 03")
    return pd.read_csv(ruta, encoding="utf-8-sig")


@pytest.fixture(scope="session")
def base_nacional() -> pd.DataFrame:
    """Base nacional 2020-2024 construida una sola vez por sesión."""
    from exp.base_nacional import construir_base_nacional

    instruccion = "ejecuta scripts/descargar_siniestros.py"
    ruta_siniestros = _exigir(RUTA_SINIESTROS, instruccion)
    ruta_personas = _exigir(RUTA_PERSONAS, instruccion)
    return construir_base_nacional(ruta_siniestros, ruta_personas)


@pytest.fixture(scope="session")
def base_con_particion(base_nacional, vista_arica) -> pd.DataFrame:
    """Base nacional con la columna ``particion`` asignada."""
    from exp.base_nacional import asignar_particion

    particion_arica = vista_arica.set_index("id_siniestro")["particion"]
    base = base_nacional.copy()
    base["particion"] = asignar_particion(base, particion_arica)
    return base


@pytest.fixture(scope="session")
def ruta_personas() -> Path:
    """Ruta del crudo de personas y vehículos, o salta la prueba."""
    return _exigir(RUTA_PERSONAS, "ejecuta scripts/descargar_siniestros.py")
