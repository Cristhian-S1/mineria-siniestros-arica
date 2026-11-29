# Glosario

Términos que aparecen en el proyecto, en orden alfabético. Cada uno se define en una o dos frases, con el sentido que tiene aquí.

**Antecedente y consecuente.** En una regla de asociación, el antecedente es la parte "si" (el patrón que se observa) y el consecuente es la parte "entonces" (lo que tiende a ocurrir).

**Aserción (assert).** Comprobación que se programa en el código para que se detenga si algo no cumple lo esperado. Sirve para verificar supuestos, por ejemplo que una llave no tenga repeticiones.

**Atípico (valor atípico).** Dato que queda muy alejado del resto. Puede ser un error de registro o un código, como la edad 999.

**Azar.** Variación que aparece en los números aunque la situación real no cambie. Con muestras pequeñas, el azar puede mover un porcentaje varios puntos de un año a otro.

**Bandera.** Columna de 0 y 1 que indica si un dato era real o fue rellenado, o si una condición se cumple.

**Base integrada.** La tabla única que une siniestros, conductor principal y atributos de OSM, con una fila por siniestro. Se guarda como `base_integrada.csv`.

**Clase minoritaria.** La categoría de la variable objetivo que aparece con menos frecuencia. Aquí es la clase grave.

**class_weight="balanced".** Opción de los clasificadores que da más peso a los errores sobre la clase poco frecuente, para que el modelo no se incline siempre por la mayoritaria.

**Clasificación.** Técnica que predice a qué categoría pertenece un caso, como grave o no grave.

**Clustering (agrupamiento).** Técnica que reúne casos parecidos en grupos sin tener una respuesta previa. Sirve para descubrir tipologías.

**Codificación.** Transformar categorías en números para que un algoritmo pueda usarlas. Una forma común es la codificación one-hot, que crea una columna de 0 y 1 por cada categoría.

**Conductor principal.** El único conductor que se conserva por siniestro cuando hay varios. Se elige por una regla fija: el de menor `ObjectId`.

**Confianza.** En una regla de asociación, la fracción de siniestros que cumplen el antecedente y también el consecuente.

**Conjunto de variables.** Grupo de predictores que se compara con otros en la etapa 2, como `base`, `conductor`, `osm` o `parte`.

**Daltonismo.** Dificultad para distinguir ciertos colores, sobre todo el rojo y el verde. Por eso las figuras usan una paleta que se distingue también para quien tiene esta condición.

**DBSCAN.** Método de agrupamiento que reúne los puntos con suficientes vecinos dentro de un radio y deja aislados los que no tienen ninguno. En el proyecto se aplica a coordenadas en metros, para que el radio se exprese en metros.

**Desbalance.** Situación en la que una clase aparece mucho menos que la otra. Puede hacer que un modelo parezca exacto aunque no detecte la clase rara.

**Desconocido.** Categoría propia que se asigna a un dato que no está registrado. Se usa en lugar de rellenar el dato con un valor inventado.

**Desviación estándar.** Medida de cuánto se alejan los valores de su promedio. Un valor pequeño indica datos agrupados, y uno grande, datos dispersos.

**Determinista.** Dicho de un procedimiento que da siempre el mismo resultado si se ejecuta con los mismos datos.

**Diccionario de datos.** Tabla que describe cada columna de una base: su nombre, su grupo, su tipo y su significado. El de este proyecto está en [`diccionario_datos.md`](diccionario_datos.md).

**Discretizar.** Convertir un número en categorías, por ejemplo tramos de distancia. Las reglas de asociación necesitan categorías.

**dpi (ppp).** Puntos por pulgada: la resolución de una imagen al guardarla. Con 150 ppp, las figuras se leen bien en pantalla y en el informe sin archivos muy pesados.

**EDA (análisis exploratorio).** Revisión inicial de los datos con tablas y gráficos, antes de modelar. No prueba hipótesis ni entrena modelos.

**Endógena.** Variable que puede depender del mismo resultado que se quiere predecir. Por ejemplo, un dato anotado después del hecho que cambia según si hubo víctimas.

**Escalado.** Transformar variables numéricas para que estén en la misma escala. Con `StandardScaler`, cada variable queda con media 0 y desviación estándar 1.

**Etapa.** Cada una de las fases del proyecto: preprocesamiento (etapa 1), clasificación (2), clustering (3), reglas de asociación (4), comparación territorial (5) y aplicación (6).

**F1.** Medida que combina precisión y recall en un solo número. Sube cuando el modelo acierta tanto al marcar graves como al no dejar graves sin marcar.

**Familia de vehículo.** Grupo que reúne tipos de vehículo con un perfil de riesgo parecido. En el proyecto son liviano, pesado, dos ruedas, fuga u otro, y sin conductor.

**Fuga de información.** Cuando un predictor contiene la respuesta, directa o indirectamente. El modelo parece muy bueno, pero no sirve para predecir casos nuevos.

**Fuga leve.** Tipo de fuga sutil en el que la prueba influye en cómo se construye una variable, por ejemplo calculando una mediana con todos los años.

**Grave.** Variable objetivo del proyecto. Vale 1 si el siniestro tuvo al menos un fallecido o un lesionado grave, y 0 en otro caso.

**Hexágono.** Celda de forma hexagonal que sirve para agrupar puntos en un mapa y contar cuántos caen en cada una.

**Iluminación (lit).** Atributo de OSM que indica si una vía tiene luz. Tiene muchos datos faltantes, así que no se usa como predictor.

**Imputar.** Rellenar un dato faltante con un valor estimado, como la mediana o la moda. En este proyecto no se imputan los datos de OSM.

**Índice espacial.** Estructura de datos que permite buscar rápido el objeto más cercano a un punto, sin revisar todos los objetos uno por uno. En el proyecto se usa STRtree.

**Ítem.** En una regla de asociación, cada par `atributo=valor` de una transacción.

**K-means.** Método de agrupamiento que asigna cada caso al grupo cuyo centro le queda más cerca. Como usa distancias entre variables numéricas, todas las variables deben estar en una escala comparable.

**Lift.** En una regla de asociación, cuánto sube la probabilidad de grave cuando aparece el patrón, en comparación con la probabilidad normal. Un lift mayor que 1 indica una asociación positiva.

**Llave.** Una o más columnas que indican qué filas de dos tablas pertenecen juntas. En este proyecto, `AÑO + ID` de siniestros con `Año + Idaccidente` de personas.

**Log1p.** Transformación `log(1 + x)`. Reduce el peso de los valores muy grandes y permite trabajar con ceros.

**Mediana.** Valor que queda en el medio cuando los datos se ordenan. Es poco sensible a los valores extremos.

**Moda.** Valor o categoría que aparece más veces.

**N:1 (muchos a uno).** Relación entre dos tablas en la que varias filas de una tabla pertenecen a una sola fila de la otra. Por ejemplo, varias personas de un mismo siniestro.

**Nulo.** Dato vacío, es decir, algo que no quedó registrado. Puede significar cosas distintas según la fuente.

**ObjectId.** Número interno de registro de una fila en el archivo de personas. Se usa para elegir un conductor principal de forma reproducible.

**ODbL.** Licencia de los datos de OSM. Exige citar a los colaboradores del mapa.

**OSM (OpenStreetMap).** Mapa libre y editable por cualquier persona, con calles, colegios y centros de salud.

**Overpass API.** Servicio que permite consultar los datos de OSM con filtros, por ejemplo, las vías de una región.

**Pandas y shapely.** Librerías de Python. Pandas trabaja con tablas, y shapely, con geometrías como puntos y líneas en un mapa.

**Parte policial.** Formulario que Carabineros completa después de atender un choque. Sus datos se anotan después del hecho.

**Partición temporal.** Separar los datos según el tiempo: primero el pasado para entrenar, luego un año siguiente para validar y el más reciente para probar. Evita que el modelo aprenda del futuro.

**Percentil.** Valor por debajo del cual cae un porcentaje dado de los casos. El percentil 90 es el valor que deja por debajo al 90 % de los datos.

**Pistas.** Número de carriles de una vía.

**Pliegue (fold) y validación cruzada.** Forma de dividir el entrenamiento en partes para repetir la validación varias veces, usando cada parte una vez como validación.

**Predictor.** Dato que un modelo usa para predecir la variable objetivo.

**Precisión.** De los siniestros que el modelo marca como graves, la fracción que realmente lo son.

**PR-AUC.** Área bajo la curva de precisión frente a recall. Resume qué tan bien el modelo separa los graves cuando son pocos.

**Proyección UTM.** Forma de representar la superficie terrestre en un plano en el que las distancias se miden en metros. UTM zona 19 Sur (EPSG:32719) cubre la región.

**Punto de interés (POI).** Lugar marcado en OSM, como un colegio, una universidad o un centro de salud.

**Pyproj.** Librería de Python que convierte coordenadas entre sistemas de referencia, por ejemplo de grados a metros.

**Recall (sensibilidad).** De los siniestros graves reales, la fracción que el modelo logra detectar.

**Reglas de asociación.** Técnica que busca patrones del tipo "si ocurre X, suele ocurrir Y", con medidas de soporte, confianza y lift.

**Reproducible.** Dicho de un análisis que da los mismos resultados cuando se vuelve a ejecutar con los mismos datos y el mismo código.

**Resultado.** Grupo de columnas que describen la gravedad del siniestro, como los conteos de víctimas. Nunca son predictores.

**Semilla (random_state).** Número fijo que se usa para que el azar del programa dé siempre el mismo resultado. En el proyecto es 42.

**Sesgo de registro.** Situación en la que lo que se anota depende del resultado. En los partes, los ilesos casi no se registran, y eso distorsiona los datos de personas.

**Sexo del conductor.** Columna del conductor principal. Puede quedar como desconocido si no hay conductor registrado.

**Simetría vehicular.** Clase que resume cuántos conductores participaron en un siniestro y si alguno iba en un vehículo vulnerable (motocicleta, bicicleta o patín) o pesado (camión, bus o minibús). Se calcula con todos los conductores, no solo con el principal.

**SMOTE.** Método que crea casos nuevos de la clase minoritaria mezclando casos parecidos. Solo se aplica a los datos de entrenamiento.

**Snapshot (foto).** Copia de un conjunto de datos tomada en una fecha. El snapshot de OSM es de 2026 y los siniestros son de 2020 a 2024, así que la red vial pudo cambiar.

**Soporte.** En una regla de asociación, la fracción de siniestros que cumplen el patrón completo.

**STRtree.** Índice espacial de la librería shapely que encuentra rápido la vía más cercana a un siniestro.

**Tasa de graves o porcentaje de graves.** Número de graves dividido entre el total del grupo, multiplicado por 100.

**Tipo de siniestro.** Clasificación oficial de CONASET que describe la forma del choque, por ejemplo colisión, choque, atropello o volcadura.

**Transacción.** En las reglas de asociación, cada siniestro expresado como una lista de ítems.

**Umbral.** Punto de corte a partir del cual un modelo dice "grave". Se elige con la validación, no con la prueba.

**Unidad de análisis.** Lo que representa cada fila de la base. En el proyecto, cada fila es un siniestro.

**Urbana y rural.** Zona en la que ocurre el siniestro, según el registro de CONASET.

**UTM.** Sistema de proyección que representa la superficie terrestre en un plano donde las distancias se miden en metros. En el proyecto se usa UTM zona 19 Sur (EPSG:32719); ver «proyección UTM».

**Variable objetivo.** Lo que el modelo intenta predecir. En el proyecto, `grave`.

**Varianza.** Medida de cuánto se alejan los valores de su promedio, elevada al cuadrado. Una variable escalada tiene varianza 1. Una columna de 0 y 1 en la que una fracción p de los casos vale 1 tiene varianza p(1 − p), que nunca supera 0,25.

**Vía (way).** En OSM, un tramo de calle representado como una línea de puntos. Tiene etiquetas que describen su tipo y sus características.

**Vista.** Copia de la base con las columnas y transformaciones que necesita una técnica. El proyecto tiene tres: clasificación, agrupamiento y transacciones.
