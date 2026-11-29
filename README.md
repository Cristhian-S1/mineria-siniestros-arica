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
├── requirements.txt          dependencias de scripts y notebooks
├── datos/crudos/             descargas de CONASET y OSM (no editar)
├── datos/procesados/         salidas de los notebooks
├── entregable/               copia lista para entregar la fase 1 (se arma copiando; no se edita a mano)
├── scripts/                  descargar_siniestros.py, descargar_osm.py, generar_informe.ps1 (+ informe_cuerpo.py, informe_ensamblar.ps1)
├── siniestros/               paquete común: configuración, métricas y privacidad
├── tests/                    pruebas del paquete con pytest
├── notebooks/                01_integracion → 02_eda → 03_preprocesamiento
├── informe/                  informe.md (fuente), informe.docx (plantilla UTA: formato_informe.docx) y figuras/
├── docs/                     explicación simple: qué se hizo y por qué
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

2. Ejecutar los notebooks en orden:

```bash
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace notebooks/01_integracion.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace notebooks/02_eda.ipynb
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace notebooks/03_preprocesamiento.ipynb
```

Los CSV de `datos/` pesan más de 100 MB y no van a git: se regeneran con estos pasos.

## Pruebas

Desde esta carpeta, con las dependencias de `requirements.txt`:

```bash
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m pytest tests -q
```

Las pruebas cubren la configuración de rutas y grupos de variables, las métricas binarias, el bootstrap y la agregación en hexágonos.

## Informe, explicación y tareas

- [`informe/informe.md`](informe/informe.md): informe de la fase 1 en formato de informe UTA (portada, índices, capítulos I a X, sin anexos). El `.docx` se genera con `powershell -ExecutionPolicy Bypass -File scripts/generar_informe.ps1` (requiere Word).
- [`docs/`](docs/): explicación simple para humanos: qué se hizo y por qué.
- [`docs/diccionario_datos.md`](docs/diccionario_datos.md): definición de cada columna de la base integrada y de las vistas. Se mantiene a mano, no lo genera ningún notebook.
- Tareas con beads: `bd ready` (trabajo disponible) y `bd list`. Detalle en [`AGENTS.md`](AGENTS.md).
- Reglas de datos (fuga, sesgo de registro, direcciones): ver la skill `proyecto-siniestros`.
