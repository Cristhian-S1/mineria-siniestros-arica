# Plan para terminar el proyecto (fases 2 a 4, contexto nacional, app e informe final)

> **Para agentes:** sub-skill requerida: superpowers:subagent-driven-development (recomendada) o superpowers:executing-plans para ejecutar este plan tarea por tarea. Los pasos usan casillas (`- [ ]`) para el seguimiento.

**Objetivo:** responder RQ1 a RQ3 con clasificación, clustering y reglas de asociación sobre las vistas de la fase 1, publicar los resultados en una app Streamlit y entregar el informe final con estructura de artículo.

**Arquitectura:** cada técnica tiene un notebook (`04` a `07`) que lee las vistas de `datos/procesados/` y escribe sus resultados en `resultados/<técnica>/` (CSV, JSON y el modelo en `joblib`). Un paquete pequeño, `siniestros/`, guarda lo que comparten los notebooks, la app y los tests: grupos de predictores, métricas con intervalos y agregación por hexágonos. La app solo lee `resultados/` y `app/datos_app/`, sin entrenar nada y sin coordenadas exactas.

**Tecnologías:** Python 3.12, pandas 3.1.1, scikit-learn 1.9.1 (incluye `HDBSCAN`), imbalanced-learn 0.14.2 (`SMOTENC`), mlxtend 0.25.0 (`fpgrowth`), scipy (Fisher y Benjamini-Hochberg), streamlit 1.67.0, plotly 7.1.0, pydeck 0.9.3 y pytest. Estas versiones se comprobaron juntas el 22-11-2026.

**Especificación:** `proyecto/proyecto_de_curso_miner_a_de_datos.md` (secciones 2.8, 3, 4 y 6), `proyecto/informe/informe.md` (RQ y objetivos, cap. II) y la skill `proyecto-siniestros`.

## Restricciones globales

- Todo en español. Prosa académica sencilla, sin formato «Qué:/Por qué:».
- `random_state=42` en todo lo aleatorio. CSV en `utf-8-sig` y rutas con `Path`.
- La prueba (`particion == "prueba"`, 1.226 siniestros, 144 graves) se usa **una sola vez**, al final de la fase 2 y con el umbral ya fijado. Hiperparámetros, umbral y elección de modelo salen de la validación cruzada estratificada de 5 pliegues dentro del entrenamiento.
- Nunca como predictores: `fallecidos`, `graves`, `total_lesionados`, `grave`, identificadores, `lat`, `lon` ni conteos de personas.
- Toda cifra escrita en un notebook o en el informe sale de una celda ejecutada. Los notebooks tienen 18 a 40 celdas, y cada celda de código va entre dos de texto.
- Los mapas no muestran ubicaciones exactas: se agregan en hexágonos y solo se muestran los que tienen 2 o más siniestros. Atribución en cada mapa: «© OpenStreetMap contributors (ODbL)» y «CONASET, a partir de registros de Carabineros (OS2)».
- No editar a mano `datos/crudos/` ni `datos/procesados/`. No regenerar `seminario/datos_congelados/`.
- Sin commit ni push sin que el usuario lo pida.
- Ejecución: desde `proyecto/`, `uv run --no-project --python 3.12 --with-requirements requirements.txt python -m jupyter nbconvert --to notebook --execute --inplace notebooks/<nb>.ipynb`. Tests: `uv run --no-project --python 3.12 --with-requirements requirements.txt python -m pytest tests -q`.

## Decisión tomada el 22-11-2026: partición estratificada (tarea 0, hecha)

El profesor sugirió no separar entrenamiento, validación y prueba por años. Se evaluó con los datos:

| Criterio | Partición por años (antes) | Estratificada por año y gravedad (ahora) |
|---|---|---|
| `periodo_covid` | 1 solo en entrenamiento; 0 en toda la validación y la prueba, así que su efecto no se puede evaluar | Presente en ambas particiones |
| % de graves | 11,89 / 13,28 / 10,13 (χ² año × grave, p = 0,049) | 11,77 / 11,75 |
| Graves en la prueba | 143 | 144 (no mejora: la precisión de las métricas depende del tamaño de la prueba, no de cómo se elige) |
| Validación | 1 año fijo (163 graves) | 5 pliegues con los 577 graves del entrenamiento |
| Coherencia con el estudio | Simula un pronóstico, que el estudio no busca | Describe asociaciones del período completo, como dicen las RQ |
| Qué se pierde | — | La evaluación «hacia adelante». Se recupera con un experimento aparte: entrenar con 2020-2023 y probar con 2024 (tarea 2) |

Un estudio de 2026 con 588.023 siniestros usa este mismo diseño: 80/20 estratificado, validación cruzada de 5 pliegues en el entrenamiento y una prueba temporal aparte. Una revisión sistemática del mismo año encontró validación cruzada en 22 % de los estudios, división aleatoria en otro 22 % y división temporal en solo 3. Otro trabajo advierte que una división aleatoria puede ocultar cambios de registro entre años. Hay que verificar estas citas antes de usarlas en el informe.

**Hallazgo al aplicar el cambio:** el registro cambió en 2023. El conductor principal figura como «dado a la fuga» en 12 siniestros de 2020-2022 y en 73 de 2023-2024. La familia `dos_ruedas` también pasa de 30-39 siniestros al año a 84-87. La comprobación temporal de la tarea 2 y la estabilidad por año de la tarea 4 deben comentarlo.

Ya está hecho: `01_integracion` asigna la partición con `train_test_split(stratify=año_grave, test_size=0.20, random_state=42)`; `02` y `03` se re-ejecutaron y sus cifras se actualizaron; también se actualizaron el diccionario, `docs/`, README, AGENTS.md y las dos copias de la skill. `informe/informe.md` (fase 1, ya entregada) no se tocó: se reescribe en la tarea 7. La copia de `entregable/` tampoco se tocó.

## Decisiones pendientes del equipo (antes de la tarea 2)

1. **RQ1 y objetivos 1 a 3 dicen «validación temporal».** Propuesta para RQ1: «¿Qué atributos del siniestro, del conductor y de la vía se asocian a que un siniestro sea grave, y cuánto mejora la clasificación al sumar la información del parte policial, del conductor y de OSM?». La validación se describe en métodos. La skill prohíbe cambiar las RQ sin pedirlo al equipo.
2. **Repositorio en GitHub para publicar la app** (Streamlit Community Cloud lee desde GitHub). Hay que definir si es público, quién lo crea y que no suba `datos/crudos/` (309 MB; GitHub rechaza archivos de más de 100 MB).
3. **Gradient boosting:** `HistGradientBoostingClassifier` de scikit-learn basta. LightGBM y SHAP son opcionales y no entran salvo que el equipo los pida.

## Revisión: fallas probables que ninguna tarea prueba por sí sola

1. **Fuga dentro de la validación cruzada:** la codificación, el escalado y SMOTENC se ajustan fuera del pliegue. Se espera un `Pipeline` completo, ajustado por pliegue. El test está en la tarea 2.
2. **La prueba se mira más de una vez,** o el umbral se ajusta con la prueba. Se espera que `umbral.json` exista antes de calcular `metricas_prueba.csv`, y que la prueba se evalúe en una sola celda. El test está en la tarea 2.
3. **Un mapa o un archivo de la app expone un punto exacto:** un hexágono con 1 siniestro, o columnas `lat`, `lon`, `x_utm_m` o `y_utm_m` en `app/datos_app/`. Se espera que no haya coordenadas por fila y que todos los conteos sean de 2 o más. Los tests están en las tareas 1 y 6.
4. **Una regla con `grave` en el antecedente,** o una regla hecha solo de ítems «desconocido». Se espera que esas reglas se descarten. El test está en la tarea 4.
5. **Un filtro de la app deja cero filas** (por ejemplo, General Lagos, rural y 2020). Se espera un aviso en vez de un error. El test está en la tarea 6.

---

### Tarea 1: Entorno y paquete común `siniestros/`

**Archivos:**
- Modificar: `proyecto/requirements.txt` (agregar `imbalanced-learn==0.14.2`, `mlxtend==0.25.0`, `scipy` fijado a la versión que resuelva uv, `streamlit==1.67.0`, `plotly==7.1.0`, `pydeck==0.9.3`, `joblib` y `pytest`)
- Crear: `proyecto/siniestros/__init__.py`, `proyecto/siniestros/config.py`, `proyecto/siniestros/evaluacion.py`, `proyecto/siniestros/privacidad.py`
- Test: `proyecto/tests/test_config.py`, `proyecto/tests/test_evaluacion.py`, `proyecto/tests/test_privacidad.py`

**Interfaces que produce:**
- `config.RAIZ: Path` (carpeta `proyecto/`), `config.PROCESADOS`, `config.RESULTADOS`, `config.SEMILLA = 42`, `config.N_PLIEGUES = 5`.
- `config.GRUPOS: dict[str, list[str]]`:
  - `base` = `["hora", "mes", "dia_semana", "zona", "comuna_grupo", "en_ruta", "periodo_covid"]`
  - `parte` = `["tipo_grupo", "causa_grupo", "ubicacion_grupo", "bicicleta", "motocicleta"]`
  - `conductor` = `["con_conductor", "sexo_conductor", "edad_conductor", "edad_desconocida", "vehiculo_grupo", "simetria_vehicular"]`
  - `osm` = `["clase_via", "maxspeed_cat", "lanes_cat", "dist_colegio_m", "dist_salud_m"]`
- `config.CONJUNTOS: dict[str, list[str]]`: las 8 combinaciones `base`, `base+conductor`, `base+osm`, `base+conductor+osm` y las mismas `+parte`.
- `config.PROHIBIDAS: set[str]` = `{"fallecidos", "graves", "total_lesionados", "grave", "id_siniestro", "anio", "particion", "lat", "lon", "x_utm_m", "y_utm_m"}`.
- `evaluacion.metricas_binarias(y: np.ndarray, prob: np.ndarray, umbral: float) -> dict[str, float]`, con las claves `pr_auc`, `roc_auc`, `f1`, `recall`, `precision` y `brier`.
- `evaluacion.umbral_max_f1(y, prob) -> float`.
- `evaluacion.intervalo_bootstrap(y, prob, umbral, metrica: str, n: int = 1000, semilla: int = 42) -> tuple[float, float]`, al 95 % por percentiles.
- `evaluacion.wilson(exitos: int, n: int) -> tuple[float, float]`.
- `privacidad.hexagonos(x_m: np.ndarray, y_m: np.ndarray, lado_m: float = 250, minimo: int = 2) -> pd.DataFrame`, con las columnas `hex_id`, `x_centro`, `y_centro` y `n`, y solo hexágonos con `n >= minimo`.

- [ ] **Paso 1: escribir los tests que fallan**
  - `test_grupos_suman_23_y_existen_en_la_vista`: la unión de `GRUPOS` tiene 23 columnas, todas presentes en `vista_clasificacion.csv`, y ninguna está en `PROHIBIDAS`.
  - `test_conjuntos_son_8`: `len(CONJUNTOS) == 8`, y `parte` está en exactamente 4 de ellos.
  - `test_metricas_modelo_perfecto`: con `y=[0,0,1,1]` y `prob=[.1,.2,.8,.9]`, `metricas_binarias(..., 0.5)` da `pr_auc == 1.0`, `f1 == 1.0` y `recall == 1.0`.
  - `test_bootstrap_contiene_estimacion`: con datos sintéticos de semilla 42, el intervalo de `recall` contiene el recall puntual y `low < high`.
  - `test_wilson_conocido`: los dos límites de `wilson(721, 6129)` rodean 721/6129 = 0,1176 y quedan a menos de 0,01 de ese valor.
  - `test_hexagonos_omite_unitarios`: 3 puntos juntos y 1 aislado dan un hexágono con `n == 3`, y el aislado no aparece.
- [ ] **Paso 2:** ejecutar `python -m pytest tests -q`. Se espera que falle porque `siniestros` no existe.
- [ ] **Paso 3:** implementar los tres módulos. Para `hexagonos`, usar una grilla axial de hexágonos sobre coordenadas en metros; no se necesita otra biblioteca.
- [ ] **Paso 4:** ejecutar los tests. Se espera PASS.
- [ ] **Paso 5:** actualizar el README (estructura y cómo correr los tests). Sin commit, salvo que el usuario lo pida.

### Tarea 2: `04_clasificacion.ipynb` (RQ1)

**Archivos:**
- Crear: `proyecto/notebooks/04_clasificacion.ipynb`
- Crear: `proyecto/resultados/clasificacion/` con:
  - `metricas_cv.csv`, una fila por modelo × conjunto × tratamiento del desbalance;
  - `umbral.json`, `metricas_prueba.csv` y `metricas_temporal_2024.csv`;
  - `importancia_permutacion.csv`, `coeficientes_logistica.csv` y `errores_prueba.csv`;
  - `curvas_pr.csv` y `modelo_final.joblib`.
- Crear: figuras `informe/figuras/fig10_*.png` a `fig13_*.png`
- Test: `proyecto/tests/test_resultados_clasificacion.py`

**Interfaces:** consume `config.GRUPOS`, `config.CONJUNTOS`, `evaluacion.*` y `vista_clasificacion.csv`. Produce los archivos de arriba. La tarea 6 lee `metricas_cv.csv`, `metricas_prueba.csv`, `importancia_permutacion.csv` y `curvas_pr.csv`.

**Diseño experimental (fijo antes de ejecutar):**

| Elemento | Valor |
|---|---|
| Modelos | `DummyClassifier(strategy="prior")`, `LogisticRegression(max_iter=2000)`, `DecisionTreeClassifier`, `RandomForestClassifier`, `HistGradientBoostingClassifier` |
| Preprocesamiento | `ColumnTransformer`: `OneHotEncoder(handle_unknown="ignore")` en las categóricas y `StandardScaler` en las numéricas (este último solo para la logística), dentro del pipeline |
| Desbalance | sin corregir, `class_weight="balanced"` (en HGB, `class_weight` también) y `SMOTENC` dentro de un `imblearn.pipeline.Pipeline` |
| Búsqueda | `RandomizedSearchCV(n_iter=20, scoring="average_precision", cv=StratifiedKFold(5, shuffle=True, random_state=42))` |
| Orden | (a) comparar los 5 modelos × 3 tratamientos con el conjunto completo (`base+conductor+osm+parte`); (b) con el mejor modelo y con la logística, los 8 conjuntos (respuesta a RQ1: cuánto aporta cada fuente) |
| Métrica principal | PR-AUC (media ± desviación en los 5 pliegues); también F1, recall de grave, ROC-AUC y Brier |
| Umbral | `umbral_max_f1` sobre las predicciones fuera de pliegue del modelo elegido, guardado en `umbral.json` |
| Prueba | una celda: reajustar con todo el entrenamiento, predecir la prueba y calcular las métricas con IC bootstrap de 1.000 réplicas |
| Comprobación temporal | entrenar el mismo pipeline (mismos hiperparámetros) con todas las filas de 2020-2023 y probar con 2024; comentar el cambio de registro de fuga y dos ruedas |
| Fuga residual aceptada | la mediana de edad (37) y la agrupación de categorías raras de `03` usan todo el entrenamiento, no cada pliegue; el efecto es mínimo y se declara en Limitaciones |
| Interpretación | importancia por permutación (PR-AUC) en los pliegues, coeficientes de la logística como razones de odds y matriz de confusión con falsos negativos por tipo de siniestro |

- [ ] **Paso 1: tests que fallan** (`test_resultados_clasificacion.py`, se saltan si falta `resultados/clasificacion/`):
  - `metricas_cv.csv` tiene 15 filas en la comparación (a) y 16 en la (b) (8 conjuntos × 2 modelos), `pr_auc` entre 0 y 1, y la PR-AUC del Dummy cerca de 0,118 (± 0,02).
  - `umbral.json` tiene la clave `umbral`, con un valor entre 0 y 1, y su fecha de modificación es anterior a la de `metricas_prueba.csv`.
  - `metricas_prueba.csv` tiene una sola fila de modelo, con columnas `*_ic_inf` y `*_ic_sup`.
  - Ninguna columna de `importancia_permutacion.csv` (`variable`) está en `config.PROHIBIDAS`.
  - `test_pipeline_ajusta_en_pliegue`: el objeto guardado es un `Pipeline` cuyo primer paso es el `ColumnTransformer`, no una matriz ya transformada.
- [ ] **Paso 2:** ejecutar los tests. Se espera que se salten o fallen.
- [ ] **Paso 3:** escribir el notebook en este orden: carga y conjuntos → línea base → comparación (a) → comparación (b) → umbral → prueba (una vez) → comprobación temporal → interpretación → errores → conclusiones para RQ1.
- [ ] **Paso 4:** ejecutar el notebook y luego los tests. Se espera PASS. Pasar las cifras de las salidas al texto.
- [ ] **Paso 5:** escribir `docs/04_clasificacion.md` (explicación simple) y cerrar el bead `sin-arg`.

### Tarea 3: `05_clustering.ipynb` (RQ2)

**Archivos:**
- Crear: `proyecto/notebooks/05_clustering.ipynb` y `proyecto/resultados/clustering/`, con:
  - `seleccion_k.csv` y `perfiles_kmeans.csv`;
  - `estabilidad.csv`;
  - `asignacion.csv` (`id_siniestro`, `grupo_kmeans`, `grupo_hdbscan`);
  - `zonas_densas_hex.csv` (solo hexágonos, `n >= 2`).
- Crear: figuras `fig14_*` a `fig17_*`
- Test: `proyecto/tests/test_resultados_clustering.py`

**Interfaces:** consume `vista_clustering.csv` (constantes `COLUMNAS_KMEANS` y `COLUMNAS_DBSCAN` de `03`) y `privacidad.hexagonos`.

**Diseño fijo:**
- **k-means** con `n_init=20` y k de 2 a 10. Se elige k con silueta (muestra de 3.000, semilla 42), Davies-Bouldin, Calinski-Harabasz y codo. A igual calidad se prefiere el k más chico que se pueda interpretar.
- **Estabilidad:**
  - ARI medio entre 50 ajustes sobre muestras bootstrap del entrenamiento;
  - ARI entre las etiquetas que los centroides del entrenamiento dan a la prueba y un k-means ajustado solo con la prueba;
  - ARI entre la versión base y una versión con las 19 indicadoras escaladas para igualar la varianza del bloque numérico (sensibilidad al 44,8 % de la varianza).
- **Perfiles:** % de graves con IC de Wilson, tipo, zona, franja y clase de vía dominantes por grupo, y lift de grave frente al 11,76 %.
- **Densidad:**
  - DBSCAN sobre `x_utm_m` e `y_utm_m`, con `min_samples=10` y `eps` del codo del gráfico de distancia al 10.º vecino;
  - `HDBSCAN(min_cluster_size=15)` como contraste;
  - se reporta el número de zonas, el % de ruido y el % de graves por zona;
  - las zonas se publican agregadas en hexágonos, nunca como puntos.

- [ ] **Paso 1: tests que fallan:**
  - `seleccion_k.csv` tiene k de 2 a 10, con las columnas `silueta`, `davies_bouldin` y `calinski_harabasz`;
  - `asignacion.csv` tiene 6.129 filas y ninguna columna de coordenadas;
  - en `zonas_densas_hex.csv`, `n.min() >= 2`;
  - en `perfiles_kmeans.csv`, la suma de `n` es 6.129.
- [ ] **Paso 2:** ejecutar los tests. Se espera que se salten o fallen.
- [ ] **Paso 3:** escribir y ejecutar el notebook en este orden: selección de k → ajuste → estabilidad → sensibilidad al peso → perfiles → DBSCAN y HDBSCAN → mapa hexagonal → conclusiones para RQ2.
- [ ] **Paso 4:** ejecutar los tests. Se espera PASS. Escribir `docs/05_clustering.md`.

### Tarea 4: `06_reglas.ipynb` (RQ3)

**Archivos:**
- Crear: `proyecto/notebooks/06_reglas.ipynb` y `proyecto/resultados/reglas/`, con:
  - `reglas_candidatas.csv` y `reglas_finales.csv`;
  - `reglas_por_anio.csv`.
- Crear: `proyecto/siniestros/reglas.py`
- Test: `proyecto/tests/test_reglas.py`

**Interfaces:**
- `reglas.a_matriz(items: pd.Series) -> pd.DataFrame`, con una columna booleana por ítem a partir de `transacciones_reglas.csv` (separador `;`).
- `reglas.hacia_grave(frecuentes: pd.DataFrame, min_conf: float, min_lift: float) -> pd.DataFrame`. Deja solo las reglas con consecuente exactamente `{"grave=1"}` y sin `grave=` en el antecedente, y descarta las de antecedente formado solo por ítems que terminan en `=desconocido` o `=desconocida`.
- `reglas.sin_redundancia(reglas) -> pd.DataFrame`. Descarta una regla si alguna regla con un subconjunto propio de su antecedente tiene un lift mayor o igual.

**Umbrales fijados antes de minar:**

| Umbral | Valor | Equivale a |
|---|---|---|
| `min_support` | 0,005 | 31 siniestros o más |
| `max_len` | 4 | antecedente de hasta 3 ítems |
| `min_conf` | 0,25 | cerca del doble del 11,76 % base |
| `min_lift` | 1,5 | |

- Las reglas se minan **solo con el entrenamiento** y su confianza y su lift se re-calculan en la prueba.
- **Significancia:** Fisher exacto unilateral (antecedente × grave) por regla y Benjamini-Hochberg con `scipy.stats.false_discovery_control`, q < 0,05.
- **Repetición entre años (RQ3):** soporte, confianza y lift por año (2020 a 2024). Una regla «se repite» si su lift es mayor que 1 en al menos 4 de 5 años. Las reglas con ítems de fuga o dos ruedas se marcan aparte por el cambio de registro de 2023.
- Hay que reportar cuántas reglas quedan tras cada filtro.

- [ ] **Paso 1: tests que fallan** (`test_reglas.py`, con datos sintéticos):
  - `hacia_grave` descarta `{grave=0} -> {grave=1}` y `{maxspeed=desconocido} -> {grave=1}`, y conserva `{tipo=ATROPELLO} -> {grave=1}`;
  - `sin_redundancia` descarta `{tipo=ATROPELLO, zona=URBANA}` cuando `{tipo=ATROPELLO}` tiene un lift igual o mayor;
  - `a_matriz` aplicada a `"a=1;b=2"` da 2 columnas booleanas.
- [ ] **Paso 2:** ejecutar los tests. Se espera FAIL.
- [ ] **Paso 3:** implementar `reglas.py`. Ejecutar los tests; se espera PASS.
- [ ] **Paso 4:** escribir y ejecutar el notebook en este orden: matriz → FP-Growth → reglas hacia grave → redundancia → Fisher y BH → validación en prueba → estabilidad por año → interpretación de las 10 a 15 reglas finales → conclusiones para RQ3.
- [ ] **Paso 5:** agregar un test de resultados: en `reglas_finales.csv` todas las filas tienen `q_bh < 0.05` y ninguna tiene `grave` en el antecedente. Escribir `docs/06_reglas.md`.

### Tarea 5: `07_contexto_nacional.ipynb` (objetivo 5)

**Archivos:** crear `proyecto/notebooks/07_contexto_nacional.ipynb` y `proyecto/resultados/contexto/comparacion_nacional.csv`.

- Leer `datos/crudos/siniestros_nacional_2020_2025.csv`, filtrar 2020-2024 y definir `grave` igual que en `01` (`FALLECIDOS > 0` o `GRAVES > 0`).
- Calcular el % de graves por año para Arica y para el país, con IC de Wilson (`evaluacion.wilson`), y repetirlo por tipo de siniestro y por zona.
- Agregar en el texto la limitación de que el registro puede diferir entre regiones.
- [ ] **Paso 1: test:** `comparacion_nacional.csv` tiene las columnas `ambito`, `anio`, `n`, `graves`, `pct`, `ic_inf` e `ic_sup`, y el total de Arica es 6.129.
- [ ] **Paso 2:** ejecutar el notebook y luego el test. Se espera PASS.

### Tarea 6: App Streamlit

**Archivos:**
- Crear: `proyecto/app/Inicio.py`, `proyecto/app/pages/1_Exploracion.py`, `2_Clasificacion.py`, `3_Clustering.py`, `4_Reglas.py`, `5_Conclusiones.py`, `proyecto/app/comun.py` (carga con `st.cache_data`, textos de fuentes y limitaciones), `proyecto/app/requirements.txt` y `proyecto/app/.streamlit/config.toml`.
- Crear: `proyecto/scripts/exportar_app.py`, que copia y agrega en `proyecto/app/datos_app/` solo lo que la app necesita, sin coordenadas por fila y sin superar 50 MB en total.
- Test: `proyecto/tests/test_app.py` con `streamlit.testing.v1.AppTest`.

**Módulos** (sección 4.1 del enunciado):

| Módulo | Página | Contenido |
|---|---|---|
| 1 | Inicio | Problema, objetivo, fuentes con licencia y las tres RQ |
| 2 | Exploración | Filtros (año, comuna, zona, tipo), % de graves con IC, nulos y mapa hexagonal |
| 3 | Clasificación | Comparación de modelos, curvas PR, aporte de cada fuente, importancia y la advertencia de que el modelo describe y no predice |
| 4 | Clustering | Perfiles de grupos, estabilidad y zonas densas en hexágonos |
| 5 | Reglas | Tabla filtrable por lift o ítem y gráfico por año |
| 6 | Conclusiones | Respuestas a RQ1-RQ3, recomendaciones y limitaciones |

- [ ] **Paso 1: tests que fallan:**
  - cada página corre con `AppTest.from_file(...).run()` sin excepciones;
  - en Exploración, un filtro que deja 0 filas muestra `st.warning` y no lanza excepción;
  - ningún CSV de `app/datos_app/` tiene las columnas `lat`, `lon`, `x_utm_m` o `y_utm_m`;
  - todo archivo de hexágonos tiene `n >= 2`.
- [ ] **Paso 2:** ejecutar los tests. Se espera FAIL.
- [ ] **Paso 3:** implementar `exportar_app.py`, `comun.py` y las 6 páginas.
- [ ] **Paso 4:** ejecutar los tests (se espera PASS) y abrir la app con `streamlit run app/Inicio.py` para revisarla a mano. Probar en un ancho de celular.
- [ ] **Paso 5: publicar** (requiere la decisión pendiente 2): repositorio en GitHub con `app/`, `siniestros/` y `app/datos_app/`, y despliegue en Streamlit Community Cloud con Python 3.12. Agregar el enlace al README y al informe.

### Tarea 7: Informe final con estructura de artículo

**Archivos:** modificar `proyecto/informe/informe.md`, `proyecto/scripts/informe_cuerpo.py` (si cambian los estilos) y regenerar `informe.docx` con `scripts/generar_informe.ps1`.

**Estructura** (sección 3 del enunciado): Título, Resumen (150 a 250 palabras, con resultados reales), 4 a 6 palabras clave, 1 Introducción (con un párrafo de contribuciones), 2 Trabajos relacionados, 3 Materiales y métodos (3.1 fuentes, 3.2 CRISP-DM, 3.3 preprocesamiento resumido desde la fase 1, 3.4 técnicas, 3.5 diseño experimental con la partición estratificada, la comprobación temporal y los umbrales fijados de antemano, 3.6 herramientas y versiones), 4 Resultados por RQ, 5 Discusión, 6 Aplicación web, 7 Limitaciones y amenazas a la validez, 8 Conclusiones y trabajo futuro, y Referencias.

- [ ] **Paso 1:** reescribir según la estructura. Cada cifra debe salir de `resultados/` o de un notebook. Citar solo trabajos verificados.
- [ ] **Paso 2:** en Discusión, contrastar con la Tabla 1 del estado del arte (atropello y vulnerables, velocidad con zona) y explicar el cambio de registro de 2023.
- [ ] **Paso 3:** generar el docx, exportar el PDF y revisar las páginas, como en la fase 1.
- [ ] **Paso 4:** actualizar `docs/explicacion.md` con las respuestas a las RQ.

### Tarea 8: Presentación final y entregable

- [ ] **Paso 1:** preparar una presentación de 12 a 15 diapositivas, centrada en el conocimiento descubierto, con una diapositiva de demo de la app (sección 7 del enunciado).
- [ ] **Paso 2:** armar `entregable_final/` como copia, igual que en la fase 1:
  - informe, presentación, `notebooks/` (01 a 07), `siniestros/` y `app/`;
  - `datos/` (crudos, procesados y diccionario) y `resultados/` (con `modelo_final.joblib`);
  - `requirements.txt`, README con instrucciones para reproducir y ejecutar la app, y el enlace publicado.
- [ ] **Paso 3:** ejecutar los 7 notebooks y los tests dentro de `entregable_final/` y comprobar que los CSV y los resultados coinciden (md5) con el proyecto.

## Orden y dependencias

```
T0 (hecha) → T1 → T2 ─┐
                T1 → T3 ─┼→ T6 → T7 → T8
                T1 → T4 ─┤
                T1 → T5 ─┘
Decisión 1 (RQ1) antes de redactar T2 y T7. Decisión 2 (GitHub) antes del paso 5 de T6.
```

T2, T3, T4 y T5 son independientes entre sí después de T1, así que se pueden repartir entre los tres integrantes.
