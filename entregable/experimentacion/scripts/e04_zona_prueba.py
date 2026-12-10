"""Conteo descriptivo de la zona en la prueba para la simetría con vulnerable.

Mirada descriptiva a la prueba de Arica, posterior a congelar los finalistas
(autorizada por el controlador): cuenta cuántas de las filas de prueba con
``simetria=multiple_con_vulnerable`` son urbanas y cuántas rurales, para explicar
por qué esa regla y ``simetria=multiple_con_vulnerable + zona=URBANA`` cubren el
mismo grupo en la prueba. No calcula gravedad ni métricas y no toca
``finalistas.json``. Guarda ``resultados/e04_zona_prueba.csv``.

Uso, desde ``proyecto/``::

    uv run --no-project --python 3.12 --with-requirements \
        experimentacion/requirements.txt python \
        experimentacion/scripts/e04_zona_prueba.py
"""

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
for carpeta in (RAIZ, RAIZ / "experimentacion"):
    if str(carpeta) not in sys.path:
        sys.path.insert(0, str(carpeta))

from exp import reglas_exp as rx  # noqa: E402

SIMETRIA = "simetria=multiple_con_vulnerable"


def main() -> None:
    datos = rx._leer_arica()
    prueba = datos[datos["particion"] == "prueba"]
    items = prueba["items_composicion"].str.split(";").map(set)
    simetria = items.map(lambda conjunto: SIMETRIA in conjunto)
    urbana = items.map(lambda conjunto: "zona=URBANA" in conjunto)
    rural = items.map(lambda conjunto: "zona=RURAL" in conjunto)
    filas = [
        ("Prueba (descriptivo): " + SIMETRIA, int(simetria.sum())),
        ("Prueba (descriptivo): ... y zona=URBANA", int((simetria & urbana).sum())),
        ("Prueba (descriptivo): ... y zona=RURAL", int((simetria & rural).sum())),
        (
            "Prueba (descriptivo): ... sin zona",
            int((simetria & ~urbana & ~rural).sum()),
        ),
        ("Prueba (descriptivo): siniestros de prueba", int(len(prueba))),
        (
            "Prueba (descriptivo): rurales en toda la prueba",
            int(rural.sum()),
        ),
    ]
    tabla = pd.DataFrame(filas, columns=["comprobacion", "valor"])
    tabla.to_csv(
        RAIZ / "experimentacion" / "resultados" / "e04_zona_prueba.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(tabla.to_string(index=False))


if __name__ == "__main__":
    main()
