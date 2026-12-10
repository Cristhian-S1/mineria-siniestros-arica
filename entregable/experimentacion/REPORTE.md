# Reporte comparativo de la experimentación

Proyecto de siniestros de tránsito, Arica y Parinacota y país, 2020–2024. Rama
`experimentacion`. Diseño: `docs/superpowers/specs/2026-11-29-experimentacion-design.md`.

Este reporte cierra la etapa de experimentación. Compara las alternativas con lo
que hoy está en el informe y en la app («el actual»). **No promueve nada:** la
parte 8 da opciones para que el equipo decida.

**Cómo leer las cifras.** Cada cifra cita su archivo en
`experimentacion/resultados/`. Hay tres niveles de evidencia, y el reporte no los
mezcla:

- **CV:** validación cruzada de 5 pliegues sobre el entrenamiento de Arica (4.903
  siniestros). Con ella se eligió todo.
- **Temporal:** entrena con 2020–2023 y valida con las 1.129 filas de 2024 del
  entrenamiento (114 graves). No toca la prueba.
- **Prueba:** los 1.226 siniestros de prueba de Arica (144 graves), abiertos solo
  para los finalistas congelados en `finalistas.json`.

«Mejora clara» o «empeora claramente» significa que el IC al 95 % de la
diferencia pareada excluye el 0. Si no lo excluye, el reporte dice «sin
diferencia clara», aunque la cifra puntual sea mayor.

Fuente: CONASET, Base de Siniestros y Base de Personas y Vehículos, a partir de
registros de Carabineros (OS2), ArcGIS Hub, descarga del 10-11-2026. Red vial: ©
OpenStreetMap contributors (ODbL).

---

## 1. Resumen

**Qué se probó.** El registro `registro_experimentos.csv` tiene 92 filas:

- clasificación: 51 (40 en la ronda 1, 10 afinados en la ronda 2 y una sensibilidad);
- clustering: 22 (16 en la ronda 1; 3 afinados, la referencia y 2 líneas base en la ronda 2);
- reglas: 19 (10 orígenes, la referencia y 2 bases en la ronda 1; 6 filas de la ronda 2 con sus 2 finalistas).

Se probaron algoritmos nuevos (LightGBM, CatBoost, EBM, Naive Bayes y ensambles
balanceados), 13 tratamientos del desbalance, variables de detalle y de
composición de vehículos, datos nacionales, k-modes, k-prototypes, Gower, GMM,
Gi* sobre hexágonos y subgroup discovery.

**Qué mejoró y qué no.**

| Etapa | Resultado | Cifra clave |
|---|---|---|
| Clasificación | En la prueba de Arica, **ningún finalista mejora de forma clara al actual**. Los modelos entrenados con el país mejoran de forma clara en CV, pero no se confirma en la temporal ni en la prueba. | C26: prueba +0,042 [−0,010; 0,091]; CV +0,051 [0,022; 0,076] (`e02_prueba_arica.csv`, `registro_experimentos.csv`) |
| Clasificación antes del hecho | Con solo lugar, fecha, hora y vía, el modelo **empeora claramente**: no sirve para anticipar la gravedad. | C27: 0,166 frente a 0,375, −0,209 [−0,286; −0,133] (`e02_prueba_arica.csv`) |
| Desbalance | Ningún tratamiento mejora a «sin corregir». Tres empeoran claramente. | SMOTENC 0,4: −0,035 [−0,056; −0,013] (`registro_experimentos.csv`) |
| Clustering | Las tipologías nuevas separan la gravedad mejor que el k-means actual, pero **no superan agrupar por tipo de siniestro**. Su valor es descriptivo, y la prueba de clustering es **exploratoria**, porque se abrió cuatro veces. | K03: ΔV +0,146 [0,032; 0,263] contra REF en la prueba, exploratoria (`e03_prueba_arica.csv`). En el entrenamiento, BASE_TIPO 0,291 frente a K03 0,173 (`e03_comparativo.csv`). |
| Reglas | Las reglas de la ronda 2 mejoran a las de la ronda 1, pero ninguna llega al clasificador actual. En la prueba, su confianza baja. | F2_R07 contra C01: −0,089 [−0,119; −0,060] (`e04_comparativo.csv`) |
| Nacional y ciudadanía | Arica tiene más graves que el resto del país. Cuánto explica la mezcla de tipos depende del detalle. Con el tipo, explica la mitad de la brecha. Con tipo × zona, deja de explicarla y la brecha queda en la gravedad dentro de cada grupo, sobre todo en la zona urbana. | Arica 11,76 % frente al resto, +1,78 pp [0,99; 2,61] (`e05_region.csv`). Mezcla con tipo: 0,92 pp [0,68; 1,17]. Con tipo detallado: 0,75 pp [0,48; 1,02]. Con tipo × zona: 0,22 pp [−0,06; 0,50] (`e05_descomposicion.csv`). |

**La cifra clave.** Con estas fuentes y los candidatos probados, la PR-AUC de
Arica se queda cerca de 0,40. El mejor finalista llega a 0,417 [0,345; 0,502] en la prueba, frente a
0,375 [0,302; 0,461] del actual y 0,118 del dummy (`e02_prueba_arica.csv`). Con
144 graves en la prueba, el IC mide ±0,08, y una ganancia de 0,04 no se puede
confirmar.

**En términos prácticos.** El 20 % de los siniestros de prueba que C24 marca
como más riesgosos reúne 90 de los 144 graves: 62,5 % [55,0; 70,6], tres veces
lo que daría el azar. Con solo lugar, fecha y hora (C27), ese 20 % reúne el
29,2 %. Es una descripción del finalista ya congelado, no una nueva elección
(`e02_captura_prueba.csv`, `scripts/captura_prueba.py`).

**Para el profesor.** Lo honesto es esto:

- Con solo datos de Arica, ninguno de los algoritmos probados supera al actual.
- Con datos del país, la mejora es clara en CV: +0,05 (`registro_experimentos.csv`).
- Esa mejora no se confirma fuera de la CV:
  - en la comprobación temporal baja a +0,01 (C24 +0,007 y C26 +0,013), con IC
    que incluyen el 0 (`e02_temporal.csv`);
  - en la prueba de Arica tampoco se confirma: +0,039 a +0,042, con IC que
    incluyen el 0 (`e02_prueba_arica.csv`).
- El problema no es solo que la prueba sea chica: la temporal también se queda
  corta.
- La conclusión vale para los candidatos que llegaron a la lista final (7.3). No
  demuestra que con estos datos no se pueda lograr nada mejor.

---

## 2. Tabla comparativa por etapa

### 2.1. Clasificación

Diferencia de PR-AUC contra el actual. En CV y en la temporal, el actual es C01:
el modelo de la etapa anterior, HGB sin corregir sobre `base+osm+parte`, CV 0,380.

| id | Qué es | CV: PR-AUC y Δ contra C01 [IC] | Temporal 2024: Δ [IC] | Prueba Arica: PR-AUC [IC] | Prueba: Δ contra el actual [IC] | ROC prueba |
|---|---|---|---|---|---|---|
| ACTUAL | HGB, `base+osm+parte` | 0,380 | 0,333 (valor) | 0,375 [0,302; 0,461] | — | 0,816 |
| R2_C26 | LightGBM nacional, país submuestreado 1:4 y Platt | 0,411; **+0,051 [0,022; 0,076]** | +0,013 [−0,052; 0,073] | 0,417 [0,345; 0,502] | +0,042 [−0,010; 0,091] | 0,831 |
| R2_C24 | LightGBM nacional, `nacional_detalle+composicion` | 0,412; **+0,052 [0,021; 0,078]** | +0,007 [−0,056; 0,070] | 0,414 [0,339; 0,499] | +0,039 [−0,019; 0,094] | 0,824 |
| R2_C09 | HGB Arica, detalle + asimetría de masa | 0,391; +0,011 [−0,005; 0,027] | −0,012 [−0,057; 0,029] | 0,404 [0,332; 0,489] | +0,029 [−0,005; 0,062] | 0,821 |
| R2_C03 | HGB Arica, detalle del parte | 0,389; +0,009 [−0,006; 0,025] | +0,017 [−0,032; 0,057] | 0,402 [0,329; 0,488] | +0,027 [−0,005; 0,057] | 0,818 |
| R2_C14 | EBM interpretable, detalle del parte | 0,392; +0,011 [−0,012; 0,033] | −0,025 [−0,089; 0,035] | 0,365 [0,296; 0,445] | −0,011 [−0,060; 0,037] | 0,795 |
| R2_C27 | LightGBM nacional, antes del hecho | 0,172; **−0,191 [−0,230; −0,155]** | **−0,197 [−0,283; −0,117]** | 0,166 [0,131; 0,219] | **−0,209 [−0,286; −0,133]** | 0,582 |

Fuentes: CV en `e02b_ronda2.csv` (`valor_cv` y `diferencia_vs_C01` con su IC, a precisión completa);
temporal en `e02_temporal.csv`; prueba en `e02_prueba_arica.csv`. En negrita, las
diferencias claras. Figura: `figuras/comparativo_clasificacion.png`.

![Diferencia de PR-AUC contra el actual en CV, temporal y prueba](figuras/comparativo_clasificacion.png)

**Lectura por nivel de evidencia.**

- **CV:** solo los nacionales (C24, C25 y C26) mejoran de forma clara, en unos
  +0,05. Los modelos de solo Arica quedan entre +0,009 y +0,011, sin diferencia
  clara.
- **Temporal:** ningún candidato se separa del actual (0,333). Los nacionales
  quedan entre 0,341 y 0,347 (`e02_temporal.csv`). Ver también el límite 7.4.
- **Prueba:** ningún finalista mejora de forma clara. Todos los de «después del
  hecho» quedan arriba del actual en la cifra puntual (+0,027 a +0,042), salvo el
  EBM, pero ningún IC excluye el 0.
- **Antes del hecho:** empeora claramente en los tres niveles.

**Métricas secundarias en la prueba** (`e02_prueba_arica.csv`).

| id | recall al umbral | precisión | precisión con recall 0,60 | Brier [IC] | colisión + choque: PR-AUC / recall |
|---|---|---|---|---|---|
| ACTUAL | 0,479 | 0,369 | 0,367 | 0,088 [0,076; 0,099] | 0,232 / 0,145 |
| R2_C26 | 0,507 | 0,432 | 0,383 | 0,084 [0,073; 0,095] | 0,277 / 0,306 |
| R2_C24 | 0,597 | 0,371 | 0,371 | 0,085 [0,073; 0,096] | 0,264 / 0,306 |
| R2_C09 | 0,694 | 0,338 | 0,360 | 0,087 [0,075; 0,099] | 0,259 / 0,339 |
| R2_C03 | 0,514 | 0,370 | 0,357 | 0,087 [0,075; 0,099] | 0,240 / 0,161 |
| R2_C14 | 0,528 | 0,333 | 0,326 | 0,089 [0,077; 0,101] | 0,232 / 0,258 |
| R2_C27 | 0,465 | 0,151 | 0,147 | 0,102 [0,089; 0,116] | 0,181 / 0,484 |

- **Brier.** La diferencia pareada de C26 contra el actual en la prueba es −0,004
  [−0,007; −0,000]. Es una diferencia clara en la prueba, porque su IC excluye
  el 0. Está en el notebook `e02b_clasificacion_ronda2.ipynb`, en la celda
  `In [15]`, la 30.ª del notebook, y no en un CSV.
  - No se declara mejora porque falta el pareado de Brier en CV. La spec, en la
    regla 4 de la sección 5, pide que una mejora se vea en CV y en la prueba.
  - Entre los demás finalistas, C27 empeora claramente: +0,015 [0,010; 0,020],
    en la misma celda. En el resto, la diferencia no es clara.
- **Colisiones y choques.** Es el segmento donde el actual pierde más graves: 53
  de los 75 que no detecta. En CV los nacionales lo mejoran de forma clara: C24
  +0,053 [0,014; 0,091] (`registro_experimentos.csv` y notebook `e02b`). En la
  prueba (62 graves) ninguna diferencia es clara: C26 +0,046 [−0,042; 0,138].
  Pasar de 9 a 19 graves detectados (recall 0,145 a 0,306) es un cambio
  operativo, pero sin IC que lo respalde.

**Prueba nacional** (resto del país, 72.280 siniestros y 7.217 graves, tasa base
0,0998; `e02_prueba_nacional.csv`). C24: 0,404 [0,391; 0,416], ROC 0,847. C26:
0,399 [0,387; 0,411], ROC 0,846. C27: 0,170 [0,164; 0,177], ROC 0,649. El actual usa OpenStreetMap, que
solo existe para Arica, así que no tiene cifra nacional. Esta PR-AUC no se compara
con la de Arica: son poblaciones con tasas base distintas (objeción 6 de Codex).

### 2.2. Clustering

La métrica de gravedad es el V de Cramér corregido entre grupo y `grave`
(`e03_comparativo.csv` para el entrenamiento; `e03_prueba_arica.csv` para la
prueba). La estabilidad es el ARI medio por bootstrap.

| id | Vista y algoritmo | Silueta (entren.) | ARI medio (entren.) | V corregido (entren.) | V corregido (prueba) | ΔV contra REF en la prueba [IC] | Rango de % graves en la prueba |
|---|---|---|---|---|---|---|---|
| REF (actual) | `actual`, k-means k = 4 | 0,153 | 0,929 | 0,091 | 0,055 | — | 10,0 a 17,0 % |
| R2_K03 | tiempo y tipo, k-modes k = 7 | 0,223 | 0,996 | 0,173 | 0,202 | **+0,146 [0,032; 0,263]** | 7,1 a 37,7 % |
| R2_K05 | tipo, causa y vehículos, k-prototypes k = 6 | 0,131 | 0,984 | 0,145 | 0,192 | **+0,137 [0,041; 0,224]** | 3,9 a 19,9 % |
| BASE_TIPO | los 5 tipos de siniestro, sin clustering | 0,453 | 1,000 | **0,291** | no evaluada | — | — |
| BASE_TIPO_FRANJA | tipo × franja, sin clustering | 0,689 | 1,000 | **0,319** | no evaluada | — | — |
| K12_250 | hot spots Gi* sobre hexágonos de 250 m | — | ρ temporal 0,249 | — | V 0,085 (bruto) | — | 11,3 a 21,0 % |

En la prueba, el ARI bootstrap es 0,98 (K03) y 0,97 (K05). El rango de % graves y
el número de grupos de la prueba solo cuentan los grupos con n suficiente: K03 tiene
6 de sus 7 y K12 deja fuera la clase «frío» (`e03_prueba_arica.csv`).

![Clustering contra REF en la prueba (exploratoria; nota con la línea base por tipo) y reglas contra C01 en CV](figuras/comparativo_clustering_reglas.png)

**Lectura.**

- En la prueba, que es exploratoria, las tipologías nuevas superan claramente al
  k-means actual. La comparación más exigente es con agrupar por tipo, y esa la
  pierden.
- Agrupar por tipo de siniestro, sin clustering, separa la gravedad mejor que
  cualquier tipología: 0,291 frente a 0,173 en el entrenamiento. Esa línea base se
  agregó después de abrir la prueba y, para no reabrirla, solo se midió con el
  entrenamiento (objeción 5 de opencode).
- El valor de K03 es descriptivo: muestra perfiles horarios dentro de cada tipo.
- **La prueba de clustering es exploratoria.** Se calculó cuatro veces con el
  mismo código de selección y con `finalistas.json` idéntico. La métrica de K12
  cambió en la tercera ejecución, al fusionar una clase pequeña después de ver la
  prueba. El valor previo no se publica: con los totales publicados, permitiría
  deducir los graves de una clase con menos de 10 siniestros.
- La zona densa de DBSCAN no es estable con ningún `eps` útil. La tipología de
  comunas del país es inestable: ARI medio 0,571 (`e03_comparativo.csv`).

### 2.3. Reglas de asociación

Las reglas se evalúan como clasificador (PR-AUC en CV, minadas dentro de cada
pliegue) y como reglas (lift y confianza en la prueba).

| id | Método | n reglas | Lift mediano: entren. → prueba | Confianza mediana: entren. → prueba | Reglas con lift > 1 en la prueba | Confianza de prueba dentro del IC de entren. | Repetición entre años (entren.) | PR-AUC CV; Δ contra C01 [IC] | PR-AUC prueba [IC] |
|---|---|---|---|---|---|---|---|---|---|
| REF (actual) | apriori, etapa anterior | 15 | 3,64 → 4,07 | 0,429 → 0,478 | — | — | 100 % | 0,234; **−0,126 [−0,157; −0,097]** | no evaluada como clasificador |
| F1_R03 | ítems simples, apriori con conteo | 4 | 2,64 → 1,92 | 0,311 → 0,226 | 4 de 4 | 25 % | 100 % | 0,233; **−0,117 [−0,150; −0,086]** | 0,284 [0,225; 0,351] |
| F2_R07 | subgrupos WRAcc con composición | 25 | 2,46 → 1,82 | 0,289 → 0,214 | 25 de 25 | 12 % | 100 % | 0,275; **−0,089 [−0,119; −0,060]** | 0,314 [0,254; 0,385] |
| C01 (clasificador) | HGB | — | — | — | — | — | — | 0,380 | 0,375 [0,302; 0,461] |

Fuentes: `e04_comparativo.csv`, `e04_prueba_arica.csv` y `e04_ronda2_vs_ronda1.csv`.
Los valores de prueba de REF vienen de `resultados/reglas/reglas_finales.csv`, de
la etapa anterior.

**Lectura.**

- **Rondas.** F2_R07 mejora claramente a su ronda 1: +0,027 [0,012; 0,042]
  (`e04_ronda2_vs_ronda1.csv`). Por eso no se declara «techo» para las reglas.
- **Contra el clasificador.** Ninguna variante de reglas llega a C01.
- **Contra las bases triviales.** F2_R07 supera claramente a BASE_TIPO, por
  +0,031 [0,013; 0,049], y a REF, por +0,037 [0,008; 0,065]. F1_R03 no supera a
  BASE_TIPO: +0,003 [−0,011; 0,018]. Las tres cifras están en `finalistas.json`: `dif_pr_auc_vs_base_tipo` y `dif_pr_auc_vs_ref`.
- **En la prueba.** Todas las reglas siguen con lift mayor que 1, pero su fuerza
  baja: es la regresión esperable después de elegir las mejores. Solo el 12 % de
  las confianzas de F2 cae dentro de su IC de entrenamiento (objeción 4 de
  opencode). Las reglas sirven para describir, no como estimación precisa.
- **Las cuatro reglas de F1 en la prueba** (`e04_reglas_finales_F1_R03.csv`).
  - El atropello se sostiene y sube: 33 % de graves en el entrenamiento y 44 %
    en la prueba (n = 123).
  - Las otras tres caen:
    - moto o bicicleta: de 31 % a 19 % (n = 67);
    - volcadura de vehículo liviano: de 30 % a 19 % (n = 62);
    - volcadura en la tarde: de 31 % a 26 % (n = 35).
- **Arica y el país.** Las reglas del país no pesan más en Arica. La mediana de la
  razón de lift es 0,89, y ninguna razón tiene el IC sobre 1
  (`e04_contraste_arica_pais.csv`).
- **Las reglas actuales (REF)** tienen más lift y confianza en la prueba que las
  nuevas, pero cubren menos siniestros. Como clasificador son peores que F2_R07.

---

## 3. Tabla de desbalance

Las 13 configuraciones se corrieron con HGB (y LightGBM o EasyEnsemble cuando el
tratamiento lo pide) sobre la vista ganadora `arica_base+parte+detalle`, con
remuestreo dentro del pliegue. Δ es la diferencia pareada contra la misma vista
sin corregir (C28_ref, PR-AUC 0,385).

| Tratamiento | id | PR-AUC CV | Δ contra sin corregir [IC] | Recall a 0,5 | Brier | Segundos |
|---|---|---|---|---|---|---|
| sin corregir (referencia) | C28_ref | 0,385 | — | 0,054 | 0,089 | 2,4 |
| sin corregir + calibración sigmoide | C28 | 0,385 | −0,006 [−0,016; 0,003] | 0,040 | 0,090 | 9,2 |
| pesos moderados (3:1) | C29 | 0,385 | −0,003 [−0,011; 0,005] | 0,430 | 0,108 | 2,6 |
| LightGBM focal (γ = 1) + sigmoide | C30 | 0,390 | +0,004 [−0,011; 0,019] | 0,118 | 0,089 | 5,6 |
| oversampling aleatorio 0,3 | C31 | 0,382 | −0,006 [−0,019; 0,008] | 0,291 | 0,097 | 2,6 |
| SMOTENC parcial 0,2 | C32 | 0,363 | −0,011 [−0,026; 0,004] | 0,132 | 0,091 | 4,4 |
| SMOTENC parcial 0,4 | C33 | 0,340 | **−0,035 [−0,056; −0,013]** | 0,250 | 0,104 | 4,7 |
| submuestreo 1:1 | C34 | 0,349 | **−0,026 [−0,045; −0,006]** | 0,669 | 0,188 | 2,3 |
| submuestreo 1:2 | C35 | 0,372 | −0,012 [−0,030; 0,006] | 0,504 | 0,124 | 2,2 |
| submuestreo 1:4 | C36 | 0,383 | −0,008 [−0,020; 0,005] | 0,248 | 0,094 | 2,4 |
| ENN | C37 | 0,382 | −0,002 [−0,017; 0,014] | 0,371 | 0,097 | 3,2 |
| Instance Hardness Threshold | C38 | 0,277 | **−0,098 [−0,131; −0,066]** | 0,939 | 0,511 | 3,0 |
| SMOTE + Tomek 0,3 | C39 | 0,376 | −0,007 [−0,021; 0,009] | 0,135 | 0,091 | 3,3 |
| EasyEnsemble | C40 | 0,377 | −0,011 [−0,026; 0,003] | 0,692 | 0,186 | 14,7 |

Fuentes: `e02_desbalance.csv` (PR-AUC, recall, Brier y segundos) y
`registro_experimentos.csv` (nota `vs_C28_ref`); Δ e IC redondeados desde la tabla de desbalance que imprime el notebook `e02a` (`In [9]`), calculada a precisión completa.

- Ningún tratamiento mejora de forma clara. Tres empeoran claramente.
- Los tratamientos que suben el recall a 0,5 lo hacen moviendo las
  probabilidades, no separando mejor las clases, y empeoran el Brier.
- El efecto del desbalance se resuelve con el umbral: máximo F1 fuera de pliegue.
- SMOTENC al 50/50 no se volvió a correr. La etapa anterior ya lo había medido:
  baja la PR-AUC entre 0,074 y 0,086 (`informe/informe.md`).
- Con datos nacionales, C26 submuestrea 1:4 los no graves del país, corrige la
  tasa base y calibra. Iguala a C24 sin submuestrear (0,411 frente a 0,412 en CV)
  en menos tiempo de ajuste.

---

## 4. Replanteamientos de la spec 5.3

| Decisión anterior | ¿Sostenida o cambiada? | Evidencia |
|---|---|---|
| Desbalance: SMOTENC al 50/50 en la comparación; el actual, sin corregir | **Sostenida:** no corregir y mover el umbral. La comparación es ahora más amplia. | Tabla de la parte 3. Ninguna de 13 alternativas mejora; tres empeoran claramente (`registro_experimentos.csv`). |
| Prioridad: el margen está en colisiones y choques; se prueban el detalle del parte y la composición de vehículos | **Cambiada en parte.** Con solo Arica, el detalle y la composición no mejoran de forma clara (C03 +0,009 [−0,006; 0,025]). Sumadas a los datos del país, sí mejoran en CV, también en el segmento. No se confirma en la prueba. Los modelos segmentados de colisiones y choques tampoco mejoran de forma clara la PR-AUC del segmento frente a C01: C18 (HGB) −0,012 [−0,040; 0,012] y C19 (logística) +0,017 [−0,012; 0,045]. | `registro_experimentos.csv`; `e02_prueba_arica.csv` (columnas `*_col_choque`). |
| Codificación: grupos de tipo y causa, hora, interacciones, target encoding | **Sostenida.** El detalle sin agrupar y las interacciones no mejoran de forma clara con solo Arica. | Ronda 1, bloques A y B (`registro_experimentos.csv`, C03 a C10; notebook `e02a`). |
| Clustering: k = 4 elegido contra las métricas | **Cambiada.** Con un criterio que suma silueta, estabilidad y separación de la gravedad, la vista actual elige k = 2. k = 4 queda con ARI mínimo de 0,787. Las tipologías finalistas usan otras vistas (K03 k = 7, K05 k = 6). | `e03_comparativo.csv`. |
| Clustering: pesos de las variables 0/1 | **Cambiada para k = 4, irrelevante para k = 2.** Con k = 4 los pesos cambian los grupos (ARI 0,33 y 0,51 contra peso 1). | `e03_comparativo.csv` (`ari_con_peso_1`). |
| Hexágono y `eps` | **Hexágono de 250 m** por mayor estabilidad temporal (ρ 0,249 frente a 0,181 y 0,108). **DBSCAN descartado:** no hay `eps` útil y estable. | `e03_hexagonos_tamano.csv`, `e03_comparativo.csv`. |
| Reglas: umbrales laxos | **Cambiada.** Hay filtros más exigentes, soporte mínimo en conteo, privacidad (n ≥ 10) y evaluación como clasificador. F2_R07 mejora claramente a la ronda 1. Su confianza baja en la prueba. | `e04_ronda2_vs_ronda1.csv`, `e04_prueba_arica.csv`. |
| Umbral de máximo F1 | **Sostenido**, con la precisión a recall 0,60 como criterio para la app: actual 0,367; C26 0,383. | `e02_prueba_arica.csv`. |
| Definición de `grave`, partición y período | **Sostenidas.** Una recomendación que no se aplicó: la prueba de Arica, con 144 graves, no tiene potencia para confirmar diferencias de 0,04 (IC ±0,08). | `e02_prueba_arica.csv`. |

---

## 5. Qué sirve para la app ciudadana

La app debe responder tres preguntas: qué **zonas**, qué **horarios** y qué
**tipos** de siniestro son más peligrosos. Lo que responde es descriptivo: el %
de siniestros registrados que fueron graves, con IC y n. No es la probabilidad de
tener un siniestro.

**Tipos** (`e05_tipo_grupo.csv`, `e05_tipo_detalle.csv`). Es lo más sólido.

| Arica | n | % graves [IC 95 %] | País (%) |
|---|---|---|---|
| Atropello | 628 | 35,2 [31,6; 39,0] | 31,8 |
| Volcadura | 486 | 27,6 [23,8; 31,7] | 22,8 |
| Colisión | 2.674 | 9,2 [8,2; 10,4] | 8,3 |
| Otro tipo | 261 | 6,9 [4,4; 10,6] | 9,3 |
| Choque | 2.080 | 4,9 [4,0; 5,9] | 5,4 |

- Ningún tipo de Arica se separa del país con claridad.
- El atropello también es la única regla que se confirma en la prueba: 44 %
  (`e04_reglas_finales_F1_R03.csv`).

**Zonas** (`e05_zona.csv`, `e05_hexagonos_arica.csv`, `e03_hot_spots_hex.csv`).

- La zona rural es más grave (17,9 %) que la urbana (10,5 %).
- La zona urbana de Arica es más grave que la del resto del país: +2,54 pp
  [1,72; 3,42], estable en los dos períodos.
- En el mapa solo hay señal débil. Hay 124 hexágonos de 250 m con n ≥ 10, que
  cubren 3.928 de los 4.903 siniestros del entrenamiento:
  - Gi* marca 2 hexágonos calientes por % de graves (n = 37 cada uno), y ninguno
    se separa del resto por sí solo;
  - un hexágono vecino (n = 34) sí se separa.
- El mapa no debe pintar el % por hexágono.

**Horarios** (`e05_franja.csv`, `e05_hora_dia.csv`).

- En Arica, la noche y la madrugada son las franjas con más % de graves: 00–02 h
  15,2 % y 21–23 h 13,9 %.
- Ninguna de las 56 celdas hora × día de Arica se separa del resto de Arica.
- Frente al país, solo la franja de 06–08 h se separa: +3,29 pp [1,15; 5,75],
  q = 0,013.
- La celda más oscura del mapa de calor (23,7 %, n = 59) es ruido.

**Arica frente al país** (`e05_region.csv`, `e05_descomposicion.csv`).

- Arica tiene 11,76 % de graves; el resto del país, 9,99 %. La diferencia es de
  +1,78 pp [0,99; 2,61].
- Con tipo × zona, la mezcla de tipos explica 0,22 pp [−0,06; 0,50], y la
  gravedad dentro de cada grupo, 1,55 pp [0,78; 2,37].
- La lectura depende del nivel de detalle: con solo 5 tipos, la mezcla explica
  0,92 pp.

**Lo que no sirve para la app.**

- **Un clasificador «antes del hecho».** C27 queda en 0,166 en la prueba, cerca
  del dummy (0,118). Una app que «anticipe» la gravedad de un siniestro según
  lugar y hora no tiene respaldo.
- **Los modelos «después del hecho».** Usan el parte (tipo, causa, vehículos):
  describen y no anticipan, así que no le sirven a un vecino.
- **Las tipologías de clustering, como mapa o filtro.** No superan a filtrar por
  tipo de siniestro.

---

## 6. Resultado de la validación externa

Codex (`gpt-6-luna`) y opencode (`opencode-go/deepseek-v4-pro`) recibieron:

- la spec;
- cinco módulos de `exp/`;
- las tablas agregadas de resultados y `finalistas.json`;
- el registro de decisiones.

No recibieron filas. Codex recibió después una consulta de seguimiento sobre
`vistas.py`, `base_nacional.py`, `registro.py` y `siniestros/config.py`. Las
respuestas están en `ideas/validacion_codex.md` e `ideas/validacion_opencode.md`.

| # | Objeción | Veredicto | Qué se hizo |
|---|---|---|---|
| Codex 1 = opencode 3 | La prueba de clustering se abrió más de una vez y una métrica cambió. | **Válida para clustering.** Opencode también menciona una «2.ª apertura» de reglas, pero no ocurrió. En el registro de decisiones era condicional: si se reejecutaba el notebook `e04`. No se reejecutó, porque la corrección de la tarea 6 solo editó markdown. Lo único que vino después fue el conteo de zona, sin gravedad (Codex 5). | Commit `7098415` (README). En 2.2 y 7.2 se declara exploratoria. No se reabre ni cambia nada. |
| Codex 2 | Sin `vistas.py` ni `base_nacional.py` no se pueden auditar las fugas. | **Válida** como límite de la primera revisión. | Se hizo la consulta de seguimiento. Respuesta: las cinco variables consultadas salen solo de conductores. |
| Codex 2a (seguimiento) | `bicicleta` y `motocicleta` vienen de la tabla de siniestros y podrían no ser de conductores. | **No válida.** Son indicadoras 0/1 de vehículo participante, no conteos de víctimas. En `datos/base_nacional.csv` solo toman 0 y 1. Siempre que hay moto entre los conductores, `motocicleta` = 1. Coinciden con `hay_moto` en el 99,6 % de los siniestros. En los 1.574 discordantes hay 9,7 % de graves, cerca del 8,0 % sin moto y lejos del 29,9 % con moto de conductor. Si la marca dependiera de una víctima, esa tasa sería alta. Además, el actual las usa, así que la comparación es pareja. | Verificación hecha en la tarea 8 sobre la base nacional, que está fuera de git. No hay cambio. |
| Codex 2b (seguimiento) | `con_conductor` codifica la presencia de personas registradas. | **No válida.** Es 1 si hay un conductor registrado, y los conductores se registran parejo (skill del proyecto, spec 5.3). Sin conductor hay 12,0 % de graves (n = 4.267), frente a 10,0 % con conductor: la señal es débil. El actual también lo usa. | Ninguno. |
| Codex 3 | La búsqueda corta de la ronda 1 pudo dejar fuera candidatos. | **Válida.** | Commit `83c352f` (README). Las conclusiones valen para los candidatos que llegaron a la lista final (7.3). |
| Codex 4 | Seis finalistas son varias comparaciones con la misma prueba. | **Válida, sin efecto.** Ninguna mejora positiva es clara, así que la multiplicidad no infla nada. No se fijó un contraste principal de antemano. | Se declara en 7.5. |
| Codex 5 | El diagnóstico de las 92 filas de prueba es posterior a abrirla. | **Válida.** | Commit `e51338e` (README): diagnóstico exploratorio. |
| Codex 6 | Las PR-AUC de Arica y del país no son comparables. | **Válida.** | Se reportan por separado (2.1). |
| opencode 1 | La mejora nacional es clara en CV, pero no en la prueba ni en la temporal. | **Válida.** El notebook `e02b` ya lo decía («sin diferencia clara»), y ningún archivo afirmaba una mejora en la prueba. | El reporte separa CV, temporal y prueba en cada tabla y en el resumen. |
| opencode 2 | `n_vehiculos` y `n_conductores_hombres` son conteos de personas. | **No válida como fuga.** Salen solo de las filas con `Calidad == "CONDUCTOR"` (`exp/base_nacional.py`, `resumir_conductores`), y la spec 5.3 permite el número de vehículos. El seguimiento de Codex lo confirma. Tampoco inflan la cifra: sin las dos variables, C24 pasa de 0,4115 a 0,4098 en CV. La diferencia pareada es −0,001 [−0,007; 0,004] (notebook `e02b`). Contra C01 sigue siendo una mejora clara: +0,050 [0,021; 0,077] (`registro_experimentos.csv`, `SENS_R2_C24`). | Ninguno. |
| opencode 4 | Las reglas no generalizan. | **Válida en parte.** Todas las reglas siguen con lift mayor que 1 en la prueba, pero la confianza baja, y solo el 12 % de F2 queda dentro de su IC. | El reporte las presenta como descriptivas (2.3). |
| opencode 5 | El clustering no se compara en la prueba con «agrupar por tipo». | **Válida en parte.** La comparación existe con el entrenamiento, y las conclusiones de `e03` ya dicen que las tipologías no superan al tipo. No se agrega a la prueba porque eso sería reabrirla. | Se dice en el resumen y en 2.2. |
| opencode 6 | «Diferencia clara» en Brier con IC marginales que se solapan. | **No válida en el fondo.** Sí hay un IC pareado: −0,004 [−0,007; −0,000] (`e02b`, celda 29). Pero toca el 0 y no hay pareado en CV. | La prosa del reporte lo trata como diferencia en el límite y no como mejora (2.1). |
| opencode 7 | `pr_auc_cv_sin_privacidad` es erróneo en `finalistas.json`. | **Válida, ya conocida.** El campo repite `pr_auc_cv`. Ya estaba declarado en el README y en el notebook `e04`, y una prueba lo fija. `finalistas.json` está congelado desde antes de abrir la prueba, así que no se edita. Los valores que propone opencode (0,275 y 0,292) son de otras variantes, no de los finalistas. | **Errata:** F1_R03 tiene 0,2744 y F2_R07 0,2720 sin privacidad (`e04_ronda2.csv`). El campo es informativo: no cambia ningún finalista ni ninguna métrica de prueba. |
| opencode 8 | El desempate eligió a C03 sobre C09, y C16 (antes del hecho con OSM) no se evaluó en la prueba. | **No válida como error. Válida como nota.** La regla se fijó antes de abrir la prueba, y C09 también entró, como segundo. En la prueba, C09 frente a C03 da 0,404 frente a 0,402, sin diferencia práctica. Su mayor recall (0,694) depende del umbral. | Se declara que el escenario «antes del hecho» con OSM de Arica solo tiene CV: C16 0,181 (7.6). |
| opencode 9 | La comprobación temporal usa hiperparámetros elegidos con 2024. | **Válida.** También vale para los modelos de Arica. | Commit `ff08518` (README) y límite 7.4. |

**Conclusiones que ambos validadores dan por sostenidas:**

- ningún finalista mejora de forma clara en la prueba;
- el modelo antes del hecho empeora claramente;
- el desbalance no es la causa del techo;
- las reglas no alcanzan al clasificador;
- la asociación entre tipologías y gravedad es descriptiva, no causal;
- la privacidad de los hexágonos quedó bien resuelta.

---

## 7. Riesgos y límites

1. **Potencia de la prueba.** Con 144 graves, el IC de la PR-AUC mide ±0,08, y
   una mejora real de 0,04 puede no confirmarse nunca con esta partición.
2. **Varias aperturas de la prueba de clustering.** Fueron cuatro, y la métrica de
   K12 cambió en la tercera.
   - Clasificación abrió la prueba una sola vez.
   - Reglas calculó sus métricas de prueba una sola vez. Después hubo un conteo
     descriptivo de zona sobre 92 filas de prueba, sin gravedad ni métricas,
     declarado como exploratorio (`e04_zona_prueba.csv`).
3. **Presupuesto corto en la ronda 1.** Algunos candidatos se buscaron con 6 a 15
   combinaciones. Un candidato infra-afinado pudo quedar fuera.
4. **Comprobación temporal imperfecta.** Los hiperparámetros se eligieron con
   datos que incluyen 2024: el 80/20 del país sin restringir el año, y la CV de
   Arica. Puede favorecer un poco a todos los candidatos.
5. **Multiplicidad.** Seis finalistas contra el mismo actual, sin un contraste
   principal fijado de antemano. Ninguna mejora es clara, así que no hay un falso
   positivo que corregir.
6. **Escenarios sin prueba.** C16 (antes del hecho con OSM de Arica) y las líneas
   base de clustering por tipo solo tienen cifras de entrenamiento.
7. **Sesgo de registro.** Los ilesos casi no se registran. El % de graves es
   condicional a estar registrado; no mide el riesgo de tener un siniestro.
   2020–2021 tienen pandemia, y en 2023 cambió el registro.
8. **Los modelos describen, no anticipan.** Tipo, causa y vehículos se conocen
   después del hecho.
9. **OpenStreetMap es posterior.** La red vial es un snapshot de 2026, y solo
   existe para Arica.
10. **Privacidad.**
    - Los CSV de esta etapa cumplen n ≥ 10 para todo %.
    - `resultados/reglas/reglas_finales.csv` y `reglas_por_anio.csv`, ya
      entregados en la etapa anterior, publican métricas con n < 10. Es una
      decisión pendiente para la promoción.
    - El registro de decisiones que se envió a los validadores incluía el valor
      previo de K12; en este repositorio se omitió.
11. **Errata informativa.** El campo `pr_auc_cv_sin_privacidad` de
    `finalistas.json` repite `pr_auc_cv`. Los valores correctos están en la
    parte 6.

---

## 8. Recomendaciones para decidir

Cada opción indica qué se promovería, su costo y su riesgo. Se pueden combinar.
La decisión es del equipo.

### Para el informe (mostrar al profesor)

| Opción | Qué se promueve | Costo | Riesgo |
|---|---|---|---|
| **I1. Techo honesto, sin cambiar el modelo.** | Se mantiene el HGB actual. Se agrega un capítulo corto: 92 experimentos registrados, la tabla 2.1 con CV, temporal y prueba, y la conclusión «con estas fuentes y los candidatos probados, la PR-AUC se queda cerca de 0,40». | Bajo: texto, la tabla y `comparativo_clasificacion.png`. | Bajo. Es lo que la evidencia sostiene. |
| **I2. El modelo nacional como resultado principal.** | C24 (LightGBM con datos del país) con su mejora clara en CV (+0,052) y la prueba «sin diferencia clara» (+0,039). | Medio: describir la base nacional, la partición del país y la corrección de tasa base. | Medio. Si el texto dice «mejora» sin separar CV y prueba, afirma más de lo que hay (objeción 1 de opencode). |
| **I3. Desbalance y replanteamientos.** | La tabla de la parte 3 y la tabla de la parte 4 como respuesta a las decisiones discutidas. | Bajo. | Bajo. |
| **I4. Clustering como resultado negativo y descriptivo.** | K03 como perfiles horarios dentro del tipo, y la línea base por tipo como hallazgo. | Bajo. | Bajo si se declara exploratoria la prueba (7.2). |
| **I5. Análisis nacional.** | Las tablas `e05_*`: Arica frente al país, descomposición, horarios y tipos. | Medio: 2 o 3 figuras `e05_*` ya hechas. | Bajo. Hay que repetir el aviso del sesgo de registro. |

### Para la app ciudadana

| Opción | Qué se promueve | Costo | Riesgo |
|---|---|---|---|
| **A1. Tipos, zona y horarios con IC.** | `e05_tipo_grupo`, `e05_zona`, `e05_franja` y `e05_hora_dia`: % de graves con IC y n, Arica y país lado a lado. | Medio: páginas nuevas de Streamlit que lean CSV ya publicados. | Bajo, si se dice «siniestros registrados» y no «riesgo». |
| **A2. Mapa de hexágonos.** | `e05_hexagonos_arica` con las clases Gi* publicadas (n ≥ 10), sin pintar el %. | Medio. | Medio. La señal es débil (2 calientes), y un mapa invita a sobreinterpretar. Hay que renombrar `es_caliente_tasa` (verdadero aunque la etiqueta diga «sin diferencia clara»). |
| **A3. Reglas en lenguaje ciudadano.** | Mantener las reglas actuales o pasar a F2_R07, que publica todo con n ≥ 10. Opción mínima: mostrar solo el atropello, la única regla que se confirma en la prueba (44 %). | Bajo a medio. | Medio. Las confianzas bajan en la prueba. Las reglas actuales ya publicadas tienen filas con n < 10. |
| **A4. Clasificador en la app.** | **No se recomienda.** El modelo antes del hecho no sirve (0,166), y el de después del hecho no le sirve a un vecino. | — | Alto: daría una falsa sensación de predicción. |
| **A5. No cambiar la app.** | Solo corregir la privacidad de las reglas ya publicadas. | Bajo. | Se pierde el contraste con el país y los horarios. |

### Para el análisis nacional

| Opción | Qué se promueve | Costo | Riesgo |
|---|---|---|---|
| **N1. Página «Arica frente al país».** | `e05_region` y `e05_descomposicion`, con la lectura de que la brecha está en la zona urbana y dentro de cada tipo. | Bajo a medio. | Bajo. La lectura cambia con el nivel de detalle (0,22 a 0,92 pp de mezcla); hay que mostrar los tres niveles. |
| **N2. Mapa nacional de hexágonos.** | `e05_hexagonos_region` y `e03_hot_spots_hex_pais`. | Medio. | Medio. Los calientes por tasa (25) y por conteo (294) no son los mismos lugares. |

**La combinación de menor costo y riesgo** es I1 + I3 + I5 para el informe y
A1 + N1 para la app. Usa solo cifras con IC que el reporte respalda y no necesita
reentrenar nada. Es una referencia, no una recomendación de promoción.
