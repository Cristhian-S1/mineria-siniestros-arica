"""Corre la ronda 2 de clasificación y guarda las predicciones fuera de pliegue.

Desde ``proyecto/``::

    uv run --no-project --python 3.12 --with-requirements \
        experimentacion/requirements.txt python experimentacion/scripts/e02_ronda2.py

Sin argumentos corre los 10 candidatos pendientes (``exp.ronda2.ORDEN``), la
comprobación temporal del modelo actual y la sensibilidad del mejor nacional;
con ids (``R2_C03 R2_C24``) solo esos. Es reanudable: lo que ya tiene
``resultados/e02b_oof/<id>.npy`` se salta, y la búsqueda nacional guarda su
avance tras cada combinación.

Solo usa el entrenamiento: nunca llama a ``abrir_prueba``. El notebook
``e02b_clasificacion_ronda2.ipynb`` lee lo que deja este script, fija los
finalistas y abre la prueba una sola vez.
"""

import sys
from pathlib import Path

CARPETA_EXPERIMENTACION = Path(__file__).resolve().parent.parent
for carpeta in (CARPETA_EXPERIMENTACION.parent, CARPETA_EXPERIMENTACION):
    if str(carpeta) not in sys.path:
        sys.path.insert(0, str(carpeta))

from exp.ronda2 import correr  # noqa: E402

if __name__ == "__main__":
    correr(sys.argv[1:] or None)
