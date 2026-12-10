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

La ronda 1 de clasificación (C01 a C40) tarda cerca de hora y media; corre en un
script reanudable y el notebook `e02a` lee lo que deja:

```
uv run --no-project --python 3.12 --with-requirements experimentacion/requirements.txt python experimentacion/scripts/e02_ronda1.py
uv run --no-project --python 3.12 --with-requirements experimentacion/requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 experimentacion/notebooks/e02a_clasificacion_ronda1.ipynb
```

La ronda 2 (afinado de 10 candidatos, comprobación temporal y sensibilidad) usa
otro script reanudable, que solo lee el entrenamiento. El notebook `e02b` fija
los finalistas en `resultados/finalistas.json` y después abre la prueba una
sola vez (reajusta cada finalista con todo su entrenamiento):

```
uv run --no-project --python 3.12 --with-requirements experimentacion/requirements.txt python experimentacion/scripts/e02_ronda2.py
uv run --no-project --python 3.12 --with-requirements experimentacion/requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 experimentacion/notebooks/e02b_clasificacion_ronda2.ipynb
```

Los notebooks `e03` a `e05` se ejecutan en orden: `e05` lee
`datos/e03_hot_spots_hex_completo.csv`, la tabla de hexágonos completa que deja
`e03` fuera de git (la versión versionada en `resultados/` no trae graves).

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
| `exp/modelos.py` | `crear_modelo` (11 algoritmos × 22 tratamientos del desbalance, todo dentro de un pipeline), `crear_busqueda` (búsqueda anidada) y `corregir_tasa_base`. |
| `exp/ronda1.py` | Definición y ejecución de los 40 experimentos de clasificación de la ronda 1 y la elección de `V*`. |
| `scripts/e02_ronda1.py` | Corre la ronda 1 (reanudable). |
| `exp/ronda2.py` | Ronda 2: los 10 candidatos, la búsqueda `BusquedaR2`, la calibración de Platt, la regla de finalistas, las métricas de prueba con IC y `cargar_prueba`. |
| `scripts/e02_ronda2.py` | Corre la ronda 2 (reanudable, solo entrenamiento). |
| `notebooks/e01_base_nacional.ipynb` | Construye la base nacional, audita coordenadas y cobertura, y asigna la partición. |
| `notebooks/e02a_clasificacion_ronda1.ipynb` | Resultados de la ronda 1 de clasificación: registro, tabla del desbalance y colisiones + choques. |
| `notebooks/e02b_clasificacion_ronda2.ipynb` | Ronda 2, comprobación temporal, calibración, finalistas y la prueba única (Arica y país). |
| `exp/reglas_exp.py`, `exp/calculos_reglas.py` | Reglas de la tarea 6: minería con conteos, filtros, subgrupos (pysubgroup), contraste Arica-país, reglas como clasificador y reglas de privacidad. Los cálculos pesados se guardan en `datos/e04_cache/`. |
| `scripts/e04_reglas.py`, `scripts/e04_ronda2_vs_ronda1.py`, `scripts/registrar_e04_ronda2.py` | Precalculan las rondas 1 y 2, comparan la ronda 2 con la 1 (bootstrap pareado) y registran la ronda 2. Solo leen el entrenamiento. |
| `scripts/construir_e04.py` | Arma `notebooks/e04_reglas.ipynb` (texto y celdas). |
| `notebooks/e04_reglas.ipynb` | Reglas, rondas 1 y 2: comparación con las líneas base y con C01, finalistas, prueba única, contraste y subgrupos. |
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
  `servicio_grupo`, `edad_conductor_min`, `edad_conductor_max`,
  `n_conductores_hombres`, `asimetria_masa` (un vehículo, solo livianos,
  liviano con pesado o bus, moto o bici con liviano, moto o bici con pesado o
  bus, otra combinación) y `categoria_detalle` (categorías CONASET distintas de
  los conductores, ordenadas, por ejemplo `AUTOMOVIL+CAMION`).
- Columna `particion`: Arica conserva la suya y el resto del país se parte
  80/20, estratificado por año × grave (semilla 42).

## Protocolo

- La selección se hace con validación cruzada de 5 pliegues sobre el
  entrenamiento de Arica (`cv_arica`). Los datos nacionales se agregan solo al
  lado de ajuste de cada pliegue.
- La comprobación temporal entrena con 2020-2023 y valida con 2024, dentro del
  entrenamiento (`validacion_temporal`). Limitación (validación externa,
  tarea 8): los hiperparámetros que usa se eligieron antes con datos que
  incluyen 2024, en la CV de Arica o, para los nacionales, en un 80/20 del
  resto del país sin restringir el año (`ajustar_pais_r2`). La comprobación no
  es una validación temporal pura y puede favorecer un poco a todos los
  candidatos por igual.
- Una mejora es clara solo si el IC del bootstrap pareado excluye el 0
  (`bootstrap_pareado`).
- La prueba solo se abre para los finalistas escritos de antemano en
  `resultados/finalistas.json` (`abrir_prueba` lanza un error si faltan).
- Aperturas de la prueba. Clasificación y reglas la abrieron una vez (reglas,
  además, contó después la zona de 92 filas de prueba, sin gravedad). La de
  clustering se calculó cuatro veces con el mismo código de selección y con
  `finalistas.json` idéntico; en la tercera, la métrica de K12 cambió (V de
  0,085 publicado) al fusionar una clase pequeña después de ver la prueba. Por
  eso las cifras de prueba de clustering, y en particular la de K12, se leen
  como exploratorias, no como una confirmación única (validación externa,
  tarea 8).
- Cada experimento queda en `resultados/registro_experimentos.csv`.
- Ronda 1 de clasificación: las probabilidades fuera de pliegue de cada
  experimento quedan en `resultados/e02_oof/<id>.npy` (orden de las filas de
  entrenamiento de `vista_clasificacion.csv`, sin ids ni coordenadas) y los
  hiperparámetros elegidos en `<id>.json`. `resultados/e02_v_estrella.json`
  fija la vista ganadora del bloque A.
- Presupuesto de búsqueda de la ronda 1, ratificado por el controlador: 20
  combinaciones (anidadas en cada pliegue de Arica) en C01 a C13 y C15 a C19.
  Por cómputo, menos en C14 (EBM, 6) y en los modelos nacionales, buscados en
  un 80/20 del resto del país: 15 en LightGBM (C20, C21, C24, C26 y C27), 12
  en HGB (C22 y C23) y 6 en CatBoost (C25). El bloque F (C28 a C40) no busca.
  El sesgo es conservador: esos modelos pueden quedar subestimados, no
  sobrestimados. Pero un candidato infra-afinado pudo quedar fuera de la
  ronda 2, y eso no lo recupera el afinado posterior: las conclusiones valen
  para los candidatos que llegaron a la lista final, no prueban que se
  encontró el mejor modelo posible (validación externa, tarea 8).
- Ronda 2 de clasificación: 60 combinaciones por candidato (anidadas en cada
  pliegue de Arica, o en el 80/20 del resto del país para los nacionales),
  salvo CatBoost nacional, con 40 porque 60 superan la hora. Salidas en
  `resultados/e02b_oof/` (OOF, temporal, sensibilidad y probabilidades de
  prueba de los finalistas, sin ids ni coordenadas), `e02b_ronda2.csv`,
  `e02_temporal.csv`, `e02_prueba_arica.csv` y `e02_prueba_nacional.csv`.
  `scripts/captura_prueba.py` escribe `e02_captura_prueba.csv`: qué parte de
  los graves de prueba cae en el 10, 20 y 30 % más riesgoso de cada finalista.

## Reglas de asociación (tarea 6)

- Reproducir: `scripts/e04_reglas.py` (cálculos de entrenamiento, reanudable),
  `scripts/construir_e04.py` (arma el notebook) y `nbconvert --execute` sobre
  `notebooks/e04_reglas.ipynb`. El notebook se ejecuta una sola vez: abre la
  prueba de Arica una vez, después de escribir `finalistas.json["reglas"]`.
- Después, `scripts/e04_ronda2_vs_ronda1.py` escribe `resultados/e04_ronda2_vs_ronda1.csv`
  y `e04_comprobaciones.csv` con el entrenamiento.
- Mirada descriptiva a la prueba, posterior a congelar y autorizada por el controlador:
  `scripts/e04_zona_prueba.py` cuenta la zona de las filas de prueba con la
  simetría con vulnerable (solo zona, sin gravedad). Las 92 son urbanas, lo que
  explica que dos reglas de F2 cubran el mismo grupo en la prueba. Es un
  diagnóstico exploratorio, posterior a abrir la prueba: no confirma ninguna
  hipótesis (validación externa, tarea 8).
- Ronda 2 solo con conjuntos de filtros publicables: R09 y R10 son clasificadores
  que usan reglas, no entran. Ninguna variante alcanza a C01 (0,380); el mejor
  finalista, F2_R07, queda en 0,275.
- Cierre de la spec 5.2: R07 mejora de forma clara en la ronda 2 (+0,027, IC 0,012 a
  0,042) y R03 no (con privacidad baja a 0,233). Por eso no se declara «techo de los
  datos con estas fuentes» para la etapa; sí se declara que las reglas no
  alcanzan a C01.
- Advertencia sobre `finalistas.json`: en cada finalista de reglas, la clave
  `pr_auc_cv_sin_privacidad` repite `pr_auc_cv` (con privacidad). No se corrigió
  porque el archivo está congelado. Los valores sin privacidad están en
  `resultados/e04_ronda2.csv` (F1_R03 0,2744 y F2_R07 0,2720) y una prueba fija
  este hecho.
- Privacidad: toda regla publicada tiene n de 10 o más y ningún grupo de 1 a 9
  siniestros se deduce por diferencia entre reglas anidadas.

Fuente: CONASET, Base de Siniestros y Base de Personas y Vehículos, a partir de
registros de Carabineros (OS2), ArcGIS Hub, descarga del 10-11-2026.
