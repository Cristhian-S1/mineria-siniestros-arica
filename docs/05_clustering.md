# 05. Clustering: tipologías y zonas de concentración

Este documento explica el notebook [`05_clustering.ipynb`](../notebooks/05_clustering.ipynb) paso a paso. Responde la pregunta RQ2: qué tipologías de siniestros hay en Arica y Parinacota, dónde se concentran y cómo se distribuye la gravedad en cada una.

Hacer clustering es agrupar siniestros parecidos sin decirle al algoritmo cuáles son graves. La gravedad se usa solo después, para describir los grupos. Hay dos tipos de agrupación:

- **k-means** forma grupos por semejanza de características (hora, tipo de siniestro, zona, vía, distancias). Da tipologías.
- **DBSCAN y HDBSCAN** forman zonas donde los siniestros están cerca unos de otros en el mapa. Dan concentraciones espaciales.

Usa las vistas que dejó listas el cuaderno 03 (`vista_clustering.csv`; ver [`03_preprocesamiento`](03_preprocesamiento.md)). Los resultados quedan en `resultados/clustering/` y las figuras 14 a 17 en `informe/figuras/`.

---

## Paso 1. Cargar la vista y separar entrenamiento y prueba

**Qué hicimos.** Leímos los 6.129 siniestros, reconstruimos las 23 columnas de k-means (4 numéricas, `fin_semana` y 18 indicadoras) y separamos el entrenamiento (4.903) de la prueba (1.226). Verificamos que ninguna columna prohibida (`grave`, coordenadas geográficas, identificadores) entrara a k-means.

**Por qué.** k-means se ajusta solo con el entrenamiento, y a la prueba se le asigna el grupo del centroide más cercano. Así comprobamos si los grupos sirven para siniestros que no participaron del ajuste. DBSCAN y HDBSCAN no pueden asignar casos nuevos, así que se ajustan con los 6.129; sus zonas son descriptivas y no alimentan ningún modelo.

**Qué cambia si no lo hiciéramos.** Si ajustáramos k-means con todos los datos, no podríamos medir cuánto se parecen los grupos en siniestros nuevos.

---

## Paso 2. Elegir k

**Qué hicimos.** Ajustamos k-means con k de 2 a 10 (20 inicializaciones, semilla 42) y calculamos cinco medidas:

| Medida | Qué mide | Mejor |
|---|---|---|
| Inercia (codo) | Cuánto se acercan los siniestros a su centroide | Menor, con codo |
| Silueta (muestra de 3.000) | Si cada siniestro está más cerca de su grupo que de los demás | Mayor |
| Davies-Bouldin | Cuánto se solapan los grupos | Menor |
| Calinski-Harabasz | Separación entre grupos frente a dispersión dentro de ellos | Mayor |
| ARI bootstrap | Si 50 remuestreos reproducen la misma partición | Mayor (máximo 1) |

Con k = 2 las tres medidas de calidad son las mejores (silueta 0,379, Davies-Bouldin 1,147). Pero ese corte solo reproduce la variable `zona` (rural frente a urbano). Desde k = 3 la silueta queda entre 0,12 y 0,17 y Davies-Bouldin cerca de 2: no hay separaciones nítidas. El codo es ambiguo (la inercia cae 10,6 %, 7,6 %, 4,7 % y 4,1 % al pasar de 2 a 3, 4, 5 y 6 grupos), así que no se usa como argumento; k = 4 es el mayor k con una partición estable (ARI medio 0,958 y mínimo 0,849; con k = 3 el mínimo es 0,251 y desde k = 5 el ARI medio es 0,803 o menos).

**Decisión.** Elegimos k = 4. No es el óptimo de las métricas internas, que prefieren k = 2; es una decisión de criterio para tener tipologías que digan algo más que rural o urbano. La sensibilidad al peso (paso 4) muestra que la estructura firme son tres grupos (rural, vía local urbana y vía secundaria urbana), y que k = 4 agrega una división por hora que no resiste ese cambio. La silueta de 0,153 indica estructura débil: son descripciones útiles y no grupos bien separados. La tabla completa está en `seleccion_k.csv`.

**Qué cambia si no lo hiciéramos.** Con k = 2 tendríamos una tipología que ya conocíamos. Con k mayor que 4, grupos cada vez menos estables (ARI medio de 0,803 con k = 5 y de 0,580 con k = 10).

---

## Paso 3. Los cuatro grupos

**Qué hicimos.** Ajustamos k = 4 con el entrenamiento, asignamos la prueba con esos centroides y numeramos los grupos de mayor a menor. Para cada grupo calculamos el porcentaje de graves con su intervalo de Wilson del 95 %, el lift (porcentaje del grupo dividido por el 11,76 % global) y las categorías dominantes.

| Grupo | Siniestros | Descripción | % de graves (IC 95 %) | Lift |
|---|---|---|---|---|
| 0 | 1.825 | Urbano, colisión, vía secundaria de 40 a 50 km/h, de mañana | 9,26 % (8,01 a 10,68) | 0,79 |
| 1 | 1.700 | Urbano, choque, vía local con velocidad desconocida, de tarde | 11,12 % (9,71 a 12,70) | 0,95 |
| 2 | 1.659 | Urbano, colisión, vía secundaria de 40 a 50 km/h, de tarde | 11,57 % (10,12 a 13,20) | 0,98 |
| 3 | 945 | Rural, volcadura, vía troncal | 18,10 % (15,77 a 20,68) | 1,54 |

La gravedad difiere entre grupos (chi cuadrado 48,26, p = 1,9e-10), pero casi toda la diferencia es del grupo rural. Entre los tres urbanos los intervalos se solapan.

**Por qué.** El intervalo importa: un 9,26 % y un 11,57 % parecen distintos, pero con unos cientos de graves por grupo la incertidumbre es de más de un punto hacia cada lado.

**Qué cambia si no lo hiciéramos.** Sin el intervalo, podríamos leer como hallazgos diferencias que caben en el azar.

---

## Paso 4. ¿Son estables los grupos?

**Qué hicimos.** Medimos la estabilidad con el índice ARI, que vale 1 cuando dos particiones son iguales y cerca de 0 cuando coinciden solo por azar:

| Comparación | ARI |
|---|---|
| 50 ajustes bootstrap frente al ajuste completo (media) | 0,958 |
| Pares de ajustes bootstrap (media) | 0,934 |
| Centroides del entrenamiento sobre la prueba frente a un k-means ajustado solo con la prueba | 0,872 |
| Variables 0/1 con el peso igualado al bloque numérico, entrenamiento | 0,535 |
| Lo mismo, prueba | 0,521 |

**Por qué.** Las 19 variables 0/1 aportan el 44,7 % de la varianza que ve k-means. Multiplicamos esas variables por 1,112 para igualar su varianza con la del bloque numérico y volvimos a agrupar. Los grupos casi no cambian al remuestrear ni en la prueba, pero sí cambian con el peso. Al revisar el cruce vemos qué sobrevive: el grupo rural y el de vías locales se reconocen en ambas versiones; la separación por hora entre los grupos 0 y 2 desaparece. La gravedad sigue concentrada en el grupo rural (18,1 % frente a 10,1 % a 10,9 % en los demás). Por eso la estructura firme son tres grupos y el cuarto es una descripción adicional.

**Qué cambia si no lo hiciéramos.** Presentaríamos la separación por hora como una tipología firme, cuando depende de una decisión de escala.

---

## Paso 5. Zonas de concentración: DBSCAN y HDBSCAN

**Qué hicimos.** Con las coordenadas en metros:

- **DBSCAN** con `min_samples = 10` y `eps` = 273 m, tomado del codo del gráfico de distancia al 10.º vecino (buscado en escala logarítmica, porque las distancias van de 0 a más de 10 km; en escala lineal el codo da `eps` = 1.998 m, fijado por la cola de siniestros aislados).
- **HDBSCAN** con `min_cluster_size = 15`, que no necesita fijar `eps`.

| | DBSCAN | HDBSCAN |
|---|---|---|
| Zonas | 21 | 132 |
| Ruido | 12,9 % | 36,1 % |
| Zona mayor | 5.000 siniestros (81,6 %), la ciudad, con 10,4 % de graves | 113 siniestros, rural |
| Graves en ruido | 20,4 % (92,5 % rural) | 12,4 % |
| Graves dentro de zonas | 10,5 % | 11,4 % |

DBSCAN con ese `eps` separa la ciudad, que queda conectada en una sola zona, de los siniestros aislados del territorio rural, que tienen el doble de graves. HDBSCAN encuentra núcleos pequeños dentro de la ciudad: la zona mayor de DBSCAN contiene 108 zonas de HDBSCAN. De las 132 zonas, 12 tienen el límite inferior del intervalo sobre el 11,76 % (7 urbanas y 5 rurales, de 15 a 113 siniestros y de 18,6 % a 39,1 % de graves). Por azar se esperarían unas 3,3, y las zonas se eligieron después de mirar, así que son candidatas y no hallazgos confirmados. El ARI entre ambos métodos es 0,025: responden a escalas distintas.

**Por qué.** DBSCAN con un solo `eps` no distingue densidades distintas: o junta la ciudad entera o la parte en pedazos (con 150 m, la zona mayor reúne solo el 56,4 %). HDBSCAN prueba varias densidades, pero con `min_cluster_size` pequeño produce muchas zonas con pocos siniestros y porcentajes de graves muy inestables.

**Qué cambia si no lo hiciéramos.** Con solo uno de los dos métodos creeríamos que la ciudad es una masa uniforme (DBSCAN) o que hay cientos de zonas independientes (HDBSCAN).

---

## Paso 6. Hexágonos y mapa

**Qué hicimos.** Asignamos cada siniestro a un hexágono de 250 m con `siniestros.privacidad.hexagonos` y conservamos solo los hexágonos con 2 o más siniestros: 355 hexágonos, que cubren 5.911 de los 6.129 siniestros. Cada uno trae el número de siniestros, la zona de DBSCAN y de HDBSCAN que domina, el grupo de k-means dominante y el centro de la celda (`lat_centro`, `lon_centro`). El porcentaje de graves se publica solo en los 138 hexágonos con 10 o más siniestros.

**Por qué.** Un mapa de puntos muestra dónde ocurrió cada siniestro; un hexágono con 2 o más casos no. El porcentaje de graves de una celda de menos de 10 siniestros permitiría deducir el resultado de uno de ellos, por eso se deja vacío.

**Qué salió.** Los hexágonos más densos de la ciudad tienen porcentajes de graves bajos (entre 2,9 % y 13,4 % los ocho primeros). La correlación de Spearman entre el número de siniestros y el porcentaje de graves es -0,32 (138 hexágonos): las celdas con más siniestros tienden a tener menos graves. De los 138, 10 muestran 0 % de graves y ninguno 100 %; se acepta porque es un agregado de al menos 10 siniestros de una fuente pública (CONASET). Los mapas son una lectura exploratoria, no una clasificación de calles.

---

## Resultados

| Archivo | Contenido |
|---|---|
| `seleccion_k.csv` | Métricas para k de 2 a 10 |
| `perfiles_kmeans.csv` | Perfil de los cuatro grupos (suma de `n` = 6.129) |
| `estabilidad.csv` | ARI de las cinco comparaciones |
| `asignacion.csv` | `id_siniestro`, `grupo_kmeans` y `grupo_hdbscan` (-1 es ruido); sin coordenadas |
| `zonas_densas_hex.csv` | Hexágonos con 2 o más siniestros y centros de celda |

## Límites

- k = 4 es una elección de criterio; las métricas internas prefieren k = 2.
- La separación por hora depende del peso de las variables 0/1.
- Las zonas de densidad dependen de `eps` y de `min_cluster_size`.
- La velocidad máxima de OSM falta en buena parte de los siniestros (queda como «desconocido»), y muchos siniestros comparten coordenadas.
- Los porcentajes por zona o celda tienen pocos casos y no se corrigen por tránsito o población.
- Todo describe siniestros registrados; no mide riesgo ni causas.
