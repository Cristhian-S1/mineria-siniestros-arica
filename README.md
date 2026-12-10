# Siniestros de tránsito en Arica y Parinacota (2020–2024)

Proyecto de curso de Minería de Datos (UTA). Busca los factores asociados a la gravedad de los siniestros y de sus víctimas, con clasificación, clustering y reglas de asociación. Todo en español.

## Fuentes

| Fuente | Qué trae | Enlace |
|---|---|---|
| CONASET · Base de Siniestros 2020–2025 | Una fila por siniestro (registros OS2 de Carabineros) | [ArcGIS CONASET](https://services3.arcgis.com/vaJl1B5HEzZj7154/ArcGIS/rest/services) |
| CONASET · Base de Personas y Vehículos | Una fila por persona o vehículo involucrado | [ArcGIS CONASET](https://services3.arcgis.com/vaJl1B5HEzZj7154/ArcGIS/rest/services) |
| OpenStreetMap | Red vial, colegios y centros de salud de Arica (ODbL) | [openstreetmap.org](https://www.openstreetmap.org) |

Ámbito: Arica y Parinacota, 2020–2024; 2025 aparte. Partición: 80 % entrenamiento y 20 % prueba, estratificadas por año y gravedad; validación cruzada de 5 pliegues dentro del entrenamiento.

Cita: "CONASET, Base de Siniestros y Base de Personas y Vehículos, a partir de registros de Carabineros (OS2), ArcGIS Hub, descarga del 10-11-2026. © OpenStreetMap contributors."

## Estructura

```text
proyecto/
├── README.md                 cómo reproducir y estructura
├── proyecto_de_curso_miner_a_de_datos.md   enunciado (no editar)
├── requirements.txt          dependencias de scripts, notebooks, pruebas y app
├── datos/crudos/             descargas de CONASET y OSM (no editar)
├── datos/procesados/         salidas de los notebooks 01 a 03
├── notebooks/                01_integracion → 02_eda → 03_preprocesamiento → 04_clasificacion
│                             → 05_clustering → 06_reglas → 07_contexto_nacional
├── resultados/               tablas de los notebooks 04 a 07 (clasificacion/, clustering/, reglas/, contexto/)
│                             y el modelo entrenado clasificacion/modelo_final.joblib
├── siniestros/               paquete común: configuración, métricas, privacidad y reglas
├── tests/                    pruebas con pytest del paquete, de los resultados y de la app
├── app/                      aplicación Streamlit (Inicio.py, pages/, comun.py y datos_app/)
├── .streamlit/               tema de Streamlit (copia de app/.streamlit/; Community Cloud lo lee desde la raíz)
├── scripts/                  descargar_siniestros.py, descargar_osm.py, exportar_app.py, generar_informe.ps1 (+ informe_cuerpo.py, informe_ensamblar.ps1),
│                             construir_presentacion.js (pptxgenjs) y generadores/ de los notebooks 04 a 06 (ver scripts/README.md)
├── informe/                  informe.md (fuente), informe.docx e informe.pdf (plantilla UTA: formato_informe.docx) y figuras/
├── presentacion/             presentacion_final.pptx y .pdf (7 diapositivas), presentacion_extendida.pptx y .pdf
│                             (19 diapositivas, respaldo), capturas_app/ y la presentación de la fase 1
├── docs/                     explicación simple: qué se hizo y por qué
├── entregable_fase1/         copia entregada en la fase 1 (no se edita a mano)
├── entregable/               entrega final: informe, presentación, app, notebooks,
│                             código, datos, resultados y README propio
├── referencias/              comparacion_datasets_conaset.docx (referencia técnica)
└── .beads/                   tareas (bd)
```

## Cómo reproducir

Desde esta carpeta, con [uv](https://docs.astral.sh/uv/) instalado. En Windows, el `python` del PATH es un alias de Microsoft Store: usa `uv`.

1. Descargar los datos crudos:

```bash
uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/descargar_siniestros.py
uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/descargar_osm.py
```

2. Ejecutar los notebooks en orden (el 04 tarda unos 15 minutos):

```bash
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/01_integracion.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/02_eda.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/03_preprocesamiento.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/04_clasificacion.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/05_clustering.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/06_reglas.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/07_contexto_nacional.ipynb
```

3. Actualizar los datos que lee la app:

```bash
uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/exportar_app.py
```

### Qué está versionado y qué no

- **Versionado:** el código, los notebooks (con sus salidas), el informe, la presentación, `resultados/`, `app/datos_app/` (sin coordenadas por siniestro) y el snapshot de OpenStreetMap `datos/crudos/osm_arica_<fecha>.json.gz`.
- **No versionado:** ningún CSV de `datos/crudos/` ni de `datos/procesados/`, ni de `entregable_fase1/datos/` ni de `entregable/datos/`. Los crudos pesan más de 100 MB. Los procesados traen coordenadas, fecha, hora y datos del conductor de cada siniestro, y el proyecto se comprometió a no publicar siniestros individuales. Están en `.gitignore`.
- **Cómo regenerarlos:** con los pasos 1 y 2 de arriba. Los scripts de descarga (`scripts/descargar_siniestros.py` y `scripts/descargar_osm.py`) crean los crudos, y los notebooks 01 a 03 crean los CSV de `datos/procesados/`. Los notebooks 04 a 07 y los pasos siguientes necesitan esos CSV.
- **Pruebas en un clon nuevo:** las que leen `datos/procesados/` se saltan solas si faltan los CSV. Regenera los datos para correrlas todas.

## Pruebas

Desde esta carpeta, con las dependencias de `requirements.txt`:

```bash
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m pytest tests -q
```

Las pruebas cubren la configuración de rutas y grupos de variables, las métricas binarias, el bootstrap, la agregación en hexágonos, las reglas, los archivos de resultados de los notebooks 04, 05 y 07, y que la app no publique coordenadas ni identificadores.

## Aplicación

Desde esta carpeta:

```bash
uv run --no-project --python 3.12 --with-requirements app/requirements.txt python -m streamlit run app/Inicio.py
```

o, con un entorno que tenga las dependencias instaladas, `streamlit run app/Inicio.py`. La app está pensada para vecinos, conductores y peatones y tiene siete páginas: Inicio y seis preguntas (tipos de siniestro, cuándo, dónde, combinaciones, si se pueden anticipar, y Arica frente al resto de Chile). Solo lee `app/datos_app/`. Se presenta en local; publicarla es opcional. Detalle y pasos: [`app/README.md`](app/README.md).

- **App:** se ejecuta en local (`streamlit run app/Inicio.py`); publicarla es opcional.
- **`local/`:** visor aparte con los puntos exactos, solo para análisis privado; no se publica ni se integra a la app ([`local/README.md`](local/README.md)).
- **Repositorio:** github.com/Cristhian-S1/mineria-siniestros-arica.

## Informe, explicación y tareas

- [`informe/informe.md`](informe/informe.md): informe final con estructura de artículo (resumen, capítulos I a VIII y referencias). El `.docx` se genera con `powershell -ExecutionPolicy Bypass -File scripts/generar_informe.ps1` (requiere Word). El informe de la fase 1 está en `entregable_fase1/informe_fase1.docx`.
- [`presentacion/presentacion_final.pptx`](presentacion/presentacion_final.pptx): presentación final de 7 diapositivas para 5 minutos, con su PDF y las capturas de la app en `presentacion/capturas_app/`. La versión larga de 19 diapositivas queda como respaldo en `presentacion/presentacion_extendida.pptx`; esa versión se regenera con `scripts/construir_presentacion.js` (pasos en [`scripts/README.md`](scripts/README.md)).
- [`entregable/`](entregable/README.md): copia para la entrega final, con su propio README para reproducir todo de punta a punta.
- [`docs/`](docs/): explicación simple para humanos: qué se hizo y por qué.
- [`docs/diccionario_datos.md`](docs/diccionario_datos.md): definición de cada columna de la base integrada y de las vistas. Se mantiene a mano, no lo genera ningún notebook.
- Tareas con beads: `bd ready` (trabajo disponible) y `bd list`. Detalle en [`AGENTS.md`](AGENTS.md).
- Reglas de datos (fuga, sesgo de registro, direcciones): ver la skill `proyecto-siniestros`.
