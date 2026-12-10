# Entrega final — Siniestros de tránsito en Arica y Parinacota (2020–2024)

Proyecto de curso de Minería de Datos (UTA). Esta carpeta reúne los tres entregables y el material para reproducirlos. Todo en español.

## Los tres entregables

| Entregable | Archivos | Qué contiene |
|---|---|---|
| Informe final | `informe_final.docx` · `informe_final.pdf` | Informe con estructura de artículo, 48 páginas, con las tablas y figuras de la experimentación. |
| Presentación | `presentacion_final.pptx` · `presentacion_final.pdf` | Versión de 7 diapositivas para una exposición de 5 minutos, con notas del orador. |
| Aplicación | `app/` | App Streamlit para público general: Inicio y seis preguntas, sin jerga técnica. Se ejecuta en local. |

La versión larga de la presentación, de 19 diapositivas, queda como respaldo para preguntas en `presentacion_extendida.pptx` y `presentacion_extendida.pdf`.

## Cómo ver cada entregable

### Informe

Abre `informe_final.pdf` o `informe_final.docx`. La fuente editable es `informe/informe.md`; el `.docx` se genera con Word usando `scripts/generar_informe.ps1`.

### Presentación

Abre `presentacion_final.pdf` o `presentacion_final.pptx`. La presentación incluye notas del orador con el guion y los tiempos. La versión larga está en `presentacion_extendida.*`.

### Aplicación

Desde esta carpeta:

```bash
uv run --no-project --python 3.12 --with-requirements app/requirements.txt python -m streamlit run app/Inicio.py
```

La app se abre en el navegador (por defecto, http://localhost:8501). Solo lee `app/datos_app/`, así que no necesita los datos crudos ni los procesados. Publicarla en Streamlit Community Cloud es opcional; el enunciado solo la exige funcionando y con una demostración en vivo.

## Qué contiene la carpeta

```text
entregable/
├── informe_final.docx / .pdf        informe para entregar
├── presentacion_final.pptx / .pdf   presentación de 5 minutos (7 diapositivas)
├── presentacion_extendida.pptx/.pdf respaldo de 19 diapositivas
├── app/                             aplicación Streamlit y sus datos agregados
├── informe/                         fuente del informe, figuras y plantilla UTA
├── notebooks/                       01 a 07, con sus salidas
├── resultados/                      tablas y modelo de los notebooks 04 a 07
├── experimentacion/                 código, resultados y REPORTE.md de la experimentación ampliada
├── scripts/                         descargas, exportación de la app y generación del informe
├── siniestros/                      paquete común: configuración, métricas, privacidad y reglas
├── tests/                           pruebas del proyecto y de la app
├── datos/                           diccionario y datos crudos/procesados (los CSV no se versionan)
└── requirements.txt                 dependencias de scripts, notebooks, pruebas y app
```

## Cómo reproducir

Desde esta carpeta, con [uv](https://docs.astral.sh/uv/) instalado. En Windows, el `python` del PATH es un alias de Microsoft Store: usa `uv`.

1. Descargar los datos crudos (si no están en `datos/crudos/`):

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

3. Actualizar los datos que lee la app (opcional; la copia incluida ya está generada):

```bash
uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/exportar_app.py
```

### Qué se versiona y qué no

- **Versionado:** el código, los notebooks con sus salidas, el informe, la presentación, `resultados/`, `app/datos_app/` (sin coordenadas por siniestro) y el snapshot de OpenStreetMap `datos/crudos/osm_arica_2026-11-13.json.gz`.
- **No versionado:** los CSV de `datos/crudos/` y de `datos/procesados/`, y las vistas nacionales de `experimentacion/datos/`. Pesan más de 100 MB y los procesados traen coordenadas, fecha, hora y datos del conductor de cada siniestro. Los crudos se descargan con los scripts y los procesados se regeneran con los notebooks 01 a 03.
- **Privacidad:** la app y los resultados publicados no incluyen coordenadas por siniestro ni identificadores individuales. Los porcentajes de gravedad solo se publican en grupos con 10 o más siniestros.

## Pruebas

Desde esta carpeta:

```bash
# Proyecto y app: 127 pruebas
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m pytest tests -q

# Experimentación ampliada: 216 pruebas (212 pasan y 4 se saltan si faltan las vistas nacionales)
uv run --no-project --python 3.12 --with-requirements experimentacion/requirements.txt python -m pytest experimentacion/tests -q
```

Las pruebas que leen `datos/procesados/` se saltan solas si faltan esos CSV.

## Fuentes y cita

| Fuente | Qué trae | Enlace |
|---|---|---|
| CONASET · Base de Siniestros 2020–2025 | Una fila por siniestro (registros OS2 de Carabineros) | [ArcGIS CONASET](https://services3.arcgis.com/vaJl1B5HEzZj7154/ArcGIS/rest/services) |
| CONASET · Base de Personas y Vehículos | Una fila por persona o vehículo involucrado | [ArcGIS CONASET](https://services3.arcgis.com/vaJl1B5HEzZj7154/ArcGIS/rest/services) |
| OpenStreetMap | Red vial, colegios y centros de salud de Arica (ODbL) | [openstreetmap.org](https://www.openstreetmap.org) |

Cita: «CONASET, Base de Siniestros y Base de Personas y Vehículos, a partir de registros de Carabineros (OS2), ArcGIS Hub, descarga del 10-11-2026. © OpenStreetMap contributors.»

Ámbito: Arica y Parinacota, 2020–2024; 2025 aparte. Partición: 80 % entrenamiento y 20 % prueba, estratificadas por año y gravedad; validación cruzada de 5 pliegues dentro del entrenamiento.

Repositorio: github.com/Cristhian-S1/mineria-siniestros-arica.
