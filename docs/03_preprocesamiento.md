# 03. Preprocesamiento por técnica

Este documento explica el notebook [`03_preprocesamiento.ipynb`](../notebooks/03_preprocesamiento.ipynb) paso a paso, en el mismo orden de sus celdas. Preprocesar significa dejar los datos en la forma que necesita cada técnica antes de usarla. Este notebook no entrena modelos: prepara la materia prima y deja escrito qué se hará en la etapa 2.

Cada paso tiene tres partes: qué hicimos, por qué y qué cambiaría si no lo hubiéramos hecho. Esta versión incluye las mejoras que salieron de la revisión externa. Al final hay una sección que explica las sugerencias que no se aplicaron y por qué.

## Antes de empezar

El notebook crea **tres vistas**, una por técnica. Una vista es una copia de la base con solo las columnas que esa técnica necesita, ya transformadas. La definición de cada columna de la base y de las vistas está en [`diccionario_datos.md`](diccionario_datos.md).

| Vista | Técnica | Qué contiene |
|---|---|---|
| `vista_clasificacion.csv` | clasificación (etapa 2) | variable objetivo, partición y 23 predictores limpios, en cuatro grupos (`base`, `parte`, `conductor` y `osm`) |
| `vista_clustering.csv` | agrupamiento (etapa 3) | variables de k-means (hora, distancias escaladas, fin de semana e indicadoras) y coordenadas en metros para DBSCAN |
| `transacciones_reglas.csv` | reglas de asociación (etapa 4) | ítems del tipo `atributo=valor`, incluido `grave=1` o `grave=0` |

Las tres vistas tienen los mismos 6.129 siniestros de 2020 a 2024. Cambia la forma en que cada técnica los representa.

---

## Paso 1. Cargar la base integrada

**Qué hicimos.** Leímos `base_integrada.csv` con sus 6.129 siniestros y 40 columnas. La columna nueva respecto de la versión anterior es `simetria_vehicular`, que se explica en el paso 5 de [`01_fuentes_e_integracion`](01_fuentes_e_integracion.md). Miramos la partición temporal, que no se modifica: 3.490 siniestros de entrenamiento, 1.227 de validación y 1.412 de prueba.

La proporción de graves por partición es 11,77 % en entrenamiento (577 de 4.903) y 11,75 % en prueba (144 de 1.226).

**Por qué.** Antes de transformar algo conviene saber qué hay y cómo están repartidos los graves entre las particiones, porque la validación y la prueba no se tocan.

**Qué cambia si no lo hiciéramos.** Si no miráramos la partición, no sabríamos si la proporción de graves cambia entre años, y esa diferencia afecta cómo se comparan los modelos.

---

## Paso 2. Control de fuga: lista explícita de columnas excluidas

**Qué hicimos.** Definimos a mano qué columnas nunca serán predictores. Se excluyen tres tipos de columnas:

1. Los **conteos de víctimas** (`fallecidos`, `graves` y `total_lesionados`), que son los que definen `grave`.
2. Los **identificadores y columnas de control**: `id_siniestro`, `anio`, `fecha`, `osm_way_id`, `tiene_personas` y `particion`.
3. La propia variable objetivo, `grave`.

Además, hay 12 columnas que ni siquiera se cargaron desde los archivos crudos. Son las lesiones de cada persona (`MENOS_GRAV`, `LEVES`, `Fallecidos`, `Lesionados_total`, `Graves (persona)`, `Menos_Graves`, `Leves`, `Pres_falle`), la columna `Siniestro`, el conteo de personas o pasajeros por siniestro, la calle y la dirección exacta.

Con esto quedan 30 columnas candidatas a predictor, de las 40 de la base (40 menos las 10 excluidas). Entre ellas está `simetria_vehicular`, que es nueva. Se conoce después del hecho, pero no revela el resultado: describe cuántos conductores y de qué tipo de vehículo participaron, no cuántas personas resultaron heridas.

**Por qué.** Una columna que ya contiene el resultado hace que el modelo "acierte" sin aprender nada. Aplicamos dos niveles de defensa. El primero es no cargar la columna desde el inicio, para que nunca entre a la base. El segundo es excluirla de los predictores si ya está en la base. El conteo de personas por siniestro se dejó fuera de la carga porque delata el resultado, por el sesgo de registro que describimos en `01_integracion`. La calle y la dirección exacta se excluyen por privacidad.

**Qué cambia si no lo hiciéramos.** Un modelo que recibe el conteo de víctimas tendría una exactitud muy alta, pero esa exactitud no serviría para predecir nada nuevo.

---

## Paso 3. Nulos: diagnóstico

**Qué hicimos.** Medimos el porcentaje de nulos de cada columna candidata y comprobamos si faltar un dato se asocia con la gravedad. Los nulos más altos son los de OSM: iluminación (`lit`) 65,9 %, velocidad máxima (`maxspeed`) 37,5 % y sentido único (`oneway`) 24,9 %. En el conductor, la edad (`edad_conductor`) tiene 11,3 % de nulos, y el sexo y el vehículo tienen 1,0 %.

Comparamos también la proporción de graves con y sin el dato:

- Sin conductor registrado: 6,5 % de graves (62 siniestros). Con conductor: 11,8 %.
- Con velocidad máxima vacía: 13,2 % de graves. Con dato: 10,9 %.
- Con iluminación vacía: 13,3 % de graves. Con dato: 8,9 %.

**Por qué.** Cada nulo significa algo distinto, y el tratamiento depende de eso. En OSM, un nulo quiere decir "la vía no tiene esa etiqueta". En el conductor, quiere decir "no hay conductor registrado" o "edad 999". Por eso no imputamos por moda: imputar por moda inventaría una vía con velocidad o iluminación conocidas.

Faltar un dato sí se asocia con la gravedad. Lo más probable es que las rutas rurales estén menos etiquetadas en OSM, y las rurales tienen más graves. Por eso el nulo se conserva como categoría y no se rellena. Los 62 siniestros sin conductor no permiten separar una diferencia de la casualidad (6,5 % frente a 11,8 %, con tan pocos casos), así que `con_conductor` queda como variable que hay que vigilar.

**Qué cambia si no lo hiciéramos.** Si rellenáramos todos los nulos con un valor típico, borraríamos la señal de que el dato falta. Si los descartáramos, perderíamos una parte grande de las vías rurales, que son justamente donde hay más graves.

---

## Paso 4. Nulos de OSM: categoría explícita "desconocido"

**Qué hicimos.** Los atributos de OSM sin etiqueta pasan a la categoría "desconocido". La velocidad máxima y las pistas se agrupan en pocas clases. Además, los siniestros con la vía a más de 50 metros (baja confianza) pasan sus atributos de vía a "desconocido". Son 14 siniestros.

De OSM conservamos cinco variables: `clase_via`, `maxspeed_cat`, `lanes_cat`, `dist_colegio_m` y `dist_salud_m`. Las variables de iluminación, sentido único y pavimento quedan fuera de las vistas.

Los resultados por categoría son estos:

- Clase de vía: secundaria 2.513, local 1.939, troncal 1.501, servicio 140, camino rural 22 y desconocido 14.
- Velocidad máxima: 40-50 km/h en 3.191 siniestros, desconocido en 2.302 (37,6 %), 30 o menos en 236, 60-70 en 192 y 80 o más en 208.
- Pistas: 2 pistas en 4.745, 3 o más en 687, 1 pista en 438 y desconocido en 259.

En `02_eda` la cifra de velocidad sin dato es 2.296, antes de marcar las 14 vías lejanas. La diferencia de 6 corresponde a siniestros de baja confianza que tenían velocidad registrada y que ahora pasan a "desconocido".

**Por qué.** Que una vía no tenga una etiqueta no significa que no tenga esa característica. Por eso "desconocido" es la categoría honesta. Si la vía asignada está lejos, sus atributos probablemente no son los del siniestro, así que también se marcan como desconocidos.

Iluminación, sentido único y pavimento se dejan fuera porque tienen demasiados nulos o casi todas las vías son pavimentadas. En ambos casos, una variable sin variación no ayuda a predecir.

**Qué cambia si no lo hiciéramos.** Si los nulos se quedaran como valores vacíos, algunos algoritmos no podrían usar la base. Si se rellenaran con un valor típico, el modelo aprendería una velocidad que nadie registró.

---

## Paso 5. Edad y sexo del conductor

**Qué hicimos.** Para los clasificadores, la edad vacía se rellena con la mediana de la edad en el conjunto de entrenamiento, que es 37 años. Esa mediana se calculó solo con el entrenamiento. Además creamos una bandera llamada `edad_desconocida`, que vale 1 cuando la edad no era real. Para las reglas de asociación, la edad se agrupa en tramos: menores de 25, de 25 a 44, de 45 a 64 y de 65 o más. Los vacíos forman el tramo "desconocida".

El resultado es que la edad queda desconocida en 690 siniestros (11,3 %). De ellos, 62 no tienen conductor y 628 tienen edad 999 o vacía. En los tramos hay 2.933 entre 25 y 44 años, 1.431 entre 45 y 64, 714 menores de 25 y 361 de 65 o más. El sexo del conductor es masculino en 4.942 casos, femenino en 1.125 y desconocido en 62.

Ojo con las cifras de edad vacía. En `01_integracion` el número 628 se cuenta sobre los 6.067 siniestros con conductor que están en la base. Aquí, sobre los 6.129 siniestros, la cifra sube a 690 porque se suman los 62 sin conductor. Versiones anteriores de la documentación citaban 646: esa cifra contaba también accidentes que no están en la base.

**Por qué.** La mediana es menos sensible a valores extremos que el promedio, y además es un valor que se puede estimar sin inventar casos. Se calcula solo con entrenamiento porque, si usáramos también 2023 y 2024, el modelo estaría mirando el futuro. Ese problema se llama **fuga leve**: la información de la prueba influye en cómo se construyen las variables. La bandera permite que el modelo distinga la edad real de la edad rellenada. Los desconocidos no se mezclan con ningún tramo real.

**Qué cambia si no lo hiciéramos.** Si rellenáramos con la mediana de todo el conjunto, la prueba influiría en el valor usado para entrenar. Sin la bandera, el modelo trataría una edad inventada como si fuera una edad observada.

---

## Paso 6. Agrupar categorías raras y familias de vehículos

**Qué hicimos.** Las categorías que no llegan al 1 % de los siniestros de entrenamiento se juntan en una categoría general. Eso ocurre con el tipo de siniestro (que pasa a "OTRO TIPO"), la causa ("OTRAS CAUSAS") y la ubicación ("OTRA"). Las comunas Putre y General Lagos, que pertenecen a la provincia de Parinacota, se agrupan en una sola. Las frecuencias se calculan solo con el entrenamiento.

El número de categorías bajó así: comuna de 4 a 3, causa de 16 a 9, tipo de siniestro de 7 a 5 y ubicación de 23 a 9.

El vehículo del conductor **no** usa el umbral del 1 %. Pasa de 12 categorías a 5 familias:

| Familia | Vehículos que incluye | Siniestros | % del entrenamiento |
|---|---|---|---|
| `liviano` | automóvil, camioneta, jeep, furgón | 5.115 | 83,72 |
| `pesado` | camión, bus/taxibus, minibús | 556 | 9,12 |
| `dos_ruedas` | motocicleta, bicicleta, patín motorizado | 277 | 4,28 |
| `fuga_u_otro` | dado a la fuga, otros | 119 | 1,86 |
| `sin_conductor` | ninguno | 62 | 1,02 |

Las demás categorías de vehículo no se perdieron: cada una pasa a la familia que le corresponde. La familia más pequeña, `fuga_u_otro`, tiene 1,86 % del entrenamiento y supera el umbral. Crece desde 2023, porque desde ese año se registra mucho más la fuga.

`simetria_vehicular` tampoco se agrupa. Sus clases se definieron en `01_integracion`, y aquí solo se comprueba que cada una supere el 1 % del entrenamiento. Las cinco superan ese umbral, desde 1,02 % en `sin_conductor` hasta 48,66 % en `multiple_livianos`.

**Por qué.** Un corte por frecuencia reúne vehículos de naturaleza distinta en un mismo grupo. Por ejemplo, un patín motorizado, un minibús y un vehículo dado a la fuga podrían quedar en la misma bolsa "otro", y ese grupo no se podría interpretar. Las familias tienen perfiles de riesgo distintos, y la diferencia se ve de inmediato: con conductor en dos ruedas, 28,2 % de los siniestros son graves; con conductor liviano, 10,7 % (cifras de `02_eda`). Un solo grupo que mezcle motos con automóviles esconde esa diferencia.

El umbral de 1 % sí se mantiene para tipo, causa y ubicación. Una categoría con unos pocos casos no permite estimar ningún patrón. En clasificación añade columnas casi vacías que favorecen el sobreajuste. En reglas produce ítems cuyo soporte no alcanza el mínimo, y en clustering genera indicadoras casi vacías. Las frecuencias se calculan solo con el entrenamiento, para que la prueba no influya en cómo se construyen las variables.

**Qué cambia si no lo hiciéramos.** Con un corte por frecuencia, las motocicletas se mezclarían con vehículos de perfil distinto y el modelo no podría distinguir el riesgo de un conductor en dos ruedas. Sin el criterio de familias, la variable `vehiculo_grupo` tendría una categoría "otro" difícil de explicar.

---

## Paso 7. Discretizar distancias, franja horaria y fin de semana

**Qué hicimos.** Cortamos las distancias en tramos. La distancia al colegio se divide en menos de 100 metros, de 100 a 300 y más de 300. La distancia al centro de salud tiene cortes propios: 500 metros o menos, de 500 a 1.500, de 1,5 a 5 kilómetros y más de 5 kilómetros. La distancia a la vía se divide en 10 metros o menos, de 10 a 50 y más de 50. La hora se agrupa en cuatro franjas: madrugada, mañana, tarde y noche. También creamos una columna que marca si el día es fin de semana.

Los resultados son estos. Distancia al colegio: 770 siniestros a menos de 100 metros, 3.012 entre 100 y 300 metros y 2.347 a más de 300. Distancia al centro de salud:

| Tramo | Siniestros | % del total | % grave |
|---|---|---|---|
| 500 m o menos | 1.930 | 31,5 | 10,1 |
| 500 a 1.500 m | 2.683 | 43,8 | 10,4 |
| 1,5 a 5 km | 710 | 11,6 | 14,1 |
| más de 5 km | 806 | 13,2 | 18,4 |

Distancia a la vía: 5.606 a 10 metros o menos, 509 entre 10 y 50 y 14 a más de 50. Franjas horarias: tarde 2.315, mañana 1.749, noche 1.063 y madrugada 1.002.

**Por qué.** Las distancias tienen una cola muy larga, con valores de decenas de kilómetros en zona rural. Las reglas de asociación necesitan categorías, no números continuos.

Los cortes de 100 y 300 metros sirven para el colegio, porque separan "al lado", "cerca" y "lejos". Para los centros de salud no sirven. OSM mapea pocos centros, así que casi todos los siniestros quedan lejos de alguno. Con los cortes del colegio, 5.072 siniestros (82,8 %) caían en "más de 300 metros", y la variable no separaba nada. Con cortes de 500 metros, 1,5 km y 5 km, cada tramo reúne entre 11,6 % y 43,8 % de los casos, y el porcentaje de graves sube con la distancia. Esa subida se confunde con la zona: los siniestros a más de 5 km son casi todos rurales (98,4 %, cifra de `02_eda`).

**Qué cambia si no lo hiciéramos.** Sin discretizar, las reglas de asociación no tendrían ítems con sentido, porque una distancia en metros casi nunca se repite exactamente igual entre dos siniestros. Con cortes que no sirven para los centros de salud, la regla sobre distancia tendría un ítem que casi siempre dice lo mismo.

---

## Paso 8. Vista de clasificación y grupos de variables

**Qué hicimos.** Armamos `vista_clasificacion.csv` con 6.129 filas y 28 columnas, sin nulos. Tiene cinco columnas de control u objetivo (`id_siniestro`, `anio`, `particion`, `dist_via_cat` y `grave`) y 23 predictores. Los predictores están agrupados en cuatro conjuntos:

- **base:** 7 columnas de contexto: hora, mes, día de la semana, zona, comuna, si ocurre en ruta y si el año es de pandemia.
- **parte:** 5 columnas del parte policial: tipo, causa, ubicación y las marcas de bicicleta y motocicleta.
- **conductor:** 6 columnas: si hay conductor, su sexo, su edad, si la edad es desconocida, la familia de su vehículo y la simetría vehicular.
- **osm:** 5 columnas de la vía y de las distancias: clase de vía, velocidad máxima, pistas, distancia al colegio y distancia al centro de salud.

Respecto de la versión anterior (30 columnas, 25 predictores) hubo tres cambios:

- Se quitó `atropello`. Esa marca vale 1 en los 628 atropellos, y en todas esas filas coincide con `tipo_grupo = ATROPELLO`. Tenerla dos veces repite la misma información.
- Se quitaron `dist_colegio_cat` y `dist_salud_cat`. Son los mismos datos de `dist_colegio_m` y `dist_salud_m`, pero en tramos. Quedan las distancias en metros, y los tramos siguen en las transacciones.
- Se agregó `simetria_vehicular` al grupo conductor.

**Por qué.** Los conjuntos permiten comparar. La etapa 2 puede probar `base`, `base + conductor`, `base + osm` y `base + conductor + osm`, y cada uno con y sin el grupo `parte`. Así se mide cuánto aporta cada fuente y cuánto del desempeño depende de variables que se conocen después del hecho.

Una variable y su transformación directa, como una distancia en metros y su tramo, se llaman **colineales**: dicen lo mismo. En una regresión logística, dos columnas así reparten el peso entre sí y los coeficientes se vuelven difíciles de leer. En los árboles, la importancia se divide entre las dos. Por eso cada dato aparece una sola vez en esta vista.

Un **predictor endógeno** es una variable que puede depender del mismo resultado que se quiere predecir. El parte policial es posiblemente endógeno porque se anota después del hecho. Por eso se compara por separado.

`lat` y `lon` no son predictores. Un modelo podría memorizar ubicaciones concretas y no aprender patrones generales. El número de personas o pasajeros queda fuera por el sesgo de registro (paso 2). Del conductor solo entran sus atributos propios.

Las categóricas siguen como texto y las numéricas sin escalar. La codificación y el escalado dependen del modelo y deben ajustarse con el entrenamiento: se dejan para la etapa 2.

**Qué cambia si no lo hiciéramos.** Sin los conjuntos, no sabríamos si una mejora en el modelo viene de la información del conductor, de OSM o de variables del parte que se anotan después del choque. Si dejáramos `atropello` y `tipo_grupo` juntos, el modelo tendría dos columnas idénticas para el mismo hecho.

---

## Paso 9. Desbalance del objetivo (solo se planifica)

**Qué hicimos.** Contamos los graves y los no graves en cada partición, y calculamos el peso de clase que equilibraría el entrenamiento.

Por cada siniestro grave hay 7,5 no graves, tanto en entrenamiento como en prueba. El peso que equilibraría el entrenamiento es 7,50. Un modelo que dijera siempre "no grave" acertaría el 88,2 % en prueba sin detectar ningún grave.

El plan para la etapa 2 tiene cuatro puntos. Primero, comparar tres versiones: sin corregir, con `class_weight="balanced"` y con SMOTE. Segundo, aplicar SMOTE solo dentro del entrenamiento y, si hay validación cruzada, dentro de cada pliegue. Tercero, nunca remuestrear la validación ni la prueba. Cuarto, elegir el umbral (el punto de corte a partir del cual el modelo dice "grave") con la validación.

**Por qué.** Con una clase minoritaria, el clasificador puede acertar casi siempre diciendo "no grave". Por eso la exactitud no alcanza. Usaremos PR-AUC, el recall (de los graves reales, qué fracción detecta el modelo) y el F1 (un resumen que combina precisión y recall).

Los términos de la etapa 2 están explicados en el [glosario](glosario.md): `class_weight` pondera más los errores sobre la clase rara, y SMOTE crea casos nuevos de esa clase mezclando casos parecidos.

**Qué cambia si no lo hiciéramos.** Si el umbral se eligiera mirando la prueba, el resultado final estaría optimizado para ella, y la prueba dejaría de ser una evaluación honesta.

---

## Paso 10. Vista de agrupamiento (clustering)

**Qué hicimos.** La vista de clustering tiene 30 columnas, y cada grupo cumple un papel distinto:

- **Columnas de k-means (23).** Son las que forman los grupos: `fin_semana`, cuatro variables escaladas (`hora_sin`, `hora_cos`, `dist_colegio_z` y `dist_salud_z`) y 18 indicadoras de 0 y 1. Las indicadoras son 5 de tipo de siniestro, 2 de zona, 6 de clase de vía y 5 de velocidad máxima.
- **Coordenadas en metros para DBSCAN (2).** `x_utm_m` e `y_utm_m`, en la proyección UTM zona 19 Sur, sin escalar.
- **Referencia para mapas (2).** `lat` y `lon`. No forman grupos.
- **Control y perfilado (3).** `id_siniestro`, `particion` y `grave`. Sirven para describir los grupos después, nunca para formarlos.

Las variables escaladas pasan por `StandardScaler`, que deja cada una con media 0 y desviación 1. El escalador se ajusta solo con el entrenamiento y luego se aplica a la prueba con `transform`. Así la estabilidad de los grupos se puede medir en siniestros que no influyeron en la vista.

La hora entra como seno y coseno, y ambas columnas se dividen por raíz de 2. Esa división se explica en la sección de por qué.

**Por qué.** Cada decisión tiene una razón.

*La hora.* Como número del 0 al 23, la medianoche (0 h) y las 23 h quedarían en extremos opuestos, aunque en la vida real están a una hora de distancia. Con seno y coseno quedan cerca. La división por raíz de 2 se entiende con varianzas. Un seno o un coseno escalado tiene varianza 1, así que el par suma 2, el doble de lo que pesa una distancia. Al dividir cada uno por √2, su varianza baja a 0,5 y el par suma 1, igual que una distancia. La hora pesa así lo mismo que una variable de distancia, y no cuenta el doble.

*Las distancias.* Se transforman con `log1p`, que comprime la cola larga (los valores de decenas de kilómetros) y acepta el cero. Después se escalan.

*Las coordenadas.* Las latitudes y longitudes escaladas llegan a |z| = 10,6 en latitud y 7,1 en longitud. Un siniestro rural, lejos de la ciudad, tiene valores extremos. Si esas coordenadas entraran a k-means, los grupos se formarían sobre todo según la ubicación geográfica y no según el tipo de siniestro. Por eso se sacaron de k-means. Para los métodos de densidad (DBSCAN o HDBSCAN) se usan las coordenadas en metros. Un radio de 500 m se escribe directamente como 500 en `x_utm_m` e `y_utm_m`. En grados, en cambio, 0,01 de latitud o de longitud equivalen a cerca de 1 km en Arica, y el radio cambiaría según la dirección.

*El escalado con entrenamiento.* Es la misma regla que se usa en las medianas y las categorías raras. Con el escalador ajustado en el entrenamiento, la media de la distancia al colegio en la prueba queda en -0,01 y su desviación en 0,99. Es lo esperado: las dos partes vienen del mismo período.

*La varianza y el peso de cada columna.* La varianza mide cuánto se alejan los valores de su promedio. Una variable escalada tiene varianza cercana a 1, y el seno y el coseno tienen 0,5. Una indicadora de 0 y 1 tiene varianza p(1 − p), donde p es la fracción de casos con valor 1. Si un tipo reúne el 10 % de los casos, su varianza es 0,10 × 0,90 = 0,09. Como p(1 − p) nunca supera 0,25 (cuando p vale 0,5), cada indicadora pesa menos que una numérica. La varianza total de las 23 columnas de k-means es 5,41. Las cuatro numéricas aportan 2,99 (55,2 %) y las 19 indicadoras (`fin_semana` y las 18 de categorías) aportan 2,42 (44,8 %). Por variable, las numéricas pesan más. Por tipo, la distancia queda repartida casi por mitades entre numéricas e indicadoras. Esto corrige lo que decía la versión anterior, que afirmaba que las categóricas podían dominar. Para equilibrarlas más, la etapa 3 puede ponderar las columnas o usar la distancia de Gower.

`grave` y la partición se guardan sin escalar y solo sirven para perfilar los grupos, nunca para formarlos. Los atributos del conductor no se usan, porque faltan en parte de los siniestros y su registro está sesgado.

**Qué cambia si no lo hiciéramos.** Sin escalar, el algoritmo daría más peso a la variable con números más grandes. Si la hora entrara sin seno y coseno, la medianoche aparecería como un extremo. Si las coordenadas z entraran a k-means, los grupos reflejarían el mapa y no los tipos de siniestro. Si la hora no se dividiera por √2, pesaría el doble que una distancia sin que nadie lo decidiera.

---

## Paso 11. Transacciones para reglas de asociación

**Qué hicimos.** Cada siniestro se convierte en una **transacción**: una lista de ítems del tipo `atributo=valor`, separados por punto y coma. Un ítem es cada par atributo y valor. Usamos 14 atributos y el objetivo, así que cada transacción tiene 15 ítems fijos. Además se agregan dos ítems solo cuando valen 1: `motocicleta=1` y `bicicleta=1`. En total hay 76 ítems distintos.

Los espacios de los valores se cambian por guion bajo. Este es el primer siniestro de la tabla:

`franja=manana;dia=Viernes;zona=URBANA;tipo=VOLCADURA;causa=DISTRACCION_DEL_CONDUCTOR;ubicacion=TRAMO_DE_VIA_RECTA;clase_via=secundaria;maxspeed=40-50;dist_colegio=>300m;dist_salud=500-1500m;edad=<25;sexo=MASCULINO;vehiculo=dos_ruedas;simetria=un_conductor;motocicleta=1;grave=0`

De las 6.129 transacciones, 5.621 tienen 15 ítems, 506 tienen 16 y 2 tienen 17. Hay 269 siniestros con `motocicleta=1` y 241 con `bicicleta=1`. Dos de ellos tienen ambas, así que suman 508 siniestros con moto o bicicleta.

Los valores "desconocido" se conservan como ítems, de acuerdo con la decisión de no imputar.

Los cambios respecto de la versión anterior (72 ítems distintos) son:

- `vehiculo` pasa de 8 valores a 5 familias (−3 ítems).
- `dist_salud` pasa de 3 tramos a 4 (+1).
- Se agrega `simetria` con 5 valores (+5).
- Se agregan `motocicleta=1` y `bicicleta=1` (+2).

**Por qué.** Las reglas de asociación trabajan con ítems categóricos, así que los datos se transforman en listas de ítems. Así la etapa 4 puede buscar reglas que terminen en `grave=1`. Una regla se lee como "si ocurre X, entonces Y". Para cada regla se miden tres cosas. El **soporte** es la fracción de siniestros que cumple el patrón completo. La **confianza** es la fracción de siniestros que cumple el lado izquierdo y también el derecho. El **lift** compara la confianza con la frecuencia normal de la consecuencia: un lift mayor que 1 indica que el patrón se asocia con más graves que el promedio.

*Las banderas de moto y bicicleta.* `vehiculo` describe al conductor principal, que se elige por el menor `ObjectId`. Si ese conductor va en un automóvil y el choque involucró una motocicleta, `vehiculo` dice `liviano` y nada más. La bandera `motocicleta=1` guarda que había una moto. De los 508 siniestros con moto o bicicleta, 247 (48,6 %) tienen como conductor principal a alguien de otra familia, y ninguno queda sin conductor. Sin la bandera, esos 247 siniestros no mostrarían la presencia de la moto o de la bicicleta. Solo se agrega el ítem `=1`, porque un ítem `=0` estaría en casi todas las transacciones y no aportaría nada a las reglas.

*Lo que no se agregó.* `en_ruta` no se incluye porque coincide con la zona rural en 98,6 % de los siniestros, y la zona ya es un ítem. `lit` no se incluye porque casi no tiene valores `no` (3 siniestros, de 2 vías): mide qué vías están mapeadas en OSM y no cuáles tienen luz.

Si una regla produce solo afirmaciones sobre datos faltantes, la etapa 4 puede quitar esos ítems del antecedente. Cada transacción conserva además su partición, para poder separar entrenamiento y evaluación al extraer las reglas.

**Qué cambia si no lo hiciéramos.** Sin esta forma, las reglas de asociación no pueden aplicarse a la base. Sin las banderas de moto y bicicleta, las reglas no verían los 247 siniestros en que participa un vulnerable detrás de un conductor de otra familia. Si quitáramos los desconocidos desde el principio, perderíamos la posibilidad de detectar que la falta de un dato se asocia con la gravedad.

---

## Paso 12. Roles de las columnas de cada vista

**Qué hicimos.** Asignamos a cada columna un rol:

- **control:** identificadores, año, partición, distancia a la vía y número de ítems.
- **objetivo:** `grave` en la vista de clasificación.
- **predictor:** las 23 columnas de la vista de clasificación.
- **agrupamiento (k-means):** las 23 columnas que forman los grupos del clustering.
- **agrupamiento (DBSCAN):** `x_utm_m` e `y_utm_m`, las coordenadas en metros.
- **referencia (mapas):** `lat` y `lon`.
- **perfilado:** `grave` en la vista de agrupamiento, solo para describir los grupos.
- **transacción:** la columna de ítems.

Los roles ya están en constantes del notebook (`GRUPO_BASE`, `GRUPO_PARTE`, `GRUPO_CONDUCTOR`, `GRUPO_OSM`, `COLUMNAS_KMEANS`, `COLUMNAS_DBSCAN` y otras), y las reunimos por vista. Con una **aserción** comprobamos que cada vista tiene exactamente las columnas con rol y ninguna otra. En total hay 23 predictores, 23 columnas de k-means, 2 de DBSCAN, 9 de control, 2 de referencia para mapas, 1 objetivo, 1 de perfilado y 1 de transacción. La definición de cada columna está en [`diccionario_datos.md`](diccionario_datos.md).

**Por qué.** El rol deja explícito qué columnas pueden entrar a un modelo y cuáles no. Es la referencia para la etapa 2.

**Qué cambia si no lo hiciéramos.** Sin roles ni aserción, nadie podría revisar con facilidad que `grave` aparece como objetivo y no como predictor, ni que `lat` y `lon` son solo para mapas, y una columna con fuga podría quedar en una vista sin que el código lo note.

---

## Paso 13. Verificación final

**Qué hicimos.** Volvimos a leer los tres archivos desde el disco. Comprobamos que ninguno contiene columnas de resultado ni identificadores prohibidos. Mostramos filas, columnas y nulos de cada vista:

| Vista | Filas | Columnas | Nulos |
|---|---|---|---|
| `vista_clasificacion` | 6.129 | 28 | 0 |
| `vista_clustering` | 6.129 | 30 | 0 |
| `transacciones_reglas` | 6.129 | 4 | 0 |

Las filas por partición son 4.903 de entrenamiento y 1.226 de prueba. La tasa de graves es 11,77 % y 11,75 %, respectivamente.

El resumen que deja el notebook para la etapa 2 es este:

- Tres vistas de 6.129 siniestros cada una.
- Partición temporal sin cambios. La mediana de edad y el escalador del clustering se calcularon solo con entrenamiento.
- Fuga controlada: 10 columnas excluidas de los predictores y 12 variables que nunca se cargaron. Releyendo los archivos, se comprobó que ninguna vista contiene conteos de víctimas, fecha, `osm_way_id` ni `tiene_personas`.
- Conjuntos para la etapa 2: `base`, `base + conductor`, `base + osm` y `base + conductor + osm`, cada uno con y sin el grupo `parte`.
- Desbalance: 11,89 % de graves en entrenamiento. En la etapa 2 se comparan `class_weight` y SMOTE, aplicados solo dentro del entrenamiento, y no remuestrear nunca validación ni prueba.
- Para revisar: el efecto de `con_conductor` (solo 62 siniestros sin conductor), el cambio en el registro de la fuga desde 2023 (familia `fuga_u_otro`, 1,86 % del entrenamiento) y el peso de las indicadoras en el clustering (44,8 % de la varianza total).

**Por qué.** Esta verificación prueba que lo que quedó guardado es lo que describimos. Vuelve a leer los archivos desde el disco en lugar de confiar en las variables que quedaron en memoria, y busca cualquier columna con fuga.

**Qué cambia si no lo hiciéramos.** Una columna con fuga podría colarse por un error de última hora, y nadie lo notaría sin esta comprobación.

---

## Sugerencias revisadas y descartadas

Una revisión externa propuso varios cambios. Cada uno se evaluó con los datos. Los que tenían sentido se aplicaron, y los que se describen aquí no se aplicaron, por los motivos que siguen.

- **Una clase propia para las vías sin clasificar (`highway=unclassified`).** Hay 156 siniestros en ese tipo de vía: 138 urbanos y 18 rurales, con 11,5 % de graves. En Arica estas vías funcionan como calles locales. Con 156 casos, una clase aparte no alcanza para estimar nada, así que se mantienen en `local`.
- **Recuperar la iluminación y mapear valores como `24/7`, `automatic` o `-1`.** Esos valores no existen en el mapa que usamos. La iluminación (`lit`) solo trae `yes` y `no`, y el sentido único (`oneway`) solo `yes`, `no` y un caso `alternating`. No hay nada que recuperar. Además, `lit` casi no tiene `no`, así que mide qué vías están mapeadas y no cuáles tienen luz.
- **Tratar los empates al buscar la vía más cercana en las esquinas.** Si dos vías quedan a la misma distancia, el índice devuelve siempre la misma. Es un criterio fijo y reproducible, y el efecto sobre el análisis es despreciable. Se mantiene.
- **Una clase propia para la fuga dentro de la simetría vehicular.** Son los siniestros con dos o más conductores, uno de ellos dado a la fuga. En el entrenamiento son 76 (1,55 %), pero casi todos son de 2023 y 2024, cuando cambió la forma de registrar la fuga. Una clase así mediría ese cambio y no un tipo de siniestro. Esos siniestros quedan en las clases de varios conductores, porque la clase se decide por los demás vehículos.
- **Usar `en_ruta` o `lit` como ítems de las reglas.** Ya se explicó en el paso 11: `en_ruta` repite la zona y `lit` mide la cobertura del mapa.

Quedan para la etapa 3 dos decisiones abiertas: ponderar las columnas del clustering o usar la distancia de Gower, y elegir entre DBSCAN y HDBSCAN con las coordenadas en metros.

---

Documento anterior: [`02_exploracion.md`](02_exploracion.md). Para el resumen general, ver [`explicacion.md`](explicacion.md). Para las palabras que aparecen aquí, ver el [glosario](glosario.md).
