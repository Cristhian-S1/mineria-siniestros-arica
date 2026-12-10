"""Corre la ronda 1 de clasificación (C01 a C40) y guarda las predicciones.

Desde ``proyecto/``::

    uv run --no-project --python 3.12 --with-requirements \
        experimentacion/requirements.txt python experimentacion/scripts/e02_ronda1.py

Sin argumentos corre todos los pendientes; con ids (``C01 C02``) solo esos. Es
reanudable: los ids que ya tienen ``resultados/e02_oof/<id>.npy`` se saltan.
El notebook ``e02a_clasificacion_ronda1.ipynb`` lee lo que deja este script.
"""

import sys
from pathlib import Path

CARPETA_EXPERIMENTACION = Path(__file__).resolve().parent.parent
for carpeta in (CARPETA_EXPERIMENTACION.parent, CARPETA_EXPERIMENTACION):
    if str(carpeta) not in sys.path:
        sys.path.insert(0, str(carpeta))

from exp.ronda1 import correr  # noqa: E402

if __name__ == "__main__":
    correr(sys.argv[1:] or None)
