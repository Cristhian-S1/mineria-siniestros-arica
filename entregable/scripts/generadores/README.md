# Generadores de notebooks

Scripts de Python que arman los notebooks 04, 05 y 06 con `nbformat` (código y texto por separado). Sirven para corregir el texto o el código sin editar el JSON a mano. Producen notebooks **sin salidas**: hay que ejecutarlos después con `nbconvert` (ver `README.md` de `proyecto/`).

| Notebook | Generador | Código y texto |
|---|---|---|
| `04_clasificacion.ipynb` | `construir_04_clasificacion.py` | `textos_04_clasificacion.py` |
| `05_clustering.ipynb` | `construir_05.py` | `codigo_05.py`, `textos_05.py` |
| `06_reglas.ipynb` | `construir_06_reglas.py` | `nuevas_celdas_06.py`, `textos_06.py` (escribe `textos_06.json`) |

Desde `proyecto/`:

```bash
uv run --no-project --python 3.12 --with-requirements requirements.txt --with black python scripts/generadores/construir_04_clasificacion.py
uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/generadores/construir_05.py
uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/generadores/construir_06_reglas.py
```

**Cuidado:** sobrescriben `notebooks/0N_*.ipynb` y borran sus salidas. El 04 acepta `--texto`, que reemplaza solo el markdown de un notebook ya ejecutado y comprueba que el código no cambió. El 04 usa `black`, que no está en `requirements.txt`.

Rutas: `construir_04` usa rutas relativas a `proyecto/` (hay que lanzarlo desde ahí); `construir_05` y `construir_06` calculan `proyecto/` desde su propia ubicación. Se comprobó que los tres reproducen las celdas de código y de texto de los notebooks actuales (27, 29 y 30 celdas). Los generadores de los notebooks 01 a 03 y 07 no existen: se editaron directamente.
