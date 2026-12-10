# Plan de experimentos, ronda 1

Cierra la lista de la **ronda 1** de clasificación, clustering y reglas. Las tareas 3
(clasificación), 5 (clustering) y 6 (reglas) ejecutan exactamente estas filas, ni más ni
menos. La ronda 2 (afinado de las 2 o 3 mejores) se decide después, con los resultados.

Fuentes: `codex.md`, `opencode.md`, `literatura.md`, la spec
(`docs/superpowers/specs/2026-11-29-experimentacion-design.md`, secciones 5 y 5.3) y los
resultados agregados de `contexto_para_agentes.md`.

| Etapa | Tope | Experimentos en la lista |
|---|---|---|
| Clasificación | 40 | 40 (C01 a C40) |
| Clustering | 15 | 15 (K01 a K15) |
| Reglas | 10 | 10 (R01 a R10) |

## 1. Qué sabemos y qué apuesta sale de ahí

**Punto de partida (CV de 5 pliegues en el entrenamiento de Arica, HGB sin corregir).**
PR-AUC 0,383 con `base+osm+parte`, 0,377 con `base+parte`, 0,172 con `base` y 0,118 el
dummy. En la prueba de Arica: 0,375 [0,302 a 0,461], recall 0,479 y precisión 0,369 al
umbral 0,213. En la comprobación temporal 2020-2023 a 2024: 0,353 [0,285 a 0,442].

**Dónde se pierde el rendimiento.** De los 75 graves no detectados en la prueba, 53 son
colisiones y choques (38 de colisión y 15 de choque). Recall por tipo: atropello 0,759,
volcadura 0,739, colisión 0,191 y choque 0,000 (0 de 15).

| Segmento | Siniestros | Graves | Tasa |
|---|---|---|---|
| Arica, colisiones + choques, entrenamiento | 3.805 | 286 | 7,5 % |
| Arica, colisiones + choques, prueba | 949 | 62 | 6,5 % |
| Resto del país, colisiones + choques, entrenamiento | 242.832 | 17.637 | 7,3 % |
| Resto del país, colisiones + choques, prueba | 60.586 | 4.396 | 7,3 % |

Con 286 graves, Arica sola casi no puede aprender interacciones en este segmento. El país
sí, con 17.637 graves reales. De ahí sale la apuesta principal.

**Apuesta.** El grueso del presupuesto va a variables que separen un choque o colisión
grave de uno leve, a modelos segmentados y a datos nacionales. El desbalance queda en un
bloque acotado de 13 configuraciones (C28 a C40).

### Qué tomamos de cada fuente

| Fuente | Se adopta | No se adopta |
|---|---|---|
| Codex | Ablaciones por bloques (detalle del parte, luego composición, luego contexto). CatBoost poco profundo y logística con interacciones. Especialista conjunto de colisión y choque que conserve el tipo como predictor. Tres ajustes nacionales: país solo, país + Arica y Arica sola. Métrica por tipo con denominadores. Con confianza 0,25 y prevalencia 11,8 % el lift mínimo implícito es 2,12. Subgrupos con `pysubgroup` dentro de cada tipo. Gi* sobre conteos más proporción suavizada. | Modelo exclusivo de choques como primera apuesta (101 graves en el entrenamiento). Repetir SMOTENC 50/50. |
| opencode | Mismo diagnóstico y misma prioridad. Incluir un bloque de 14 configuraciones de desbalance. Corrección de probabilidad por submuestreo nacional `p = p_s / (p_s + (1 - p_s)/q)`. Sospecha sobre `n_conductores_hombres`. Revisar que `PROHIBIDAS` no sea la lista completa. | Naive Bayes como finalista, GMM sobre categóricas sin tratar y CBA sin librería. Gran parte de sus tablas son listas de palabras sueltas y no se usaron. |
| Literatura | Rango esperado de PR-AUC y ROC-AUC (filas 1 y 2). Segmentar con k-prototypes y modelar cada grupo (fila 4). Submuestreo por clusters (fila 3). Gi* con FDR (filas 7 y 8). `pysubgroup` (filas 10 a 12). | Gower no tiene respaldo propio en la literatura recuperada. |

Revisión de una duda de Codex: la llave `id_siniestro` es única en toda la base (367.527
valores distintos, igual que la llave `anio + id_siniestro`), así que `asignar_particion`
no mezcla años. Sigue pendiente la verificación de `ubicacion_detalle` y `n_vehiculos`
(sección 6).

## 2. Reglas comunes de la ronda 1

**Datos (columna «datos»).**

- **Arica**: CV de 5 pliegues sobre el entrenamiento de Arica (4.903 siniestros).
- **País a Arica**: ajuste solo con el entrenamiento del resto del país, evaluado en los pliegues de Arica.
- **País + Arica**: el entrenamiento del resto del país se agrega al ajuste de cada pliegue; se evalúa siempre en el pliegue de Arica.
- Modelos nacionales sin OSM. Todo remuestreo y todo target encoding van dentro del pliegue.

**`V*`.** Vista ganadora del bloque A: la de mayor PR-AUC de CV entre C03 y C06; si los IC
pareados la separan poco, gana la más simple. Las filas C07 a C15, C18, C19 y
C28 a C40 usan `V*`. Donde una fila aplica `INTERACCIONES` (C07, C13, C19), solo
entran los pares cuyas dos columnas estén en `V*`; el resto se omite. Se fija por escrito en el registro antes de correr el bloque B.

**Presupuesto de búsqueda.** 20 combinaciones aleatorias de hiperparámetros por
configuración de A a E (spec 4, «Cómputo»). El bloque F no busca: reutiliza los
hiperparámetros del control C28.

**Métricas por experimento.** Todas llevan PR-AUC de CV (media y sd), ROC-AUC, Brier,
recall y precisión al umbral de máximo F1 y precisión a recall 0,60 (spec 5.1).
Además, la columna **Sub** declara la métrica obligatoria en colisiones + choques:

- **S1**: PR-AUC y recall de graves, dentro de las filas `COLISION` y `CHOQUE` de los
  pliegues, con las predicciones fuera de pliegue, al umbral global y a igual número de
  alertas globales.
- **S2**: lo mismo, pero el comparador es C01 restringido a las mismas filas (no el
  PR-AUC global), porque el segmento tiene otra tasa base. Se reportan siempre `n` y
  graves del segmento.

Una mejora cuenta solo si el IC del bootstrap pareado de la diferencia de PR-AUC excluye
0. En el segmento solo se declara mejora si además aparece en S1.

**Sensibilidades (ronda 2, no cuentan en el tope).** Composición sin `n_vehiculos` ni
`n_conductores_hombres`; ajuste temporal 2020-2023 a 2024 con filas nacionales cortadas
igual; calibración isotónica del finalista.

## 3. Clasificación (40)

### A. Variables sobre HGB, Arica (10)

| id | vista | datos | algoritmo | tratamiento | hipótesis | Sub |
|---|---|---|---|---|---|---|
| C01 | `base+osm+parte` | Arica | HGB | Control actual, se reejecuta para guardar predicciones fuera de pliegue | Reproduce 0,383 de CV | S1 |
| C02 | `base+parte` | Arica | HGB | Control sin OSM | Reproduce 0,377. Es la referencia de los modelos nacionales | S1 |
| C03 | `arica_base+parte+detalle` | Arica | HGB | `tipo_detalle` (24 niveles), `causa_detalle` (62) y `ubicacion_detalle` (23) sin agrupar. Categorías con menos de 20 casos pasan a `OTRA` dentro del pliegue | El detalle separa colisión frontal, lateral o por alcance, y choque con objeto. Mejora más en S1 que en lo global | S1 |
| C04 | `arica_base+parte+composicion` | Arica | HGB | Composición de todos los conductores: `n_vehiculos`, pesado, bus, moto, bici, `servicio_grupo`, edad mínima y máxima, hombres | La combinación de vehículos (moto con pesado, pesado con liviano) explica la gravedad de la colisión | S1 |
| C05 | `arica_base+parte+detalle+composicion` | Arica | HGB | Detalle más composición | Se suman: la mejora conjunta supera a cada bloque por separado | S1 |
| C06 | `arica_base+osm+parte+detalle+composicion` | Arica | HGB | C05 más OSM (clase de vía, velocidad, carriles, distancias) | OSM aporta poco, como antes (+0,006), pero la velocidad máxima pesa más en colisiones | S1 |
| C07 | `V*` | Arica | HGB | Interacciones de `INTERACCIONES` cuyas dos columnas estén en `V*` (tipo × zona, tipo × ruta, moto × ruta, pesado × tipo, tipo_detalle × ubicacion_detalle) más `noche` y `fin_de_semana` derivados | Las interacciones que un árbol pequeño no encuentra con 286 graves ayudan en S1 | S1 |
| C08 | `V*` | Arica | HGB | Hora cíclica (seno y coseno) y franjas, en lugar de la hora entera | Efecto pequeño. Se mide para decidir la codificación | S1 |
| C09 | `V*` + `asimetria_masa` | Arica | HGB | **Asimetría de masa** entre los vehículos de todos los conductores, con cinco clases: un vehículo, solo livianos, liviano con pesado o bus, moto o bici con liviano, moto o bici con pesado o bus | Un choque entre masas muy distintas es más grave. Es la variable más directa para S1 | S1 |
| C10 | `V*` + `categoria_detalle` | Arica | HGB | **Categoría detallada**: combinación ordenada de las categorías CONASET de todos los conductores (por ejemplo `AUTOMOVIL+CAMION`). Las combinaciones con menos de 20 casos pasan a `OTRA` dentro del pliegue | Distingue casos que `hay_pesado` y `hay_moto` mezclan (camión con camioneta o con taxi colectivo) | S1 |

**Columnas derivadas de la tarea 3.** `asimetria_masa` y `categoria_detalle` salen de las filas de
conductor y no existen todavía en la base nacional. La tarea 3 las agrega a
`resumir_conductores` de `exp/base_nacional.py` (con pruebas), vuelve a ejecutar el
cuaderno `e01_base_nacional.ipynb` y recién ahí crea las vistas `V* + asimetria_masa` y
`V* + categoria_detalle` en `exp/vistas.py`. No se agregaron ahora porque no se pueden
probar sin las columnas. `asimetria_masa` usa solo conteos por clase de vehículo de los
conductores, sin pasajeros ni víctimas.

### B. Algoritmos sobre `V*`, Arica (5)

| id | vista | datos | algoritmo | tratamiento | hipótesis | Sub |
|---|---|---|---|---|---|---|
| C11 | `V*` | Arica | LightGBM | Categóricas nativas, `min_data_in_leaf` y `cat_smooth` en la búsqueda | Maneja mejor el detalle de tipo y causa que el HGB con códigos ordinales | S1 |
| C12 | `V*` | Arica | CatBoost | Profundidad 6 o menos, estadísticas de objetivo ordenadas | Gana en categóricas de cardinalidad alta con pocos datos | S1 |
| C13 | `V*` | Arica | Logística L2 | Interacciones de `INTERACCIONES` cuyas columnas estén en `V*`, one-hot, `C` en la búsqueda | Candidata a mejor interpretable. Pierde poco frente a HGB | S1 |
| C14 | `V*` | Arica | EBM (`interpret`) | Hasta 5 interacciones | Cercano a HGB, con explicación por variable. Otra candidata interpretable | S1 |
| C15 | `V*` | Arica | Naive Bayes categórico | Variables discretizadas | Línea base rápida. Mide cuánto aportan las interacciones. No se espera como finalista | S1 |

### C. Vistas de una fuente y antes del hecho (2)

| id | vista | datos | algoritmo | tratamiento | hipótesis | Sub |
|---|---|---|---|---|---|---|
| C16 | `antes_del_hecho` | Arica | HGB | Solo lugar, fecha, hora y vía; sin tipo ni causa | PR-AUC cercano a 0,19 (la etapa anterior midió `base+osm` en 0,194). Es la gravedad dado que ocurre un siniestro. Finalista «antes del hecho» | S1 |
| C17 | `minima_parte` | Arica | HGB | Seis variables | Pierde poco frente a `base+parte` (0,377). Si es así, el techo no depende de tener muchas variables | S1 |

### D. Modelos segmentados para colisiones + choques (4)

Solo entran filas con `tipo_grupo` en `SEGMENTO_COLISIONES_CHOQUES`. El segmento se define
por el tipo del parte, nunca por `grave`.

| id | vista | datos | algoritmo | tratamiento | hipótesis | Sub |
|---|---|---|---|---|---|---|
| C18 | `V*` | Arica (286 graves) | HGB | Un modelo propio del segmento | Mejora S2 frente a C01 restringido. Riesgo alto de sobreajuste por 286 graves | S2 |
| C19 | `V*` | Arica | Logística L2 | Modelo propio del segmento, con las interacciones cuyas columnas estén en `V*` | Con tan pocos graves, un modelo simple iguala o supera a C18 | S2 |
| C20 | `nacional_detalle+composicion` | País a Arica (17.637 graves) | LightGBM | Un modelo propio del segmento, sin ajuste con Arica | Transferencia directa: detecta graves de Arica sin haberlos visto | S2 |
| C21 | `nacional_detalle+composicion` | País + Arica | LightGBM | Especialista conjunto de colisión y choque, con `tipo_grupo` y `tipo_detalle` como predictores | Mejor apuesta del bloque: 17.637 graves reales más los de Arica | S2 |

### E. Datos nacionales (6)

| id | vista | datos | algoritmo | tratamiento | hipótesis | Sub |
|---|---|---|---|---|---|---|
| C22 | `nacional_base+parte` | País a Arica | HGB | Sin ajuste con Arica | Rinde menos que C02, pero cerca: los patrones de tipo y causa se parecen | S1 |
| C23 | `nacional_base+parte` | País + Arica | HGB | Peso de muestra igual para todas las filas | Supera a C02 con más graves reales (IC pareado) | S1 |
| C24 | `nacional_detalle+composicion` | País + Arica | LightGBM | Detalle y composición con 289.118 filas del país en el ajuste | Mayor ganancia en S1 que en lo global | S1 |
| C25 | `nacional_detalle+composicion` | País + Arica | CatBoost | `comuna` con estadística de objetivo ordenada (target encoding dentro del pliegue) | La comuna aporta poco sobre `region` y `zona`. Se mide | S1 |
| C26 | `nacional_detalle+composicion` | País + Arica | LightGBM | Submuestreo 1:4 de no graves del resto del país, con corrección de tasa base antes de fijar el umbral | Mismo PR-AUC que C24 en menos tiempo, con Brier bueno tras la corrección | S1 |
| C27 | `nacional_base` | País + Arica | LightGBM | Solo lugar, fecha y hora (versión nacional de «antes del hecho») | Mejor que C16 sin OSM por los datos adicionales. Finalista nacional «antes del hecho» | S1 |

### F. Desbalance, bloque acotado (13 configuraciones)

**Cuenta final: 13 configuraciones, contando cada punto de cada barrido, sobre 2
algoritmos (HGB y LightGBM).** Está dentro de las 10 a 15 de la spec (5.3, «Prioridad»).
No hay sub-ids: cada fila es una configuración.

Vista `V*`, preprocesamiento común (one-hot de las categóricas y hora cíclica) para que
los métodos de vecinos tengan distancias numéricas. El ensamble balanceado usa HGB como
estimador base, de modo que sigue siendo HGB. LightGBM solo corre la pérdida focal. Sin
búsqueda de hiperparámetros: los de C28. Todo remuestreo va dentro del pliegue. Se
informa PR-AUC, recall a 0,5, Brier y segundos para cada configuración (tabla del
reporte).

| id | vista | datos | algoritmo | tratamiento | hipótesis | Sub |
|---|---|---|---|---|---|---|
| C28 | `V*` | Arica | HGB | Solo umbral (máximo F1 y precisión a recall 0,60) más calibración sigmoide. Control del bloque | PR-AUC igual a C01 por construcción. La calibración mejora Brier | S1 |
| C29 | `V*` | Arica | HGB | Pesos moderados con matriz de costos FN:FP de 3:1 (peso positivo 3) | Dentro del ruido en PR-AUC. Sube el recall y empeora la precisión | S1 |
| C30 | `V*` | Arica | LightGBM | Pérdida focal con γ = 1 y calibración | Sin ganancia en PR-AUC. Mejora el recall en el segmento | S1 |
| C31 | `V*` | Arica | HGB | Oversampling aleatorio de graves, estrategia 0,3 | Sin ganancia: duplica casos, no crea señal | S1 |
| C32 | `V*` | Arica | HGB | SMOTENC parcial, estrategia 0,2, solo categóricas | Menos daño que el 50/50, sin mejora clara | S1 |
| C33 | `V*` | Arica | HGB | SMOTENC parcial, estrategia 0,4, solo categóricas | Más sintéticos, peor que C32 | S1 |
| C34 | `V*` | Arica | HGB | Submuestreo aleatorio de no graves a 1:1 | Deja solo unas 1.150 filas: pierde PR-AUC. Marca el extremo | S1 |
| C35 | `V*` | Arica | HGB | Submuestreo aleatorio de no graves a 1:2 | Pierde PR-AUC, mejora el recall | S1 |
| C36 | `V*` | Arica | HGB | Submuestreo aleatorio de no graves a 1:4 | Cercano a C28 en PR-AUC | S1 |
| C37 | `V*` | Arica | HGB | ENN (limpieza de frontera) | Limpia ruido; riesgo de borrar graves informativos | S1 |
| C38 | `V*` | Arica | HGB | Instance Hardness Threshold, con logística como estimador (submuestreo informado) | Mejor que el aleatorio al mismo tamaño, sin superar a C28 | S1 |
| C39 | `V*` | Arica | HGB | SMOTE + Tomek, estrategia 0,3 | Sin ganancia sobre C32 | S1 |
| C40 | `V*` | Arica | HGB como base de EasyEnsemble | Ensamble balanceado | Competitivo en recall, no en PR-AUC | S1 |

**Cobertura de las familias de la spec y lo que se dejó fuera de la ronda 1.**

| Familia de la spec | Qué entra | Qué se deja fuera y por qué |
|---|---|---|
| Oversampling aleatorio y SMOTENC parcial | C31, C32, C33 | Oversampling a 0,2 y 0,4: el 0,3 representa la familia; SMOTENC 0,3: lo cubren 0,2 y 0,4 |
| Submuestreo de no graves a varias razones | C34, C35, C36 | 1:8: es la razón natural (1:7,5) y no cambia nada |
| Limpieza e informado | C37 (ENN), C38 (IHT), Tomek dentro de C39 | Tomek solo: ya va en SMOTE + Tomek. One-Sided Selection: es Tomek con una condensación y no agrega información. NearMiss: elige los no graves más cercanos a los graves y deja puro ruido en datos categóricos. Cluster Centroids: reemplaza casos reales por centroides sobre one-hot |
| Combinaciones | C39 | SMOTE + ENN: variante de C39, con ENN ya medido por separado en C37 |
| Ensambles balanceados | C40 | BalancedRF, BalancedBagging y RUSBoost: son algoritmos nuevos, superarían los dos algoritmos del bloque y repiten el submuestreo por árbol que ya mide C40 |
| Pesos, costo, focal y `scale_pos_weight` | C29, C30 | `scale_pos_weight` con LightGBM: es el mismo peso positivo de C29 |
| Solo umbral | C28 | Sin descarte |

**Cuenta del tope.** A (10) + B (5) + C (2) + D (4) + E (6) + F (13) = 40. El desbalance es
el 32,5 % de las filas; los bloques A a E suman 27 (67,5 %) y concentran el trabajo nuevo
de variables, algoritmos, segmentos y datos nacionales.

## 4. Clustering (15)

Todo el ajuste (k, `eps`, hexágono, pesos) se hace con el entrenamiento de Arica o del
país. La prueba solo confirma. Las asignaciones se calculan con grupos ajustados en el
entrenamiento y aplicados a las demás filas.

**Criterios de cada fila.** Silueta (con Gower cuando corresponda), estabilidad por
bootstrap (ARI medio y mínimo) y **separación de la gravedad**: tasa de graves por grupo
con IC de Wilson, dispersión `S = Σ n_c (p_c − p̄)² / Σ n_c` y diferencia entre el mayor y
el menor grupo. `grave` nunca entra como variable del clustering. Como elegir `k` con la
gravedad guía el resultado hacia el objetivo, esa decisión se congela antes de ver la
prueba. No se publica ningún grupo con n < 10 ni hexágono con n < 2.

| id | vista | datos | algoritmo | tratamiento | hipótesis |
|---|---|---|---|---|---|
| K01 | Vista actual de clustering | Arica | k-means | Control. `k` de 2 a 8, elegido con un criterio compuesto de silueta, estabilidad (ARI mínimo ≥ 0,8) y `S` | Con criterio compuesto el `k` sale entre 2 y 4. `k = 4` hoy: 9,3, 11,1, 11,6 y 18,1 % de graves |
| K02 | Vista actual de clustering | Arica | k-means | Pesos 0,5 y 2 para las variables 0/1 frente a las numéricas | Los pesos cambian los grupos, no la separación de gravedad |
| K03 | Tiempo + tipo (franja, fin de semana, `tipo_grupo`) | Arica | k-modes | `k` de 3 a 6 | Grupos fáciles de leer. Separación de gravedad baja salvo por tipo |
| K04 | Entorno vial (`zona`, `en_ruta`, `clase_via`, `maxspeed_cat`) | Arica | Gower + PAM propio (sin `scikit-learn-extra`) | `k` de 3 a 6 | Separa por zona y vía. Sin ganancia de gravedad sobre tipo y zona |
| K05 | Tipo + causa + vehículos (`tipo_detalle`, `causa_grupo`, `ubicacion_grupo`, pesado, moto, bici) | Arica | k-prototypes | `k` de 3 a 6 | Mejor separación que la vista actual por incluir el tipo detallado |
| K06 | Coordenadas UTM | Arica | DBSCAN | Barrido de `eps` en 100, 200, 300 y 500 m con `min_samples` = 10, elegido con el entrenamiento por silueta, número de grupos y proporción de ruido | El `eps` cambia mucho el resultado: con 100 m casi todo es ruido, con 500 m un solo bloque urbano. Se fija en el entrenamiento (spec 5.3) |
| K07 | Tipo + causa + vehículos | Arica | Gower + HDBSCAN | `min_cluster_size` de 30 a 100 en entrenamiento | Muchos puntos de ruido. Útil para ver grupos extremos |
| K08 | Tiempo + tipo + vehículos, en 10 componentes (PCA de one-hot) | Arica | Mezcla gaussiana (GMM), covarianza diagonal | `k` de 3 a 6 por BIC | Aproxima clases latentes. Sin ganancia sobre k-modes |
| K09 | Detalle + composición, solo colisiones y choques | Arica | k-prototypes | `k` de 3 a 5 | Dentro del segmento hay grupos con tasa de graves que difiere de la media. Se mide con IC |
| K10 | Detalle + composición, solo colisiones y choques | País | k-prototypes | `k` de 3 a 6, muestra de 50.000 para el ajuste y asignación a las demás | Más grupos estables que en Arica. Se compara con K09 |
| K11 | Perfil por comuna (% por tipo, % rural, % nocturno, tasa de graves) | País (comunas con n ≥ 50) | k-means | `k` de 3 a 6, estandarizado | Tipologías de comunas legibles. Con la tasa de graves incluida como descriptor, no como criterio |
| K12 | Hexágonos de 250, 400 y 600 m sobre coordenadas UTM | Arica | Getis-Ord Gi* | Vecindad por lado compartido. Conteo de graves. FDR de Benjamini-Hochberg | Pocos hexágonos con datos: puede salir poco o nada tras FDR (literatura, fila 8) |
| K13 | Mismos hexágonos | Arica | Proporción suavizada (empírica bayesiana) de graves | Solo celdas con n ≥ 10 para mostrar | Separa «mucho volumen» de «más graves». Estable entre 2020-2022 y 2023-2024 |
| K14 | Coordenadas UTM | Arica | HDBSCAN | `min_cluster_size` y `min_samples` por silueta y estabilidad | Concentraciones en el centro urbano y rutas. Compara con K12 |
| K15 | Hexágonos regionales | País | Getis-Ord Gi* | Misma receta que K12, resolución de 1 km | Más potencia que en Arica. Sirve para la vista ciudadana |

## 5. Reglas (10)

Ajuste y filtros con el entrenamiento. La prueba solo confirma confianza y lift. Ningún
antecedente contiene `grave`. Se muestran solo reglas con `n_antecedente` ≥ 10. Se
reporta siempre `n_antecedente`, graves cubiertos, confianza con IC y ganancia sobre la
regla padre.

| id | ítems | datos | algoritmo | tratamiento | hipótesis |
|---|---|---|---|---|---|
| R01 | Ítems actuales | Arica | Apriori | Control con filtros por percentil del entrenamiento: lift mínimo igual al percentil 90 de las 482 reglas y confianza ≥ 0,35 | Hoy el filtro de lift ≥ 1,5 no descarta nada (482 de 482). Con percentiles el filtro de lift sí descarta reglas |
| R02 | Ítems actuales | Arica | Apriori | Soporte mínimo en conteo (≥ 30 siniestros y ≥ 10 graves) más q de Benjamini-Hochberg < 0,01 | Elimina reglas por azar y deja solo las que tienen respaldo en conteo |
| R03 | Ítems simples (tipo, causa, zona, vehículo, franja) | Arica | Apriori, largo máximo 3 | Sin edad, sexo ni distancias | Reglas más cortas y estables entre años |
| R04 | Ítems actuales más composición (moto + pesado, `n_vehiculos`, servicio) | Arica | Apriori | Ítems nuevos de la base ampliada | Aparecen reglas de colisión con moto y pesado |
| R05 | Ítems simples | País | Apriori | Soporte 0,001 en conteo (367.527 transacciones), mismos filtros que R02 | Más reglas estables, con IC más estrechos |
| R06 | Ítems simples | País y Arica | Comparación | Para cada regla de R05, razón de lift Arica sobre el país, con IC | Algunas reglas pesan más en Arica (peatones de madrugada) |
| R07 | Ítems actuales más composición | Arica | `pysubgroup`, WRAcc | Profundidad 2, piso de 50 antecedentes y 10 graves | Encuentra los mismos subgrupos que Apriori con menos reglas (literatura, filas 10 y 11) |
| R08 | Ítems con detalle de tipo y composición, solo colisiones y choques | País | `pysubgroup`, WRAcc | Descubre en el entrenamiento del país y confirma en la prueba del país | Perfiles de colisión grave (moto con pesado, madrugada, ruta) con cobertura alta |
| R09 | Ítems de las reglas de R02 | Arica | Logística penalizada sobre indicadores de reglas | Minería y ajuste dentro de cada pliegue. PR-AUC de CV comparado con C01 | Pierde frente a HGB. Se informa para la comparación con O1 |
| R10 | Ítems de R04 | Arica | Reglas como indicadores dentro de HGB | Mismas reglas, agregadas como variables binarias dentro del pliegue | Sin ganancia: el árbol ya las aprende |

## 6. Verificaciones previas para las tareas 3, 5 y 6

1. **Detalle del parte.** Auditar el significado y el momento de registro de
   `tipo_detalle`, `causa_detalle` y `ubicacion_detalle`. La segunda y tercera se
   normalizan tomando el primer tramo separado por `;`: comprobar qué representa.
2. **`n_vehiculos`.** Cuenta filas de conductores por registro; comprobar que equivale al
   número de vehículos y que su cobertura es estable entre años y regiones. Correr C04 con
   y sin `n_vehiculos` y `n_conductores_hombres` (sensibilidad de ronda 2).
3. **`PROHIBIDAS`.** No es la lista completa de salidas. Antes de cada corrida, además de
   `test_vistas_sin_prohibidas`, verificar que ninguna columna de la vista sea
   `anio`, `fecha`, `id_siniestro`, `particion`, coordenadas ni derivados de víctimas.
4. **Perfiles de clustering actuales.** Los perfiles de `k = 4` suman 6.129 filas (usan
   todas, no solo el entrenamiento). Son una descripción histórica; K01 reajusta con
   entrenamiento.
5. **Candado.** `finalistas.json` fija también configuración, umbral y métricas antes de
   abrir la prueba. La prueba de Arica ya se miró en la etapa anterior: lo nuevo sobre
   esas filas es una comparación de seguimiento, no una confirmación independiente.
6. **Comparación entre alcances.** No mezclar la CV de Arica con la CV nacional ni los
   PR-AUC de poblaciones con distinta tasa base (segmento, país, Arica).

## 7. Cobertura de la sección 5.3 de la spec

| Punto de 5.3 | Dónde se cubre |
|---|---|
| SMOTENC u oversampling aleatorio parcial | C31, C32, C33 |
| Submuestreo de no graves a 1:1, 1:2 y 1:4 (el 1:8 equivale a la razón natural) | C34, C35, C36 |
| Tomek, ENN, One-Sided Selection | C37 (ENN), C39 (Tomek); One-Sided Selection descartado |
| NearMiss, Cluster Centroids, Instance Hardness | C38 (IHT); NearMiss y Cluster Centroids descartados |
| SMOTE + Tomek y SMOTE + ENN | C39 (SMOTE + ENN descartado) |
| EasyEnsemble, BalancedRF, BalancedBagging, RUSBoost | C40 (EasyEnsemble); los otros tres descartados |
| Pesos moderados, costo y focal loss | C29, C30 |
| Solo umbral, con y sin calibración | C28 |
| Submuestreo nacional con corrección de tasa base | C26 |
| Tipo y causa con su detalle; ubicación detallada | C03, C05, C06 |
| Composición de todos los conductores; edad y sexo de cada uno | C04, C05, C06 |
| Asimetría de masa y categoría detallada de los vehículos | C09, C10 (columnas derivadas en la tarea 3) |
| Contexto e interacciones; velocidad OSM | C06, C07 |
| Modelos segmentados para colisiones + choques | C18 a C21 |
| Métrica adicional en colisiones + choques | columna Sub de cada fila |
| Hora cíclica o franjas | C08 |
| Interacciones tipo × zona y moto × ruta | C07 |
| Target encoding de comuna en la vista nacional | C25 |
| Agrupamientos de `tipo_grupo` y `causa_grupo` | C03 frente a C02 |
| `k` con criterio que incluya la gravedad; pesos 0/1 | K01, K02 |
| Tamaño de hexágono y `eps` de DBSCAN | K12 a K15 (hexágonos); K06 (barrido de `eps`) |
| Reglas: umbrales por percentil, soporte en conteo, reglas como clasificador | R01, R02, R09 |
| Precisión a recall 0,60 junto al umbral de máximo F1 | todas las filas de clasificación |

## 8. Experimentos descartados en la ronda 1

**Clasificación**

- **SMOTENC y oversampling al 50/50, y SMOTENC con datos nacionales:** el 84 % de los graves del 50/50 es sintético, ya empeoró la PR-AUC entre 0,074 y 0,086 y no cabe en memoria con 367 mil filas.
- **`class_weight='balanced'` y `scale_pos_weight = n0/n1`:** ya medidos, dentro del ruido en PR-AUC; sobrecorrigen. Solo entran los pesos moderados (C29).
- **XGBoost:** redundante con LightGBM y CatBoost (misma familia).
- **Stacking:** necesita los mejores modelos de la ronda 1; pasa a la ronda 2 con la calibración isotónica.
- **Calibración isotónica:** con 577 graves en el entrenamiento se queda en la sigmoide (C28).
- **GAM con splines:** EBM (C14) cubre el interpretable no lineal.
- **Modelos separados para choque y para colisión:** el choque tiene 101 graves en el entrenamiento de Arica; el especialista conjunto (C21) usa el tipo como predictor.
- **One-Sided Selection, NearMiss, Cluster Centroids, SMOTE + ENN, BalancedRF, BalancedBagging, RUSBoost y los puntos extra de oversampling y de submuestreo (1:8):** ver la tabla de cobertura del bloque F.
- **Modelo exclusivo de choques como primera apuesta (Codex):** misma razón.
- **`solo_conductor`, `solo_osm`, `base+conductor`:** ya medidos en la etapa anterior (PR-AUC 0,254 y 0,194 para los dos últimos). Solo se reejecutan los que aportan al plan (C16, C17).
- **`arica_detalle+composicion` y `nacional_base+conductor+parte` (con atributos del conductor principal):** sensibilidad de la ronda 2; la composición ya resume a todos los conductores.
- **Peso extra a las filas de Arica en el ajuste nacional:** es otro parámetro por buscar; ronda 2 si C23 a C25 muestran sesgo regional.
- **Target encoding de `comuna_grupo` en Arica:** pocas categorías; se prueba solo en la vista nacional (C25).
- **CV anidada completa:** el costo no se justifica; la selección usa IC pareado sobre predicciones fuera de pliegue y la prueba se abre una sola vez.
- **Naive Bayes como finalista:** entra a la lista (C15) solo como línea base.
- **Variables de pasajeros, peatones o conteos de personas:** sesgo de registro y fuga.

**Clustering**

- **KDE:** no da inferencia; Gi* con FDR responde la misma pregunta con significancia.
- **Clases latentes con librería propia:** no hay librería mantenida en los requisitos; el GMM sobre PCA (K08) es la aproximación.
- **k-medoids de `scikit-learn-extra`:** no es compatible con scikit-learn 1.9; se implementa PAM sobre la matriz de Gower.
- **Hexágonos de 100 m:** casi todas las celdas tendrían menos de 2 casos y no pasarían la regla de privacidad.
- **Gower + jerárquico (enlace promedio):** repite lo que ya miden k-prototypes (K05) y Gower + HDBSCAN (K07) sobre la misma vista.
- **Elegir `k` por el grupo con mayor % de graves:** sobreajusta al objetivo.

**Reglas**

- **CBA y RIPPER:** sin librería mantenida en los requisitos; R09 y R10 miden las reglas como clasificador.
- **Reglas con `grave` o derivados en el antecedente:** fuga.
- **Reglas del país con confianza 0,25 y soporte 0,005:** producirían cientos de miles de reglas sin filtro útil (302.026 en Arica con esos umbrales).
- **Confirmar con años de lift mayor que 1 sobre los mismos años del descubrimiento:** aporta poca evidencia adicional (Codex).

## 9. Skills y plugins

**Revisados.**

- `claude plugin list`: `context-mode`, `godot-prompter` (juegos, no aplica), `humanizer-blader`, `session-usage`, `typescript-lsp` y los sincronizados `claude-mem`, `superpowers`, `playwright`, `pr-review-toolkit`, `pyright-lsp`, `commit-commands`, `code-review`, `code-simplifier`, `bash-language-server` y `cowork-plugin-management`.
- Mercados configurados: `claude-plugins-official`, `anthropic-plugin-directory`, `context-mode`, `ponytail`, `taste-skill`, `thedotmack`, `claude-code-lsps`, `humanizer`, `mods-personales` y `godot-prompter-marketplace`.
- En `claude-plugins-official`, los de datos o ML: `data` (Airflow y Astronomer, no aplica), `duckdb-skills`, `mlflow` (seguimiento de agentes), `deepeval`, `fiftyone` (visión), `huggingface-skills`, `databricks` y `datarobot-agent-skills`.
- Skills ya disponibles y útiles: `dataviz` (figuras del reporte), `humanizer` (O7), `anthropic-skills:docx`, `pdf` y `xlsx`, `deep-research`, `graphify` y `agent-reach`. De estas, `agent-reach` no hizo falta: Exa cubrió la búsqueda.

**Instalados: ninguno.** Razones:

- El registro de experimentos es un CSV (`registro_experimentos.csv`); MLflow agrega servidor y dependencias para nada nuevo.
- Pandas y scikit-learn alcanzan para los datos (770 mil filas de personas); no hace falta DuckDB.
- Los de Hugging Face, DataRobot, Databricks y FiftyOne son de otras plataformas.
- `pyright-lsp` ya está activo para el código Python.

**Recomendados para más adelante.**

- `dataviz` al armar las figuras del reporte (tarea de reporte).
- `humanizer` en O7, sobre `informe/informe.md`.
- `duckdb-skills` solo si la base de personas no cabe en los 13,8 GB de memoria.

`experimentacion/requirements.txt` no cambia: `kmodes`, `pysubgroup`, `esda`, `libpysal`,
`lightgbm`, `catboost`, `interpret-core` e `imbalanced-learn` ya están fijados. Gower se
calcula con `scipy` en un módulo propio.

## 10. Vistas y constantes agregadas a `exp/vistas.py`

- `arica_base+parte+detalle` (C03), `arica_base+parte+composicion` (C04),
  `arica_base+parte+detalle+composicion` (C05) y
  `arica_base+osm+parte+detalle+composicion` (C06).
- `SEGMENTO_COLISIONES_CHOQUES` (C18 a C21, S1 y S2) e `INTERACCIONES` (C07, C13, C19).
- Pendiente para la tarea 3: columnas `asimetria_masa` y `categoria_detalle` en `resumir_conductores` y sus vistas (C09, C10).
- Pasan `test_vistas_sin_prohibidas`, más una prueba nueva que comprueba que las
  interacciones usan columnas de la vista y ninguna prohibida.
