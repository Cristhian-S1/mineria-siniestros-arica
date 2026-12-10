# Siniestros de tránsito en Arica y Parinacota (2020-2024): fase 1

Esta entrega corresponde a la primera fase del proyecto: comprensión y preparación de los datos. Se integran tres fuentes públicas (siniestros y personas y vehículos de CONASET, y la red vial de OpenStreetMap) y se prepara una vista de los datos para cada técnica: clasificación, clustering y reglas de asociación.

## Contenido

| Archivo o carpeta | Qué contiene |
| :---- | :---- |
| `informe_fase1.docx` | Informe de la fase 1 |
| `presentacion_fase1.pptx` | Presentación de la fase 1 |
| `notebooks/` | Los tres notebooks del trabajo, que se ejecutan en orden |
| `datos/crudos/` | Datos tal como se descargaron (no se editan) |
| `datos/procesados/` | Datos que generan los notebooks |
| `datos/diccionario_datos.md` | Definición de cada columna de los datos procesados |
| `scripts/` | Scripts para volver a descargar los datos crudos |
| `notebooks/requirements.txt` | Versiones de las bibliotecas de Python |

Notebooks

1. `01_integracion.ipynb`: une siniestros, personas y OpenStreetMap, y crea la variable `grave`. Genera `base_integrada.csv` y `extra_2025_siniestros.csv`.  
2. `02_eda.ipynb`: análisis exploratorio. Genera `resumen_eda.csv` y las figuras del informe (en `informe/figuras/`, carpeta que se crea al ejecutarlo).  
3. `03_preprocesamiento.ipynb`: control de fuga, partición temporal (2020-2022 entrenamiento, 2023 validación, 2024 prueba) y una vista por técnica. Genera `vista_clasificacion.csv`, `vista_clustering.csv` y `transacciones_reglas.csv`.

Todas las cifras del informe salen de estos notebooks.

## Cómo reproducir

Se necesita Python 3.12. Los comandos se ejecutan desde esta carpeta.

Con [uv](https://docs.astral.sh/uv/):

```sh
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace notebooks/01_integracion.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace notebooks/02_eda.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace notebooks/03_preprocesamiento.ipynb
```

Con pip:

```sh
python -m venv .venv
.venv\Scripts\activate          # en Linux o macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m jupyter nbconvert --to notebook --execute --inplace notebooks/01_integracion.ipynb
python -m jupyter nbconvert --to notebook --execute --inplace notebooks/02_eda.ipynb
python -m jupyter nbconvert --to notebook --execute --inplace notebooks/03_preprocesamiento.ipynb
```

## Datos

Los datos crudos se incluyen para que los resultados se puedan repetir exactamente.

| Archivo | Fuente | Descarga |
| :---- | :---- | :---- |
| `siniestros_arica_2020_2025.csv` | CONASET, Base de siniestros | 22-10-2026 |
| `siniestros_nacional_2020_2025.csv` | CONASET, Base de siniestros (todo el país, solo como contexto) | 09-11-2026 |
| `personas_vehiculos_2020_2024.csv` | CONASET, Base de personas y vehículos | 10-11-2026 |
| `osm_arica_2026-11-13.json.gz` | OpenStreetMap, mediante Overpass API | 13-11-2026 |

Para volver a descargarlos:

```sh
python scripts/descargar_siniestros.py --out datos/crudos/siniestros_arica_2020_2025.csv
python scripts/descargar_siniestros.py --nacional --out datos/crudos/siniestros_nacional_2020_2025.csv
python scripts/descargar_siniestros.py --personas --nacional --out datos/crudos/personas_vehiculos_2020_2024.csv
python scripts/descargar_osm.py
```

OpenStreetMap cambia con el tiempo, así que una descarga nueva puede dar cifras algo distintas a las del informe.

## Fuentes y licencias

- CONASET, Base de Siniestros y Base de Personas y Vehículos, a partir de registros de Carabineros (OS2), ArcGIS Hub. Datos públicos, sin nombres ni RUT.  
- © OpenStreetMap contributors, bajo licencia ODbL.