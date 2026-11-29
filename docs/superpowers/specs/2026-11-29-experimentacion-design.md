# Diseño: etapa de experimentación (`experimentacion/`)

Fecha: 29-11-2026. Proyecto: siniestros de tránsito CONASET + OSM, Arica y Parinacota y país, 2020–2024.

## 1. Intención y por qué

El equipo considera decepcionantes los resultados actuales de clasificación, clustering y reglas (ver `informe/informe.md` y `resultados/`). Quiere llegar a los **mejores resultados que los datos permitan de verdad**, por dos razones:

1. mostrarlos al profesor;
2. publicar una app ciudadana **confiable**. Un vecino de Arica debe poder saber qué zonas, horarios y tipos de siniestro son más peligrosos. También se quiere un análisis general con la base nacional (unos 367 mil siniestros 2020–2024).

Esta etapa es **exploratoria**. Se prueban alternativas y se entrega un reporte comparativo contra lo actual. **No se toca** lo ya entregado (notebooks 01–07, `resultados/`, `app/`, `informe/`, `entregable_final/`). Las decisiones de qué se promueve a la app o al informe se toman *después* del reporte, con el equipo (decisión del usuario).

## 2. Objetivos

**O1. Clasificación de `grave`.** Mejorar o explicar el techo actual (HGB, PR-AUC 0,375 en prueba de Arica). Se juega con:

- **Vistas:**
  - mínimas, de pocos atributos;
  - combinaciones de atributos;
  - de una sola fuente: solo siniestros, solo conductor o solo OSM + base;
  - **antes del hecho**, solo con lugar, fecha, hora y vía. Es lo que sirve a una app que anticipa, sin tipo ni causa.
  - **después del hecho**, con el parte.
- **Algoritmos nuevos**:
  - gradient boosting con categóricas nativas: LightGBM, CatBoost o XGBoost;
  - modelos interpretables: EBM o GAM, y logística con interacciones;
  - Naive Bayes;
  - ensambles balanceados: BalancedRandomForest y EasyEnsemble;
  - stacking;
  - calibración.
- **Datos nacionales.** Entrenar con el país, con o sin Arica, y evaluar en Arica. Se comprueba si más datos mejoran el modelo de Arica y cuánto rinde un modelo nacional.

**O2. Clustering.**

- **Tipologías con vistas más simples**, por ejemplo solo tiempo + tipo o solo lugar + vía.
- **Algoritmos para datos mixtos o categóricos:**
  - k-prototypes o k-modes;
  - Gower + clustering jerárquico o HDBSCAN;
  - GMM o clases latentes.
- **Concentraciones espaciales con hot spots** (Getis-Ord Gi* o KDE sobre hexágonos) y HDBSCAN ajustado. Responden «qué zonas son más peligrosas».
- **Tipología de comunas del país** según su perfil de siniestros.
- **Criterios de evaluación:** silueta, estabilidad por bootstrap y, además, **cuánto separan la gravedad** los grupos (dispersión del % de graves entre grupos, con IC).

**O3. Reglas de asociación.**

- **Reglas sobre transacciones nacionales:** más soporte, más robustez.
- **Ítems más simples.**
- **Reglas Arica vs. país:** reglas que en Arica pesan más.
- **Alternativas:**
  - *subgroup discovery*, por ejemplo con `pysubgroup`;
  - un clasificador basado en reglas (CBA o similar), medido con la misma PR-AUC para comparar con O1.

**O4. Análisis nacional general.** Gravedad por región, zona, hora × día y tipo, con intervalos de confianza. Se compara con Arica.

**O5. Vistas para la ciudadanía** (insumo para decidir la app después):

- zonas peligrosas (hexágonos o hot spots);
- horarios peligrosos (hora × día);
- tipos de siniestro más graves.

Todo en Arica y también en el país, con IC y con las reglas de privacidad.

**O6. Reporte y comparativo final** (sección 6).

**O7. Al final, aparte:**

1. pasar la skill `humanizer` por `informe/informe.md` (el informe actual), sin cambiar cifras ni contenido;
2. regenerar `informe.docx` y `informe.pdf` con `scripts/generar_informe.ps1` y la exportación a PDF usada en la tarea 7;
3. actualizar las copias de `entregable_final/`.

## 3. No objetivos y anti-objetivos

- **No objetivo:** modificar la app, el informe (salvo O7) o los notebooks 01–07. Tampoco publicar la app.
- **Anti-objetivo (falla aunque «funcione»): métricas infladas por fuga.**
  - Nunca se usan como predictor los conteos de víctimas (`FALLECIDOS`, `GRAVES`, `MENOS_GRAV`, `LEVES`, `TOTAL_LESI`, `Siniestro`, y de personas `Fallecidos`, `Lesionados_total`, `Graves`, `Menos_Graves`, `Leves`, `Pres_falle`), ni nada derivado de ellos.
  - Tampoco se usan conteos de pasajeros o de personas por siniestro: se registran más cuando hay lesionados.
- **Anti-objetivo: elegir con la prueba.**
  - Probar decenas de configuraciones y reportar la mejor en la prueba es sobreajustar la prueba.
  - La selección se hace con validación cruzada dentro del entrenamiento.
  - La prueba solo se mira para los finalistas fijados de antemano (sección 5).
- **Anti-objetivo: publicar datos individuales.** No van coordenadas por siniestro en ningún archivo versionado. Los hexágonos necesitan n ≥ 2 y el % de graves solo se muestra con n ≥ 10.
- **Anti-objetivo: esconder resultados negativos.** Si lo nacional o un algoritmo no mejora, el reporte lo dice con la misma claridad.

## 4. Restricciones

**Datos.**

- Crudos en `datos/crudos/`: `siniestros_nacional_2020_2025.csv` (162 MB), `personas_vehiculos_2020_2024.csv` (141 MB) y `osm_arica_2026-11-13.json.gz`.
- Período 2020–2024. 2025 queda fuera.
- La llave es `AÑO + ID` (siniestros) = `Año + Idaccidente` (personas), N:1.
- Las reglas de la skill `proyecto-siniestros` siguen vigentes:
  - en personas se usan solo atributos del **conductor**;
  - `Edad = 999` es nulo;
  - no se suman víctimas después de unir;
  - etcétera.
- **OSM solo existe para Arica.** Las vistas nacionales no tienen variables de vía de OSM.

**Partición.**

- **Arica:** se reutiliza tal cual la partición existente (`datos/procesados/vista_clasificacion.csv`, columna `particion`: 4.903 de entrenamiento y 1.226 de prueba). Así se compara directo con los resultados actuales.
- **Resto del país:** partición nueva estratificada por año × grave, 80/20, semilla 42.
- **Ningún siniestro de la prueba de Arica entra jamás a un entrenamiento**, tampoco al nacional.

**Validación.**

- Validación cruzada estratificada de 5 pliegues dentro del entrenamiento para elegir hiperparámetros, tratamiento del desbalance, umbral y modelo.
- Comprobación temporal: entrena con 2020–2023 y prueba con 2024.
- Todo remuestreo (SMOTE y similares) va dentro del pliegue.

**Métrica principal de clasificación.**

- PR-AUC en la prueba de Arica, con IC por bootstrap.
- Secundarias: ROC-AUC, recall y precisión al umbral fijado en entrenamiento, y Brier.
- Referencia: el dummy (0,118) y el modelo actual (0,375 [0,302–0,461]).
- Para modelos nacionales se reporta también la PR-AUC en la prueba nacional.

**Cómputo.**

- Equipo: Ryzen 7 7730U (16 hilos) y 13,8 GB de RAM.
- La búsqueda de hiperparámetros tiene presupuesto acotado: búsqueda aleatoria o Optuna, del orden de 20 a 40 combinaciones por configuración.
- Con datos nacionales no se usa SMOTENC (memoria y tiempo); se usan pesos de clase.

**Convenciones.**

- Todo en español.
- Rutas con `Path`, CSV `utf-8-sig`, `random_state=42` y líneas de 88 caracteres o menos.
- Toda cifra escrita sale de una celda o script ejecutado.
- Python con `uv run --no-project --python 3.12 --with-requirements ...`. El `python` del PATH es el alias de la Microsoft Store.
- Se puede reutilizar el paquete `siniestros/` (config, evaluación, reglas, privacidad) importándolo; no se modifica salvo que sea imprescindible.

**Git.**

- El trabajo va en una rama nueva `experimentacion` del repo `proyecto/`, con commits locales.
- **No se hace push sin que el usuario lo pida.**
- Las vistas procesadas nacionales y cualquier archivo con coordenadas quedan fuera de git (`.gitignore`). Se versiona código, resultados agregados y el reporte.

**Agentes externos.**

- **Codex** (`codex` 0.172) y **opencode** (2.4.2) están instalados. El usuario pidió usarlos para **dar ideas y validar**:
  - al inicio, una ronda de ideas sobre el diseño experimental;
  - al final, una validación independiente del protocolo, del código de evaluación y del reporte.
- Se les envía código, diseño y resultados agregados. **Nunca datos crudos ni filas individuales.**
- **Búsqueda web:** Exa y agent-reach, para literatura y buenas prácticas (por ejemplo, PR-AUC típica en clasificación de gravedad o hot spots con Gi*).
- **Skills y plugins:** el usuario pidió buscar los adecuados (de ciencia de datos, ML o informes). El constructor revisa los disponibles e instala solo lo que aporte, y lo deja anotado.

## 5. Protocolo para no engañarse (decidido)

1. Cada experimento queda registrado en una tabla única: `experimentacion/resultados/registro_experimentos.csv`. Cada fila trae:
   - id, etapa, vista, fuentes, datos (Arica o país), algoritmo y tratamiento;
   - métrica de CV (media ± sd) y segundos;
   - nota.
2. En clasificación, la selección se hace solo con CV en entrenamiento.
3. Antes de abrir la prueba se fija por escrito una **lista corta de finalistas**, de 6 como máximo, en `experimentacion/resultados/finalistas.json`. Ese archivo debe existir antes que las métricas de prueba (orden de celdas o fecha). Incluye:
   - el mejor modelo «después del hecho»;
   - el mejor «antes del hecho»;
   - el mejor entrenado con datos nacionales;
   - el mejor interpretable.

   Solo ellos se evalúan en la prueba de Arica, una vez.
4. Una mejora se declara solo si es **consistente**: se ve en CV y en la prueba, y se informa con IC. Si los IC se solapan con el modelo actual, se dice «sin diferencia clara».
5. En clustering y reglas, todo ajuste (k, eps, filtros, selección de reglas) se hace con entrenamiento. La prueba solo confirma (por ejemplo, la confianza y el lift de las reglas en la prueba).

### 5.1. Precisiones (decisiones del controlador tras la revisión del constructor)

- **Comparación entre alcances de datos (decisión propia).**
  - Todos los modelos de clasificación se comparan con la **misma CV de 5 pliegues sobre el entrenamiento de Arica**.
  - Para los modelos con datos nacionales, el entrenamiento nacional (resto del país) se agrega solo a la parte de entrenamiento de cada pliegue. Se evalúa siempre sobre el pliegue de Arica.
  - Los modelos nacionales no tienen OSM. Por eso se comparan contra el modelo de Arica sin OSM (`base+parte`, CV 0,377) y contra el actual (`base+osm+parte`, 0,383).
  - Aparte, y sin mezclar con lo anterior, se reporta la CV sobre el entrenamiento nacional, cuya tasa base es otra.
- **Comprobación temporal (decisión propia).**
  - Se hace **solo dentro del entrenamiento**: entrena con las filas de entrenamiento 2020–2023 y valida con las filas de entrenamiento 2024 (Arica: 1.129).
  - No toca la prueba.
- **Prueba nacional (decisión propia).**
  - Es el 20 % del resto del país, sin Arica.
  - La prueba de Arica (1.226) es la principal y se reporta por separado.
  - Modelos con datos nacionales: «país sin Arica» y «país + entrenamiento de Arica».
- **Congelamiento por etapa (decisión propia).**
  - `finalistas.json` tiene una sección por etapa:
    - clasificación: hasta 6 modelos;
    - clustering: hasta 3 configuraciones (vista, algoritmo, k o eps);
    - reglas: hasta 2 conjuntos de filtros.
  - Ante un empate en CV gana el más simple: menos variables, o interpretable.
- **Umbral (decisión propia).**
  - Máximo F1 en las predicciones fuera de pliegue, igual que hoy, para comparar directo.
  - Además se informa la precisión cuando el recall es 0,60, una referencia útil para la app.
- **Coordenadas y personas nacionales.**
  - La primera tarea audita la calidad: nulos, rango, cobertura por año y región, y qué par de columnas usar (`lat`/`lon` o `Latitud`/`longitud`).
  - Personas cubre el país: 770.414 filas y 385.399 accidentes.
- **Qué se envía a Codex y opencode (decisión propia).**
  - Se envía código, el diseño y métricas agregadas.
  - Nunca tablas por hexágono, ni filas, ni grupos con n < 10.
- **Criterio de parada:** ver sección 5.2.

### 5.2. Esfuerzo y criterio de parada (decisión del usuario)

Hay **dos rondas por etapa** (clasificación, clustering y reglas):

1. **Ronda 1 (amplia):** muchas alternativas, cada una con un presupuesto de búsqueda modesto.
2. **Ronda 2 (afinado):** las 2 o 3 mejores de la ronda 1, con más presupuesto e ideas de Codex y opencode.

Si la ronda 2 no mejora de forma clara, la etapa se cierra y se declara «techo de los datos con estas fuentes». Una mejora es clara si el IC de la diferencia en CV, con bootstrap pareado sobre las predicciones fuera de pliegue, excluye 0. Después se congelan los finalistas y se abre la prueba.

### 5.3. Replanteamiento de decisiones tomadas (pedido del usuario, 29-11-2026)

El usuario pide revisar las decisiones de la etapa anterior y buscar mejores caminos. Cada una se prueba como una alternativa más del registro, con el mismo protocolo, y el reporte dice si se sostuvo o se cambió. No se toca la regla de no fuga ni la de una sola prueba. Las decisiones a revisar son:

- **Desbalance: SMOTENC al 50/50.** El análisis del usuario muestra que es el peor tratamiento, por estas razones:
  - el 84 % de los graves que ve el modelo son sintéticos;
  - los vecinos se buscan sobre 23 variables mayormente categóricas, así que se combinan siniestros poco parecidos;
  - la proporción real es 11,8 % y el 50/50 la sobrecorrige;
  - la PR-AUC cae entre 0,074 y 0,086, el Brier empeora y el tiempo se duplica.

  Se prueban alternativas que corrigen menos o con datos reales:
  - SMOTENC u oversampling aleatorio con `sampling_strategy` parcial (0,2 a 0,4), con pocas variables numéricas o sin ellas;
  - submuestreo aleatorio de no graves y EasyEnsemble / BalancedRandomForest;
  - pesos de clase moderados, no `balanced`;
  - focal loss o `scale_pos_weight` en LightGBM o XGBoost;
  - solo mover el umbral, con o sin calibración.
  - **Reducir los no graves** (pedido del usuario, 29-11-2026): submuestreo aleatorio a razones 1:1, 1:2, 1:4 y 1:8, y métodos de submuestreo informado. Los métodos de vecinos y de limpieza requieren variables numéricas o codificadas:
    - limpieza de frontera con Tomek links, ENN y One-Sided Selection;
    - NearMiss;
    - Cluster Centroids;
    - Instance Hardness Threshold.
  - **Combinaciones:** SMOTE + Tomek, SMOTE + ENN, y BalancedBagging o RUSBoost.
  - **Aprendizaje sensible al costo**, con matriz de costos explícita y focal loss.
  - **Con datos nacionales**, submuestrear los no graves del resto del país para entrenar más rápido y con más graves reales. Se corrige la probabilidad por el cambio de tasa base antes de fijar el umbral.

  Todo remuestreo va dentro del pliegue, y la tabla del desbalance del reporte incluye cada técnica.

  Con datos nacionales hay decenas de miles de graves **reales**, así que la hipótesis principal es que más datos reales reemplazan a los sintéticos. El reporte incluye una tabla como la del usuario (PR-AUC, recall a 0,5, Brier y segundos) para cada tratamiento.
- **Prioridad: dónde se pierde el rendimiento** (análisis del usuario, 29-11-2026).
  - **El desbalance queda descartado como causa principal.** Con PR-AUC, que no depende del umbral, los pesos de clase quedan dentro del ruido (±0,05 entre pliegues) y SMOTENC empeora de forma sistemática. El desbalance solo importa para el umbral (ya resuelto con 0,213), la calibración y la varianza de las estimaciones: con 144 graves, el IC es de ±0,08.
  - **Por eso el bloque de desbalance se acota.** Son unas 10–15 configuraciones sobre 1–2 algoritmos, suficientes para la tabla del reporte. **El grueso del presupuesto va a variables.**
  - **El margen está en los choques y colisiones.** De los 75 graves no detectados en la prueba, 53 son colisiones y choques (0 de 15 choques), mientras el modelo encuentra el 76 % de los atropellos y el 74 % de las volcaduras. Faltan variables que separen un choque grave de uno leve. Se prueba:
    - **Tipo y causa con su detalle original**, en lugar de agrupados: `TIPO_SINIE` (por ejemplo colisión frontal vs. lateral) y `CAUSA_SINI`. También la ubicación detallada.
    - **Composición de vehículos de todos los conductores:**
      - número de vehículos (conductores registrados, que se registran parejo; no son víctimas);
      - presencia de pesado, bus, moto o bicicleta;
      - asimetría de masa;
      - servicio (particular, público o carga);
      - categoría detallada.
    - **Contexto:** noche, fin de semana, ruta o troncal, velocidad máxima OSM e interacciones tipo × contexto.
    - **Atributos del conductor:** edad y sexo de cada conductor, no solo de uno.
    - **Modelos segmentados:** un modelo propio para colisiones y choques, que en el país tienen miles de graves reales.
  - **Métrica adicional obligatoria:** PR-AUC y recall de graves **dentro de colisiones + choques**, en CV y en la prueba.
- **Codificación y variables.** Se revisan:
  - los agrupamientos de categorías (`tipo_grupo`, `causa_grupo`);
  - la hora como cíclica o en franjas;
  - interacciones (tipo × zona, motocicleta × ruta);
  - *target encoding* de comuna, dentro del pliegue, para la vista nacional.
- **Clustering, k = 4 elegido contra las métricas** (que preferían k = 2). Se revisan:
  - la elección de k con un criterio que incluya la separación de la gravedad;
  - los pesos de las variables 0/1;
  - el tamaño de hexágono y el `eps` de DBSCAN, elegidos con entrenamiento.
- **Reglas: umbrales laxos.** Con confianza 0,25 el filtro de lift queda inactivo, y la significancia y la repetición no descartan nada. Se revisan:
  - umbrales más exigentes o fijados por percentiles con entrenamiento;
  - un soporte mínimo en conteo;
  - la evaluación de reglas como clasificador.
- **Regla de selección del modelo, umbral F1.** Se mantiene para comparar, pero se informa también un criterio orientado a la app: precisión a un recall de 0,60.
- **Las demás decisiones** (definición de `grave`, partición y período) se mantienen para que la comparación sea válida. Si surge una razón fuerte para cambiarlas, se anota en el reporte como recomendación, no se aplica.

## 6. Entregable: reporte y comparativo

- `experimentacion/REPORTE.md`, en español y legible para el equipo, con:
  - qué se probó y por qué;
  - una tabla comparativa por etapa (actual vs. alternativas), con IC;
  - qué mejoró y qué no;
  - qué sirve para la app ciudadana;
  - los riesgos;
  - recomendaciones para decidir.
- El comparativo central es una tabla por etapa:
  - **clasificación:** PR-AUC y ROC en prueba de Arica y en la prueba nacional;
  - **clustering:** silueta, estabilidad y separación de la gravedad;
  - **reglas:** cuántas sobreviven, lift y confianza en la prueba, y repetición entre años.
- Figuras en `experimentacion/figuras/`.
- La validación de Codex y opencode se resume en el reporte: qué objetaron y qué se corrigió.
- Opcional: una página HTML (Artifact) con el comparativo, si ayuda a leerlo.

## 7. Estructura sugerida (el constructor puede ajustarla)

```
experimentacion/
  README.md                  cómo reproducir
  notebooks/  e01_vistas_nacionales.ipynb, e02_clasificacion.ipynb, e03_clustering.ipynb,
              e04_reglas.ipynb, e05_nacional_y_ciudadania.ipynb
  exp/                       funciones propias de la experimentación (si hacen falta)
  datos/                     vistas generadas (fuera de git)
  resultados/                registro_experimentos.csv, finalistas.json, métricas agregadas
  figuras/
  REPORTE.md
tests/test_experimentacion.py (o experimentacion/tests/)
```

## 8. Lo que queda al constructor

- Qué vistas concretas y qué combinaciones de atributos probar, dentro de lo de la sección 2.
- Qué librerías instalar: lightgbm, catboost, interpret, kmodes, pysubgroup, esda o libpysal, etcétera. Se agregan a un `experimentacion/requirements.txt` propio.
- Cuántos experimentos por etapa, dentro del presupuesto de cómputo.
- El formato de las figuras y del reporte.
- Cómo orquestar Codex y opencode: CLI no interactivo (`codex exec`, `opencode run`) o trabajadores de Orca.
