<!-- Fuente del informe final (estructura de artículo). El .docx se genera con scripts/generar_informe.ps1 y la plantilla informe/formato_informe.docx. La copia del informe de la fase 1 está en entregable/informe_fase1.docx. -->

# RESUMEN

Los siniestros de tránsito de Arica y Parinacota, región fronteriza del norte de Chile, tienen una proporción de casos graves mayor que la del resto del país, pero no se habían estudiado con minería de datos. Este trabajo identifica los factores asociados a la gravedad de 6.129 siniestros registrados entre 2020 y 2024, integrando la base de siniestros y la de personas y vehículos de CONASET con la red vial de OpenStreetMap. Siguiendo CRISP-DM y sin variables que revelen el resultado, se compararon cinco clasificadores con validación cruzada estratificada, una prueba única y una comprobación temporal; se agruparon los siniestros con k-means, DBSCAN y HDBSCAN; y se extrajeron reglas con FP-Growth y umbrales fijados de antemano. El mejor modelo, HistGradientBoosting, alcanzó una PR-AUC de 0,375 en la prueba (0,118 al azar) y detectó 69 de los 144 graves. El parte policial explicó casi todo ese desempeño: la PR-AUC subió de 0,172 a 0,377 al agregarlo, mientras que OpenStreetMap sumó 0,007. En una experimentación ampliada con 92 experimentos, un LightGBM entrenado con datos del país mejoró la PR-AUC en validación cruzada (+0,052 [0,021; 0,078]), pero no en la comprobación temporal (+0,007) ni en la prueba (+0,039, con un intervalo que incluye el 0); con estas fuentes y los candidatos probados, la PR-AUC se queda cerca de 0,40. El clustering separó un grupo rural con 18,1 % de graves de tres grupos urbanos con 9,3 % a 11,6 %. De 186 reglas significativas y estables entre años, 12 de las 15 finales combinan atropellos o imprudencia del peatón con la noche, el fin de semana u otras condiciones. Arica supera al resto del país (11,76 % frente a 9,99 %), diferencia que se concentra en la zona urbana y que, al separar por tipo y zona, se debe a la gravedad dentro de cada grupo más que a la mezcla de tipos, y se detectó un probable cambio de registro en 2023. Los resultados se publican en una aplicación Streamlit.

**Palabras clave:** siniestros de tránsito; gravedad; minería de datos; reglas de asociación; OpenStreetMap; Chile.

# I. INTRODUCCIÓN

Los siniestros de tránsito dejan cada año personas fallecidas y lesionadas en Chile. La Comisión Nacional de Seguridad de Tránsito (CONASET) publica los registros que Carabineros levanta sobre estos hechos, y con ellos se puede estudiar en qué condiciones un siniestro termina siendo grave.

Arica y Parinacota es la región más al norte del país y limita con Perú y Bolivia. Entre 2020 y 2024 CONASET registró en ella 6.129 siniestros, de los cuales 721 (11,76 %) dejaron al menos un fallecido o un lesionado grave. En el mismo período, el porcentaje del resto del país fue de 9,99 %. Saber qué condiciones acompañan a los siniestros graves de la región sirve para orientar la fiscalización y la información a la ciudadanía.

La literatura sobre gravedad de siniestros usa sobre todo modelos que combinan muchos árboles de decisión. Varios trabajos advierten que los patrones cambian con el tiempo (Mannering, 2018), que las clases están desbalanceadas (Wen et al., 2021) y que no siempre se aclara si se excluyeron los atributos que solo se conocen después del hecho (Gabardo et al., 2025). Para Chile hay estudios con CONASET a escala nacional (Córdova et al., 2025), y los datos de la vía tomados de OpenStreetMap (OSM) se han usado en ciudades grandes (Huang et al., 2023).

Entre los trabajos revisados no hay estudios sobre Arica y Parinacota, ni uno que combine siniestros, personas y OSM, ni uno que aplique clasificación, clustering y reglas de asociación sobre la misma base. Los datos de CONASET se publican en tablas separadas y sin describir la vía, de modo que unirlos es un trabajo previo a cualquier análisis.

Este trabajo responde tres preguntas de investigación:

- RQ1. ¿Qué atributos del siniestro, del conductor y de la vía se asocian a que un siniestro sea grave, y cuánto mejora la clasificación al sumar la información del parte policial, del conductor y de OSM?
- RQ2. ¿Qué tipologías de siniestros existen en Arica y Parinacota, dónde se concentran y cómo se distribuye la gravedad en cada una?
- RQ3. ¿Qué combinaciones de condiciones (tipo, causa, horario, zona, vía y conductor) se asocian con que un siniestro sea grave, y cuáles de ellas se repiten en los distintos años del período 2020-2024?

Ninguna busca riesgo por habitante ni causalidad: no hay datos de población ni de tránsito, y los resultados son asociaciones entre siniestros registrados.

El objetivo general es identificar y caracterizar, mediante clasificación, clustering y reglas de asociación, los factores asociados a la gravedad de los siniestros de tránsito en Arica y Parinacota (2020-2024), integrando la base de siniestros y la de personas y vehículos de CONASET con la red vial de OSM, contrastarlos con el Norte, el Centro-Sur y el país, y ponerlos a disposición de la ciudadanía en una aplicación Streamlit. Los objetivos específicos son:

1. Construir una base integrada de siniestros, conductor y vía, reproducible y sin fuga, y prepararla según cada técnica.
2. Comparar clasificadores de gravedad y medir cuánto aportan el parte policial, el conductor y OSM (RQ1).
3. Encontrar tipologías y concentraciones espaciales de siniestros y describir su gravedad (RQ2).
4. Extraer reglas interpretables que terminen en `grave = 1` y comprobar si se repiten entre años (RQ3).
5. Comprobar si los patrones de Arica se repiten en el Norte, el Centro-Sur y el país.
6. Construir una aplicación Streamlit que explique los resultados y sus límites.

Las principales contribuciones de este trabajo son: (i) una base integrada y reproducible de siniestros, conductores y vía para Arica y Parinacota, con control explícito de las variables que revelan el resultado; (ii) una comparación de clasificadores que mide por separado el aporte del parte policial, del conductor y de OSM, y que muestra que el parte explica casi toda la capacidad de clasificar; (iii) una tipología de siniestros y un mapa de concentraciones, agregado para no exponer ubicaciones exactas, que separa un grupo rural de mayor gravedad; (iv) un conjunto de 15 reglas con umbrales fijados antes de minar, corrección por comparaciones múltiples y revisión año a año; (v) la identificación de un probable cambio en el registro de 2023 que afecta a la fuga y a los vehículos de dos ruedas; y (vi) una aplicación web que pone estos resultados a disposición de la ciudadanía.

El capítulo II revisa los trabajos relacionados. El III describe las fuentes, la metodología y el diseño experimental. El IV presenta los resultados ordenados por pregunta de investigación y el V los discute. El VI describe la aplicación web, el VII las limitaciones y el VIII las conclusiones.

# II. TRABAJOS RELACIONADOS

Este capítulo compara los trabajos sobre gravedad de siniestros según los datos que usan, las técnicas que aplican, sus resultados y sus limitaciones. La Tabla 1 resume los más cercanos a este trabajo.

## 2.1. Clasificación de la gravedad

Las revisiones coinciden en que los modelos que combinan muchos árboles de decisión son los más usados. Santos et al. (2022), con 56 estudios, encuentran que Random Forest fue el mejor algoritmo en el 29 % de los trabajos, pero advierten que faltan estudios sobre causas, sobre diferencias entre casos que los datos no registran y sobre cómo cambian los patrones con el tiempo. Mannering (2018) muestra que los factores asociados a la gravedad no son estables entre años, lo que obliga a revisar la estabilidad temporal de cualquier resultado.

Wen et al. (2021) señalan que se usan técnicas para equilibrar las clases (sobremuestreo y submuestreo) a pesar de sus límites, y Ali et al. (2024), que las clases de gravedad se definen de forma inconsistente. Kotsyubynska et al. (2026), en un metaanálisis de 74 estudios, reportan que el 45 % se validó solo con una división de los datos o con validación cruzada dentro de la misma fuente, y que combinar el remuestreo con dar más peso a la clase minoritaria subió la detección de casos fatales de 42,1 % a 73,6 %.

## 2.2. Chile y Latinoamérica

Para Chile, Córdova et al. (2025) usan la base de CONASET 2017-2022 a escala nacional para estudiar la gravedad de las lesiones de peatones: k-means para agrupar siniestros fatales y graves, y Random Forest y SVM para predecir la gravedad. Su resumen no describe validación temporal ni atributos de la vía. En Colombia, Angarita-Zapata et al. (2021) comparan AutoML y aprendizaje clásico en tres ciudades; AutoGluon y CatBoost resultan competitivos con clases desbalanceadas, y el estudio se centra en elegir el modelo.

Gabardo et al. (2025) obtienen un AUC-ROC de 0,99 al clasificar si hubo fallecidos en rutas federales del sur de Brasil (2021-2024) con RF, kNN, MLP y SMOTE; el resumen no aclara si la partición fue temporal ni qué variables posteriores al hecho se excluyeron. Merino-Vivanco et al. (2026), en Loja (Ecuador), entrenan con 2020-2024, prueban en 2025 y limitan los predictores para reducir la fuga, con un AUC de 0,766. Como los datos y diseños difieren, los valores de AUC no son comparables entre estudios, aunque la fuga es una de las posibles fuentes de resultados optimistas.

## 2.3. Datos de la vía y del entorno urbano

Huang et al. (2023) unen 2,8 millones de siniestros de EE. UU. (2016-2021) con datos de las vías de OSM y predicen gravedad por nodo con redes neuronales de grafos, que superan a las líneas base. J. Wang et al. (2023) combinan registros policiales de Shenyang (2.022 siniestros) con la densidad de puntos de interés y de red vial en 500 m; con RF-SHAP, la densidad de comercios y servicios figura entre los factores de mayor peso. En ambos casos el entorno ayuda a explicar la gravedad, aunque se trata de ciudades grandes.

## 2.4. Clustering y reglas de asociación

En clustering espacial, D. Wang et al. (2023) identifican 39 puntos negros en Hangzhou con HDBSCAN (3.536 siniestros en tres meses), que supera a DBSCAN y k-means. Roy et al. (2026) lo aplican en Siliguri (India), ciudad ubicada en una ruta de transporte entre países, y agrupan el 81,9 % de los incidentes. Según sus resúmenes, ambos ubican dónde se concentran los siniestros, sin medir su gravedad.

En reglas, Gu et al. (2022) extraen 1.452 reglas con el algoritmo Apriori a partir de 1.068 siniestros con varios fallecidos en China, y J. Wang et al. (2023) las combinan con Random Forest. Los umbrales se fijan por ensayo y error: con 2 % de soporte y 50 % de confianza, Gu et al. obtuvieron 63.974 reglas sin patrón útil y debieron subirlos.

**Tabla 1.** Comparación de los trabajos más cercanos.

| Trabajo | Datos | Técnicas | Limitación |
|----------------|--------------------|----------------|----------------------------|
| Córdova et al. (2025) | CONASET, 2017-2022, nacional; peatones | k-means, RF, SVM | Escala nacional; el resumen no describe validación temporal ni variables de la vía |
| Merino-Vivanco et al. (2026) | Loja (Ecuador), 3.349 eventos | Regresión logística, RF, XGBoost | Una ciudad intermedia; sin datos de tránsito |
| Huang et al. (2023) | 2,8 millones de siniestros de EE. UU. y OSM | Redes neuronales de grafos | No evalúa la calidad de OSM |
| J. Wang et al. (2023) | Shenyang, 2.022 siniestros, POI y red | RF-SHAP, Apriori | Una ciudad; muestra pequeña |
| Gu et al. (2022) | 1.068 siniestros con varios fallecidos, China | Apriori | Umbrales por ensayo y error; solo casos graves |
| D. Wang et al. (2023) | 3.536 siniestros de Hangzhou | HDBSCAN | Ubica dónde se concentran, sin gravedad |

## 2.5. Brecha de investigación

Los trabajos revisados dejan cuatro vacíos. Casi no hay evidencia para regiones fronterizas del norte de Chile. Ninguno combina siniestros, personas o vehículos y atributos de OSM. Pocos declaran qué variables posteriores al hecho excluyeron o miden cuánto dependen de ellas. Y ninguno reúne clasificación, clustering y reglas de asociación sobre la misma base.

Este trabajo se diferencia en esos cuatro puntos. Estudia Arica y Parinacota con las tres fuentes integradas, compara clasificadores midiendo por separado el aporte del parte policial, del conductor y de OSM, agrupa con k-means, DBSCAN y HDBSCAN describiendo la gravedad de cada grupo, y extrae reglas con umbrales fijados antes de minar. Además contrasta la región con el Norte, el Centro-Sur y el país, y publica los resultados en una aplicación web.

# III. MATERIALES Y MÉTODOS

## 3.1. Fuentes de datos

Se usan tres fuentes públicas (Tabla 2). Las dos de CONASET provienen del mismo servicio ArcGIS (registros OS2 de Carabineros) y se unen por accidente. OSM no tiene llave común con los siniestros y se enlaza por ubicación.

**Tabla 2.** Fuentes de datos.

| | Siniestros (CONASET) | Personas y vehículos (CONASET) | OpenStreetMap |
|--------|--------------------|--------------------|--------------------|
| Origen | Capa `Base_SINIESTROS_2020_2025` (ArcGIS) | Capa `Base_de_persona_vehiculo_4` (ArcGIS) | Overpass API, área administrativa de la región |
| Período y descarga | 2020-2025 (análisis 2020-2024); Arica 22-10-2026, país 09-11-2026 | 2020-2024; 10-11-2026 | Captura del 13-11-2026 |
| Registros | Arica: 7.673 (6.129 en 2020-2024 y 1.544 en 2025). País 2020-2024: 367.527 | País: 770.414 filas. Arica: 13.554 filas, 6.340 accidentes | 13.730 vías (12.105 para vehículos); 177 puntos de interés (159 colegios y universidades, 18 centros de salud) |
| Atributos | 38 columnas: fecha, hora, comuna, zona, tipo, causa, ubicación, coordenadas, conteos de víctimas | 22 columnas: rol, sexo, edad, vehículo, servicio, lesión por persona | `highway`, `maxspeed`, `lanes`, `lit`, `oneway`, `surface`; `amenity` |
| Unidad | Un siniestro | Una persona o vehículo | Una vía o un punto de interés |
| Licencia | Públicos, sin nombres ni RUT. Licencia explícita no confirmada; se atribuyen a CONASET | Igual | ODbL: «© OpenStreetMap contributors» |

El período de análisis es 2020-2024, los años en que todos los siniestros tienen registros en la tabla de personas. Los 1.544 siniestros de 2025 no tienen personas y se guardan aparte, sin entrar en las estadísticas. La base nacional de siniestros se usa para el contexto territorial y, en la experimentación ampliada, para entrenar modelos (sección 3.5).

La variable objetivo es `grave = 1` si el siniestro tiene al menos un fallecido o un lesionado grave. Con esa definición hay 721 siniestros graves en Arica y Parinacota (11,76 %).

## 3.2. Metodología: CRISP-DM

Se sigue CRISP-DM (Chapman et al., 2000), que organiza un proyecto de minería de datos en seis fases (Tabla 3). Schröer et al. (2021) lo describen como el estándar de hecho para estos proyectos. Se eligió frente a KDD (Fayyad et al., 1996) porque incluye una fase de comprensión del problema, separa la evaluación del modelado y termina en el despliegue, que aquí es la aplicación Streamlit.

El modelo se adaptó en tres puntos. El control de fuga es un paso explícito de la preparación. La preparación produce una vista distinta para cada técnica. Y cada paso está en un notebook numerado que se ejecuta completo, de modo que toda cifra del informe sale de una celda ejecutada o de un archivo de `resultados/`. CRISP-DM admite volver a fases anteriores, y así ocurrió: el cambio de partición descrito en la sección 3.5 llevó a re-ejecutar la preparación.

**Tabla 3.** Fases de CRISP-DM y notebooks que las cubren.

| Fase CRISP-DM | Actividad | Notebook o producto |
|----------------|----------------------------|----------------|
| Comprensión del problema | Contexto, preguntas, objetivos y alcance | Capítulo I |
| Comprensión de los datos | Fuentes, llave y análisis exploratorio | `01_integracion`, `02_eda` |
| Preparación de los datos | Unión con personas y OSM, limpieza, control de fuga, partición y vistas por técnica | `01_integracion`, `03_preprocesamiento` |
| Modelado | Clasificación, clustering y reglas de asociación | `04_clasificacion`, `05_clustering`, `06_reglas` |
| Evaluación | Validación cruzada, prueba única, comprobación temporal, estabilidad y contexto nacional | `04` a `07_contexto_nacional`; experimentación ampliada (`e01` a `e05`) |
| Despliegue | Aplicación Streamlit | `app/` |

## 3.3. Preprocesamiento

El preprocesamiento se describió en detalle en el informe de la fase 1. Aquí se resumen las decisiones que afectan a los resultados.

**Integración.** La llave es `AÑO + ID` en siniestros y `Año + Idaccidente` en personas. Las personas se reducen a una fila por siniestro antes de unir, para no repetir los conteos de víctimas. El cruce es completo: el 100,0 % de los siniestros de 2020-2024 tiene filas en personas. Cada siniestro se asigna a la vía de OSM más cercana, con coordenadas en UTM 19S. La mediana de distancia a la vía es de 2,7 m, y los 14 siniestros (0,23 %) a más de 50 m quedan con atributos de vía «desconocido».

**Personas y sesgo de registro.** En Arica figura con lesión o fallecimiento el 79,8 % de los pasajeros y el 78,2 % de los peatones, frente al 25,8 % de los conductores: los ilesos casi no se registran. Por eso no se cuentan personas ni pasajeros por siniestro, y a nivel siniestro se usan solo atributos del conductor. El conductor principal es el de menor `ObjectId`, una regla fija que no implica responsabilidad. La variable `simetria_vehicular` resume los vehículos de todos los conductores del siniestro en cinco clases.

**Nulos y categorías.** La edad 999 pasa a nulo y se rellena con la mediana del entrenamiento (37 años), con una bandera `edad_desconocida`. Los nulos de OSM pasan a «desconocido», porque la falta de etiqueta no es aleatoria: `lit` falta en el 65,9 % de los siniestros y `maxspeed` en el 37,5 %. Se excluyen `lit`, `oneway` y `surface`. Las categorías de menos de 1 % del entrenamiento se agrupan en «otra»: comuna pasa de 4 a 3 categorías, causa de 16 a 9, tipo de 7 a 5 y ubicación de 23 a 9. El vehículo se agrupa en cinco familias (liviano, pesado, dos ruedas, fuga u otro y sin conductor).

**Control de fuga.** Los conteos de víctimas (`fallecidos`, `graves`, `total_lesionados` y los demás de ambas tablas) nunca son predictores, y tampoco los identificadores, las coordenadas ni nada derivado del resultado. La lista se define a mano y se comprueba al guardar y al leer cada vista. El tipo, la causa y la ubicación forman el grupo `parte`, porque se conocen después del hecho; su aporte se mide por separado.

**Vistas por técnica.** `vista_clasificacion.csv` tiene 6.129 filas y 23 predictores en cuatro grupos: `base` (hora, mes, día, zona, comuna, ruta y período COVID), `parte` (tipo, causa, ubicación, bicicleta y motocicleta), `conductor` (sexo, edad, bandera de edad, vehículo, presencia de conductor y simetría) y `osm` (clase de vía, velocidad máxima, pistas y distancias al colegio y al centro de salud más cercanos). `vista_clustering.csv` tiene 23 columnas para k-means (4 numéricas escaladas con el entrenamiento, `fin_semana` y 18 variables 0/1) y las coordenadas en metros para DBSCAN y HDBSCAN. `transacciones_reglas.csv` tiene 6.129 transacciones de 15 a 17 ítems `atributo=valor`, con 76 ítems distintos.

## 3.4. Técnicas y algoritmos

### 3.4.1. Clasificación (RQ1)

Se comparan cinco clasificadores: una línea base que asigna a todos la proporción de graves (Dummy), regresión logística, árbol de decisión, Random Forest y HistGradientBoosting (HGB). Cada modelo es un pipeline que codifica las categorías en columnas 0/1, escala las numéricas en la logística y luego clasifica, de modo que todo se ajusta solo con los pliegues de entrenamiento.

El desbalance se trata de tres formas: sin corregir, con más peso para la clase grave (`class_weight="balanced"`) y con SMOTENC, que crea graves sintéticos respetando las variables categóricas. SMOTENC se aplica dentro del pipeline, solo sobre los pliegues de entrenamiento.

Para cada combinación se prueban 20 juegos de hiperparámetros al azar (`RandomizedSearchCV`) y se elige el de mayor PR-AUC. Los espacios de búsqueda incluyen la regularización `C` de la logística, la profundidad y el tamaño mínimo de hoja del árbol y del Random Forest, y la tasa de aprendizaje, el número de hojas, el tamaño mínimo de hoja, la regularización L2 y el número de iteraciones del HGB.

La interpretación usa dos herramientas. La importancia por permutación mide cuánto cae la PR-AUC al desordenar una variable (10 repeticiones en cada pliegue). Los coeficientes de la logística, con las 23 variables, se leen como razones de odds.

### 3.4.2. Clustering (RQ2)

Para las tipologías se usa k-means, con *k* de 2 a 10, 20 inicializaciones y semilla 42. *k* se elige con la inercia, la silueta (muestra de 3.000 siniestros), los índices de Davies-Bouldin y Calinski-Harabasz, y la estabilidad medida con el índice de Rand ajustado (ARI) entre 50 remuestreos. k-means se ajusta con el entrenamiento y a la prueba se le asigna el centroide más cercano. `grave` no entra en el agrupamiento: solo describe los grupos después.

Para las concentraciones espaciales se usa DBSCAN, con `min_samples = 10` y `eps` tomado del codo de la distancia al 10.º vecino, y HDBSCAN, con `min_cluster_size = 15`, que no necesita fijar `eps`. Ambos trabajan con las coordenadas en metros de los 6.129 siniestros, porque no asignan casos nuevos y sus zonas son solo descriptivas.

La gravedad de cada grupo se describe con el porcentaje de graves, su intervalo de Wilson al 95 % y el lift frente al 11,76 % global. Para publicar mapas, los siniestros se agregan en hexágonos de 250 m; solo se muestran los que tienen 2 o más siniestros, y el porcentaje de graves solo en los que tienen 10 o más.

### 3.4.3. Reglas de asociación (RQ3)

Las reglas se extraen con FP-Growth sobre el entrenamiento. Se conservan solo las que terminan exactamente en `grave = 1` y cuyo antecedente no está formado solo por ítems «desconocido». Una regla se descarta por redundante si otra con un subconjunto propio de su antecedente tiene un lift igual o mayor.

Cada regla se prueba con la prueba exacta de Fisher unilateral, y los valores p se corrigen con el procedimiento de Benjamini-Hochberg para controlar los falsos hallazgos que aparecen al probar muchas reglas. Una regla «se repite» si su lift es mayor que 1 en al menos 4 de los 5 años. Finalmente se eligen hasta 15 reglas, ordenadas por lift, que cubran siniestros distintos (similitud de Jaccard menor que 0,5 entre sus coberturas).

### 3.4.4. Comparación territorial

El contexto nacional es descriptivo. Se comparan cuatro ámbitos: Arica y Parinacota; el Norte (Arica y Parinacota, Tarapacá, Antofagasta, Atacama y Coquimbo); el Centro-Sur (las otras once regiones); y el país. El porcentaje de graves se acompaña del intervalo de Wilson. Las diferencias se prueban con chi cuadrado frente al resto del país (país menos Arica), para no comparar a la región consigo misma, con corrección de Bonferroni dentro de cada grupo de pruebas (años, tipos o zonas).

### 3.4.5. Experimentación ampliada

Después se hizo una experimentación más amplia, con 92 experimentos: 51 de clasificación, 22 de clustering y 19 de reglas. En clasificación se agregaron LightGBM, CatBoost, Explainable Boosting Machine (EBM, un modelo aditivo interpretable), Naive Bayes y ensambles balanceados, variables del parte sin agrupar y de composición de los vehículos, y 13 tratamientos del desbalance (sección 4.1.5). En clustering se probaron k-modes, k-prototypes, la distancia de Gower, mezclas gaussianas y el estadístico Gi* de Getis-Ord sobre hexágonos, y la gravedad de los grupos se midió con el V de Cramér corregido. En reglas se agregó el descubrimiento de subgrupos (WRAcc). El contraste con el país se repitió por región, tipo, zona, franja y día, con control de falsos descubrimientos, y la diferencia de Arica se separó en la parte que viene de su mezcla de tipos y la que viene de la gravedad dentro de cada tipo.

## 3.5. Diseño experimental

**Partición.** Los 6.129 siniestros se dividen en 80 % de entrenamiento (4.903 siniestros, 577 graves, 11,77 %) y 20 % de prueba (1.226, 144 graves, 11,75 %), estratificando por año y gravedad con semilla 42. Al inicio se usó una partición temporal (2020-2022, 2023 y 2024), pero se reemplazó el 22-11-2026, por sugerencia del profesor: con ella la proporción de graves cambiaba entre particiones (11,89 %, 13,28 % y 10,13 %) y la validación quedaba en un solo año con 163 graves. Con la nueva partición, todas las medianas, frecuencias y escalados se recalcularon con el nuevo entrenamiento.

**Validación.** Los hiperparámetros, el tratamiento del desbalance, el modelo y el umbral se eligen con validación cruzada estratificada de 5 pliegues dentro del entrenamiento. La prueba se usa una sola vez, al final y con el umbral ya fijado.

**Comprobación temporal.** Como la partición mezcla los años, se agrega un experimento aparte: el modelo elegido se entrena con todos los siniestros de 2020-2023 (4.717) y se evalúa con todos los de 2024 (1.412, 143 graves). Así se ve qué pasaría al aplicar el modelo a un año nuevo.

**Experimentación ampliada.** Para entrenar con datos del país se construyó una base nacional con los 367.527 siniestros de 2020-2024, con las mismas reglas de integración y de fuga que la de Arica, pero sin OSM. Arica conserva su partición, y el resto del país se divide 80/20 estratificando por año y gravedad, con semilla 42 (289.118 siniestros de entrenamiento y 72.280 de prueba). Los hiperparámetros de los modelos nacionales se buscan en el 80/20 del resto del país, sin filas de Arica; la comparación y la elección de finalistas se hacen con la validación cruzada de 5 pliegues sobre el entrenamiento de Arica, y los datos del país se agregan solo al lado de ajuste de cada pliegue. Hubo una ronda corta para muchos candidatos y otra de 60 combinaciones (40 en CatBoost) para los diez mejores. La comprobación temporal de esta etapa valida con los 1.129 siniestros de 2024 del entrenamiento (114 graves), sin tocar la prueba.

Los finalistas y sus umbrales se escribieron en un archivo congelado (`finalistas.json`) antes de abrir la prueba, que en clasificación se abrió una sola vez. Las diferencias con el modelo de la sección 4.1.3 se miden con un bootstrap pareado, y una mejora se llama clara solo si el intervalo del 95 % excluye el 0.

**Comparaciones.** La clasificación tiene dos comparaciones. En la primera (a), los cinco modelos y los tres tratamientos del desbalance usan las 23 variables. En la segunda (b), HGB y la logística sin corregir se entrenan con ocho conjuntos de variables, todos con `base`: con y sin `parte`, `conductor` y `osm`. Todos los modelos usan los mismos pliegues y las mismas métricas.

**Métricas.** Un modelo que dijera siempre «no grave» acertaría el 88,2 % de la prueba sin detectar ningún grave. Por eso la métrica principal es la PR-AUC (área bajo la curva de precisión y recall), cuyo valor al azar es la proporción de graves (0,118). Se informan también la ROC-AUC, el F1, el recall y la precisión de la clase grave y el puntaje de Brier. En la prueba, los intervalos de confianza se calculan con 1.000 remuestreos (bootstrap).

**Umbrales fijados de antemano.** El umbral de decisión del clasificador se fija como el que maximiza el F1 en las predicciones fuera de pliegue del entrenamiento (0,213) y se guarda antes de mirar la prueba. Los umbrales de las reglas se fijaron antes de minar: soporte mínimo 0,005 (al menos 25 siniestros), antecedente de hasta 3 ítems, confianza mínima 0,25, lift mínimo 1,5 y q de Benjamini-Hochberg menor que 0,05. El umbral de Jaccard de la selección final (0,5) se fijó después del minado, y se informa su sensibilidad.

## 3.6. Herramientas y entorno

El trabajo se ejecuta en Python 3.12, gestionado con `uv`, en notebooks que se ejecutan completos con `nbconvert` en un computador portátil con Windows 11, sin GPU. Las versiones están fijadas en `requirements.txt`: pandas 3.1.1, numpy 2.5.4, scikit-learn 1.9.1 (incluye HDBSCAN y HistGradientBoosting), imbalanced-learn 0.14.2 (SMOTENC), mlxtend 0.25.0 (FP-Growth), scipy 1.18.1 (pruebas de Fisher y chi cuadrado, y Benjamini-Hochberg), shapely 2.2.0 y pyproj 3.8.0 (unión espacial), matplotlib 3.11.2, joblib 1.6.0 y pytest 9.2.0. La aplicación usa streamlit 1.67.0, plotly 7.1.0 y pydeck 0.9.3. La experimentación ampliada suma, en `experimentacion/requirements.txt`, lightgbm 4.7.0, catboost 1.2.10, interpret-core 0.7.8 (EBM), kmodes 0.12.2, pysubgroup 0.8.0 (subgrupos), y esda 2.10.0 y libpysal 4.15.1 (Gi*).

Toda operación aleatoria usa la semilla 42. Los notebooks se ejecutan en orden (`01_integracion` a `07_contexto_nacional`) y regeneran las vistas, los archivos de `resultados/` y las figuras. El código, la configuración de los algoritmos y las instrucciones de reproducción están en el repositorio del equipo (https://github.com/Cristhian-S1/mineria-siniestros-arica).

# IV. RESULTADOS

Como punto de partida, la Figura 1 muestra que la gravedad difiere sobre todo por tipo de siniestro y por zona: atropello 35,2 % y volcadura 27,6 % de graves, frente a 9,2 % en colisión y 4,9 % en choque; zona rural 17,9 % y urbana 10,5 %.

![Figura 1. Porcentaje de graves según tipo de siniestro, zona y comuna (2020-2024).](figuras/fig04_tipo_zona_comuna.png)

## 4.1. RQ1: atributos asociados a la gravedad y aporte de cada fuente

### 4.1.1. Modelos y tratamiento del desbalance

La Tabla 4 resume la comparación (a). HGB y Random Forest quedan empatados arriba (PR-AUC 0,376 y 0,375), la logística muy cerca (0,353) y el árbol más atrás (0,305). Todos superan con holgura a la línea base (0,118). Las diferencias entre los tres mejores son menores que la variación entre pliegues.

Corregir el desbalance no ayuda. Con más peso para la clase grave la PR-AUC queda igual o baja levemente, y con SMOTENC baja en todos los modelos, por ejemplo de 0,376 a 0,296 en HGB.

**Tabla 4.** PR-AUC en validación cruzada de 5 pliegues (media ± desviación), con las 23 variables.

| Modelo | Sin corregir | Peso de clase | SMOTENC |
|----------------|--------:|--------:|--------:|
| Dummy | 0,118 | 0,118 | 0,118 |
| Regresión logística | 0,353 ± 0,053 | 0,350 ± 0,050 | 0,278 ± 0,034 |
| Árbol de decisión | 0,305 ± 0,034 | 0,296 ± 0,035 | 0,231 ± 0,016 |
| Random Forest | 0,375 ± 0,057 | 0,365 ± 0,064 | 0,289 ± 0,033 |
| HGB | 0,376 ± 0,049 | 0,364 ± 0,041 | 0,296 ± 0,024 |

Las curvas de precisión y recall de HGB, Random Forest y la logística casi se superponen (Figura 2). Para encontrar la mitad de los graves, la precisión es de 0,351 en Random Forest y 0,341 en HGB: unas dos de cada tres alertas serían falsas. Una precisión de 0,5 o más solo se alcanza con un recall de hasta 0,25.

![Figura 2. Curvas de precisión y recall de los modelos sin corregir, con predicciones fuera de pliegue del entrenamiento.](figuras/fig10_curvas_pr_modelos.png)

### 4.1.2. Aporte de cada fuente

La Tabla 5 y la Figura 3 muestran la comparación (b). El parte policial es lo que más aporta: con HGB, la PR-AUC pasa de 0,172 con `base` a 0,377 con `base + parte`. El conductor ayuda cuando falta el parte (de 0,172 a 0,254), pero cuando el parte está no suma, porque el parte ya indica si participó una motocicleta o una bicicleta y qué tipo de siniestro fue. OSM aporta poco: 0,021 sin el parte y 0,007 junto a él, menos que la desviación entre pliegues.

**Tabla 5.** PR-AUC en validación cruzada según el conjunto de variables (modelos sin corregir).

| Conjunto | Variables | HGB | Logística |
|----------------|-----:|--------:|--------:|
| base | 7 | 0,172 | 0,182 |
| base + conductor | 13 | 0,254 | 0,255 |
| base + osm | 12 | 0,194 | 0,179 |
| base + conductor + osm | 18 | 0,266 | 0,248 |
| base + parte | 12 | 0,377 | 0,363 |
| base + conductor + parte | 18 | 0,373 | 0,356 |
| base + osm + parte | 17 | 0,383 | 0,359 |
| base + conductor + osm + parte | 23 | 0,376 | 0,353 |

![Figura 3. PR-AUC por conjunto de variables (media ± desviación en 5 pliegues). La línea punteada es la proporción de graves.](figuras/fig11_pr_auc_por_conjunto.png)

### 4.1.3. Modelo elegido, prueba y comprobación temporal

Se eligió la fila de mayor PR-AUC de la comparación (b): HGB sin corregir con `base + osm + parte` (17 variables). Su umbral, fijado antes de mirar la prueba, es 0,213. La Tabla 6 presenta su desempeño en la prueba y en la comprobación temporal.

En la prueba, el modelo detecta 69 de los 144 graves (recall 0,479) con 118 falsas alarmas (precisión 0,369). Su PR-AUC (0,375) coincide con la de validación cruzada, así que no se sobreajustó a los pliegues. Los intervalos son anchos porque hay pocos graves.

En la comprobación temporal, el modelo entrenado con 2020-2023 ordena los siniestros de 2024 casi igual de bien (PR-AUC 0,353, ROC-AUC 0,814). Con el umbral fijo, el recall sube a 0,615 y la precisión baja a 0,340: el modelo marca como graves al 18,3 % de los siniestros de 2024, frente al 15,3 % de la prueba, en un año con menos graves (10,1 %).

**Tabla 6.** Desempeño del modelo elegido (HGB, `base + osm + parte`, umbral 0,213), con intervalos bootstrap del 95 %.

| Métrica | Prueba (1.226 siniestros, 144 graves) | 2020-2023 → 2024 (1.412 siniestros, 143 graves) |
|----------------|--------------------|--------------------|
| PR-AUC | 0,375 (0,302-0,461) | 0,353 (0,285-0,442) |
| ROC-AUC | 0,816 (0,781-0,852) | 0,814 (0,776-0,848) |
| F1 | 0,417 (0,346-0,486) | 0,438 (0,373-0,498) |
| Recall de grave | 0,479 (0,394-0,569) | 0,615 (0,531-0,692) |
| Precisión | 0,369 (0,294-0,440) | 0,340 (0,281-0,400) |
| Brier | 0,088 (0,076-0,099) | 0,077 (0,067-0,087) |
| Matriz de confusión: VP, FP, FN, VN | 69, 118, 75, 964 | 88, 171, 55, 1.098 |

En la comprobación temporal, la matriz de confusión se obtiene del recall y la precisión de la Tabla 6 (88 de 143 graves detectados, con 259 alertas).

### 4.1.4. Atributos asociados a la gravedad

La importancia por permutación del HGB (Figura 4, izquierda) muestra que el tipo de siniestro domina: al desordenarlo la PR-AUC cae 0,195. Le siguen la participación de una motocicleta (0,054), la causa (0,045), la hora (0,035) y la distancia al colegio más cercano (0,027). Las variables de OSM sobre la vía (clase, velocidad y pistas) casi no cambian la PR-AUC.

Los coeficientes de la logística (Figura 4, derecha) apuntan en la misma dirección. Aumentan la chance de grave el atropello (razón de odds 4,02), la comuna de Camarones (2,48), la imprudencia del peatón (2,04), la curva horizontal (1,50), la volcadura (1,44), la velocidad imprudente (1,42), el conductor dado a la fuga u otro vehículo (1,40) y el alcohol en el conductor (1,28). La disminuyen el choque (0,47), la distracción del conductor (0,63) y los siniestros con varios vehículos livianos (0,68). El sexo y la edad del conductor casi no influyen.

![Figura 4. Importancia por permutación del HGB (izquierda) y razones de odds de la regresión logística (derecha).](figuras/fig12_importancia_y_odds.png)

Los errores de la prueba se concentran en los tipos comunes (Figura 5). El modelo encuentra el 76 % de los atropellos graves (41 de 54) y el 74 % de las volcaduras graves (17 de 23), pero solo el 19 % de las colisiones graves (9 de 47) y ninguno de los 15 choques graves. Colisiones y choques suman 53 de los 75 graves no detectados.

![Figura 5. Aciertos y errores del modelo elegido en la prueba, por tipo de siniestro.](figuras/fig13_errores_prueba.png)

### 4.1.5. Experimentación ampliada

El HGB de la sección 4.1.3 sigue siendo el modelo de referencia. Con el protocolo de la experimentación ampliada (sección 3.5) obtiene 0,380 en validación cruzada y 0,333 en la comprobación temporal, que aquí usa solo el 2024 del entrenamiento y no se compara con la Tabla 6. La Tabla 7 y la Figura 6 lo comparan con los seis finalistas.

**Tabla 7.** Finalistas de la experimentación ampliada frente al modelo de referencia. En CV, la PR-AUC es la media de los 5 pliegues, y Δ (IC 95 %) sale del bootstrap pareado sobre las predicciones fuera de pliegue reunidas (referencia 0,356; C24 0,408), así que no es la resta de las medias. En negrita, las diferencias claras.

| Modelo | CV: PR-AUC; Δ | Temporal 2024: Δ | Prueba: PR-AUC (IC 95 %) | Prueba: Δ | ROC prueba |
|----------------|----------------|----------------|----------------|----------------|-----:|
| Referencia: HGB, `base + osm + parte` | 0,380 | 0,333 (valor) | 0,375 (0,302-0,461) | — | 0,816 |
| C24: LightGBM con datos del país | 0,412; **+0,052 [0,021; 0,078]** | +0,007 [−0,056; 0,070] | 0,414 (0,339-0,499) | +0,039 [−0,019; 0,094] | 0,824 |
| C26: igual a C24, país submuestreado 1:4 y calibrado | 0,411; **+0,051 [0,022; 0,076]** | +0,013 [−0,052; 0,073] | 0,417 (0,345-0,502) | +0,042 [−0,010; 0,091] | 0,831 |
| C09: HGB de Arica, detalle del parte y asimetría de masa | 0,391; +0,011 [−0,005; 0,027] | −0,012 [−0,057; 0,029] | 0,404 (0,332-0,489) | +0,029 [−0,005; 0,062] | 0,821 |
| C03: HGB de Arica, detalle del parte | 0,389; +0,009 [−0,006; 0,025] | +0,017 [−0,032; 0,057] | 0,402 (0,329-0,488) | +0,027 [−0,005; 0,057] | 0,818 |
| C14: EBM, detalle del parte | 0,392; +0,011 [−0,012; 0,033] | −0,025 [−0,089; 0,035] | 0,365 (0,296-0,445) | −0,011 [−0,060; 0,037] | 0,795 |
| C27: LightGBM con datos del país, antes del hecho | 0,172; **−0,191 [−0,230; −0,155]** | **−0,197 [−0,283; −0,117]** | 0,166 (0,131-0,219) | **−0,209 [−0,286; −0,133]** | 0,582 |

![Figura 6. Diferencia de PR-AUC de cada finalista contra el modelo de referencia en validación cruzada, en la comprobación temporal y en la prueba, con intervalos pareados del 95 %.](figuras/fig22_comparativo_clasificacion.png)

El resultado principal de esta etapa es C24, un LightGBM entrenado con los siniestros del país y de Arica, con el detalle del parte y la composición de vehículos. Su mejora es clara en validación cruzada (+0,052 [0,021; 0,078]), pero no se confirma en la comprobación temporal (+0,007 [−0,056; 0,070]) ni en la prueba (+0,039 [−0,019; 0,094]): en ambos casos el intervalo incluye el 0. Lo mismo ocurre con C26. Los modelos con solo datos de Arica no se separan del de referencia en ningún nivel. Como la prueba tiene poca potencia (sección 7.3), la conclusión es acotada: con estas fuentes y los candidatos probados, la PR-AUC de Arica se queda cerca de 0,40. El modelo que solo usa lugar, fecha, hora y vía (C27) empeora claramente en los tres niveles y queda cerca del azar en la prueba (0,166 frente a 0,118). En términos prácticos, el 20 % de los siniestros de prueba que C24 marca como más riesgosos reúne 90 de los 144 graves (62,5 %, IC 95 % [55,0; 70,6]), tres veces lo que se encontraría al azar; con solo lugar, fecha y hora (C27), ese 20 % reúne el 29,2 % (`e02_captura_prueba.csv`).

La Tabla 8 resume los 13 tratamientos del desbalance, aplicados dentro de cada pliegue y comparados con la misma vista sin corregir. Ninguno mejora de forma clara, y tres empeoran claramente. Con datos del país pasa lo mismo: C26, que submuestrea 1:4 los no graves y recalibra, queda igual que C24 (0,411 frente a 0,412).

**Tabla 8.** Tratamientos del desbalance en validación cruzada (HGB salvo donde se indica, vista `base + parte` con detalle). PR-AUC y Δ contra «sin corregir» se calculan como en la Tabla 7; la negrita marca las diferencias claras (IC que excluye 0).

| Tratamiento | PR-AUC | Δ (IC 95 %) | Recall con umbral 0,5 | Brier |
|----------------------------|-----:|----------------|-----:|-----:|
| Sin corregir (referencia) | 0,385 | — | 0,054 | 0,089 |
| Calibración sigmoide | 0,385 | −0,006 [−0,016; 0,003] | 0,040 | 0,090 |
| Pesos moderados (3:1) | 0,385 | −0,003 [−0,011; 0,005] | 0,430 | 0,108 |
| LightGBM con pérdida focal y calibración | 0,390 | +0,004 [−0,011; 0,019] | 0,118 | 0,089 |
| Sobremuestreo aleatorio 0,3 | 0,382 | −0,006 [−0,019; 0,008] | 0,291 | 0,097 |
| SMOTENC parcial 0,2 | 0,363 | −0,011 [−0,026; 0,004] | 0,132 | 0,091 |
| SMOTENC parcial 0,4 | 0,340 | **−0,035 [−0,056; −0,013]** | 0,250 | 0,104 |
| Submuestreo 1:1 | 0,349 | **−0,026 [−0,045; −0,006]** | 0,669 | 0,188 |
| Submuestreo 1:2 | 0,372 | −0,012 [−0,030; 0,006] | 0,504 | 0,124 |
| Submuestreo 1:4 | 0,383 | −0,008 [−0,020; 0,005] | 0,248 | 0,094 |
| ENN | 0,382 | −0,002 [−0,017; 0,014] | 0,371 | 0,097 |
| Instance Hardness Threshold | 0,277 | **−0,098 [−0,131; −0,066]** | 0,939 | 0,511 |
| SMOTE + Tomek 0,3 | 0,376 | −0,007 [−0,021; 0,009] | 0,135 | 0,091 |
| EasyEnsemble | 0,377 | −0,011 [−0,026; 0,003] | 0,692 | 0,186 |

## 4.2. RQ2: tipologías, concentraciones y gravedad

### 4.2.1. Elección de k

Con *k* = 2 las métricas internas son las mejores (silueta 0,379, Davies-Bouldin 1,147), pero ese corte solo reproduce la zona rural o urbana (Figura 7). Desde *k* = 3 la silueta queda entre 0,12 y 0,17, y el codo de la inercia es ambiguo. Se eligió *k* = 4 por criterio: es el mayor *k* con una partición estable (ARI medio 0,958 y mínimo 0,849 en 50 remuestreos), mientras que con *k* = 3 el ARI mínimo es 0,251 y desde *k* = 5 el ARI medio es 0,803 o menos. La silueta de 0,153 indica una estructura débil, así que los grupos sirven como descripciones y no están bien separados.

![Figura 7. Métricas internas y estabilidad de k-means para k de 2 a 10.](figuras/fig14_seleccion_k.png)

### 4.2.2. Tipologías

La Tabla 9 y la Figura 8 describen los cuatro grupos. Tres son urbanos y se distinguen por la vía y la hora; el cuarto es rural, con volcaduras en vías troncales. La gravedad difiere entre grupos (chi cuadrado 48,26, p = 1,9 × 10⁻¹⁰), pero casi toda la diferencia es del grupo rural, con 18,1 % de graves y un lift de 1,54. Entre los tres urbanos los intervalos se solapan. Los porcentajes de la prueba son parecidos a los del entrenamiento en los cuatro grupos.

**Tabla 9.** Tipologías de k-means (k = 4) y su gravedad.

| Grupo | Siniestros | Perfil dominante | % grave (IC 95 %) | Lift |
|-----|-------:|----------------------------|----------------|-----:|
| 0 | 1.825 | Urbano, colisión, vía secundaria de 40-50 km/h, de mañana | 9,26 (8,01-10,68) | 0,79 |
| 1 | 1.700 | Urbano, choque, vía local con velocidad desconocida, de tarde | 11,12 (9,71-12,70) | 0,95 |
| 2 | 1.659 | Urbano, colisión, vía secundaria de 40-50 km/h, de tarde | 11,57 (10,12-13,20) | 0,98 |
| 3 | 945 | Rural, volcadura, vía troncal | 18,10 (15,77-20,68) | 1,54 |

![Figura 8. Gravedad de cada grupo de k-means con su intervalo de Wilson (izquierda) y composición de cada grupo (derecha).](figuras/fig15_perfiles_kmeans.png)

Los grupos son estables al remuestrear (ARI medio 0,958) y se reconocen en la prueba (ARI 0,872 entre los centroides del entrenamiento y un k-means ajustado solo con la prueba). En cambio, cambian al igualar el peso de las variables 0/1 con el de las numéricas (ARI 0,535): el grupo rural y el de vías locales se mantienen, pero la separación por hora entre los grupos 0 y 2 desaparece. La estructura firme son tres grupos, y el cuarto es una descripción adicional.

### 4.2.3. Concentraciones espaciales

DBSCAN, con `eps` de 273 m tomado del codo en escala logarítmica (Figura 9), encuentra 21 zonas y 12,9 % de ruido. La zona mayor reúne 5.000 siniestros (81,6 %): es la ciudad de Arica, conectada en una sola zona, con 10,4 % de graves. Los siniestros que quedan como ruido son sobre todo rurales (92,5 %) y tienen 20,4 % de graves, el doble que los de dentro de las zonas (10,5 %).

HDBSCAN encuentra 132 zonas y deja 36,1 % de ruido; la zona mayor de DBSCAN contiene 108 de ellas. De las 132, 12 tienen el límite inferior de su intervalo sobre el 11,76 % global (7 urbanas y 5 rurales, de 15 a 113 siniestros y de 18,6 % a 39,1 % de graves). Por azar se esperarían unas 3,3, y las zonas se eligieron después de mirar, por lo que son candidatas y no hallazgos confirmados. El ARI entre ambos métodos es 0,025: responden a escalas distintas.

![Figura 9. Distancia al 10.º vecino con el codo elegido (izquierda) y sensibilidad de DBSCAN a eps (derecha).](figuras/fig16_dbscan_eps.png)

La Figura 10 agrega los siniestros de la ciudad en hexágonos de 250 m. Hay 355 hexágonos con 2 o más siniestros, que cubren 5.911 de los 6.129 siniestros; 138 tienen 10 o más y muestran su porcentaje de graves. Los hexágonos más densos tienen porcentajes de graves bajos, y la correlación de Spearman entre el número de siniestros y el porcentaje de graves es de -0,32 (p = 0,00015): donde hay más siniestros, una menor parte es grave.

![Figura 10. Hexágonos de 250 m con 2 o más siniestros en la ciudad de Arica: siniestros, porcentaje de graves y zonas de DBSCAN. © OpenStreetMap contributors (ODbL). CONASET, a partir de registros de Carabineros (OS2).](figuras/fig17_mapa_hexagonos.png)

### 4.2.4. Tipologías de la experimentación ampliada

Las tipologías nuevas separan la gravedad mejor que k-means, pero no mejor que agrupar por tipo de siniestro. La mejor, k-modes con siete grupos sobre la franja, el fin de semana y el tipo, tiene un V de Cramér corregido de 0,173 en el entrenamiento, frente a 0,091 del k-means; los cinco tipos, sin clustering, llegan a 0,291. En la prueba supera al k-means (+0,146 [0,032; 0,263]), pero la cifra es exploratoria (sección 7.2). Su valor es descriptivo: muestra perfiles horarios dentro de cada tipo. Con Gi* sobre los 124 hexágonos con 10 o más siniestros (la grilla de la Figura 10, pero solo con el entrenamiento; por eso no son 138), solo 2 quedan en un vecindario con más graves de lo esperable, y ninguno se separa del resto por sí solo.

## 4.3. RQ3: reglas asociadas a la gravedad y su repetición entre años

La Tabla 10 muestra cuántas reglas quedan tras cada filtro. FP-Growth encontró 78.548 conjuntos frecuentes y 302.026 reglas con confianza de al menos 0,25. De ellas, 482 terminan en `grave = 1`, y el filtro de redundancia las reduce a 186.

Los filtros de lift, significancia y repetición no descartaron ninguna regla. Una confianza de 0,25 ya implica un lift cercano a 2,1, todas las reglas tienen q menor que 0,05, y las 186 tienen lift mayor que 1 en al menos 4 años (170 en los cinco y 16 en cuatro). En la prueba, que no se usó para filtrar, 177 de las 186 mantienen un lift mayor que 1 y 155 de al menos 1,5. Como los valores p se calculan sobre los mismos datos que ya se filtraron por lift, deben leerse como algo optimistas.

**Tabla 10.** Reglas que quedan tras cada paso (entrenamiento; las dos últimas filas son informativas).

| Paso | Reglas |
|----------------------------|-------:|
| Conjuntos frecuentes (soporte ≥ 0,005) | 78.548 |
| Reglas con confianza ≥ 0,25 | 302.026 |
| Consecuente exactamente `grave = 1`, sin antecedentes solo «desconocido» | 482 |
| Lift ≥ 1,5 | 482 |
| Sin redundancia | 186 |
| Fisher con q de Benjamini-Hochberg < 0,05 | 186 |
| Se repiten (lift > 1 en 4 de 5 años) | 186 |
| Finales (cobertura distinta, hasta 15) | 15 |
| Lift > 1 en la prueba | 177 |
| Lift ≥ 1,5 en la prueba | 155 |

La Tabla 11 lista las 15 reglas finales. Doce incluyen el atropello o la imprudencia del peatón, combinados, entre otras condiciones, con la noche o la madrugada, el fin de semana, el conductor hombre o la vía troncal. Las otras tres incluyen una motocicleta o un vehículo de dos ruedas; esas tres se marcan porque el registro de esos vehículos probablemente cambió en 2023 (sección 5.4). La regla más general, `tipo = ATROPELLO`, tiene 505 siniestros en el entrenamiento, confianza 33,1 % y lift 2,81, y queda entre las 186 candidatas.

**Tabla 11.** Reglas finales hacia `grave = 1`, ordenadas por lift en el entrenamiento. n: siniestros que cumplen el antecedente. Las marcadas con * incluyen ítems de dos ruedas.

| Antecedente | n | Confianza | Lift | n prueba | Lift prueba |
|------------------------------------|----:|-----:|-----:|----:|-----:|
| franja = madrugada, sexo = masculino, tipo = atropello | 43 | 0,67 | 5,73 | 9 | — |
| causa = imprudencia del peatón, dist. colegio > 300 m, tipo = atropello | 63 | 0,59 | 4,99 | 14 | 5,47 |
| causa = imprudencia del peatón, simetría = un conductor, ubicación = tramo recto | 95 | 0,57 | 4,83 | 21 | 4,46 |
| causa = imprudencia del peatón, velocidad = desconocida, tipo = atropello | 47 | 0,53 | 4,52 | 9 | — |
| causa = imprudencia del peatón, clase de vía = local, simetría = un conductor | 50 | 0,50 | 4,25 | 9 | — |
| clase de vía = troncal, sexo = masculino, tipo = atropello | 79 | 0,44 | 3,76 | 20 | 4,26 |
| franja = mañana, motocicleta = 1, sexo = masculino * | 58 | 0,43 | 3,66 | 11 | 3,87 |
| motocicleta = 1, tipo = colisión, vehículo = liviano * | 70 | 0,43 | 3,64 | 9 | — |
| edad = 25-44, velocidad = desconocida, tipo = atropello | 60 | 0,42 | 3,54 | 17 | 2,50 |
| día = domingo, tipo = atropello | 60 | 0,42 | 3,54 | 15 | 3,97 |
| día = sábado, tipo = atropello | 65 | 0,42 | 3,53 | 23 | 4,07 |
| franja = noche, sexo = masculino, tipo = atropello | 85 | 0,41 | 3,50 | 22 | 4,64 |
| dist. colegio > 300 m, vehículo = dos ruedas * | 71 | 0,41 | 3,47 | 15 | 2,27 |
| día = lunes, sexo = masculino, tipo = atropello | 67 | 0,40 | 3,42 | 14 | 2,43 |
| dist. colegio > 300 m, tipo = atropello, ubicación = tramo recto | 103 | 0,40 | 3,38 | 26 | 4,26 |

Nota: «—» indica que el lift de prueba se oculta porque la regla cubre menos de 10 siniestros de la prueba, igual que en `resultados/reglas/reglas_finales.csv`.

Las 11 reglas con 10 o más siniestros en la prueba mantienen en ella un lift mayor que 1, entre 2,27 y 5,47 (Figura 11). Como cada una cubre entre 11 y 26 siniestros de la prueba, ese lift es muy variable.

![Figura 11. Lift de las reglas finales en el entrenamiento y en la prueba. Las cuatro reglas sin barra de prueba cubren menos de 10 siniestros de la prueba y su lift se oculta.](figuras/fig18_reglas_lift_entrenamiento_prueba.png)

Las 15 reglas tienen un lift mayor que 1 en los cinco años, según el filtro de repetición (Figura 12). El lift varía entre años, por ejemplo de 2,0 a 4,6 en la regla de atropello en tramo recto lejos de un colegio, pero con una mediana de 12 siniestros por regla y año esas variaciones no son tendencias.

![Figura 12. Lift de cada regla final por año, calculado con el entrenamiento. Las celdas en blanco se ocultan porque el año tiene menos de 10 siniestros de la regla, o para que su valor no se pueda despejar del total.](figuras/fig19_reglas_lift_por_anio.png)

La lista de 15 depende del umbral de Jaccard. Sin diversificar, las 15 primeras cubren 175 siniestros y todas son de atropello o imprudencia del peatón; con 0,5 cubren 528 y entran las de motocicleta. Con un umbral de 0,3 coinciden 12 de las 15 finales, y con 0,9 coinciden 8.

En la experimentación ampliada, las reglas también se evaluaron como clasificador. La mejor variante, 25 subgrupos elegidos con WRAcc, alcanza una PR-AUC de validación cruzada de 0,275 y queda claramente bajo el HGB de referencia (−0,089 [−0,119; −0,060]), de modo que sirven para describir combinaciones de condiciones y no para clasificar.

## 4.4. Contexto nacional

Arica y Parinacota tiene un porcentaje de graves mayor que el de los otros tres ámbitos en el total del período, y su intervalo no se cruza con ninguno (Tabla 12, Figura 13). Frente al resto del país la diferencia es de 1,78 puntos (11,76 % frente a 9,99 %; p = 4,3 × 10⁻⁶). Por año, Arica queda sobre el país los cinco años, pero la diferencia solo es significativa tras la corrección en 2022 (13,07 %) y 2023 (13,28 %).

**Tabla 12.** Porcentaje de siniestros graves por ámbito, 2020-2024.

| Ámbito | % grave | IC 95 % | % grave urbano | % grave rural |
|----------------|------:|----------|------:|------:|
| Arica y Parinacota | 11,76 | 10,98-12,59 | 10,53 | 17,92 |
| Norte | 9,72 | 9,47-9,99 | 7,27 | 20,01 |
| Centro-Sur | 10,06 | 9,96-10,17 | 8,15 | 16,87 |
| País | 10,02 | 9,92-10,11 | 8,03 | 17,26 |

![Figura 13. Porcentaje de siniestros graves por año y total del período, por ámbito, con intervalos de Wilson del 95 %.](figuras/fig20_porcentaje_grave_por_ambito.png)

La brecha está en la zona urbana: 10,53 % en Arica frente a 7,99 % en el resto del país (p ajustado = 7,3 × 10⁻¹¹). En la zona rural no hay diferencia (17,92 % frente a 17,25 %). Por tipo, Arica supera al resto del país en atropellos (35,19 % frente a 31,72 %) y volcaduras (27,57 % frente a 22,68 %), pero ninguna diferencia por tipo es significativa tras la corrección; la más cercana es la de volcaduras (p ajustado = 0,055).

Los patrones de gravedad sí se repiten en los cuatro ámbitos (Figura 14). En todos, el atropello y la volcadura son los tipos con más graves, el choque el de menos, y la zona rural supera a la urbana.

![Figura 14. Porcentaje de siniestros graves por tipo de siniestro y por zona, en los cuatro ámbitos.](figuras/fig21_porcentaje_grave_tipo_zona.png)

Arica tiene además otra mezcla de tipos: los atropellos son el 10,2 % de sus siniestros, frente al 6,9 % en el país. Con su mezcla de tipos y los porcentajes por tipo del país, Arica tendría 10,91 % de graves en lugar de 11,76 %. La experimentación ampliada repitió esta descomposición con intervalos y tres niveles de detalle (Tabla 13, Figura 15). Con cinco tipos, la mezcla explica 0,92 de los 1,78 puntos, cerca de la mitad; con más detalle explica menos, y al separar también por zona su aporte (0,22) no se distingue de cero. A ese nivel, la diferencia está en la gravedad dentro de cada combinación de tipo y zona, sobre todo en la ciudad, donde Arica supera al resto del país por 2,54 puntos (1,72 a 3,42), diferencia que se mantiene en 2020-2022 y en 2023-2024.

**Tabla 13.** Descomposición de la diferencia entre Arica (11,76 %) y el resto del país (9,99 %), en puntos porcentuales, con intervalos bootstrap del 95 %.

| Nivel de detalle | Grupos | Por la mezcla de tipos | Por la gravedad dentro de cada grupo |
|----------------|-----:|----------------|----------------|
| Tipo | 5 | 0,92 [0,68; 1,17] | 0,85 [0,08; 1,64] |
| Tipo detallado | 19 | 0,75 [0,48; 1,02] | 1,03 [0,29; 1,80] |
| Tipo × zona | 10 | 0,22 [−0,06; 0,50] | 1,55 [0,78; 2,37] |

![Figura 15. Descomposición de la diferencia de graves entre Arica y el resto del país con tipo y con tipo × zona: diferencia total, parte debida a la mezcla de siniestros y parte debida a la gravedad dentro de cada grupo (IC 95 %).](figuras/fig23_descomposicion_arica_pais.png)

Por horario (Figura 16), en Arica la madrugada y la noche tienen más graves: 15,2 % entre las 00 y las 02 h y 13,9 % entre las 21 y las 23 h, aunque ninguna franja es claramente más grave que el resto de Arica. Frente al resto del país, solo la franja de 06 a 08 h es más grave (+3,29 puntos, 1,15 a 5,75; q = 0,013). Por día, el país tiene más graves el fin de semana, y Arica no: sus lunes, martes, jueves y viernes son más graves que los del resto del país (de +2,43 a +3,86 puntos), y sus sábados y domingos no se distinguen. Ninguna de las 56 combinaciones de día y franja de Arica se separa del resto de Arica.

![Figura 16. Porcentaje de graves por bloque horario, franja de 3 horas y día de la semana, en Arica y en el país, con intervalos de Wilson del 95 %. Los tres bloques son post hoc y no se marcan. El asterisco marca las diferencias claras de Arica con el resto del país (q < 0,05).](figuras/fig24_horarios_arica_pais.png)

# V. DISCUSIÓN

## 5.1. Interpretación de los resultados

Las tres técnicas apuntan en la misma dirección: la gravedad de un siniestro en Arica y Parinacota se asocia sobre todo a quién recibe el impacto y a dónde ocurre. Los atropellos y los siniestros con motocicleta, en que la víctima no tiene la protección de un vehículo, encabezan la importancia del clasificador y aparecen en las 15 reglas finales. La zona rural, con volcaduras en vías troncales, forma el único grupo de k-means con más gravedad, y los siniestros aislados del territorio rural tienen el doble de graves que los de la ciudad.

El clasificador separa los graves bastante mejor que el azar (PR-AUC 0,375 frente a 0,118), pero con una precisión baja: de cada tres alertas, dos son falsas. Casi toda su capacidad viene del parte policial. Por eso el modelo describe qué siniestros resultaron graves y no anticipa cuáles lo serán: el tipo y la causa se escriben después del hecho, y la propia gravedad puede influir en cómo se registran.

En la ciudad, la gravedad no sigue a la cantidad de siniestros. Los hexágonos con más siniestros tienen menos graves en proporción, y los tres grupos urbanos de k-means tienen porcentajes de graves que no se distinguen. Los lugares con muchos siniestros, que suelen ser los que se atienden primero, no son necesariamente los de siniestros más graves.

## 5.2. Comparación con trabajos anteriores

**Atropellos y usuarios vulnerables.** Córdova et al. (2025) estudian la gravedad de las lesiones de peatones con CONASET a escala nacional (Tabla 1). Este trabajo encuentra el mismo foco en la región: el atropello tiene la mayor razón de odds (4,02), 12 de las 15 reglas finales lo incluyen a él o a la imprudencia del peatón, y la comparación territorial muestra que el atropello es el tipo con más graves en los cuatro ámbitos (de 30,4 % a 35,2 %). Lo que agrega este trabajo es que, en Arica, el atropello pesa más por frecuencia que por gravedad: la región tiene una proporción mayor de atropellos (10,2 % frente a 6,9 %), y con cinco tipos esa mezcla explica cerca de la mitad de su brecha con el país, aunque con más detalle explica menos (sección 4.4).

**Velocidad, vía y zona.** Huang et al. (2023) y J. Wang et al. (2023) encuentran que el entorno vial ayuda a explicar la gravedad en ciudades grandes. Aquí los atributos de OSM agregan poco cuando la zona ya está en el modelo: 0,021 de PR-AUC sin el parte y 0,007 con él. La exploración de la fase 1 ya mostraba por qué: el 98 % de los siniestros en vías de 80 km/h o más ocurre en zona rural, de modo que la velocidad de la vía y la zona dicen casi lo mismo. La causa «velocidad imprudente», registrada en el parte, sí se asocia a la gravedad (razón de odds 1,42). En una región pequeña, con una ciudad y un territorio rural extenso, la diferencia que importa es ciudad o ruta, y la etiqueta de la vía la repite.

**Desbalance.** Kotsyubynska et al. (2026) reportan que combinar remuestreo y pesos sube la detección de casos fatales. Aquí corregir el desbalance no mejoró la PR-AUC, y SMOTENC la empeoró en todos los modelos. Los dos resultados son compatibles: la detección depende del umbral, y bajar el umbral a 0,213 basta para encontrar la mitad de los graves sin alterar cómo el modelo ordena los siniestros. Con muchas variables categóricas, los graves sintéticos de SMOTENC agregan casos que no se parecen a los reales.

La experimentación ampliada confirma que el desbalance no explica por qué la PR-AUC se queda cerca de 0,40: de 13 tratamientos, ninguno mejora de forma clara (Tabla 8). Los que suben el recall cambian la escala de las probabilidades y empeoran el Brier, sin mejorar la capacidad de ordenar los siniestros, que es lo que mide la PR-AUC; mover el umbral sube el recall sin ese costo. Con estas fuentes y los candidatos probados, la mejora que el modelo nacional muestra en la validación cruzada no se confirma fuera de ella: la prueba tiene poca potencia (sección 7.3) y la comprobación temporal tampoco la confirma. Esto no demuestra que no exista un modelo mejor.

**Modelos.** Como en la revisión de Santos et al. (2022), los modelos de árboles combinados (HGB y Random Forest) quedan arriba, pero la regresión logística queda a menos de 0,03 de PR-AUC, dentro de la variación entre pliegues. Con 577 graves en el entrenamiento, un modelo lineal interpretable rinde casi igual. Los valores de AUC no son comparables con los de Gabardo et al. (2025) o Merino-Vivanco et al. (2026), por las diferencias de datos y diseño. Lo que sí comparte este trabajo con el de Loja es la decisión de limitar los predictores para reducir la fuga, y aquí además se mide cuánto depende el desempeño de las variables del parte.

**Concentraciones.** D. Wang et al. (2023) prefieren HDBSCAN para ubicar puntos negros, y Roy et al. (2026) agrupan el 81,9 % de los incidentes. Aquí DBSCAN junta el 81,6 % de los siniestros en una sola zona, la ciudad, y HDBSCAN la divide en más de cien núcleos pequeños. Ninguno de los dos trabajos mide la gravedad de sus zonas; al medirla, solo 12 de 132 zonas de HDBSCAN superan la tasa global con su intervalo, y por azar se esperarían unas 3. Donde se concentran los siniestros no es necesariamente donde se concentra la gravedad.

**Reglas.** Gu et al. (2022) ajustaron los umbrales por ensayo y error hasta obtener reglas útiles. Aquí se fijaron antes de minar, y aun así resultaron laxos: la confianza mínima de 0,25 hizo inactivo el filtro de lift, y la significancia y la repetición no descartaron ninguna regla. Lo que redujo de verdad el conjunto fue el filtro de redundancia (de 482 a 186) y la selección por cobertura distinta. Fijar umbrales de antemano evita elegirlos según el resultado, pero no garantiza que filtren.

## 5.3. Resultados inesperados

Tres resultados fueron inesperados. El primero es que OSM aporte tan poco, pese a que la exploración mostraba diferencias claras por clase de vía y velocidad. Esas diferencias eran, en buena parte, la diferencia entre ciudad y ruta. El segundo es que la brecha de Arica con el país esté solo en la zona urbana; en la rural, Arica (17,92 %) queda bajo el Norte (20,01 %). El tercero es el probable cambio de registro de 2023, que se describe a continuación.

## 5.4. El cambio de registro de 2023

Los conteos indican un probable cambio desde 2023 en la forma de registrar el vehículo del conductor y la fuga; no se encontró documentación de CONASET que lo confirme. En la vista de clasificación, el conductor principal figura con un vehículo de dos ruedas en 30 a 39 siniestros por año entre 2020 y 2022 (2,75 % a 3,35 %), y en 84 y 87 en 2023 y 2024 (6,85 % y 6,16 %). La familia «fuga u otro» pasa de 7 a 16 siniestros por año (0,64 % a 1,19 %) a 33 y 55 (2,69 % y 3,90 %). En cambio, los siniestros con la marca de motocicleta del parte no aumentan: son de 38 a 66 por año (3,61 % a 5,38 %), con 55 en 2024 (3,90 %).

El cambio afecta sobre todo a lo que usa el grupo `conductor`. Las reglas con ítems de dos ruedas o de fuga (27 de las 186 y 3 de las 15 finales) pueden reflejar el registro y no solo el siniestro, y por eso se marcan. El modelo elegido (`base + osm + parte`) no usa la familia del vehículo del conductor, así que el cambio no lo afecta de forma directa.

En el mismo período ocurre otro hecho que sí afecta al modelo. Los siniestros con motocicleta de 2024, según la marca del parte, fueron menos graves: el 23,6 % de los 55 de ese año, frente al 37,9 % de los 214 de 2020-2023 (36,8 % a 39,4 % por año). Como el modelo aprendió que la motocicleta se asocia a la gravedad, esa caída probablemente contribuye a la baja de precisión en 2024 (p = 0,057). No se sabe si se debe al registro o a un cambio real. La mayor proporción de alertas en 2024 (18,3 % frente a 15,3 % en la prueba) no queda explicada con estos datos.

Este hallazgo coincide con la advertencia de Mannering (2018) sobre la inestabilidad temporal. Con una partición aleatoria el cambio queda repartido entre entrenamiento y prueba y no se nota; la revisión de los conteos y de las reglas por año permitió verlo.

## 5.5. Implicaciones y contextos de uso

Los resultados pueden servir para orientar la prevención en la región. Los atropellos de noche, de madrugada y en fin de semana, y los siniestros con motocicleta, concentran los graves. La ruta rural concentra la gravedad, aunque no la cantidad de siniestros. Y en la ciudad, los lugares con más siniestros no son los de mayor gravedad, por lo que priorizar solo por cantidad dejaría fuera parte de los graves.

El clasificador no debe usarse para anticipar siniestros ni para evaluar a personas. Un modelo que solo usa lugar, fecha, hora y vía queda cerca del azar (sección 4.1.5). Sirve para describir qué combinaciones se asocian a la gravedad entre los siniestros ya registrados. Las zonas de HDBSCAN con más graves son candidatas para revisar en terreno, no hallazgos confirmados.

## 5.6. Decisiones revisadas en la experimentación ampliada

La Tabla 14 resume qué decisiones de diseño anteriores se sostienen y cuáles cambian tras la experimentación ampliada.

**Tabla 14.** Decisiones de diseño revisadas en la experimentación ampliada.

| Decisión anterior | Resultado | Evidencia |
|----------------------------|----------------|------------------------------|
| No corregir el desbalance y fijar el umbral de máximo F1 | Sostenida | Ninguno de 13 tratamientos mejora y tres empeoran claramente (Tabla 8) |
| Buscar margen en colisiones y choques con el detalle del parte y los vehículos | Cambiada en parte | Con solo Arica no mejora (C03 +0,009 [−0,006; 0,025]), ni con un modelo solo de ese segmento. Con datos del país mejora en validación cruzada, no en la temporal ni en la prueba |
| *k* = 4 en k-means | Cambiada | Sumando silueta, estabilidad y separación de la gravedad, la vista actual elige *k* = 2 |
| Hexágonos de 250 m; DBSCAN | 250 m sostenido; DBSCAN descartado | 250 m es el tamaño más estable entre períodos; DBSCAN no tiene un `eps` útil y estable |
| Umbrales de reglas laxos | Cambiada | Soporte en conteo, n ≥ 10 y evaluación como clasificador; los subgrupos mejoran a su primera ronda (+0,027 [0,012; 0,042]) |
| Partición, período y definición de `grave` | Sostenidas | La prueba tiene poca potencia (sección 7.3) |

## 5.7. Qué se aprendió

Se sabía de antemano que los atropellos y las rutas rurales eran graves. El estudio mide cuánto pesa cada cosa en esta región: el tipo de siniestro y la participación de un usuario vulnerable explican casi todo lo que los datos permiten separar, y la información de la vía apenas agrega algo una vez que se sabe si el siniestro fue en la ciudad o en la ruta. También muestra que la diferencia de Arica con el país está en la ciudad, que cuánto se debe a su mayor proporción de atropellos depende del detalle con que se mire, y que el registro de los vehículos probablemente cambió en 2023, algo que cualquier análisis de estos datos debe considerar.

# VI. APLICACIÓN WEB

**Ejecución de la aplicación:** en local, desde la carpeta del proyecto, con `streamlit run app/Inicio.py`. Publicarla en Streamlit Community Cloud es opcional y los pasos están en `app/README.md`.

La aplicación pone los resultados a disposición de la ciudadanía. Se diseñó para explorar y entender los resultados. No se evaluó con usuarios, por lo que no se afirma que mejore la toma de decisiones. El código fuente está en el repositorio del equipo (https://github.com/Cristhian-S1/mineria-siniestros-arica), en la carpeta `app/`.

## 6.1. Arquitectura

La aplicación usa Streamlit 1.67.0 con varias páginas. No entrena modelos ni accede a los datos crudos. Lee archivos ya calculados por los notebooks y copiados en `app/datos_app/`: los resultados de `resultados/`, una tabla de siniestros sin coordenadas ni identificadores para la exploración, los hexágonos ya agregados por período y, en `datos_app/nacional/`, las tablas de Arica frente al país de la experimentación ampliada. Un módulo común (`comun.py`) concentra la carga de datos con caché, el cálculo del intervalo de Wilson, el formato de las cifras, los gráficos con plotly y los mapas de hexágonos sobre un mapa base.

Esta arquitectura separa el cómputo, que ocurre una vez en los notebooks, de la presentación. Así, las cifras de la aplicación son las mismas del informe, y la aplicación carga rápido y puede publicarse en Streamlit Community Cloud sin recursos de cómputo adicionales.

## 6.2. Módulos

La Tabla 15 resume los ocho módulos y su relación con las preguntas de investigación.

**Tabla 15.** Módulos de la aplicación.

| Módulo | Contenido | Relación con el estudio |
|----------------|------------------------------|----------------|
| Inicio | Problema, objetivo, preguntas, fuentes, guía de uso y limitaciones | Capítulo I |
| Exploración | Filtros por año, comuna, zona y tipo; porcentaje de graves con intervalo; distribución por atributo; cruce de dos atributos; valores faltantes; mapa de hexágonos; contexto nacional | Fase 1 y sección 4.4 |
| Clasificación | Comparación de modelos y del aporte de cada fuente, curvas de precisión y recall, desempeño en prueba y en 2024, importancia de variables y errores | RQ1 |
| Clustering | Selección de *k*, perfiles de los cuatro grupos, estabilidad y mapa de hexágonos de las zonas de concentración | RQ2 |
| Reglas | Reglas finales con sus métricas en entrenamiento, prueba y por año, y la marca del cambio de registro de 2023 | RQ3 |
| Conclusiones | Respuestas a las tres preguntas, contexto nacional, recomendaciones y limitaciones | Capítulos V, VII y VIII |
| Gravedad por tipo, zona y horario | Porcentaje de siniestros registrados que fueron graves por tipo, zona, franja y día × hora, con Arica y el país lado a lado (IC 95 % y n); mapa de hexágonos con las clases Gi*, sin pintar el porcentaje | Secciones 4.2.4 y 4.4 |
| Arica y el país | Diferencia con el resto del país, las 16 regiones y la descomposición de la brecha en mezcla de tipos y gravedad dentro de cada grupo, en tres niveles de detalle | Sección 4.4 |

## 6.3. Interacción y visualización

En la exploración, el usuario filtra los siniestros y todas las cifras y gráficos se recalculan, con el porcentaje de graves acompañado de su intervalo de confianza. El mapa colorea cada hexágono por número de siniestros o por porcentaje de graves y deja en gris los que tienen menos de 10 siniestros.

Las demás páginas también son interactivas. En clasificación se elige la métrica de la comparación y los modelos cuyas curvas se muestran. En clustering se elige la métrica para comparar valores de *k*, el grupo que se quiere ver en detalle, si el mapa se colorea por siniestros, por porcentaje de graves o por grupo de k-means dominante, y el mínimo de siniestros por hexágono. En reglas se elige el conjunto de reglas, se filtran por lift mínimo y por las condiciones que deben incluir, se pueden ocultar las que usan datos cuyo registro cambió en 2023 y se eligen las reglas cuyo lift por año se grafica. Los gráficos de plotly permiten ver el valor de cada barra o celda al pasar el cursor.

En la página de tipo, zona y horario, el usuario elige el nivel de detalle de los tipos y si el cuadro de día y hora muestra Arica o el país. Su mapa marca los hexágonos cuyo vecindario tiene más o menos graves según Gi*, avisa que la señal es débil y no pinta el porcentaje de cada hexágono, que es descriptivo y tiene un IC ancho; cuenta solo los siniestros del entrenamiento (4.903). La página de Arica y el país muestra los tres niveles de la descomposición. Ambas hablan de siniestros registrados, no de riesgo. La aplicación no incluye un clasificador: el que no usa el parte no sirve para anticipar, y el que lo usa no le sirve a un vecino.

Cada página indica sus fuentes («CONASET, a partir de registros de Carabineros (OS2)» y «© OpenStreetMap contributors (ODbL)») y sus limitaciones. Los mapas nunca muestran ubicaciones exactas: solo hexágonos de 250 m con 2 o más siniestros.

# VII. LIMITACIONES Y AMENAZAS A LA VALIDEZ

## 7.1. Fuentes de datos

**Sesgo de registro de personas.** Los ilesos casi no se registran: figura con lesión o fallecimiento el 79,8 % de los pasajeros y el 78,2 % de los peatones, frente al 25,8 % de los conductores. Por eso se usan solo atributos de conductores, y los porcentajes por rol valen solo para las personas registradas, no para la población. La regla del conductor principal es arbitraria y afecta a los siniestros con dos o más conductores. Los porcentajes de la sección 4.4 y de la aplicación son de siniestros registrados que fueron graves, no el riesgo de tener un siniestro.

**OSM es una captura posterior a los siniestros.** La red vial se descargó el 13-11-2026 y pudo cambiar después de 2020-2024. Sus etiquetas están incompletas y no al azar (la velocidad falta en el 37,5 % de los siniestros, sobre todo en zona rural), solo hay 18 centros de salud mapeados y la asignación a la vía más cercana no se validó con otra fuente.

**Probable cambio de registro de 2023.** La fuga y los vehículos de dos ruedas del conductor se registran mucho más desde 2023 (sección 5.4), sin que CONASET lo documente. Puede afectar a los modelos que usan el grupo `conductor` y a las reglas con esos ítems. Además, en 2024 los siniestros con motocicleta fueron menos graves, lo que baja la precisión de la comprobación temporal.

**Diferencias de registro entre regiones.** El criterio para registrar un lesionado como grave o leve, o un siniestro sin lesionados, puede diferir entre regiones. Un registro más completo de los siniestros leves baja el porcentaje de graves aunque el riesgo sea el mismo. Por eso la brecha de Arica con el país no se interpreta como que sus calles sean más peligrosas.

**Sin denominadores.** No hay población, tránsito ni parque vehicular, así que no hay tasas por habitante ni por kilómetro. Los 211 accidentes de la tabla de personas sin siniestro no se rellenan, y los años 2020 y 2021 estuvieron afectados por las restricciones de movilidad.

## 7.2. Metodología

**Los modelos describen y no anticipan.** El tipo, la causa y la ubicación se conocen después del hecho, y casi toda la capacidad del clasificador viene de ellos. La causa registrada puede depender de la propia gravedad.

**Fuga residual aceptada.** La mediana de edad (37 años) y la agrupación de categorías raras se calcularon con todo el entrenamiento en el notebook 03, y no dentro de cada pliegue de la validación cruzada. Es una fuga pequeña y aceptada, que puede volver algo optimistas las métricas de validación. Además, el análisis exploratorio miró el período completo, y algunas decisiones de diseño (cortes de distancia, variables que se conservan) se tomaron después de verlo.

**Selección optimista.** La PR-AUC de validación cruzada del modelo elegido (0,383) es la mejor entre muchas combinaciones medidas en los mismos pliegues, y por eso algo optimista. La cifra de referencia es la de prueba (0,375).

**Umbrales de reglas laxos.** Con una confianza mínima de 0,25, el filtro de lift no descartó ninguna regla, y la significancia y la repetición tampoco. La lista final depende del umbral de Jaccard, fijado después del minado, y las reglas se ordenaron por lift en el mismo conjunto en que se minaron.

**k = 4 elegido por criterio.** Las métricas internas prefieren *k* = 2, y la silueta de *k* = 4 (0,153) indica una estructura débil. La separación por hora entre dos grupos urbanos no resiste un cambio en el peso de las variables 0/1.

**DBSCAN con una zona dominante.** Con un solo `eps`, DBSCAN junta la ciudad en una zona con el 81,6 % de los siniestros y no distingue densidades dentro de ella. Las zonas de ambos métodos dependen de `eps` y de `min_cluster_size`, y las 12 zonas de HDBSCAN con más graves se eligieron después de mirar.

**Prueba de clustering exploratoria.** En la experimentación ampliada, las métricas de prueba de clustering se calcularon cuatro veces, y en la tercera cambió la de los hexágonos Gi*, al fusionar una clase pequeña después de ver la prueba. La comparación con agrupar por tipo solo se midió con el entrenamiento.

**Conteo de zona en la prueba de reglas.** Las reglas calcularon sus métricas de prueba una sola vez; después se hizo un conteo descriptivo de zona sobre 92 filas de la prueba, sin gravedad ni métricas, declarado como exploratorio (`e04_zona_prueba.csv`).

**Hiperparámetros elegidos con datos de 2024.** La comprobación temporal de la experimentación ampliada usa hiperparámetros elegidos en el 80/20 del resto del país, que incluye 2024, así que no es una validación temporal pura y puede favorecer un poco a todos los candidatos.

**Búsqueda limitada.** En la primera ronda, algunos candidatos se buscaron con 6 a 15 combinaciones, y uno mal afinado pudo quedar fuera; las conclusiones valen para los candidatos que llegaron a la lista final. Seis finalistas se compararon con la misma prueba, pero como ninguna mejora es clara, esto no infla ningún resultado.

## 7.3. Métricas y generalización

La prueba tiene 144 graves, así que los intervalos son anchos y las diferencias entre los mejores modelos no son significativas. El intervalo de la PR-AUC mide unos ±0,08, de modo que una mejora real de 0,04 puede no confirmarse nunca con esta partición. Las reglas finales cubren entre 9 y 26 siniestros de la prueba, y su lift en ella es muy variable; por privacidad, el lift no se publica cuando la regla cubre menos de 10 siniestros, en la prueba o en un año. La PR-AUC depende de la proporción de graves, que cambia entre años (de 10,1 % a 13,3 %), por lo que no se compara directamente entre la prueba y 2024.

Los resultados valen para los siniestros registrados en Arica y Parinacota entre 2020 y 2024. No se generalizan a otras regiones sin repetir el análisis: la comparación nacional muestra que los patrones por tipo y zona se repiten, pero los modelos con datos del país se eligieron para clasificar los siniestros de Arica, no los de cada región. La definición del Norte y del Centro-Sur es propia de este trabajo.

# VIII. CONCLUSIONES Y TRABAJO FUTURO

Este trabajo integró 6.129 siniestros de Arica y Parinacota (2020-2024) con su conductor principal y la vía de OSM más cercana, y aplicó clasificación, clustering y reglas de asociación sobre la misma base, con control explícito de las variables que revelan el resultado.

**Respuesta a RQ1.** Los atributos más asociados a que un siniestro sea grave son el tipo (atropello y volcadura), la participación de una motocicleta, la causa (imprudencia del peatón y velocidad imprudente) y la hora; del conductor, solo la fuga y la combinación de vehículos. El parte policial es la fuente que más mejora la clasificación: con HGB la PR-AUC sube de 0,172 a 0,377. El conductor ayuda solo cuando falta el parte (de 0,172 a 0,254), y OSM agrega 0,007 junto al parte. El mejor modelo alcanza en la prueba una PR-AUC de 0,375 y encuentra 69 de los 144 graves con una precisión de 0,369, y mantiene su capacidad de ordenar en 2024 (PR-AUC 0,353). En la experimentación ampliada, un LightGBM con datos del país mejora claramente solo en validación cruzada, no en la comprobación temporal ni en la prueba. Con estas fuentes y los candidatos probados, la PR-AUC se queda cerca de 0,40, y ningún tratamiento del desbalance la mejora de forma clara.

**Respuesta a RQ2.** Hay un grupo rural, de volcaduras en vías troncales, con 18,1 % de graves, y tres grupos urbanos con 9,3 % a 11,6 % que no se distinguen por gravedad; la estructura firme son tres grupos. La ciudad de Arica forma una sola zona de concentración con DBSCAN, y los siniestros aislados del territorio rural tienen el doble de graves. Dentro de la ciudad, los hexágonos con más siniestros tienen menos graves en proporción (Spearman -0,32). Las tipologías probadas después separan la gravedad mejor que k-means, pero peor que agrupar por tipo de siniestro, así que su valor es descriptivo.

**Respuesta a RQ3.** Quedaron 186 reglas no redundantes y significativas que terminan en `grave = 1`, y todas se repiten en al menos 4 de los 5 años. De las 15 finales, 12 combinan el atropello o la imprudencia del peatón con la noche, la madrugada, el fin de semana, el conductor hombre o la vía troncal, y 3 involucran motocicletas o vehículos de dos ruedas. Las 15 tienen un lift mayor que 1 en los cinco años, y las 11 que cubren 10 o más siniestros de la prueba lo mantienen en ella.

En el contexto nacional, Arica tiene más graves que el resto del país (11,76 % frente a 9,99 %), y la brecha está en la zona urbana. Con cinco tipos, cerca de la mitad se explica por su mayor proporción de atropellos; separando también por zona, la brecha queda en la gravedad dentro de cada grupo. Frente al resto del país, Arica tiene más graves entre las 06 y las 08 h y de lunes a viernes, salvo el miércoles. Los patrones por tipo y zona se repiten en el Norte, el Centro-Sur y el país.

Las contribuciones son una base integrada y reproducible para la región, una medición del aporte de cada fuente a la clasificación, una tipología con su gravedad y un mapa agregado, un conjunto de reglas filtradas con criterios fijados de antemano, la identificación de un probable cambio de registro en 2023 y una aplicación web abierta a la ciudadanía. Los resultados describen asociaciones entre siniestros registrados y no causas ni riesgos por habitante.

Quedan cuatro líneas de trabajo futuro. Primero, repetir el análisis con años posteriores a 2024, cuando la base de personas los incluya, para ver si el cambio de registro de 2023 se estabiliza. Segundo, incorporar denominadores de tránsito o población para pasar de proporciones a tasas de riesgo. Tercero, contar con una prueba con más graves, por ejemplo con años nuevos, para confirmar o descartar la mejora que los modelos con datos del país muestran en validación cruzada; un clasificador con solo hora, lugar y vía ya se probó y no sirve para anticipar. Y cuarto, validar en terreno las zonas candidatas de HDBSCAN y comparar los patrones con otras regiones mediante modelos entrenados en cada una.

# REFERENCIAS

Ali, Y., Hussain, F., & Haque, M. M. (2024). Advances, challenges, and future research needs in machine learning-based crash prediction models: A systematic review. *Accident Analysis & Prevention, 194*, Artículo 107378. https://doi.org/10.1016/j.aap.2023.107378

Angarita-Zapata, J. S., Maestre-Gongora, G., & Calderín, J. F. (2021). A bibliometric analysis and benchmark of machine learning and AutoML in crash severity prediction: The case study of three Colombian cities. *Sensors, 21*(24), Artículo 8401. https://doi.org/10.3390/s21248401

Chapman, P., Clinton, J., Kerber, R., Khabaza, T., Reinartz, T., Shearer, C., & Wirth, R. (2000). *CRISP-DM 1.0: Step-by-step data mining guide*. SPSS Inc.

Comisión Nacional de Seguridad de Tránsito. (s. f.-a). *Base de siniestros 2020–2025* [Conjunto de datos]. ArcGIS Hub. Recuperado el 22 de octubre y el 9 de noviembre de 2026, de https://services3.arcgis.com/vaJl1B5HEzZj7154/ArcGIS/rest/services/Base_SINIESTROS_2020_2025/FeatureServer/0

Comisión Nacional de Seguridad de Tránsito. (s. f.-b). *Base de personas y vehículos* [Conjunto de datos]. ArcGIS Hub. Recuperado el 10 de noviembre de 2026, de https://services3.arcgis.com/vaJl1B5HEzZj7154/ArcGIS/rest/services/Base_de_persona_vehiculo_4/FeatureServer/0

Córdova, F., De Saint Pierre, T., & Montt, C. (2025). Pedestrian injury severity in traffic accidents: A data science and artificial intelligence-driven approach for fatality prevention. *Procedia Computer Science, 266*, 762–769. https://doi.org/10.1016/j.procs.2025.08.096

Fayyad, U., Piatetsky-Shapiro, G., & Smyth, P. (1996). From data mining to knowledge discovery in databases. *AI Magazine, 17*(3), 37–54. https://doi.org/10.1609/aimag.v17i3.1230

Gabardo, A. M. P., Schünemann, G. A. A., Jaskowiak, P. A., Moreira, B. G., & Pfitscher, R. J. (2025). Highway to... Determining fatal outcomes in traffic accidents based on police reports. *Anais da Brazilian Conference on Intelligent Systems (BRACIS)*. Sociedade Brasileira de Computação. https://sol.sbc.org.br/index.php/bracis/article/view/40861

Gu, C., Xu, J., Gao, C., Mu, M., E, G., & Ma, Y. (2022). Multivariate analysis of roadway multi-fatality crashes using association rules mining and rules graph structures: A case study in China. *PLOS ONE, 17*(10), Artículo e0276817. https://doi.org/10.1371/journal.pone.0276817

Huang, B., Hooi, B., & Shu, K. (2023). TAP: A comprehensive data repository for traffic accident prediction in road networks. En *Proceedings of the 31st ACM International Conference on Advances in Geographic Information Systems (SIGSPATIAL '23)*. ACM. https://doi.org/10.1145/3589132.3625655

Kotsyubynska, Y., Kozan, N., Chadiuk, V., Kostyshyn, A., Kotsyubynsky, A., & Fentsyk, V. (2026). Machine learning and deep learning for predicting traffic crash injury severity: A systematic review and meta-analysis (2014–2025). *Journal of Road Safety*. https://doi.org/10.33492/jrs-d-26-1-2721386

Mannering, F. (2018). Temporal instability and the analysis of highway accident data. *Analytic Methods in Accident Research, 17*, 1–13. https://doi.org/10.1016/j.amar.2017.10.002

Merino-Vivanco, X., Díaz-Muñoz, F., García-Ramírez, Y., & Roblez-Torres, V. (2026). Urban road crash severity prediction using explainable machine learning and spatial hotspot analysis: Evidence from Loja, Ecuador. *Urban Science, 10*(10), Artículo 583. https://doi.org/10.3390/urbansci10100583

OpenStreetMap contributors. (s. f.). *OpenStreetMap* [Base de datos geográfica]. Fundación OpenStreetMap. Recuperado el 13 de noviembre de 2026, mediante Overpass API, de https://www.openstreetmap.org. Licencia ODbL: © OpenStreetMap contributors.

Roy, S., Mohammadi, A., & Roy, R. (2026). Road traffic accident hotspot detection: A GIS-based machine learning approach using HDBSCAN and spatial clustering techniques. *Geographies, 6*(2), Artículo 55. https://doi.org/10.3390/geographies6020055

Santos, K., Dias, J. P., & Amado, C. (2022). A literature review of machine learning algorithms for crash injury severity prediction. *Journal of Safety Research, 80*, 254–269. https://doi.org/10.1016/j.jsr.2021.12.007

Schröer, C., Kruse, F., & Gómez, J. M. (2021). A systematic literature review on applying CRISP-DM process model. *Procedia Computer Science, 181*, 526–534. https://doi.org/10.1016/j.procs.2021.01.199

Wang, D., Huang, Y., & Cai, Z. (2023). A two-phase clustering approach for traffic accident black spots identification: Integrated GIS-based processing and HDBSCAN model. *International Journal of Injury Control and Safety Promotion, 30*(2), 270–281. https://doi.org/10.1080/17457300.2022.2164309

Wang, J., Ma, S., Jiao, P., Ji, L., Sun, X., & Lu, H. (2023). Analyzing the risk factors of traffic accident severity using a combination of random forest and association rules. *Applied Sciences, 13*(14), Artículo 8559. https://doi.org/10.3390/app13148559

Wen, X., Xie, Y., Jiang, L., Pu, Z., & Ge, T. (2021). Applications of machine learning methods in traffic crash severity modelling: Current status and future directions. *Transport Reviews, 41*(6), 855–879. https://doi.org/10.1080/01441647.2021.1954108
