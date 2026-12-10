"""Tabla única de experimentos (sección 5 del diseño)."""

from pathlib import Path

import pandas as pd

CARPETA_EXPERIMENTACION = Path(__file__).resolve().parent.parent
REGISTRO = CARPETA_EXPERIMENTACION / "resultados" / "registro_experimentos.csv"

COLUMNAS_REGISTRO = (
    "id",
    "etapa",
    "ronda",
    "vista",
    "fuentes",
    "datos",
    "algoritmo",
    "tratamiento",
    "metrica",
    "valor_cv",
    "sd_cv",
    "segundos",
    "nota",
)


def registrar(fila: dict, ruta: Path = REGISTRO) -> None:
    """Agrega una fila al registro de experimentos.

    La fila debe traer exactamente las columnas de ``COLUMNAS_REGISTRO``; si
    falta o sobra alguna, lanza ``ValueError``. El archivo se crea con
    encabezado (``utf-8-sig``) la primera vez.
    """
    faltan = [columna for columna in COLUMNAS_REGISTRO if columna not in fila]
    sobran = [columna for columna in fila if columna not in COLUMNAS_REGISTRO]
    if faltan or sobran:
        raise ValueError(f"fila del registro: faltan {faltan}, sobran {sobran}")

    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tabla = pd.DataFrame([fila], columns=list(COLUMNAS_REGISTRO))
    if ruta.exists():
        # Sin BOM al agregar: el archivo ya lo trae desde su creación.
        tabla.to_csv(ruta, mode="a", header=False, index=False, encoding="utf-8")
    else:
        tabla.to_csv(ruta, index=False, encoding="utf-8-sig")
