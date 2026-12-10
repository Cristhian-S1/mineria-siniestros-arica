# Siniestros de tránsito en Arica y Parinacota (2020-2024): entrega final

Proyecto de curso de Minería de Datos (Universidad de Tarapacá). Autores: Cristhian Sánchez, Joshua Jara y Fabian Quezada.

El proyecto identifica los factores asociados a la gravedad de 6.129 siniestros de tránsito registrados en Arica y Parinacota entre 2020 y 2024. Integra la base de siniestros y la de personas y vehículos de CONASET con la red vial de OpenStreetMap, y aplica clasificación, clustering y reglas de asociación. Los resultados se publican en una aplicación Streamlit.

- **App:** se ejecuta en local (`streamlit run app/Inicio.py`); publicarla es opcional.
- **Repositorio:** github.com/Cristhian-S1/mineria-siniestros-arica.

## Contenido

| Archivo o carpeta | Qué contiene |
| :---- | :---- |
| `informe_final.docx`, `informe_final.pdf` | Informe final con estructura de artículo |
| `presentacion_final.pptx`, `presentacion_final.pdf` | Presentación final, con la demostración de la app |
| `notebooks/` | Los siete notebooks del trabajo, que se ejecutan en orden |
| `siniestros/` | Paquete común: rutas, grupos de variables, métricas, privacidad y reglas |
| `app/` | Código de la aplicación Streamlit; `app/datos_app/` tiene los únicos datos que lee |
| `scripts/` | Descarga de los datos crudos, exportación de datos para la app y generación del informe |
| `tests/` | Pruebas con pytest del paquete, de los resultados y de la app |
| `datos/crudos/` | Datos tal como se descargaron (no se editan) |
| `datos/procesados/` | Datos que generan los notebooks 01 a 03 |
| `datos/diccionario_datos.md` | Definición de cada columna de los datos procesados |
| `resultados/` | Tablas de resultados de los notebooks 04 a 07 y el modelo entrenado (`clasificacion/modelo_final.joblib`) |
| `informe/` | Fuente del informe (`informe.md`), plantilla UTA (`formato_informe.docx`) y `figuras/` (24 figuras: la 1 a la 21 las generan los notebooks y la 22 a la 24 vienen de `experimentacion/figuras/`). `scripts/generar_informe.ps1` arma el `.docx` desde aquí (requiere Word) |
| `experimentacion/` | Experimentación ampliada (92 experimentos de clasificación, clustering y reglas, con datos de Arica y del país): código, notebooks `e01` a `e05`, resultados, figuras, pruebas y `REPORTE.md`. No incluye `experimentacion/datos/` (vistas nacionales con coordenadas por siniestro), que se regenera con `e01`; ver `experimentacion/README.md` |
| `requirements.txt` | Versiones de las bibliotecas de Python |

## Notebooks

1. `01_integracion.ipynb`: une siniestros, personas y OpenStreetMap, y crea la variable `grave`. Genera `base_integrada.csv` y `extra_2025_siniestros.csv`.
2. `02_eda.ipynb`: análisis exploratorio. Genera `resumen_eda.csv` y las figuras 1 a 9.
3. `03_preprocesamiento.ipynb`: control de fuga, partición estratificada (80 % entrenamiento y 20 % prueba) y una vista por técnica. Genera `vista_clasificacion.csv`, `vista_clustering.csv` y `transacciones_reglas.csv`.
4. `04_clasificacion.ipynb`: compara cinco clasificadores y el aporte de cada fuente (RQ1). Genera `resultados/clasificacion/`, con `modelo_final.joblib`, y las figuras 10 a 13.
5. `05_clustering.ipynb`: k-means, DBSCAN y HDBSCAN (RQ2). Genera `resultados/clustering/` y las figuras 14 a 17.
6. `06_reglas.ipynb`: reglas de asociación hacia `grave = 1` con FP-Growth (RQ3). Genera `resultados/reglas/` y las figuras 18 y 19.
7. `07_contexto_nacional.ipynb`: compara Arica con el Norte, el Centro-Sur y el país. Genera `resultados/contexto/` y las figuras 20 y 21.

Los notebooks generan las figuras 1 a 21 del informe; las figuras 22 a 24 (comparativo de clasificación, descomposición de la brecha con el país y horarios) vienen de la experimentación ampliada, en `experimentacion/`. Las cifras del informe salen de estos notebooks y de los resultados de `experimentacion/`. Toda operación aleatoria usa la semilla 42.

## Cómo reproducir

Se necesita Python 3.12. Los comandos se ejecutan desde esta carpeta.

Con [uv](https://docs.astral.sh/uv/) (en Windows, el `python` del PATH suele ser un alias de Microsoft Store, así que conviene usar `uv`):

```sh
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/01_integracion.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/02_eda.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/03_preprocesamiento.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/04_clasificacion.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/05_clustering.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/06_reglas.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/07_contexto_nacional.ipynb
```

Con pip:

```sh
python -m venv .venv
.venv\Scripts\activate          # en Linux o macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/01_integracion.ipynb
# ... y así con los notebooks 02 a 07, en orden
```

El notebook 04 es el más lento (unos 15 minutos en un portátil sin GPU, por la búsqueda de hiperparámetros); los demás tardan entre segundos y pocos minutos.

Después de volver a ejecutar los notebooks, los datos de la app se actualizan con:

```sh
uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/exportar_app.py
```

## Pruebas

```sh
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m pytest tests -q
```

Las pruebas cubren la configuración de rutas y grupos de variables, las métricas, el bootstrap, la agregación en hexágonos, las reglas, los archivos de resultados de los notebooks 04, 05 y 07, y que la app no publique coordenadas ni identificadores.

## Cómo ejecutar la aplicación

Desde esta carpeta:

```sh
uv run --no-project --python 3.12 --with-requirements app/requirements.txt python -m streamlit run app/Inicio.py
```

o, con el entorno de pip activado, `streamlit run app/Inicio.py`. La app se abre en el navegador (por defecto en `http://localhost:8501`). Tiene ocho páginas: Inicio, Exploración, Clasificación, Clustering, Reglas y Conclusiones, más dos de la experimentación ampliada: la 6, «Gravedad por tipo, zona y horario», y la 7, «Arica y Parinacota frente al país», que leen las tablas de `app/datos_app/nacional/`. No entrena modelos ni lee los datos crudos: solo lee `app/datos_app/`.

**Publicación:** opcional; la app se presenta en local. Las instrucciones para publicarla en Streamlit Community Cloud están en `app/README.md`.

## Datos

Los datos crudos se incluyen en esta entrega para que los resultados se puedan repetir exactamente. Los CSV de `datos/crudos/` pesan más de 100 MB y no van al repositorio de git (están en `.gitignore`); se entregan junto a esta carpeta. Los CSV de `datos/procesados/` tampoco van a git, porque traen coordenadas por siniestro: se regeneran con los notebooks 01 a 03 (ver arriba).

| Archivo | Fuente | Descarga |
| :---- | :---- | :---- |
| `siniestros_arica_2020_2025.csv` | CONASET, Base de siniestros | 22-10-2026 |
| `siniestros_nacional_2020_2025.csv` | CONASET, Base de siniestros (todo el país, para el contexto nacional) | 09-11-2026 |
| `personas_vehiculos_2020_2024.csv` | CONASET, Base de personas y vehículos | 10-11-2026 |
| `osm_arica_2026-11-13.json.gz` | OpenStreetMap, mediante Overpass API | 13-11-2026 |

Para volver a descargarlos:

```sh
uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/descargar_siniestros.py --out datos/crudos/siniestros_arica_2020_2025.csv
uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/descargar_siniestros.py --nacional --out datos/crudos/siniestros_nacional_2020_2025.csv
uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/descargar_siniestros.py --personas --nacional --out datos/crudos/personas_vehiculos_2020_2024.csv
uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/descargar_osm.py
```

CONASET y OpenStreetMap cambian con el tiempo, así que una descarga nueva puede dar cifras algo distintas a las del informe.

## Fuentes y licencias

- CONASET, Base de Siniestros y Base de Personas y Vehículos, a partir de registros de Carabineros (OS2), ArcGIS Hub. Datos públicos, sin nombres ni RUT.
- © OpenStreetMap contributors, bajo licencia ODbL.
- Los mapas no muestran ubicaciones exactas: agregan los siniestros en hexágonos de 250 m y solo muestran los que tienen 2 o más.
