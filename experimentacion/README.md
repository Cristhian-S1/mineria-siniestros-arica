# Experimentación

Etapa de experimentación del proyecto de siniestros de tránsito. Prueba
alternativas a las decisiones de la etapa anterior (clasificación, clustering y
reglas) con datos de Arica y Parinacota y del país, bajo un protocolo fijo para
no inflar las métricas. El diseño está en
`docs/superpowers/specs/2026-11-29-experimentacion-design.md`.

## Cómo reproducir

Desde `proyecto/`, con los crudos de `datos/crudos/` descargados y los notebooks
01 a 03 ya ejecutados (generan `datos/procesados/vista_clasificacion.csv`):

```
uv run --no-project --python 3.12 --with-requirements experimentacion/requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 experimentacion/notebooks/e01_base_nacional.ipynb
```

Pruebas:

```
uv run --no-project --python 3.12 --with-requirements experimentacion/requirements.txt python -m pytest experimentacion/tests -q
```

El `python` del PATH es el alias de la Microsoft Store; usa siempre `uv`.
`experimentacion/requirements.txt` repite las versiones de `requirements.txt` y
agrega las librerías de esta etapa con versión exacta.

## Estructura

| Carpeta o archivo | Contenido |
|---|---|
| `exp/base_nacional.py` | `construir_base_nacional`, `asignar_particion` y `auditar_coordenadas`. |
| `exp/vistas.py` | `VISTAS`: nombre de la vista → variables. `VISTAS_NACIONALES`: las que se arman sin OpenStreetMap. |
| `exp/protocolo.py` | `cv_arica`, `validacion_temporal`, `bootstrap_pareado`, `precision_a_recall`, `metricas_subgrupo` y el candado `abrir_prueba`. |
| `exp/registro.py` | `registrar`: agrega una fila a `resultados/registro_experimentos.csv`. |
| `notebooks/e01_base_nacional.ipynb` | Construye la base nacional, audita coordenadas y cobertura, y asigna la partición. |
| `datos/` | Vistas generadas, con coordenadas por siniestro. **Fuera de git.** |
| `resultados/` | Registro de experimentos, finalistas y tablas agregadas (sin coordenadas). |
| `tests/` | Pruebas de la base, las vistas y el protocolo. |

## Base nacional

`datos/base_nacional.csv` tiene una fila por siniestro 2020-2024 del país
(367.527). Repite las reglas de los notebooks 01 y 03: las filas de Arica
reproducen `vista_clasificacion.csv` en todas las columnas que no dependen de
OpenStreetMap. Los cambios respecto de Arica son:

- `region` y `comuna` reemplazan a `comuna_grupo`.
- Tipo, causa y ubicación se agrupan con el vocabulario de Arica, y el detalle
  sin agrupar queda en `tipo_detalle`, `causa_detalle` y `ubicacion_detalle`.
- Variables nuevas de composición, calculadas solo con las filas de conductor:
  `n_vehiculos`, `hay_pesado`, `hay_bus`, `hay_moto`, `hay_bici`,
  `servicio_grupo`, `edad_conductor_min`, `edad_conductor_max` y
  `n_conductores_hombres`.
- Columna `particion`: Arica conserva la suya y el resto del país se parte
  80/20, estratificado por año × grave (semilla 42).

## Protocolo

- La selección se hace con validación cruzada de 5 pliegues sobre el
  entrenamiento de Arica (`cv_arica`). Los datos nacionales se agregan solo al
  lado de ajuste de cada pliegue.
- La comprobación temporal entrena con 2020-2023 y valida con 2024, dentro del
  entrenamiento (`validacion_temporal`).
- Una mejora es clara solo si el IC del bootstrap pareado excluye el 0
  (`bootstrap_pareado`).
- La prueba solo se abre para los finalistas escritos de antemano en
  `resultados/finalistas.json` (`abrir_prueba` lanza un error si faltan).
- Cada experimento queda en `resultados/registro_experimentos.csv`.

Fuente: CONASET, Base de Siniestros y Base de Personas y Vehículos, a partir de
registros de Carabineros (OS2), ArcGIS Hub, descarga del 10-11-2026.
