"""Arma notebooks/05_clustering.ipynb a partir de codigo_05.py y textos_05.py.

Uso, desde proyecto/: python scripts/generadores/construir_05.py [salida.ipynb]
"""
import sys
from pathlib import Path

import nbformat

sys.path.insert(0, str(Path(__file__).parent))
from codigo_05 import CODIGO
from textos_05 import TEXTOS

assert len(TEXTOS) == len(CODIGO) + 1, (len(TEXTOS), len(CODIGO))
celdas = []
for i, texto in enumerate(TEXTOS):
    celdas.append(nbformat.v4.new_markdown_cell(texto.strip()))
    if i < len(CODIGO):
        celdas.append(nbformat.v4.new_code_cell(CODIGO[i].strip()))
nb = nbformat.v4.new_notebook(cells=celdas)
nb.metadata["kernelspec"] = {
    "display_name": "Python 3",
    "language": "python",
    "name": "python3",
}
nb.metadata["language_info"] = {"name": "python"}
destino = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else Path(__file__).resolve().parents[2] / "notebooks" / "05_clustering.ipynb"
)
nbformat.write(nb, destino)
print("celdas:", len(celdas))
