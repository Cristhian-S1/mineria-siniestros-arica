<!-- Fuente del informe de la fase 1. El .docx se genera con scripts/generar_informe.ps1 y la plantilla informe/formato_informe.docx. -->

# I. INTRODUCCIÓN

Los siniestros de tránsito dejan cada año personas fallecidas y lesionadas en Chile. CONASET publica los registros de Carabineros sobre estos hechos, y con ellos se puede estudiar en qué condiciones un siniestro termina siendo grave. Este proyecto estudia la región de Arica y Parinacota entre 2020 y 2024.

Este informe presenta la primera fase del proyecto, que consiste en comprender y preparar los datos. Se unen tres fuentes públicas: la base de siniestros y la de personas y vehículos de CONASET, y la red vial de OpenStreetMap (OSM). El resultado es una base integrada y una versión preparada para cada técnica que se aplicará después: clasificación, clustering y reglas de asociación.

# II. PLANTEAMIENTO DEL PROYECTO

## 2.1. Contexto y problema

Arica y Parinacota es la región más al norte de Chile y limita con Perú y Bolivia. Entre 2020 y 2024 CONASET registró en ella 6.129 siniestros de tránsito, el 1,67 % de los 367.527 del país. De ellos, 721 (11,76 %) dejaron un fallecido o un lesionado grave.

El porcentaje de siniestros graves difiere por zona: 17,9 % en la rural y 10,5 % en la urbana. Conocer qué condiciones se asocian a los siniestros graves permite orientar la fiscalización y la información a la ciudadanía.

Los datos de CONASET son públicos, pero se publican en tablas separadas (siniestros y personas o vehículos) y sin describir la vía. OSM describe la vía, con cobertura desigual.

La literatura usa sobre todo modelos que combinan muchos árboles de decisión, como Random Forest; pocos trabajos validan en el tiempo y varios usan atributos conocidos solo después del hecho. Para Chile hay estudios con CONASET a escala nacional.

Entre los trabajos revisados no hay estudios sobre Arica y Parinacota, ni uno que combine siniestros, personas y OSM, ni uno que aplique clasificación, clustering y reglas sobre la misma base.

El problema que aborda el proyecto es, por tanto, identificar qué condiciones del siniestro, del conductor y de la vía se asocian a la gravedad en la región, con datos públicos que hoy están dispersos. Esta primera fase prepara esos datos para responderlo.

## 2.2. Preguntas de investigación

- RQ1. ¿Qué atributos del siniestro, del conductor y de la vía se asocian a que un siniestro sea grave, y cuánto mejora la clasificación al sumar la información del parte policial, del conductor y de OSM, con validación temporal?
- RQ2. ¿Qué tipologías de siniestros existen en Arica y Parinacota, dónde se concentran y cómo se distribuye la gravedad en cada una?
- RQ3. ¿Qué combinaciones de condiciones (tipo, causa, horario, zona, vía y conductor) se asocian con que un siniestro sea grave, y cuáles de ellas se repiten en los distintos años del período 2020-2024?

Ninguna busca riesgo por habitante ni causalidad: no hay datos de población ni de tránsito. Son asociaciones entre siniestros registrados.

## 2.3. Objetivos

El objetivo general es identificar y caracterizar, mediante clasificación, clustering y reglas de asociación, los factores asociados a la gravedad de los siniestros de tránsito en Arica y Parinacota (2020-2024), integrando la base de siniestros y la de personas y vehículos de CONASET con la red vial de OpenStreetMap, y ponerlos a disposición de la ciudadanía en una aplicación Streamlit. El total nacional se usa solo como contexto.

Hay un objetivo específico por cada etapa del proyecto, y cada uno tiene sus tareas.

1. Preprocesamiento (fase 1, este informe). Construir una base integrada de siniestros, conductor y vía, reproducible y sin fuga, y prepararla según cada técnica.
   - Integrar siniestros, personas y OSM por llave y por ubicación, midiendo la calidad del enlace.
   - Tratar nulos, atípicos y categorías raras sin usar la validación ni la prueba.
   - Definir `grave`, excluir las columnas con fuga, fijar la partición temporal y generar una vista por técnica.

2. Clasificación (RQ1). Comparar clasificadores de gravedad con validación temporal y medir cuánto aportan el conductor y OSM.
   - Entrenar una línea base, regresión logística, árbol, random forest y gradient boosting con 2020-2022.
   - Ajustar los hiperparámetros y el umbral con 2023 y evaluar una sola vez en 2024.
   - Comparar los conjuntos de variables, con y sin `parte`, con PR-AUC, F1 y recall de la clase grave.

3. Clustering (RQ2). Encontrar tipologías y concentraciones espaciales de siniestros y describir su gravedad.
   - Agrupar con k-means, elegir *k* con métricas internas y medir cuánto cambian los grupos según el peso de las variables 0/1.
   - Detectar concentraciones con DBSCAN y HDBSCAN sobre las coordenadas.
   - Describir cada grupo según `grave` y comprobar su estabilidad entre 2020-2022 y 2023-2024.

4. Reglas de asociación (RQ3). Extraer reglas interpretables que terminen en `grave = 1`.
   - Generar reglas con FP-Growth y umbrales fijados antes de mirar los resultados.
   - Descartar las reglas cuyas condiciones no agregan información, comparando su lift con el de cada condición por separado.
   - Comprobar si se repiten en los distintos años y controlar los falsos hallazgos que aparecen al probar muchas reglas, con el procedimiento de Benjamini-Hochberg.

5. Comparación territorial y contexto nacional. Situar a Arica frente al total nacional, de forma descriptiva.
   - Calcular el porcentaje anual de graves de Arica y del país con la misma definición.
   - Repetir la descripción por tipo de siniestro y zona con el total nacional.
   - Acompañar las diferencias con intervalos de confianza y declarar las diferencias de registro como limitación.

6. Aplicación web. Construir una aplicación Streamlit que explique a la ciudadanía los resultados y sus límites.
   - Leer los CSV procesados y los resultados calculados de antemano, sin entrenar modelos dentro de la aplicación.
   - Organizarla en seis módulos (presentación, exploración, clasificación, clustering, reglas y conclusiones), con fuentes y limitaciones en cada uno.
   - Mostrar los mapas por zonas agrupadas, para no exponer ubicaciones exactas.

## 2.4. Alcance y resultados esperados

Se analizan siniestros ya ocurridos y reportados en 2020-2024. La unidad es el siniestro, y la persona se usa solo para obtener atributos de los conductores. Los siniestros de 2025 se conservan aparte.

No se predice dónde ocurrirá un siniestro, porque la base no incluye los casos en que no pasó nada. Tipo, causa y personas se conocen después del hecho, así que los modelos solo describen asociaciones. No se usan población, parque vehicular ni clima, y esta fase no incluye modelos.

Se espera obtener (i) los factores asociados a la gravedad y su estabilidad en el tiempo, (ii) cuánto aportan el conductor y la vía a la clasificación, (iii) un número reducido de tipologías con su perfil de gravedad y (iv) un conjunto acotado de reglas con soporte, confianza y lift verificados.

## 2.5. Organización del informe

El capítulo III revisa el estado del arte y el IV describe las fuentes. El V presenta la metodología y el VI, la unión de las tres fuentes. El VII analiza la base integrada y el VIII justifica el preprocesamiento de cada técnica a partir de ese análisis. Los capítulos IX y X presentan las limitaciones y las conclusiones.

# III. ESTADO DEL ARTE

Este capítulo compara los trabajos sobre gravedad de siniestros según los datos que usan, las técnicas que aplican, sus resultados y sus limitaciones. La Tabla 1 resume los más cercanos a este proyecto.

## 3.1. Clasificación de la gravedad

Las revisiones coinciden en que los modelos que combinan muchos árboles de decisión son los más usados. Santos et al. (2022), con 56 estudios, encuentran que Random Forest fue el mejor algoritmo en el 29 % de los trabajos, pero advierten que faltan estudios sobre causas, sobre diferencias entre casos que los datos no registran y sobre cómo cambian los patrones con el tiempo (Mannering, 2018).

Wen et al. (2021) señalan que se usan técnicas para equilibrar las clases (sobremuestreo y submuestreo) a pesar de sus límites, y Ali et al. (2024), que las clases de gravedad se definen de forma inconsistente. Kotsyubynska et al. (2026), en un metaanálisis de 74 estudios, reportan que el 45 % se validó solo con una división de los datos o con validación cruzada dentro de la misma fuente, y que combinar el remuestreo (repetir o quitar casos para equilibrar las clases) con dar más peso a la clase minoritaria subió la detección de casos fatales de 42,1 % a 73,6 %.

## 3.2. Chile y Latinoamérica

Para Chile, Córdova et al. (2025) usan la base de CONASET 2017-2022 a escala nacional: k-means para agrupar siniestros fatales y graves, y Random Forest y SVM para predecir gravedad. Su resumen no describe validación temporal ni atributos de la vía. En Colombia, Angarita-Zapata et al. (2021) comparan AutoML y aprendizaje clásico en tres ciudades; AutoGluon y CatBoost resultan competitivos con clases desbalanceadas, y el estudio se centra en elegir el modelo.

Gabardo et al. (2025) obtienen AUC-ROC de 0,99 al clasificar si hubo fallecidos en rutas federales del sur de Brasil (2021-2024) con RF, kNN, MLP y SMOTE; el resumen no aclara si la partición fue temporal ni qué variables posteriores al hecho se excluyeron. Merino-Vivanco et al. (2026), en Loja (Ecuador), entrenan con 2020-2024, prueban en 2025 y limitan los predictores para reducir fuga. Informan un AUC de 0,766. Como los datos y diseños difieren, los valores de AUC no son comparables entre estudios, aunque la fuga es una de las posibles fuentes de resultados optimistas.

## 3.3. Datos de la vía y del entorno urbano

Huang et al. (2023) unen 2,8 millones de siniestros de EE. UU. (2016-2021) con datos de las vías de OSM y predicen gravedad por nodo con redes neuronales de grafos, que superan a las líneas base. J. Wang et al. (2023) combinan registros policiales de Shenyang (2.022 siniestros) con densidad de puntos de interés y de red vial en 500 m; con RF-SHAP, la densidad de comercios y servicios figura entre los factores de mayor peso. En ambos casos el entorno ayuda a explicar la gravedad, aunque se trata de ciudades grandes.

## 3.4. Clustering y reglas de asociación

En clustering espacial, D. Wang et al. (2023) identifican 39 puntos negros en Hangzhou con HDBSCAN (3.536 siniestros en tres meses), que supera a DBSCAN y k-means. Roy et al. (2026) lo aplican en Siliguri (India), ciudad ubicada en una ruta de transporte entre países, y agrupan el 81,9 % de los incidentes. Según sus resúmenes, ambos ubican dónde se concentran los siniestros, sin medir su gravedad.

En reglas, Gu et al. (2022) extraen 1.452 reglas con el algoritmo Apriori a partir de 1.068 siniestros con varios fallecidos en China, y J. Wang et al. (2023) las combinan con Random Forest. Los umbrales se fijan por ensayo y error: con 2 % de soporte y 50 % de confianza, Gu et al. obtuvieron 63.974 reglas sin patrón útil y debieron subirlos.

**Tabla 1.** Comparación de los trabajos más cercanos.

| Trabajo | Datos | Técnicas | Limitación |
|----------------|--------------------|----------------|----------------------------|
| Córdova et al. (2025) | CONASET, 2017-2022, nacional | k-means, RF, SVM | Escala nacional; el resumen no describe validación temporal ni variables de la vía |
| Merino-Vivanco et al. (2026) | Loja (Ecuador), 3.349 eventos | Regresión logística, RF, XGBoost | Una ciudad intermedia; sin datos de tránsito |
| Huang et al. (2023) | 2,8 millones de siniestros de EE. UU. y OSM | Redes neuronales de grafos | No evalúa la calidad de OSM |
| J. Wang et al. (2023) | Shenyang, 2.022 siniestros, POI y red | RF-SHAP, Apriori | Una ciudad; muestra pequeña |
| Gu et al. (2022) | 1.068 siniestros con varios fallecidos, China | Apriori | Umbrales por ensayo y error; solo casos graves |
| D. Wang et al. (2023) | 3.536 siniestros de Hangzhou | HDBSCAN | Ubica dónde se concentran, sin gravedad |

## 3.5. Vacío identificado

Los trabajos revisados muestran cuatro vacíos. Casi no hay evidencia para regiones fronterizas del norte de Chile. Ninguno de ellos combina siniestros, personas o vehículos y atributos de OSM. Pocos validan en el tiempo o declaran qué variables posteriores al hecho excluyeron. Y ninguno reúne clasificación, clustering y reglas de asociación sobre la misma base.

Este proyecto estudia Arica y Parinacota (2020-2024) e integra siniestros y personas o vehículos de CONASET con atributos de la vía tomados de OSM. Su diseño compara clasificadores con partición temporal y sin conteos de víctimas, agrupa con k-means, DBSCAN y HDBSCAN, y extrae reglas que terminan en `grave = 1`. Los resultados se publicarán en una aplicación Streamlit abierta a la ciudadanía.

# IV. FUENTES DE DATOS

Se usan tres fuentes (Tabla 2). Las dos de CONASET provienen del mismo servicio ArcGIS (`https://services3.arcgis.com/vaJl1B5HEzZj7154/ArcGIS/rest/services`, registros OS2 de Carabineros) y se unen por accidente. OSM no tiene llave común con los siniestros y se enlaza por ubicación.

**Tabla 2.** Fuentes de datos.

| | Siniestros (CONASET) | Personas y vehículos (CONASET) | OpenStreetMap |
|--------|--------------------|--------------------|--------------------|
| Origen | Capa `Base_SINIESTROS_2020_2025` (ArcGIS) | Capa `Base_de_persona_vehiculo_4` (ArcGIS) | Overpass API, área administrativa de la región |
| Período y descarga | 2020-2025 (análisis 2020-2024); Arica 22-10-2026, país 09-11-2026 | 2020-2024; 10-11-2026 | Captura del 13-11-2026 |
| Registros | Arica: 7.673 (6.129 en 2020-2024, 1.544 en 2025). País 2020-2024: 367.527 | País: 770.414 filas. Arica: 13.554 filas, 6.340 accidentes | 13.730 vías (12.105 para vehículos); 177 puntos de interés (159 colegios y universidades, 18 centros de salud) |
| Atributos | 38 columnas: fecha, hora, comuna, zona, tipo, causa, ubicación, coordenadas, conteos de víctimas | 22 columnas: rol (`Calidad`), sexo, edad, vehículo, servicio, lesión por persona | `highway`, `maxspeed`, `lanes`, `lit`, `oneway`, `surface`; `amenity` |
| Unidad | Un siniestro | Una persona o vehículo | Una vía o un punto de interés |
| Licencia y restricciones | Públicos, sin nombres ni RUT. Licencia explícita no confirmada; se atribuye a CONASET | Igual | ODbL: citar «© OpenStreetMap contributors» y mantener la licencia en las bases derivadas que se publiquen |

Las fuentes se citan como CONASET (s. f.-a, s. f.-b) y «© OpenStreetMap contributors (ODbL)».

# V. METODOLOGÍA

## 5.1. Modelo de proceso CRISP-DM

Se sigue CRISP-DM (Chapman et al., 2000), que organiza un proyecto de minería de datos en seis fases: comprensión del problema, comprensión de los datos, preparación de los datos, modelado, evaluación y despliegue (Tabla 3). Schröer et al. (2021) lo describen como el estándar de hecho para proyectos de minería de datos, aplicable en cualquier sector.

Se eligió frente a KDD (Fayyad et al., 1996) por tres razones. Incluye una fase de comprensión del problema, donde caben el contexto, las preguntas de investigación y los objetivos del capítulo II. Separa la evaluación del modelado, lo que corresponde a la validación temporal y a la prueba única en 2024. Y termina en el despliegue, que según la guía puede ser desde un informe hasta una herramienta de uso continuo; en este proyecto es la aplicación Streamlit.

CRISP-DM también admite volver a una fase anterior. Así ocurrió en este trabajo: varias decisiones de preparación, como los cortes de distancia y las variables que se descartan, salieron del análisis exploratorio.

Esta fase del proyecto cubre las tres primeras fases de CRISP-DM. El modelo se adaptó en tres puntos: el control de fuga es un paso explícito de la preparación, la preparación produce una vista por técnica, y cada paso está en un notebook numerado que se ejecuta completo, de modo que toda cifra del informe sale de una celda ejecutada.

**Tabla 3.** Fases de CRISP-DM y parte del proyecto que las cubre.

| Fase CRISP-DM | Actividad | Capítulo o notebook | Fase del proyecto |
|----------------|----------------------------|----------------|--------|
| Comprensión del problema | Contexto, preguntas, objetivos y alcance | Capítulo II | 1 |
| Comprensión de los datos | Fuentes, período, unidad, llave y análisis exploratorio | `01_integracion`, `02_eda` | 1 |
| Preparación de los datos | Unión con personas y OSM, limpieza, control de fuga, partición temporal y una vista por técnica | `01_integracion`, `03_preprocesamiento` | 1 |
| Modelado | Clasificación, clustering y reglas de asociación | Fases 2 a 4 | 2 a 4 |
| Evaluación | Validación temporal, prueba en 2024 y estabilidad entre años | Fases 2 a 4 | 2 a 4 |
| Despliegue | Aplicación Streamlit | Aplicación | Final |

## 5.2. Herramientas y entorno

El trabajo se ejecuta en Python 3.12, gestionado con `uv`, en notebooks que se ejecutan con `nbconvert`. Las versiones fijadas en `requirements.txt` son: pandas 3.1.1, numpy 2.5.4, matplotlib 3.11.2, scikit-learn 1.9.1, shapely 2.2.0, pyproj 3.8.0, ipykernel 7.4.0, nbconvert 7.17.2, nbclient 0.11.0, nbformat 5.11.1 y jupyter-core 5.9.1. La aplicación web se desarrollará con Streamlit. Los notebooks se ejecutan en orden (`01_integracion`, `02_eda` y `03_preprocesamiento`) y regeneran todas las cifras, tablas y figuras de este informe.

# VI. INTEGRACIÓN DE LAS FUENTES

Este capítulo describe cómo se unen las tres fuentes en una base de una fila por siniestro. Las cifras salen del notebook `01_integracion`.

## 6.1. Llaves y unión de siniestros con personas

La llave es `AÑO + ID` en siniestros y `Año + Idaccidente` en personas. Los nombres de año difieren y se renombran antes de unir. La llave es única en siniestros (0 duplicados en 7.673 filas).

Un siniestro tiene varias personas, y unir todas las filas repetiría los conteos de víctimas en cada una (un accidente con 3 fallecidos y 7 personas sumaría 21). Por eso las personas se reducen a una fila por siniestro y la unión se valida con `validate="one_to_one"`.

El cruce es exacto: el 100,0 % de los siniestros de 2020-2024 tiene filas en personas. En sentido inverso, 211 accidentes de personas de Arica no figuran en siniestros; se documentan y no se rellenan.

Extracto de `01_integracion.ipynb`:

```python
# Conductor principal: primer registro (menor ObjectId) de cada accidente
conductor_principal = conductores.drop_duplicates(LLAVE, keep="first")

base = base.merge(
    conductor_principal[COLUMNAS_CONDUCTOR],
    on=LLAVE,
    how="left",
    validate="one_to_one",
)
assert len(base) == len(siniestros)  # la unión no duplica ni pierde siniestros
```

## 6.2. Filtro temporal y año 2025

El análisis usa 2020-2024, los años en que todos los siniestros tienen registros en la tabla de personas. Los 1.544 siniestros de 2025 no tienen personas y usan otro rango de `ID`. Se guardan en `extra_2025_siniestros.csv` (34 columnas, solo variables de siniestro y de OSM) y no entran en las estadísticas principales. El costo es dejar fuera del análisis un año reciente.

Se marca `periodo_covid = 1` en 2020-2021 (restricciones de movilidad), para que un modelo no atribuya ese efecto a otros factores. `FECHA` viene en milisegundos a medianoche UTC; no se convierte a hora de Santiago porque la fecha se movería un día.

## 6.3. Personas: conductor principal y sesgo de registro

De personas se usa solo al conductor. En Arica figura con lesión o fallecimiento el 79,8 % de los pasajeros y el 78,2 % de los peatones, frente al 25,8 % de los conductores (calculado sobre la tabla de personas de Arica). Los datos sugieren que los ilesos casi no se registran.

De ello se siguen tres reglas. No se cuentan personas ni pasajeros por siniestro, porque revelan el resultado. A nivel siniestro se usan solo atributos de conductores. Y los porcentajes por rol valen solo para las personas registradas, no para la población.

Las 13.554 filas de Arica incluyen 10.537 conductores, 2.132 pasajeros, 866 peatones y 19 sin rol. De los 6.340 accidentes de la tabla de personas, 6.272 tienen al menos un conductor y 6.067 de ellos están en la base de siniestros. De esos 6.067, 3.850 (63,5 %) tienen dos o más conductores.

El conductor principal es el de menor `ObjectId`: una regla arbitraria, pero fija y repetible, que no implica responsabilidad. Su riesgo es que afecta a más de la mitad de los siniestros con conductor. Los 62 siniestros sin conductor (1,0 %) se conservan con `con_conductor = 0`.

Como esa regla descarta a los demás conductores, se agrega `simetria_vehicular`, calculada con todos los conductores del siniestro antes de elegir uno. Sus cinco clases son `un_conductor`, `multiple_con_vulnerable` (alguno en moto, bicicleta o patín motorizado), `multiple_con_pesado` (con camión, bus o minibús, sin vulnerables), `multiple_livianos` (el resto, incluida la fuga) y `sin_conductor`. No hay clase de fuga: solo 8 siniestros del entrenamiento (0,23 %) la tendrían.

Como cuenta solo conductores, que se registran de forma más pareja, se ve menos afectada por el sesgo de pasajeros y peatones, aunque no lo elimina por completo. Es del grupo `conductor` y se conoce después del hecho.

## 6.4. Unión con OpenStreetMap

Se descargó una copia de OSM con la API Overpass, limitado al área administrativa de la región para no traer vías de Perú ni Bolivia. De las 13.730 vías de OSM se descartan sendas, escaleras, peatonales y ciclovías (quedan 12.105), porque un siniestro en una calle podría asignarse a la vereda paralela.

El tipo de vía se agrupa en cinco clases (`troncal`, `secundaria`, `local`, `servicio`, `camino_rural`) para evitar categorías con pocos casos. Las coordenadas se convierten al sistema UTM zona 19S (EPSG:32719), que mide en metros, y cada siniestro se asigna a la vía más cercana con un índice espacial, una estructura que encuentra esa vía con rapidez. En una esquina el índice entrega siempre la misma vía; los empates afectan a 19 siniestros (Tabla 6).

Extracto de `01_integracion.ipynb`:

```python
# WGS84 (grados) a UTM 19S (metros)
transformador = Transformer.from_crs(4326, 32719, always_xy=True)
arbol_vias = shapely.STRtree([linea_en_metros(via) for via in vias])

x, y = transformador.transform(base["lon"].values, base["lat"].values)
puntos_siniestros = shapely.points(x, y)
indices, distancias = arbol_vias.query_nearest(
    puntos_siniestros, return_distance=True, all_matches=False
)
base["dist_via_m"] = distancias.round(1)
```

Cada siniestro queda muy cerca de su vía asignada: la mediana de distancia a la vía es de 2,7 m, el percentil 90 de 9,4 m y el 99 de 36,6 m. Solo 14 siniestros (0,23 %) quedan a más de 50 m (13 urbanos y 1 rural; el máximo es de 218,6 m). Se marcan con `via_baja_confianza = 1`, porque probablemente cayeron en una vía no mapeada o tienen coordenada imprecisa.

También se calcula la distancia al colegio o universidad (159 puntos) y al hospital o clínica (18 puntos) más cercanos; la mediana es de 254 m y de 768 m (633 m en zona urbana, 13.428 m en zona rural).

La distancia mide cercanía y no confirma que la vía asignada sea la correcta, porque no se validó contra otra fuente. Todas las asignaciones tienen clase de vía, pero las demás etiquetas están incompletas (Tabla 4), algo que también se observa en OSM a escala mundial. OSM es una captura de 2026 y la red puede haber cambiado desde 2020-2024.

**Tabla 4.** Porcentaje de siniestros de 2020-2024 con el atributo OSM presente.

| Atributo OSM | Urbana (%) | Rural (%) | Total (%) |
|----------------|-----------:|----------:|----------:|
| `clase_via` | 100,0 | 100,0 | 100,0 |
| `surface` | 97,5 | 99,2 | 97,8 |
| `lanes` | 95,6 | 97,7 | 96,0 |
| `oneway` | 79,4 | 53,6 | 75,1 |
| `maxspeed` | 68,3 | 33,8 | 62,5 |
| `lit` | 40,4 | 2,6 | 34,1 |

# VII. ANÁLISIS EXPLORATORIO

Este capítulo presenta el análisis exploratorio de la base integrada, ordenado según la pregunta de investigación a la que aporta. Sus resultados son descriptivos: las diferencias entre categorías no se acompañan aquí de pruebas estadísticas y orientan el preprocesamiento del capítulo siguiente.

La exploración describe el período 2020-2024 completo, incluida la prueba de 2024. Los valores que se calculan con datos (medianas, frecuencias de categorías y escalado) usan solo el entrenamiento, pero algunas decisiones de diseño, como los cortes de distancia y las variables que se conservan, se apoyaron en esta exploración. Se declara como limitación.

## 7.1. Base integrada y contexto nacional

La base integrada tiene 6.129 siniestros y 40 columnas; 721 son graves (11,76 %). El volumen anual sube de 896 en 2020 a 1.347 en 2022, baja a 1.227 en 2023 y llega a 1.412 en 2024 (Figura 1). El total bajo de 2020 se debe probablemente a las restricciones de movilidad.

![Figura 1. Siniestros por año en Arica y Parinacota, graves y no graves.](figuras/fig01_siniestros_por_anio.png)

El porcentaje de graves de Arica varía entre 10,1 % (2024) y 13,3 % (2023). El del país baja de 10,4 % en 2020 a 9,4 % en 2024. Arica queda sobre el país los cinco años, por entre 0,6 y 3,4 puntos (Figura 2).

Con entre 896 y 1.412 siniestros por año, variaciones de uno o dos puntos son poco precisas, y la diferencia puede reflejar cómo se registra. No se presenta como hallazgo.

![Figura 2. Porcentaje de siniestros graves por año: Arica y Parinacota frente al total del país.](figuras/fig02_tasa_grave_arica_vs_pais.png)

## 7.2. Diferencias de gravedad (RQ1)

Hay más siniestros de día (las horas con más casos son las 17, 19, 8 y 18 h), pero la gravedad es mayor de madrugada (14,3 %) y de noche (13,5 %) que de mañana (11,0 %) y de tarde (10,5 %) (Figura 3). Por día de la semana va de 9,2 % (miércoles) a 13,2 % (lunes); con 770 a 970 siniestros por día, la diferencia es modesta.

![Figura 3. Siniestros por hora y porcentaje de graves por franja horaria y día de la semana.](figuras/fig03_hora_y_dia_semana.png)

El tipo de siniestro es la variable con mayores diferencias (Figura 4): atropello 35,2 % y volcadura 27,6 % de graves, contra 9,2 % en colisión y 4,9 % en choque. La zona rural tiene 17,9 % y la urbana 10,5 %.

Camarones (39,3 %, 112 casos) supera a Arica (11,1 %), pero con pocos casos y rutas largas, de modo que comuna y zona se confunden. Los tipos con menos de 30 casos (caída, 17; incendio, 4) y General Lagos (17 casos) quedan fuera de la comparación por su tamaño.

![Figura 4. Porcentaje de graves según tipo de siniestro, zona y comuna.](figuras/fig04_tipo_zona_comuna.png)

Las variables de OSM también muestran diferencias (Figura 5). Las vías troncales tienen 14,7 % de graves, frente a 11,3 % de las secundarias y 10,4 % de las locales. Las de 80 km/h o más, 23,6 % (208 casos), contra 8,9 % y 10,1 % en las de 50 km/h o menos. Los siniestros sin dato de velocidad (2.296) tienen 13,2 %. Por número de pistas las diferencias son menores (de 6,9 % a 12,3 %).

El 98 % de los siniestros en vías de 80 km/h o más y el 35 % de los de vías troncales están en zona rural. Clase de vía, velocidad y zona se confunden, y ninguna explica por sí sola la gravedad.

![Figura 5. Porcentaje de graves según clase de vía, velocidad máxima y número de pistas (OSM).](figuras/fig05_osm_clase_via_velocidad_pistas.png)

Dentro de cada zona, las diferencias por clase de vía son menores (rural, de 17,1 % a 19,0 %; urbana, de 10,1 % a 12,3 %). En zona rural la velocidad mantiene diferencias, con 24,0 % a 80 km/h o más (204 casos) frente a 10,0 % a 60-70 km/h (80 casos).

También hay diferencias según el conductor (Figura 6). Con el principal en dos ruedas es grave el 28,2 % (277 casos), frente a 10,7 % con un liviano y 13,7 % con un pesado. La simetría vehicular muestra diferencias mayores: 26,5 % con dos o más conductores y alguno vulnerable (452 casos), 17,9 % con uno solo (2.217), 10,1 % con algún pesado y 5,3 % con solo livianos (3.002). El sexo (de 8,6 % a 12,5 %) y la edad (de 11,5 % a 16,1 %) muestran diferencias menores. Estos atributos se conocen después del hecho y no se ajustan por tipo.

![Figura 6. Porcentaje de graves según simetría vehicular y familia del vehículo del conductor principal.](figuras/fig09_conductor_y_simetria.png)

Por causa destacan la imprudencia del peatón (50,3 %, 181 casos) y la velocidad imprudente (17,7 %, 632); por ubicación, las curvas (26,0 % y 31,1 %, contra 12,4 % en el tramo recto). La gravedad sube con la distancia al colegio y al centro de salud (18,4 % a más de 5 km), pero esos tramos son sobre todo rurales (98,4 % de los que están a más de 5 km).

La Tabla 5 resume las diferencias más claras y su lift como regla simple: el porcentaje de graves de la categoría dividido por el de toda la base (11,76 %). Atropello y volcadura más que duplican la tasa base; choque y colisión quedan bajo ella. Tres condiciones limitan RQ1: los nulos de OSM se relacionan con la gravedad (Tabla 6), la edad tiene 11,3 % de nulos y la prueba tendrá 143 graves.

**Tabla 5.** Gravedad por categoría (2020-2024) y lift de la regla simple categoría → `grave = 1`.

| Categoría | Siniestros | Graves | % grave | Lift |
|-----------------------------|-------:|------:|-------:|-----:|
| Toda la base | 6.129 | 721 | 11,76 | 1,00 |
| Atropello | 628 | 221 | 35,2 | 3,0 |
| Conductor principal en dos ruedas | 277 | 78 | 28,2 | 2,4 |
| Volcadura | 486 | 134 | 27,6 | 2,3 |
| Dos o más conductores, alguno vulnerable | 452 | 120 | 26,5 | 2,3 |
| Velocidad máxima de 80 km/h o más | 208 | 49 | 23,6 | 2,0 |
| Zona rural | 1.027 | 184 | 17,9 | 1,5 |
| Vía troncal | 1.507 | 221 | 14,7 | 1,2 |
| Madrugada (0-6 h) | 1.002 | 143 | 14,3 | 1,2 |
| Colisión | 2.674 | 247 | 9,2 | 0,8 |
| Choque | 2.080 | 101 | 4,9 | 0,4 |

## 7.3. Estructura espacial (RQ2)

La Figura 7 muestra la densidad de siniestros en la ciudad de Arica: el recuadro cubre 5.075 de los 5.102 siniestros urbanos y 534 de los graves. Los siniestros se concentran en el centro-poniente (cerca de los 70,31° de longitud oeste y los 18,48° de latitud sur) y a lo largo de las vías principales. Los graves están más dispersos y no siempre coinciden con los hexágonos de más siniestros.

Los siniestros rurales no caben en un mapa urbano. Para no mostrar ubicaciones exactas se agrupan en hexágonos y no se dibuja ninguno con menos de 2 casos. Es una lectura visual; la fase 3 la estudia con clustering.

![Figura 7. Densidad de siniestros (izquierda) y de siniestros graves (derecha) en la ciudad de Arica. Red vial: © OpenStreetMap contributors.](figuras/fig06_mapa_siniestros_arica.png)

## 7.4. Valores de referencia para las reglas (RQ3)

La vista de reglas tiene 6.129 transacciones de 15 a 17 ítems y 77 ítems distintos. Con una tasa base de 11,76 %, un lift de 1,5 exige al menos 17,6 % de confianza.

Las reglas simples de la Tabla 5 dan una referencia: una regla con varias condiciones aporta información nueva solo si su lift supera al de sus condiciones por separado. Como zona, clase de vía y velocidad se confunden, en la fase 4 se filtran las reglas cuyas condiciones repiten la misma información.

## 7.5. Interpretación

La gravedad se concentra en atropellos y volcaduras, en la zona rural y en las vías rápidas, pero estas tres cosas se confunden: una vía de 80 km/h o más es casi siempre rural (98 %). Dentro de cada zona las diferencias por clase de vía son menores, y en lo rural solo la velocidad mantiene diferencias. Por eso la fase 2 mide la relación de la velocidad con la gravedad controlando por zona y tipo de siniestro, sin interpretarla como causa.

Que las variables de la vía muestren diferencias coincide con estudios de ciudades más grandes revisados en el capítulo III. Las etiquetas de OSM están incompletas (la iluminación figura solo en el 34,1 % de los siniestros). Como un nulo de OSM se asocia con la gravedad, el patrón puede deberse a que unas zonas están mejor mapeadas que otras, y no conviene tratarlo como un dato perdido al azar.

Arica queda sobre el país los cinco años, pero la diferencia puede ser de registro y no se interpreta. La regla del conductor principal afecta a más de la mitad de los siniestros con conductor (63,5 % tiene dos o más). Si en la fase 2 el desempeño cae mucho al quitar el grupo `parte`, indicará que el modelo depende de variables conocidas después del hecho. En todos los casos, los resultados describen asociaciones entre siniestros registrados.

# VIII. PREPROCESAMIENTO

Este capítulo justifica la preparación de los datos para cada técnica, a partir de la exploración del capítulo anterior. Primero se describen las decisiones comunes y luego la preparación de cada técnica. Las cifras salen del notebook `03_preprocesamiento`.

## 8.1. Limpieza, nulos y valores atípicos

Los nulos de OSM significan que la vía no tiene la etiqueta. Los del conductor, que no hay conductor registrado o que la edad es 999. Cada tipo exige un tratamiento distinto (Tabla 6, Figura 8).

![Figura 8. Porcentaje de nulos por variable (2020-2024) y edad de los conductores sin el código 999.](figuras/fig07_nulos_y_edad_conductor.png)

**Tabla 6.** Decisiones de limpieza y alternativas descartadas, con su justificación y su costo.

| Decisión (alternativa descartada) | Justificación | Costo o riesgo | Efecto observado |
|--------------|--------------|--------------|--------------|
| `Edad = 999` pasa a nulo, con bandera `edad_desconocida`; la edad nula toma la mediana del entrenamiento, 36 años (se descartó dejar 999, borrar filas o usar la mediana global) | 999 significa «no informada»; la mediana no debe mirar validación ni prueba | Edades rellenadas y reales comparten columna; la bandera las distingue | 1.050 de 10.537 conductores (10,0 %); edad desconocida en 690 siniestros (11,3 %: 628 con edad 999 o nula y 62 sin conductor); edades válidas de 1 a 87 |
| Nulos de OSM pasan a «desconocido» (se descartó rellenar con la moda o la mediana) | Falta de etiqueta no es falta de característica. El nulo se relaciona con la gravedad: 13,3 % de graves con `lit` nulo frente a 8,9 % con dato; 13,2 % frente a 10,9 % en `maxspeed` | La categoría puede reflejar el mapeo (las rutas rurales tendrían menos etiquetas) | `lit` 65,9 %, `maxspeed` 37,5 %, `oneway` 24,9 %, `lanes` 4,0 % de nulos |
| Se excluyen `lit`, `oneway` y `surface` de las vistas (se descartó incluirlas) | Demasiados nulos (`lit`, `oneway`) o casi todo pavimentado (`surface`) | Se pierde la iluminación, aunque su nulo se asociaba con la gravedad | Quedan `clase_via`, `maxspeed_cat`, `lanes_cat` y las distancias |
| Vía a más de 50 m: atributos «desconocido» (se descartó conservarlos) | La vía asignada no es confiable | Se descartan atributos quizá correctos, en pocos casos | 14 siniestros (0,23 %) |
| Categorías de menos de 1 % se agrupan en «otra» (se descartó dejarlas) | Una categoría con pocos casos no se puede estimar bien y multiplica las variables 0/1; las frecuencias se toman del entrenamiento | Se pierde el detalle de las categorías raras | Comuna 4 a 3, causa 16 a 9, tipo 7 a 5, ubicación 23 a 10. El vehículo no usa el umbral |
| `highway=unclassified` queda en `local` (se descartó una clase propia) | En Arica funciona como vía local: 138 de sus 156 siniestros son urbanos | Los 18 rurales quedan con las locales | 11,5 % graves |
| `lit` no se reconstruye (se descartó mapear `24/7` o `-1`) | Esos valores no existen en la copia descargada: `lit` solo tiene `yes` y `no` | No hay iluminación utilizable | `lit` es `no` en 3 siniestros |
| Empates de `query_nearest` en esquinas sin regla de desempate | Solo 19 siniestros (0,31 %) tienen dos o más vías a la misma distancia, y en todos ellos las vías empatadas son de la misma clase | Otras etiquetas de la vía (velocidad, pistas) pueden diferir en esos 19 casos | 0,31 % de los siniestros |

Los 62 siniestros sin conductor tienen 6,5 % de graves frente a 11,8 % con conductor. Con tan pocos casos la estimación es poco precisa, y `con_conductor` se conserva como variable; su aporte se mide en la clasificación.

## 8.2. Variable objetivo y control de fuga

La variable objetivo es `grave = 1` si el siniestro tiene fallecidos o lesionados graves: 721 casos en 2020-2024. Los conteos de víctimas se guardan solo para calcular `grave` y describir. Una columna que ya contiene el resultado haría que el modelo acierte sin aprender nada.

Por eso la lista de exclusiones se define a mano y se comprueba al guardar cada vista (Tabla 7). De las 40 columnas de la base integrada, 10 se excluyen de los predictores y quedan 30 candidatas; 12 variables nunca se cargan desde los crudos. El costo es renunciar a variables informativas, como el número de personas, y una lista manual solo protege contra lo que contiene, por lo que se comprueba otra vez al leer los archivos guardados.

**Tabla 7.** Columnas excluidas de los predictores.

| Columnas | Origen | Motivo | Tratamiento |
|------------------|----------|--------------------------|------------------|
| `fallecidos`, `graves`, `total_lesionados` | Siniestros | Definen `grave` | Grupo «resultado»; fuera de las vistas |
| `MENOS_GRAV`, `LEVES`, `Siniestro` | Siniestros | Conteos de víctimas y marca de fallecimiento | No se cargan |
| `Fallecidos`, `Lesionados_total`, `Graves`, `Menos_Graves`, `Leves`, `Pres_falle` | Personas | Lesión por persona: es el resultado | No se cargan |
| Número de personas o pasajeros por siniestro | Personas | Delata el resultado (sesgo de registro) | No se calcula |
| `id_siniestro`, `anio`, `fecha`, `osm_way_id`, `tiene_personas`, `particion` | Control | Identifican filas o el cruce | Solo `id_siniestro`, `anio` y `particion` quedan como control; los demás no aparecen en las vistas |
| `lat`, `lon` | Siniestros | Permitirían memorizar ubicaciones | No son predictores; solo sirven para mapas |
| Calles y dirección | Siniestros | Privacidad | No se cargan |
| Tipo, causa, ubicación y marcas de atropello, bicicleta y moto | Parte policial | Se conocen tras el hecho; pueden estar influidas por la propia gravedad | Grupo `parte`, con y sin él |
| Puntos críticos y tramos de CONASET | ArcGIS | Se construyeron con los resultados de los propios siniestros | No se usan |

Los 23 predictores de la vista de clasificación quedan en cuatro grupos: `base` (hora, día, zona, comuna, ruta, período COVID), `parte`, `conductor` y `osm`.

## 8.3. Partición temporal

La partición es temporal: entrenamiento 2020-2022, validación 2023 y prueba 2024 (Tabla 8). Una partición aleatoria mezclaría años y podría dar una estimación optimista del desempeño, porque los patrones cambian con el tiempo. El costo es una prueba pequeña, con 143 graves.

La proporción de graves cambia entre particiones (Figura 9), así que las métricas que dependen de esa proporción no se pueden comparar directamente entre 2023 y 2024.

**Tabla 8.** Partición temporal y desbalance.

| Partición | Años | Siniestros | Graves | % grave | No graves por grave |
|--------------|-----------|--------:|-----:|------:|-----:|
| Entrenamiento | 2020-2022 | 3.490 | 415 | 11,89 | 7,4 |
| Validación | 2023 | 1.227 | 163 | 13,28 | 6,5 |
| Prueba | 2024 | 1.412 | 143 | 10,13 | 8,9 |
| Aparte | 2025 | 1.544 | 150 | 9,72 | n. d. |

![Figura 9. Desbalance del objetivo por partición.](figuras/fig08_desbalance_particiones.png)

Un modelo que dijera siempre «no grave» acertaría el 89,9 % en prueba sin detectar ningún grave. Por eso la fase 2 usará métricas centradas en la clase grave, como PR-AUC, F1 y recall. En esta fase el desbalance solo se mide; en la fase 2 se comparará no corregirlo, usar `class_weight` y usar SMOTE dentro del entrenamiento.

## 8.4. Preparación por técnica

Cada técnica exige una forma distinta de los datos, por lo que `03_preprocesamiento` genera tres vistas (Tabla 9). Todas parten de la misma base, filtrada a 2020-2024 y sin conteos de víctimas ni otras columnas que revelen el resultado. `grave` se conserva como etiqueta en clasificación, para describir los grupos en clustering y como resultado de las reglas. Las Tablas 10 a 12 indican, para cada técnica, qué se decidió, por qué y con qué costo o riesgo.

**Tabla 9.** Vistas preparadas por técnica.

| Vista | Técnica | Filas × columnas | Contenido |
|-------------------|----------|----------|--------------------------------|
| `vista_clasificacion.csv` | Clasificación | 6.129 × 28 | 23 predictores (7 `base`, 5 `parte`, 6 `conductor`, 5 `osm`) + `grave` + 4 de control (`id_siniestro`, `anio`, `particion`, `dist_via_cat`); sin nulos |
| `vista_clustering.csv` | Clustering | 6.129 × 30 | 23 columnas de k-means (4 variables escaladas, 18 variables 0/1 y `fin_semana`) + `x_utm_m` e `y_utm_m` (DBSCAN) + `lat` y `lon` (solo mapas) + `grave` (solo para describir) + `id_siniestro` y `particion` |
| `transacciones_reglas.csv` | Reglas | 6.129 × 4 | 15 ítems por transacción (14 atributos y `grave`), más `motocicleta=1` o `bicicleta=1` cuando valen 1; 77 ítems distintos |

La definición de cada columna de la base integrada y de las vistas está en `docs/diccionario_datos.md` del repositorio.

### 8.4.1. Clasificación (RQ1)

La clasificación debe predecir `grave` con validación temporal y medir cuánto aporta cada fuente. Su preparación evita que un predictor contenga el resultado y que algo calculado con la validación o la prueba entre en el ajuste.

**Tabla 10.** Decisiones de preparación para clasificación.

| Decisión | Por qué, según el objetivo de la técnica | Costo o riesgo |
|----------------|--------------------------|--------------------------|
| Predictores en cuatro grupos: `base`, `parte`, `conductor` y `osm` | Permiten medir cuánto aporta cada fuente y cuánto depende de variables conocidas tras el hecho | `parte` puede estar influido por la propia gravedad |
| Nulos con categorías explícitas y bandera `edad_desconocida`; edad nula igual a la mediana del entrenamiento | La vista no debe tener nulos (se comprueba) y la mediana de 2020-2022 evita que la validación y la prueba influyan | Edades rellenadas y reales comparten columna en 690 siniestros (11,3 %) |
| Vehículo en cinco familias (`liviano`, `pesado`, `dos_ruedas`, `fuga_u_otro`, `sin_conductor`) en vez del umbral de 1 % | El umbral juntaba categorías opuestas (jeep, minibús y patín en una «otra»); cada familia tiene un perfil de riesgo | `fuga_u_otro` queda en 0,89 % del entrenamiento; se mantiene como familia propia porque la masa del vehículo es desconocida y no corresponde unirla a otra familia |
| `simetria_vehicular` en el grupo `conductor` | Recoge los vehículos de todos los conductores; sus cinco clases superan el 1 % del entrenamiento | Se conoce después del hecho |
| Vista sin duplicados: sin `atropello` ni distancias categóricas | `atropello` coincide con `tipo_grupo = ATROPELLO` | Las distancias categóricas quedan en las transacciones |
| Desbalance medido y sin corregir (peso de clase de 7,41) | La corrección depende del modelo: en la fase 2 se comparan sin corregir, `class_weight` y SMOTE, aplicados solo dentro del entrenamiento | La proporción de graves cambia entre particiones, así que las métricas que dependen de ella no se comparan directamente |

### 8.4.2. Clustering (RQ2)

El clustering debe encontrar tipologías y concentraciones espaciales sin variable objetivo. Su preparación busca que la distancia entre siniestros refleje su semejanza y que ninguna variable domine.

**Tabla 11.** Decisiones de preparación para clustering.

| Decisión | Por qué, según el objetivo de la técnica | Costo o riesgo |
|----------------|--------------------------|--------------------------|
| Hora con seno y coseno, divididos por √2 tras el escalado | La hora es circular (las 23 h y las 0 h quedan cerca) y, con la división, pesa como una variable | La hora ocupa dos columnas |
| Cuatro variables numéricas (seno y coseno de la hora y dos distancias con `log1p`) escaladas con `StandardScaler` ajustado solo con el entrenamiento | La distancia que usa k-means depende de la unidad de cada variable; `log1p` reduce el efecto de las distancias muy grandes. Ajustar con 2020-2022 permite medir la estabilidad frente a 2023-2024 | En 2023-2024 las distancias escaladas tienen media de -0,19 y -0,23 |
| Tipo de siniestro, zona, clase de vía y velocidad máxima como 18 variables 0/1, más `fin_semana` | Tienen señal de gravedad en la exploración y caracterizan los grupos | Por variable pesan más las numéricas (varianza 1 frente a 0,25 como máximo), pero la varianza total queda casi por mitades: 53,2 % numéricas y 46,8 % variables 0/1. La fase 3 mide cuánto cambian los grupos con este peso |
| Sin atributos del conductor | Faltan en parte de los siniestros y su registro está sesgado | Las tipologías no describen al conductor |
| Sin coordenadas en k-means; `x_utm_m` e `y_utm_m` (metros, sin escalar) para DBSCAN y HDBSCAN; `lat` y `lon` solo para mapas; `grave` solo para describir los grupos | Estandarizadas, las coordenadas llegaban a \|z\| de 9,9 y dominaban k-means; dejar `grave` fuera mantiene los grupos independientes del resultado | Los grupos pueden no coincidir con la gravedad; se revisa al describirlos |

### 8.4.3. Reglas de asociación (RQ3)

Las reglas deben ser interpretables y terminar en `grave = 1`. Cada siniestro es una transacción con 15 ítems básicos `atributo=valor` (14 atributos y `grave`) y hasta dos adicionales cuando participa una motocicleta o una bicicleta, con 77 ítems distintos en total, y `grave` solo aparece como resultado de la regla.

**Tabla 12.** Decisiones de preparación para reglas de asociación.

| Decisión | Por qué, según el objetivo de la técnica | Costo o riesgo |
|----------------|--------------------------|--------------------------|
| Distancia al colegio en `<100 m`, `100-300 m` y `>300 m`; edad en cuatro tramos más «desconocida»; hora en cuatro franjas | FP-Growth necesita ítems categóricos; los cortes de 100 y 300 m separan «al lado», «cerca» y «lejos» | Se pierde el detalle numérico |
| Distancia a salud con cortes propios (`<=500 m`, `500-1500 m`, `1.5-5 km`, `>5 km`) | Con los cortes del colegio, el 82,8 % caía en `>300 m` | Los tramos lejanos son rurales y se confunden con la zona |
| `motocicleta=1` y `bicicleta=1` solo cuando valen 1; `vehiculo` en familias y `simetria` | En 247 de 508 siniestros con moto o bicicleta, el conductor principal es de otro vehículo; un ítem `=0` estaría casi siempre | Transacciones de 15 a 17 ítems |
| Sin `en_ruta` ni `lit` | `en_ruta` coincide con la zona rural (98,6 %); `lit` vale `no` en 3 siniestros | Se pierde la iluminación |
| Valores «desconocido» conservados como ítems | Rellenarlos inventaría vías con velocidad o iluminación conocidas | Pueden aparecer reglas que solo hablan de datos faltantes; en la fase 4 se descartan las reglas cuyas condiciones son solo ítems «desconocido» |
| Categorías de menos de 1 % agrupadas, con frecuencias del entrenamiento | Una categoría con pocos casos genera reglas de soporte mínimo | Se pierde el detalle de las categorías poco frecuentes |

# IX. LIMITACIONES

Los datos policiales no cubren todos los casos, y CONASET cuenta como fallecidos solo a quienes mueren dentro de las 48 horas. Por rol, figura con lesión o fallecimiento el 79,8 % de los pasajeros y el 78,2 % de los peatones, frente al 25,8 % de los conductores. Por eso, los porcentajes por rol valen solo para las personas registradas.

Tipo, causa y personas se conocen después del hecho. Los modelos solo describen asociaciones, y la causa registrada puede depender de la propia gravedad.

La prueba de 2024 tiene 143 graves, así que las métricas serán inestables. También cambia la proporción de graves entre particiones (11,89 %, 13,28 % y 10,13 %).

OSM es una captura de 2026 y describe la red actual. Los nulos de etiquetas no son aleatorios (iluminación 65,9 %, velocidad 37,5 %, sobre todo en zona rural). Hay solo 18 centros de salud mapeados, de modo que `dist_salud_m` mide la distancia a los mapeados y no al más cercano real. En 19 siniestros hay empates de vía en una esquina, y la distancia a un colegio no significa lo mismo en la ciudad que en el altiplano.

La regla del conductor principal (el primer registro) es arbitraria: en 247 de los 508 siniestros con moto o bicicleta, el principal es otro vehículo. Los 211 accidentes de personas sin siniestro no se rellenan.

Los años 2020-2021 estuvieron afectados por restricciones de movilidad (se marca `periodo_covid`). El campo `UBICACION` cambió de formato en 2025.

No hay población, tránsito ni parque vehicular, así que no hay tasas por habitante ni por kilómetro. La diferencia entre Arica y el país puede deberse a qué tan completo es el registro.

Los resultados valen para siniestros registrados en Arica y Parinacota en 2020-2024. No se confirmó una licencia explícita de los datos de CONASET; se atribuyen a la institución.

El análisis exploratorio incluyó el año 2024. Aunque ese año no se usa para ajustar nada, algunas decisiones de diseño (cortes de distancia y variables que se conservan) se tomaron después de observar el período completo, lo que puede volver algo optimista la evaluación final.

# X. CONCLUSIONES

Esta fase dejó preparada la base del estudio. Se integraron 6.129 siniestros de 2020-2024 con su conductor principal y la vía de OSM más cercana; 721 son graves (11,76 %). Cada siniestro queda cerca de su vía asignada (mediana de 2,7 m), aunque la asignación no se validó con otra fuente, y las etiquetas de OSM están incompletas, por lo que los nulos se conservan como «desconocido».

El control de fuga se aplicó de forma explícita: 10 columnas quedan fuera de los predictores, 12 variables no se cargan y todo lo que se calcula con datos (medianas, frecuencias y escalado) usa solo el entrenamiento. La partición temporal deja 3.490 siniestros para entrenar, 1.227 para validar y 1.412 para la prueba.

Cada técnica recibe su propia vista: 23 predictores en cuatro grupos para clasificación, 23 columnas escaladas o de valor 0/1 para k-means más coordenadas en metros para DBSCAN, y 6.129 transacciones con 77 ítems distintos para reglas.

El análisis exploratorio señala los atropellos, las volcaduras, la zona rural, las vías rápidas y los siniestros con conductores en dos ruedas como las situaciones con más casos graves. También muestra que zona, clase de vía y velocidad se confunden, por lo que cada factor debe evaluarse controlando por los demás.

Los aportes de esta fase son una base integrada y reproducible de siniestros, conductores y vía para la región, la medición de la calidad del enlace con OSM y de qué tan completas están sus etiquetas, y una descripción de cómo varía la gravedad en la región.

Las fases siguientes responden las preguntas de investigación con estas vistas. La fase 2 compara clasificadores con validación temporal y mide cuánto aportan el conductor y OSM (RQ1). La fase 3 busca tipologías y zonas de concentración con k-means y HDBSCAN (RQ2). La fase 4 extrae reglas que terminan en `grave = 1` y revisa si se repiten en los distintos años (RQ3). Al final, los resultados se publican en una aplicación Streamlit.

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
