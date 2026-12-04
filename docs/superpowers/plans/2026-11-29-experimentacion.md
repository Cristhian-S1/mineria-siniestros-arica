# Experimentación Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** buscar, con un protocolo que no se engañe, mejores resultados de clasificación, clustering y reglas usando vistas nuevas, otros algoritmos y la base nacional, y entregar `experimentacion/REPORTE.md` con el comparativo contra lo actual.

**Architecture:**
- Carpeta `experimentacion/` autocontenida, en la rama `experimentacion`.
- Un paquete pequeño `experimentacion/exp/` contiene:
  - la construcción de la base nacional;
  - el protocolo de evaluación: CV de Arica con datos extra, bootstrap pareado y el candado de la prueba;
  - el registro único de experimentos.
- Cinco notebooks (e01–e05) usan ese paquete y el paquete existente `siniestros/`.
- Codex y opencode dan ideas (tarea 2) y validan (tarea 8).

**Tech Stack:**
- Python 3.12 con uv, pandas 3.1, scikit-learn 1.9 e imbalanced-learn.
- Librerías nuevas: lightgbm, catboost, xgboost, interpret (EBM), kmodes, pysubgroup, esda + libpysal, optuna y mlxtend.
- Agentes: CLI de Codex 0.172 y opencode 2.4.2. Búsqueda web: Exa y agent-reach.

**Spec:** `docs/superpowers/specs/2026-11-29-experimentacion-design.md`. Léela entera: las secciones 3, 4, 5, 5.1, 5.2 y 5.3 obligan a todas las tareas.

## Global Constraints

**Rutas y entorno:**
- Todo comando se ejecuta desde `proyecto/`.
- Python: `uv run --no-project --python 3.12 --with-requirements experimentacion/requirements.txt python ...`. Ese archivo repite los pines de `requirements.txt` y agrega los nuevos con `==`.
- Los notebooks se ejecutan con `... python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 experimentacion/notebooks/<nb>.ipynb`.

**Datos y partición:**
- Período 2020–2024. 2025 queda fuera.
- La llave es `AÑO + ID` = `Año + Idaccidente`, con `validate="many_to_one"`.
- `grave = 1` si `FALLECIDOS > 0` o `GRAVES > 0`.
- **Nunca son predictores:** `FALLECIDOS`, `GRAVES`, `MENOS_GRAV`, `LEVES`, `TOTAL_LESI`, `Siniestro`, `Fallecidos`, `Lesionados_total`, `Graves`, `Menos_Graves`, `Leves`, `Pres_falle`, ni nada derivado de ellos. Tampoco conteos de pasajeros o personas por siniestro.
- En personas se usan solo atributos del conductor. `Edad = 999` es nulo.
- **Partición de Arica:** la columna `particion` de `datos/procesados/vista_clasificacion.csv`, tal cual (4.903 de entrenamiento y 1.226 de prueba).
- **Resto del país:** 80/20 estratificado por año × grave, semilla 42.
- **Ningún siniestro de la prueba de Arica entra a un entrenamiento.**

**Evaluación:**
- CV estratificada de 5 pliegues (semilla 42) sobre el entrenamiento de Arica para todos los modelos. Los datos nacionales se suman solo al lado de entrenamiento de cada pliegue.
- La comprobación temporal se hace dentro del entrenamiento: entrena 2020–2023 y valida con 2024 de entrenamiento.
- Remuestreo solo dentro del pliegue. Sin SMOTENC con datos nacionales.
- **Métrica principal:** PR-AUC en la prueba de Arica, con IC por bootstrap. Referencias: dummy 0,118; actual 0,375 [0,302–0,461]; CV actual `base+parte` 0,377 y `base+osm+parte` 0,383.
- **Umbral:** máximo F1 fuera de pliegue. Además, la precisión con recall 0,60.
- **Dos rondas por etapa.** Una mejora es «clara» si el IC del bootstrap pareado de la diferencia en CV excluye 0.
- La prueba se abre solo después de escribir `experimentacion/resultados/finalistas.json`:
  - clasificación: 6 modelos como máximo;
  - clustering: 3 configuraciones;
  - reglas: 2 conjuntos de filtros.
  - Ante un empate gana el más simple.

**Privacidad:**
- Ningún archivo versionado lleva `lat`, `lon`, `x_utm_m`, `y_utm_m` ni `id_siniestro` junto a coordenadas.
- Hexágonos con n ≥ 2. El % de graves solo con n ≥ 10. Las tablas agregadas de comunas o celdas con n < 10 no muestran el %.
- A Codex y opencode solo se envía código, diseño y métricas agregadas.

**Convenciones:**
- Español, rutas con `Path`, CSV `utf-8-sig`, `random_state=42` y líneas de 88 caracteres o menos.
- Cada celda de código va entre dos de texto, con 18–40 celdas por notebook.
- Toda cifra escrita sale de una celda ejecutada.

**Git:**
- Rama `experimentacion` desde `master`, con commits locales por tarea y **sin push**.
- Quedan fuera de git: `experimentacion/datos/` y cualquier CSV con coordenadas.
- No se modifican notebooks 01–07, `resultados/`, `app/` ni `siniestros/`. Única excepción: `informe/` y `entregable_final/` en la tarea 9.

## Review Focus

1. **Fuga de la prueba de Arica al entrenamiento nacional o a los pliegues.** Ningún `id_siniestro` de la prueba de Arica puede aparecer en el entrenamiento de ningún ajuste. Pruebas: `test_prueba_arica_fuera_de_entrenamiento` y `test_cv_arica_no_usa_prueba` (tarea 1).
2. **Variables prohibidas o derivadas en alguna vista.** Todas las listas de variables de `exp.vistas.VISTAS` excluyen las prohibidas y cualquier conteo de personas. Prueba: `test_vistas_sin_prohibidas` (tarea 1).
3. **Prueba abierta antes de congelar finalistas.** `abrir_prueba()` falla si `finalistas.json` no existe o no tiene la sección. Pruebas: `test_candado_prueba` (tarea 1) y `test_finalistas_antes_que_prueba` (tarea 4).
4. **Salidas con datos individuales.** Ningún CSV de `experimentacion/resultados/` puede tener columnas de coordenadas ni celdas con n < 2, ni % de graves con n < 10. Prueba: `test_resultados_privados` (tarea 7, ejecutada sobre todo el directorio).
5. **Categorías nacionales que no existen en Arica, o al revés.** Un pipeline entrenado con el país predice sin error sobre filas de Arica, porque comparten nombres de columnas y usan `handle_unknown`. Prueba: `test_modelo_nacional_predice_arica` (tarea 1).

---

### Task 1: Base nacional, vistas y protocolo de evaluación

**Files:**
- Create: `experimentacion/README.md`, `experimentacion/requirements.txt`, `experimentacion/exp/__init__.py`
- Create: `experimentacion/exp/base_nacional.py`, `experimentacion/exp/vistas.py`, `experimentacion/exp/protocolo.py`, `experimentacion/exp/registro.py`
- Create: `experimentacion/notebooks/e01_base_nacional.ipynb`
- Create: `experimentacion/tests/conftest.py`, `experimentacion/tests/test_base_y_protocolo.py`
- Modify: `.gitignore` (agregar `experimentacion/datos/`)

**Interfaces:**
- Consumes:
  - `siniestros.config` (`SEMILLA`, `N_PLIEGUES`, `PROHIBIDAS`, `GRUPOS`);
  - `siniestros.evaluacion` (`metricas_binarias`, `umbral_max_f1`, `intervalo_bootstrap`, `wilson`);
  - la lógica de derivación de los notebooks 01 y 03: `tipo_grupo`, `causa_grupo`, `ubicacion_grupo`, conductor, `simetria_vehicular`, `vehiculo_grupo`, `en_ruta`, `periodo_covid`, edad, etcétera. Se reimplementa en `base_nacional.py` con las mismas reglas.
- Produces:
  - `construir_base_nacional(ruta_siniestros: Path, ruta_personas: Path) -> pd.DataFrame`. Devuelve una fila por siniestro 2020–2024 del país con `id_siniestro` (mismo formato que Arica), `region`, `comuna`, `anio`, `grave`, `lat`, `lon` y las variables base, parte y conductor con los mismos nombres y categorías que `vista_clasificacion.csv`. `comuna_grupo` se reemplaza por `region` y `comuna` en lo nacional.
  - **Variables extra en la base nacional**, para Arica y el país, que la tarea 3 usa para separar los choques graves:
    - `tipo_detalle` (`TIPO_SINIE`), `causa_detalle` (`CAUSA_SINI`), `ubicacion_detalle`;
    - `n_vehiculos` (conductores registrados);
    - `hay_pesado`, `hay_bus`, `hay_moto`, `hay_bici`;
    - `servicio_grupo`;
    - `edad_conductor_min`, `edad_conductor_max`, `n_conductores_hombres`.

    Todas salen solo de las filas de conductor y nunca de víctimas ni de pasajeros. Las agrega `test_vistas_sin_prohibidas` y las comprueba `test_variables_extra_solo_conductores` (Step 2).
  - `asignar_particion(base: pd.DataFrame, particion_arica: pd.Series) -> pd.Series`. Valores `entrenamiento` o `prueba`. Arica conserva su valor y el resto se parte 80/20 estratificado por año × grave.
  - `auditar_coordenadas(base) -> pd.DataFrame`. Nulos y fuera de rango por año y región; elige el par `lat`/`lon` válido.
  - `VISTAS: dict[str, list[str]]` en `vistas.py`. Nombre de vista → variables. Mínimo:
    - las actuales (`base`, `base+parte`, `base+osm+parte`, etcétera);
    - `antes_del_hecho` (lugar, fecha, hora y vía; sin tipo ni causa);
    - `minima_parte` (≤ 6 variables);
    - `solo_conductor`;
    - `solo_osm` (base temporal + OSM);
    - `nacional_base+parte` (sin OSM).

    La tarea 2 puede agregar vistas.
  - `cv_arica(crear_modelo: Callable[[], Estimator], X_arica, y_arica, X_extra=None, y_extra=None) -> np.ndarray`. Devuelve la probabilidad fuera de pliegue para cada fila de entrenamiento de Arica. Usa `StratifiedKFold(N_PLIEGUES, shuffle=True, random_state=SEMILLA)`; los extra se concatenan solo al lado de entrenamiento.
  - `validacion_temporal(crear_modelo, X, y, anio, X_extra=None, y_extra=None, anio_extra=None) -> np.ndarray`. Entrena 2020–2023 y predice 2024, todo dentro del entrenamiento.
  - `bootstrap_pareado(y, prob_a, prob_b, metrica="pr_auc", n=2000) -> dict`. Claves `diferencia`, `ic_inf`, `ic_sup` y `clara: bool` (el IC excluye 0).
  - `precision_a_recall(y, prob, recall=0.60) -> float`.
  - `abrir_prueba(etapa: str, ruta_finalistas: Path = FINALISTAS) -> dict`. Lanza `RuntimeError` si el archivo no existe o le falta la sección `etapa`. Si no, devuelve la sección.
  - `registrar(fila: dict, ruta: Path = REGISTRO) -> None` en `registro.py`. Agrega una fila a `experimentacion/resultados/registro_experimentos.csv` con las columnas fijas `id, etapa, ronda, vista, fuentes, datos, algoritmo, tratamiento, metrica, valor_cv, sd_cv, segundos, nota`; valida que estén todas.
  - `experimentacion/datos/base_nacional.csv`, que genera e01 y queda fuera de git.

- [ ] **Step 1: Crear la rama.** `git switch -c experimentacion` desde `master` limpio.
- [ ] **Step 2: Escribir las pruebas que fallan** en `experimentacion/tests/test_base_y_protocolo.py`:
  - `test_arica_reproduce_vista`: para las filas de Arica de `construir_base_nacional`, `grave` y las columnas comunes con `vista_clasificacion.csv` coinciden en al menos el 99 % de las filas, por `id_siniestro`. Si una columna difiere, la prueba la nombra.
  - `test_totales_nacionales`:
    - 367.527 siniestros en 2020–2024;
    - Arica 6.129;
    - `grave.mean()` de Arica igual a 0,1176 ± 0,001.
  - `test_prueba_arica_fuera_de_entrenamiento`: los 1.226 ids de prueba de Arica tienen `asignar_particion == "prueba"`, y el resto del país queda en 80/20 ± 0,5 % en cada año.
  - `test_vistas_sin_prohibidas`: ninguna lista de `VISTAS` contiene nombres de `PROHIBIDAS`, ni columnas que empiecen por `n_personas`, `n_pasajeros`, `fallec`, `lesion` o `grave`.
  - `test_cv_arica_no_usa_prueba`: con un estimador espía que registra los índices con que se ajusta, ningún id de prueba de Arica aparece en ningún ajuste de `cv_arica` ni de `validacion_temporal`.
  - `test_bootstrap_pareado`: con `prob_a == prob_b`, la diferencia es 0 y `clara` es False. Con `prob_a = y` y `prob_b` aleatorio, `clara` es True.
  - `test_candado_prueba`: `abrir_prueba("clasificacion", ruta_inexistente)` lanza `RuntimeError`, y también lo hace un json sin esa sección.
  - `test_modelo_nacional_predice_arica`: un pipeline (`OneHotEncoder(handle_unknown="ignore")` + logística) ajustado con 5.000 filas nacionales de `nacional_base+parte` predice sobre las filas de Arica sin error.
  - `test_registrar_valida_columnas`: una fila con una columna faltante lanza `ValueError`.
  - `test_variables_extra_solo_conductores`:
    - en un mini caso sintético de personas con un conductor sedán, un pasajero en camión y un peatón, `hay_pesado == 0` y `n_vehiculos == 1`;
    - `n_vehiculos` nunca cuenta pasajeros ni peatones.
  - `test_metrica_subgrupo`: `metricas_subgrupo(y, prob, tipo, ("COLISION", "CHOQUE"))` calcula la PR-AUC y el recall solo sobre esas filas. Es una función nueva de `protocolo.py` con firma `metricas_subgrupo(y, prob, grupo: pd.Series, valores: tuple[str, ...], umbral: float | None = None) -> dict`.

  Usa un `conftest.py` que salte las pruebas si faltan los crudos o la vista, como hace `tests/conftest.py`.
- [ ] **Step 3: Confirmar que fallan.** Run: `uv run ... python -m pytest experimentacion/tests -q`. Expected: FAIL por import de `exp`.
- [ ] **Step 4: Implementar** `base_nacional.py`, `vistas.py`, `protocolo.py` y `registro.py` con las firmas de arriba. Lee los crudos con `usecols` y tipos para no pasar de unos 3 GB de RAM.
- [ ] **Step 5: Confirmar que pasan.** Run: el mismo comando. Expected: PASS.
- [ ] **Step 6: Escribir y ejecutar `e01_base_nacional.ipynb`**, con prosa entre celdas. Hace lo siguiente:
  1. construye la base;
  2. audita coordenadas y cobertura por año y región;
  3. asigna la partición;
  4. guarda `experimentacion/datos/base_nacional.csv`;
  5. resume tamaños y % de graves por partición y región, en `experimentacion/resultados/e01_resumen_particion.csv`.
- [ ] **Step 7: Escribir `experimentacion/README.md`** (cómo reproducir) y `requirements.txt`, con las versiones exactas que uv resuelva.
- [ ] **Step 8: Correr todo y hacer commit.** `python -m pytest experimentacion/tests tests -q` termina en PASS. Luego `git add experimentacion .gitignore` y `git commit -m "Experimentación T1: base nacional, vistas y protocolo"`.

### Task 2: Ronda de ideas (Codex, opencode y literatura) y plan de experimentos

**Files:**
- Create: `experimentacion/ideas/codex.md`, `experimentacion/ideas/opencode.md`, `experimentacion/ideas/literatura.md`
- Create: `experimentacion/ideas/plan_experimentos.md`
- Modify: `experimentacion/exp/vistas.py` (solo para agregar vistas que el plan adopte), `experimentacion/requirements.txt`

**Interfaces:**
- Consumes: la spec, `VISTAS` y los resultados actuales en `resultados/` (métricas agregadas).
- Produces: `plan_experimentos.md`, la lista cerrada de la **ronda 1** que ejecutan las tareas 3, 5 y 6. Para cada etapa trae una tabla `id | vista | datos | algoritmo | tratamiento | hipótesis` y un tope de experimentos:
  - clasificación ≤ 40;
  - clustering ≤ 15;
  - reglas ≤ 10.

  El plan debe cubrir cada punto de la spec 5.3 (replanteamientos), incluida la tabla de tratamientos del desbalance:
  - SMOTENC parcial y oversampling aleatorio;
  - submuestreo de no graves a varias razones;
  - Tomek, ENN, OSS, NearMiss, Cluster Centroids e Instance Hardness;
  - SMOTE + Tomek y SMOTE + ENN;
  - EasyEnsemble, BalancedRF, BalancedBagging y RUSBoost;
  - pesos moderados, costo y focal loss;
  - solo umbral.

  El bloque de desbalance se acota a 10–15 configuraciones sobre 1–2 algoritmos (spec 5.3, «Prioridad»). **El grueso de los 40–60 experimentos de clasificación va a variables nuevas para separar choques y colisiones graves de leves:**
  - tipo y causa detallados;
  - composición de vehículos de todos los conductores;
  - contexto e interacciones;
  - modelos segmentados para colisiones + choques.

  Cada experimento declara su métrica en el subgrupo colisiones + choques. Agrega una sección «Skills y plugins»: los que se revisaron, los que se instalaron y por qué.

- [ ] **Step 1: Pedir ideas a Codex.** `codex exec --sandbox read-only -C <ruta de proyecto> "<prompt>"` (verifica las opciones con `codex exec --help`). El prompt incluye:
  - la spec;
  - `exp/vistas.py`;
  - una tabla con las métricas actuales;
  - la pregunta: «propón vistas, algoritmos, tratamientos del desbalance y alternativas de clustering y reglas que mejoren de verdad estos resultados sin fuga; marca qué esperas que funcione y por qué».

  Guarda la respuesta íntegra en `ideas/codex.md`.
- [ ] **Step 2: Repetir con opencode.** Mismo prompt con `opencode run "<prompt>"` (verifica con `opencode run --help`). Guarda la respuesta en `ideas/opencode.md`. Si un CLI falla (credenciales o cuota), anota el error exacto en su archivo y sigue.
- [ ] **Step 3: Buscar en la web** con Exa (`web_search_exa`) y agent-reach:
  - PR-AUC o ROC típicos en clasificación de gravedad de siniestros, con y sin datos del parte;
  - hot spots con Getis-Ord Gi* sobre hexágonos;
  - k-prototypes y Gower para siniestros;
  - subgroup discovery en seguridad vial.

  En `literatura.md` van 6–12 referencias con la cifra o idea útil y su URL.
- [ ] **Step 4: Escribir `plan_experimentos.md`** sintetizando las tres fuentes y respetando los topes. Cada experimento descartado lleva una línea de por qué.
- [ ] **Step 5: Revisar skills y plugins.** Usa `claude plugin` y los listados disponibles para buscar los de ciencia de datos o ML. Instala solo lo que aporte y anótalo en la sección del plan.
- [ ] **Step 6: Comprobar y hacer commit.** `python -m pytest experimentacion/tests -q` termina en PASS (`test_vistas_sin_prohibidas` cubre las vistas nuevas). Luego `git commit -m "Experimentación T2: ideas y plan de experimentos"`.

### Task 3: Clasificación, ronda 1 (amplia)

**Files:**
- Create: `experimentacion/notebooks/e02a_clasificacion_ronda1.ipynb`, `experimentacion/exp/modelos.py`
- Create: `experimentacion/tests/test_modelos.py`

**Interfaces:**
- Consumes: `VISTAS`, `cv_arica`, `bootstrap_pareado`, `precision_a_recall`, `registrar`, `base_nacional.csv` y `plan_experimentos.md` (sección clasificación).
- Produces:
  - `crear_modelo(algoritmo: str, tratamiento: str, columnas_cat: list[str], columnas_num: list[str], params: dict | None = None) -> Estimator`. Algoritmos: `logistica`, `arbol`, `random_forest`, `hgb`, `lightgbm`, `catboost`, `xgboost`, `ebm`, `naive_bayes`, `balanced_rf`, `easy_ensemble`.
    Tratamientos:
    - `sin_corregir`, `pesos_moderados`, `class_weight`, `costo`, `focal`, `scale_pos_weight`;
    - `smotenc_parcial`, `oversampling`;
    - `submuestreo_1a1`, `submuestreo_1a2`, `submuestreo_1a4`, `submuestreo_1a8`;
    - `tomek`, `enn`, `one_sided`, `nearmiss`, `cluster_centroids`, `instance_hardness`;
    - `smote_tomek`, `smote_enn`;
    - `balanced_bagging`, `rusboost`.

    `params["sampling_strategy"]` sobrescribe la razón. Las combinaciones no válidas lanzan `ValueError`, por ejemplo NearMiss sobre categóricas sin codificar o focal en un modelo que no la admite.
  - `corregir_tasa_base(prob: np.ndarray, tasa_original: float, tasa_entrenamiento: float) -> np.ndarray`. Corrige la probabilidad tras submuestrear, con la corrección de prior: `p' = p·r / (p·r + (1−p))` y `r = (π/(1−π)) / (π_s/(1−π_s))`.
  - `experimentacion/resultados/e02_oof/<id>.npy`, con las probabilidades fuera de pliegue de cada experimento.
  - Filas `ronda=1` en el registro.
  - `experimentacion/resultados/e02_desbalance.csv`, con columnas `algoritmo, tratamiento, pr_auc, recall_05, brier, segundos`.

- [ ] **Step 1: Escribir las pruebas que fallan** en `test_modelos.py`:
  - `test_crear_modelo_todas_las_combinaciones`: cada par válido ajusta y predice sobre 600 filas sintéticas mixtas, y `predict_proba` devuelve valores en [0, 1].
  - `test_smotenc_no_con_nacional`: `crear_modelo("hgb", "smotenc_parcial", ...)` con `params={"n_filas": 300_000}` lanza `ValueError`.
  - `test_remuestreo_dentro_del_pipeline`: los tratamientos de remuestreo devuelven un `imblearn.pipeline.Pipeline`.
  - `test_submuestreo_razon`: con `submuestreo_1a4`, el remuestreador aplicado a 1.000 filas con 100 graves deja 100 graves y 400 no graves.
  - `test_corregir_tasa_base`: con `tasa_original == tasa_entrenamiento`, la probabilidad no cambia. Con π = 0,118 y π_s = 0,5, p = 0,5 pasa a ≈ 0,118.
- [ ] **Step 2: Confirmar que fallan; implementar `modelos.py`; confirmar que pasan.**
- [ ] **Step 3: Escribir y ejecutar `e02a`.** Corre cada experimento del plan con `cv_arica`. La búsqueda de hiperparámetros, de 20 a 40 combinaciones, se hace dentro de la CV de cada experimento; se usa `RandomizedSearchCV` u Optuna anidado solo sobre el lado de entrenamiento del pliegue. Registra todo, guarda los `.npy` y la tabla de desbalance. La prosa interpreta la tabla de desbalance contra el análisis del usuario de la spec 5.3. **No lee filas de prueba.**
- [ ] **Step 4: Comprobar y hacer commit.** `python -m pytest experimentacion/tests -q` termina en PASS. Luego `git commit -m "Experimentación T3: clasificación ronda 1"`.

### Task 4: Clasificación, ronda 2, finalistas y prueba única

**Files:**
- Create: `experimentacion/notebooks/e02b_clasificacion_ronda2.ipynb`
- Create: `experimentacion/resultados/finalistas.json` (sección `clasificacion`)
- Create: `experimentacion/resultados/e02_prueba_arica.csv`, `experimentacion/resultados/e02_prueba_nacional.csv`, `experimentacion/resultados/e02_temporal.csv`
- Test: `experimentacion/tests/test_clasificacion_resultados.py`

**Interfaces:**
- Consumes: el registro de la ronda 1, los `.npy`, `crear_modelo`, `bootstrap_pareado`, `validacion_temporal` y `abrir_prueba`.
- Produces:
  - `finalistas.json["clasificacion"]`: una lista de 6 como máximo de `{id, vista, datos, algoritmo, tratamiento, params, umbral, categoria}`. Las categorías son `despues_del_hecho`, `antes_del_hecho`, `nacional` e `interpretable`.
  - Las tablas de prueba con IC: PR-AUC, ROC-AUC, F1, recall, precisión, Brier, precisión con recall 0,60, VP, FP, FN y VN. El modelo actual va como fila de referencia, leído de `resultados/clasificacion/metricas_prueba.csv`.

- [ ] **Step 1: Escribir las pruebas** en `test_clasificacion_resultados.py`. Se saltan si los archivos no existen:
  - `test_finalistas_antes_que_prueba`: en el notebook e02b, la celda que escribe `finalistas.json` va antes que la primera llamada a `abrir_prueba`.
  - `test_finalistas_validos`: hay 6 o menos y cada uno trae `categoria` y `umbral`.
  - `test_prueba_arica_tamano`: `e02_prueba_arica.csv` trae `siniestros == 1226` y `graves == 144` en cada fila.
- [ ] **Step 2: Escribir y ejecutar `e02b`.** Hace, en este orden:
  1. ronda 2 sobre las 2 o 3 mejores de cada categoría, con más presupuesto (60–100 combinaciones) e ideas de la tarea 2;
  2. bootstrap pareado contra el actual (`base+osm+parte` HGB, reajustado con `cv_arica`);
  3. validación temporal dentro del entrenamiento;
  4. umbral con máximo F1 fuera de pliegue;
  5. escribe `finalistas.json`;
  6. `abrir_prueba("clasificacion")`: reajusta cada finalista con todo su entrenamiento y evalúa **una vez** en la prueba de Arica y, para los nacionales, en la prueba nacional.

  La prosa declara «mejora clara» o «sin diferencia clara» según la regla de la spec.
- [ ] **Step 3: Comprobar y hacer commit.** `python -m pytest experimentacion/tests -q` termina en PASS. Luego `git commit -m "Experimentación T4: clasificación ronda 2 y prueba"`.

### Task 5: Clustering, rondas 1 y 2

**Files:**
- Create: `experimentacion/notebooks/e03_clustering.ipynb`, `experimentacion/exp/agrupamiento.py`
- Create: `experimentacion/tests/test_agrupamiento.py`
- Create: `experimentacion/resultados/e03_*.csv`, `finalistas.json` (sección `clustering`)

**Interfaces:**
- Consumes: `datos/procesados/vista_clustering.csv` (Arica), `base_nacional.csv`, `registrar`, `abrir_prueba`, `siniestros.privacidad.hexagonos` y `plan_experimentos.md` (sección clustering).
- Produces:
  - `separacion_gravedad(etiquetas: np.ndarray, grave: np.ndarray) -> dict`. Claves:
    - `rango_pct`: máximo menos mínimo del % de graves entre grupos de n ≥ 30;
    - `chi2_p`;
    - `cramer_v`.
  - `estabilidad_bootstrap(ajustar: Callable[[np.ndarray], np.ndarray], X, n=50) -> dict`. Claves `ari_medio` y `ari_minimo`.
  - `hot_spots_gi(hex_tabla: pd.DataFrame, columna="pct_grave", k_vecinos=6) -> pd.DataFrame`. Agrega las columnas `gi_z`, `gi_p` y `clase` (`caliente`, `frio` o `ns`), con esda.
  - Tablas `e03_comparativo.csv` (`id, vista, algoritmo, k_o_eps, silueta, ari_medio, rango_pct, cramer_v`), `e03_hot_spots_hex.csv` (hexágono, n y clase; % solo con n ≥ 10) y `e03_tipologia_comunas.csv` (solo comunas con n ≥ 10).

- [ ] **Step 1: Escribir las pruebas que fallan:**
  - `test_separacion_gravedad`: dos grupos con 10 % y 30 % de graves dan `rango_pct ≈ 20`; con etiquetas al azar, `cramer_v < 0.05`.
  - `test_estabilidad_bootstrap`: sobre tres manchas bien separadas, `ari_medio > 0.9`.
  - `test_hot_spots_gi`: en una grilla sintética con un bloque de valores altos, ese bloque sale `caliente`.
- [ ] **Step 2: Confirmar que fallan; implementar `agrupamiento.py`; confirmar que pasan.**
- [ ] **Step 3: Escribir y ejecutar `e03`.**
  - **Ronda 1:**
    - vistas simples;
    - k-prototypes y k-modes;
    - Gower + jerárquico o HDBSCAN;
    - GMM;
    - revisión de k con la separación de la gravedad como criterio adicional;
    - pesos de las 0/1;
    - Gi* con hexágonos de entrenamiento;
    - tipología de comunas del país.
  - **Ronda 2:** afina las 2 o 3 mejores.
  - Todo el ajuste usa solo el entrenamiento. Después de `finalistas.json["clustering"]`, `abrir_prueba("clustering")` asigna la prueba a los grupos y confirma `rango_pct` y estabilidad.
  - Registra todo.
- [ ] **Step 4: Comprobar y hacer commit.** `python -m pytest experimentacion/tests -q` termina en PASS. Luego `git commit -m "Experimentación T5: clustering"`.

### Task 6: Reglas de asociación, rondas 1 y 2

**Files:**
- Create: `experimentacion/notebooks/e04_reglas.ipynb`, `experimentacion/exp/reglas_exp.py`
- Create: `experimentacion/tests/test_reglas_exp.py`
- Create: `experimentacion/resultados/e04_*.csv`, `finalistas.json` (sección `reglas`)

**Interfaces:**
- Consumes:
  - `datos/procesados/transacciones_reglas.csv` (Arica);
  - `base_nacional.csv`;
  - `siniestros.reglas` (`a_matriz`, `minar_reglas`, `hacia_grave`, `sin_redundancia`, `fisher_bh`, `metricas_por_anio`, `metricas_de_regla`);
  - `registrar` y `abrir_prueba`.
- Produces:
  - `transacciones_nacionales(base: pd.DataFrame, columnas: list[str]) -> pd.Series`, con ítems `col=valor` en el mismo formato que Arica.
  - `reglas_como_clasificador(reglas: pd.DataFrame, items: pd.Series) -> np.ndarray`. Puntaje por siniestro igual a la confianza máxima de las reglas que cumple, o la tasa base si no cumple ninguna. Se evalúa con PR-AUC.
  - `contraste_arica_pais(reglas_arica, reglas_pais) -> pd.DataFrame`, con el lift en cada ámbito y la razón.
  - Tablas `e04_comparativo.csv` (`id, datos, filtros, n_reglas, lift_mediano, conf_mediana, soporte_min_n, pct_se_repite, pr_auc_cv`), `e04_reglas_finales_*.csv` y `e04_subgrupos.csv` (pysubgroup).

- [ ] **Step 1: Escribir las pruebas que fallan:**
  - `test_transacciones_nacionales_formato`: para las filas de Arica, los ítems comunes coinciden con `transacciones_reglas.csv` en al menos el 99 %.
  - `test_reglas_como_clasificador`: un siniestro que cumple una regla de confianza 0,6 recibe 0,6; uno que no cumple ninguna recibe la tasa base.
  - `test_sin_items_prohibidos`: ningún ítem empieza por un nombre de `PROHIBIDAS`.
- [ ] **Step 2: Confirmar que fallan; implementar; confirmar que pasan.**
- [ ] **Step 3: Escribir y ejecutar `e04`.**
  - **Ronda 1:**
    - reglas nacionales con soporte mínimo en conteo;
    - umbrales más exigentes o por percentiles (spec 5.3);
    - ítems simples;
    - contraste Arica vs. país;
    - subgroup discovery;
    - reglas como clasificador con PR-AUC en CV de Arica, comparable con la tarea 3.
  - **Ronda 2:** afina las 2 mejores.
  - Los filtros se eligen con el entrenamiento. `finalistas.json["reglas"]` va antes que `abrir_prueba("reglas")`, que confirma confianza y lift en la prueba.
  - Registra todo.
- [ ] **Step 4: Comprobar y hacer commit.** `python -m pytest experimentacion/tests -q` termina en PASS. Luego `git commit -m "Experimentación T6: reglas"`.

### Task 7: Análisis nacional general y vistas para la ciudadanía

**Files:**
- Create: `experimentacion/notebooks/e05_nacional_y_ciudadania.ipynb`
- Create: `experimentacion/resultados/e05_*.csv`, `experimentacion/figuras/e05_*.png`
- Create: `experimentacion/tests/test_privacidad_exp.py`

**Interfaces:**
- Consumes: `base_nacional.csv`, `siniestros.evaluacion.wilson`, `siniestros.privacidad.hexagonos` y `hot_spots_gi` (tarea 5).
- Produces:
  - Tablas agregadas con IC de Wilson:
    - % de graves por región, zona y tipo;
    - hora × día de la semana, en Arica y en el país;
    - hexágonos peligrosos de Arica.
  - Las tablas que necesitaría una app ciudadana: zonas, horarios y tipos.

- [ ] **Step 1: Escribir `test_resultados_privados`**, que recorre todos los CSV de `experimentacion/resultados/`:
  - ninguna columna es `lat`, `lon`, `x_utm_m` ni `y_utm_m`;
  - si hay columna `n`, todo `n ≥ 2`;
  - si hay `pct_grave`, es nulo donde `n < 10`;
  - no hay columna `id_siniestro` en archivos que tengan `hex_id`.
- [ ] **Step 2: Escribir y ejecutar `e05`.** La prosa responde, para Arica y para el país, qué zonas, horarios y tipos son más peligrosos, y cómo se ubica Arica frente al país.
- [ ] **Step 3: Comprobar y hacer commit.** `python -m pytest experimentacion/tests -q` termina en PASS. Luego `git commit -m "Experimentación T7: nacional y ciudadanía"`.

### Task 8: Validación externa y reporte comparativo

**Files:**
- Create: `experimentacion/ideas/validacion_codex.md`, `experimentacion/ideas/validacion_opencode.md`
- Create: `experimentacion/REPORTE.md`, `experimentacion/figuras/comparativo_*.png`
- Modify: lo que la validación obligue a corregir, con commits separados.

**Interfaces:**
- Consumes: el registro, `finalistas.json`, todas las tablas `e0*` y los notebooks.
- Produces: `REPORTE.md` según la spec, sección 6.

- [ ] **Step 1: Pedir la validación a Codex y opencode.** Mismo mecanismo que en la tarea 2. El prompt incluye:
  - la spec;
  - `exp/protocolo.py`;
  - el registro;
  - `finalistas.json`;
  - las tablas de prueba.

  La pregunta: «busca fugas, sobreajuste a la prueba, comparaciones injustas y conclusiones que las cifras no sostienen». Guarda las respuestas.
- [ ] **Step 2: Corregir cada objeción válida** con un commit propio. Las objeciones que no se acepten llevan una línea de por qué en el reporte.
- [ ] **Step 3: Escribir `REPORTE.md`** con estas partes:
  1. resumen de una página: qué mejoró, qué no y la cifra clave;
  2. tabla comparativa por etapa, actual vs. alternativas, con IC;
  3. tabla de desbalance;
  4. replanteamientos de la spec 5.3: sostenido o cambiado;
  5. qué sirve para la app ciudadana;
  6. resultado de la validación externa;
  7. riesgos y límites;
  8. recomendaciones para decidir.

  Toda cifra se cita con su archivo `resultados/e0*`.
- [ ] **Step 4: Comprobar y hacer commit.** `python -m pytest experimentacion/tests tests -q` termina en PASS. Luego `git commit -m "Experimentación T8: validación y reporte"`.

### Task 9: Humanizer sobre el informe actual y regeneración

**Files:**
- Modify: `informe/informe.md`, `informe/informe.docx`, `informe/informe.pdf`
- Modify: `entregable_final/informe_final.docx`, `entregable_final/informe_final.pdf`, `entregable_final/informe/` (copias)

**Interfaces:**
- Consumes: la skill `humanizer:humanizer` y `scripts/generar_informe.ps1`, más la exportación a PDF usada en la tarea 7 anterior (Word por COM, o LibreOffice si así se hizo).
- Produces: un informe con la misma estructura y las mismas cifras, sin marcas de texto de IA.

- [ ] **Step 1: Guardar las cifras de referencia.** Extrae todas las cifras de `informe/informe.md` (regex de números con coma decimal, porcentajes y años) a una lista ordenada.
- [ ] **Step 2: Aplicar la skill `humanizer`** sección por sección. No se cambian cifras, encabezados, tablas, referencias, pies de figura ni el marcador del enlace de la app.
- [ ] **Step 3: Verificar las cifras.** La lista de cifras después del cambio es idéntica a la de referencia (comparación de multiconjuntos), y los encabezados `^#` no cambian.
- [ ] **Step 4: Regenerar y copiar.** Regenera el docx y el PDF, revisa el número de páginas y que las figuras estén. Copia los archivos a `entregable_final/`.
- [ ] **Step 5: Hacer commit.** `git commit -m "Informe: pasada de humanizer y regeneración de docx/pdf"`.

---

**Dependencias:**
- La tarea 1 va antes de todas.
- La tarea 2 va antes de las tareas 3, 5 y 6.
- La tarea 4 depende de la 3.
- La tarea 7 usa `hot_spots_gi` de la tarea 5.
- La tarea 8 depende de las tareas 3 a 7.
- La tarea 9 va al final, independiente.
- Las tareas 5 y 6 pueden correr en paralelo con la 3 y la 4, porque tocan archivos distintos. El único archivo compartido es `finalistas.json`, que se escribe por secciones con lectura, fusión y escritura.

---

## Promoción decidida por el equipo (04-12-2026)

El equipo leyó `experimentacion/REPORTE.md` (parte 8) y eligió: para el informe **I1 + I2 + I3 + I5**; para la app **A1 + N1 + A2**; después, la Tarea 9. Orden: Tarea 11 (app) → Tarea 10 (informe, que describe las páginas nuevas) → Tarea 9 (humanizer y regeneración). Todo sigue en la rama `experimentacion`; no se hace merge ni push sin pedirlo.

### Task 11: App ciudadana con tipos, zona, horarios, Arica frente al país y mapa Gi*

**Files:**
- Create: `app/datos_app/nacional/*.csv` (copias de `experimentacion/resultados/e05_*` que usen las páginas), `app/pages/6_Peligro_por_tipo_zona_horario.py`, `app/pages/7_Arica_y_el_pais.py`
- Modify: `scripts/exportar_app.py` (copia de los e05), `app/comun.py` solo si hace falta un helper compartido, `app/pages/3_Clustering.py` o una página nueva para el mapa Gi* (A2), `tests/test_app.py`, `tests/test_privacidad.py`, `app/README.md`
- Modify (privacidad de lo ya publicado): `app/datos_app/reglas/*.csv`, `app/datos_app/clustering/zonas_densas_hex.csv` y su origen en `resultados/`

**Requisitos:**
- A1: % de graves con IC 95 % y n por tipo (`e05_tipo_grupo`, `e05_tipo_detalle`), zona (`e05_zona`), franja (`e05_franja`) y hora × día (`e05_hora_dia`), Arica y país lado a lado. Texto: «% de los siniestros registrados que fueron graves», nunca «riesgo» ni «probabilidad». «Más/menos grave» solo si el IC lo sostiene (las tablas traen la etiqueta).
- N1: `e05_region` y `e05_descomposicion` con los tres niveles de detalle (0,92, 0,75 y 0,22 pp) y la lectura «la brecha está sobre todo en la zona urbana y dentro de cada tipo».
- A2: mapa de `e05_hexagonos_arica` con las clases Gi* publicadas (n ≥ 10), **sin pintar el %**, con la columna `es_caliente_tasa` renombrada a algo que no contradiga la etiqueta (p. ej. `vecindario_caliente_gi`) y un aviso de que la señal es débil (2 hexágonos).
- Privacidad: ningún % ni conteo de graves con n < 10 en `app/datos_app/` (incluidas las reglas ya publicadas y `pct_grupo_dominante` de `zonas_densas_hex.csv`); sin lat/lon/UTM por fila nuevos; avisos de sesgo de registro.
- Pruebas: cada página nueva carga sin error (patrón de `tests/test_app.py`); `tests/test_privacidad.py` cubre `app/datos_app/nacional/` y falla con n < 10.
- Comprobar: `pytest tests -q` y `pytest experimentacion/tests -q` en PASS; `streamlit run app/Inicio.py` arranca y las páginas nuevas se ven (captura con Playwright si está disponible). Commit: `App: tipos, zona, horarios, Arica frente al país y mapa Gi*`.

### Task 10: Informe con la experimentación ampliada

**Files:**
- Modify: `informe/informe.md` (resumen, 3.4/3.5 métodos, 4.1, 4.2, 4.4, V discusión, VI aplicación, VII limitaciones, VIII conclusiones), `informe/figuras/` (copiar `comparativo_clasificacion.png` y las `e05_*` elegidas)

**Requisitos:**
- I1: el modelo de referencia del informe sigue siendo el HGB actual; se agrega la experimentación ampliada (92 experimentos registrados) con la tabla CV / temporal / prueba y la conclusión «con estas fuentes y los candidatos probados, la PR-AUC se queda cerca de 0,40».
- I2: C24 (LightGBM con datos del país) como resultado principal de la experimentación: mejora clara en CV (+0,052 [0,022; 0,078]), sin diferencia clara en la temporal (+0,007) ni en la prueba (+0,039). Nunca «mejora» sin decir dónde.
- I3: tabla de desbalance (parte 3 del REPORTE) y replanteamientos (parte 4) en 4.1.1 y en la discusión.
- I5: análisis nacional con `e05_*` (Arica 11,76 % frente a 9,99 %, descomposición en sus tres niveles, horarios y tipos) en 4.4, con 2 o 3 figuras ya hechas.
- VI describe las páginas nuevas de la Tarea 11. VII suma los límites 7.x del REPORTE que correspondan (prueba de clustering exploratoria, hiperparámetros nacionales con 2024, sesgo de registro).
- No cambiar RQ1–RQ3 ni la estructura de capítulos. Toda cifra sale de un CSV de `resultados/` o `experimentacion/resultados/` y se verifica con pandas. El humanizer **no** se aplica aquí (es la Tarea 9).
- Comprobar: script de verificación de cifras (cada número nuevo contra su CSV), `pytest tests -q`. Commit: `Informe: experimentación ampliada, modelo nacional, desbalance y país`.
