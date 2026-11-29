# 01. Fuentes e integración

Este documento explica el notebook [`01_integracion.ipynb`](../notebooks/01_integracion.ipynb) paso a paso, en el mismo orden de sus celdas. Cada paso tiene tres partes: qué hicimos, por qué lo hicimos y qué cambiaría si no lo hubiéramos hecho. Las cifras son las que salen al ejecutar el notebook.

## Antes de empezar

**Un notebook** es un cuaderno donde se mezclan texto y código. Se ejecuta de arriba abajo, y cada celda de código usa lo que dejaron las celdas anteriores.

**Un siniestro** es un choque de tránsito registrado por Carabineros. En nuestra tabla principal, cada siniestro ocupa una fila. Esa decisión tiene nombre: la *unidad de análisis* es el choque, no cada persona que se vio involucrada.

Trabajamos con tres fuentes que contienen cosas distintas:

- **Siniestros (CONASET):** el registro del hecho. Dice cuándo y dónde ocurrió, qué tipo de choque fue y si hubo muertos o heridos.
- **Personas y vehículos (CONASET):** una fila por cada persona o vehículo involucrado. Trae el rol (conductor, pasajero o peatón), el sexo, la edad y el tipo de vehículo.
- **OpenStreetMap (OSM):** un mapa libre que cualquier persona puede editar. Tiene calles, colegios y centros de salud.

Los datos de CONASET vienen de los partes que llena Carabineros. Un archivo **crudo** es una descarga tal como la entrega la fuente. Un archivo **procesado** es el que generan los notebooks a partir de los crudos. Los crudos no se editan a mano.

---

## Paso 1. Cargar los siniestros de Arica y comprobar la llave

**Qué hicimos.** Leímos el archivo de siniestros de la región, que tiene 7.673 filas con datos de 2020 a 2025. Cambiamos el nombre de dos columnas: `AÑO` pasó a llamarse `anio` e `ID` pasó a llamarse `id_siniestro`. Después comprobamos que ninguna pareja de año e ID se repite, y no hubo repeticiones. Por año quedaron 896 siniestros en 2020, 1.247 en 2021, 1.347 en 2022, 1.227 en 2023, 1.412 en 2024 y 1.544 en 2025. Entre 2020 y 2024 suman 6.129.

**Por qué.** Para unir los siniestros con las personas usamos una **llave**: un par de columnas que indica qué filas pertenecen juntas. Es parecido a un número de trámite: el número solo puede repetirse en otro año, así que hay que sumar el año. En nuestro caso la llave es `AÑO + ID` en siniestros y `Año + Idaccidente` en personas. El ID solo no basta, porque 2025 usa otro rango de números.

Antes de unir revisamos que la llave sea única en la tabla de siniestros. Así la relación queda como **N:1** (muchos a uno): varias personas pertenecen a un mismo siniestro, pero cada persona pertenece a un solo siniestro. Los especialistas también lo llaman relación de muchos a uno. Además, en el archivo de personas la columna del año se llama `Año` y en siniestros `AÑO`. Renombrarlas antes de unir evita que el cruce falle sin avisar.

**Qué cambia si no lo hiciéramos.** Si la llave tuviera repeticiones, cada unión copiaría un mismo siniestro varias veces y los conteos quedarían inflados. Si no renombráramos la columna del año, la unión no encontraría las coincidencias.

---

## Paso 2. Variables de tiempo y lugar

**Qué hicimos.** Seleccionamos el día de la semana, la hora aproximada (un número de 0 a 23), la comuna, la zona (urbana o rural) y las coordenadas. A partir de la fecha creamos cuatro columnas:

- `fecha`, en formato AAAA-MM-DD.
- `mes`.
- `periodo_covid`, que vale 1 para 2020 y 2021.
- `particion`, que indica a qué parte del tiempo pertenece cada siniestro.

Los 1.544 siniestros de 2025 van en un grupo aparte. No hubo coordenadas vacías, y el año de la fecha coincidió con la columna `AÑO` en todas las filas. La calle y la dirección exacta no pasaron a la base.

**Por qué.** La fecha de CONASET viene en milisegundos desde el 1 de enero de 1970, a medianoche en tiempo universal (UTC). Ese detalle importa. Si la convirtiéramos a la hora de Santiago, la medianoche UTC caería en la tarde del día anterior y el día quedaría corrido. Por eso no la convertimos.

Cuando ya está calculada `grave`, se asigna la **partición**. Separamos al azar el 20 % de los siniestros como prueba (1.226 siniestros, 144 graves) y dejamos el 80 % para entrenar (4.903, 577 graves). El azar está **estratificado** por año y gravedad: cada año aporta el 80 % de sus siniestros al entrenamiento, y las dos partes tienen 11,8 % de graves. Es como sacar las preguntas del examen final de todo el semestre, sin mostrárselas antes al estudiante. La validación no es un año fijo: en la etapa 2 se hace con validación cruzada dentro del entrenamiento.

Al principio separábamos por años (entrenamiento 2020-2022, validación 2023 y prueba 2024). El profesor sugirió mezclar los años, y al revisarlo vimos dos problemas de la separación por años: `periodo_covid` valía 0 en toda la validación y la prueba, así que su efecto no se podía evaluar, y la proporción de graves cambiaba de 11,9 % a 13,3 % y 10,1 %. Como el estudio describe asociaciones y no pronostica, conviene que las partes representen el mismo período. Lo que la separación por años sí mostraba, si el modelo funciona en un año nuevo, se revisa en la etapa 2 con una prueba aparte: entrenar con 2020-2023 y probar con 2024.

La columna `periodo_covid` marca 2020 y 2021, años con restricciones de movilidad. Así el modelo no atribuye a otros factores lo que se debe a esas restricciones. La calle y la dirección exacta no aportan al análisis y no queremos publicar direcciones, por eso no se guardan.

**Qué cambia si no lo hiciéramos.** Sin la partición por años, la prueba dejaría de ser un examen con preguntas nuevas. Sin `periodo_covid`, el efecto de la baja movilidad de 2020 podría mezclarse con el de otros factores.

---

## Paso 3. Variables del parte policial y la variable objetivo

**Qué hicimos.** Agregamos el tipo de siniestro (la clasificación oficial de CONASET, como colisión, choque o atropello), la causa, la ubicación de la vía, si el hecho ocurre en una ruta, y las marcas de atropello, bicicleta y motocicleta. Cuando la ubicación trae varias opciones separadas por punto y coma (algo que ocurre en 2025), tomamos la primera. También cambiamos la Ñ por N para que el texto quede uniforme. La marca de ruta (`en_ruta`) trata como vacía también una ruta que solo tiene espacios. Hoy esta protección no cambia ningún valor, pero evita un error en descargas futuras.

Luego creamos la **variable objetivo** `grave`. Vale 1 si hubo al menos un fallecido o al menos un lesionado grave, y 0 en otro caso. Las columnas con el conteo de víctimas (fallecidos, graves y total de lesionados) se guardaron solo para calcular `grave` y para describir los datos.

El resultado es una tabla de 7.673 filas y 23 columnas, sin nulos. La proporción de siniestros graves por año fue 11,5 % en 2020, 10,9 % en 2021, 13,1 % en 2022, 13,3 % en 2023, 10,1 % en 2024 y 9,7 % en 2025.

**Por qué.** El parte policial es el formulario que se completa después del choque. Lo que se anota, como el tipo de hecho o la causa, puede depender de lo que pasó, por ejemplo de si hubo víctimas. Por eso las marcamos como variables del grupo `parte` y las separamos. La etapa 2 compara modelos con y sin ellas.

Los conteos de víctimas no pueden ser predictores, porque definen la respuesta. Usarlos sería como predecir si un alumno aprobó el curso mirando su nota final: el modelo parecería muy bueno y no aprendería nada útil.

**Qué cambia si no lo hiciéramos.** Si el conteo de víctimas entrara como predictor, el modelo "acertaría" porque la respuesta ya estaría en los datos. Si no marcáramos las variables del parte, no podríamos saber cuánto aportan a la predicción por separado.

---

## Paso 4. Cargar las personas de Arica

**Qué hicimos.** Leímos del archivo nacional de personas solo las columnas que necesitamos: año, ID del accidente, `ObjectId`, región, rol, sexo, edad y categoría del vehículo. Después filtramos la región de Arica y Parinacota.

El archivo nacional tiene 770.414 filas. Las de Arica son 13.554, que corresponden a 6.340 accidentes distintos. Por rol hay 10.537 conductores, 2.132 pasajeros, 866 peatones y 19 filas sin rol. La edad vale 999 en 1.096 filas. En cuanto a vehículos, predominan los automóviles, con 8.290 filas.

**Por qué.** El archivo pesa 141 MB. Leer solo las columnas necesarias es más rápido y deja claro qué se usa.

No leímos las columnas de lesión de cada persona (`Fallecidos`, `Lesionados_total`, `Graves`, `Menos_Graves`, `Leves` y `Pres_falle`). Revelan el resultado del choque, así que no deben entrar a la base.

Hay que distinguir **filas** de **accidentes**. Una fila es una persona, y un mismo accidente puede tener varias. Por eso en esta tabla un accidente aparece muchas veces. El valor 999 en la edad es un código que significa "no informada", no una edad real.

**Qué cambia si no lo hiciéramos.** Si cargáramos las lesiones de cada persona, la base tendría la respuesta dentro. Si tomáramos el 999 como una edad real, cualquier promedio de edad quedaría distorsionado.

---

## Paso 5. Elegir un conductor por siniestro

**Qué hicimos.** Nos quedamos solo con las filas de conductor. Cuando un siniestro tiene varios conductores, elegimos el de menor `ObjectId`, que es un número interno de registro y equivale al primer registro del accidente en el archivo. Convertimos el 999 de la edad en un dato vacío (nulo).

Hay conductor registrado en 6.272 accidentes del archivo de personas. De ellos, 6.067 están también en la tabla de siniestros, y solo esos se usan en la base. Entre los 6.067, 3.850 (63,5 %) tienen dos o más conductores. Sobre los 6.129 siniestros de la base, que incluyen 62 sin conductor, el porcentaje es 62,8 %. La edad del conductor principal queda vacía en 628 de los 6.067 casos.

Ojo con las cifras de conductor. La versión anterior de este documento contaba 3.925 siniestros (62,6 %) y 646 casos vacíos sobre los 6.272 accidentes del archivo de personas, incluidos 205 que no están en la tabla de siniestros. Ahora el denominador es claro: los siniestros de la base. Por eso las cifras cambian a 3.850 de 6.067 y 628. `03_preprocesamiento` usa 628 y luego suma los 62 siniestros sin conductor para llegar a 690 con edad desconocida.

**Por qué.** Hay dos razones. La primera es el **sesgo de registro**. En los partes, los ilesos casi no se anotan, mientras que casi todos los pasajeros y peatones que aparecen están lesionados. Si contáramos pasajeros por siniestro, el número ya diría si hubo heridos. Los conductores se registran de forma más pareja, así que usamos solo ellos.

La segunda razón es que necesitamos una sola fila por siniestro. La regla de elegir el menor `ObjectId` es arbitraria, pero **determinista**: siempre da el mismo resultado al ejecutarla. Que el conductor elegido sea el primer registro no significa que sea el responsable del choque.

**Qué cambia si no lo hiciéramos.** Si usáramos todos los conductores, tendríamos más de una fila por siniestro y la unión los duplicaría. Si eligiéramos al azar sin fijar una semilla, cada ejecución daría resultados distintos.

**Simetría vehicular: una variable nueva.** El conductor principal deja fuera a los demás conductores. Para no perder ese contraste, la variable `simetria_vehicular` se calcula con todos los conductores del siniestro, nunca con pasajeros ni peatones. Cada siniestro recibe una de cinco clases, en este orden de prioridad:

- `multiple_con_vulnerable`: dos o más conductores, y alguno va en motocicleta, bicicleta o patín motorizado.
- `multiple_con_pesado`: dos o más conductores, sin vulnerables, y alguno va en camión, bus o minibús.
- `multiple_livianos`: el resto de los siniestros con dos o más conductores. Incluye los casos con un vehículo "dado a la fuga" o de categoría "otros".
- `un_conductor`: un solo conductor registrado.
- `sin_conductor`: ningún conductor registrado.

Algunos ejemplos. Un automóvil y un camión dan `multiple_con_pesado`. Un automóvil, un camión y una motocicleta dan `multiple_con_vulnerable`, porque la prioridad va primero a los vulnerables. Un automóvil y un vehículo dado a la fuga dan `multiple_livianos`, porque la clase se decide por los vehículos identificados. Un solo automóvil da `un_conductor`.

Las cifras de 2020 a 2024, sobre los 6.129 siniestros, son estas: 2.217 de un conductor (17,9 % graves), 452 con vulnerable (26,5 %), 396 con pesado (10,1 %), 3.002 solo livianos (5,3 %) y 62 sin conductor (6,5 %).

**Por qué.** Con solo el conductor principal, un choque entre un automóvil y una motocicleta podría registrarse como si fuera solo un automóvil. La simetría muestra que había un vulnerable involucrado, y la diferencia en gravedad entre 26,5 % y 5,3 % es grande. No se creó una clase propia para la fuga. En el entrenamiento hay 76 siniestros (1,55 %) con dos o más conductores y uno dado a la fuga, pero la fuga casi solo se registra desde 2023: el conductor principal figura como dado a la fuga en 12 siniestros de 2020-2022 y en 73 de 2023-2024. Una clase así mediría un cambio en la forma de registrar y no un tipo de siniestro.

**Qué cambia si no lo hiciéramos.** Sin la variable, el modelo no sabría si el conductor principal iba solo o acompañado de un vehículo vulnerable. Si contáramos vehículos sin distinguir familias, la diferencia entre los choques con moto y los de solo livianos se perdería.

---

## Paso 6. Unir con los siniestros y medir la calidad del cruce

**Qué hicimos.** Unimos el conductor principal con cada siniestro usando la llave, con una relación de uno a uno: cada siniestro recibe como máximo un conductor. Creamos dos columnas. `con_conductor` vale 1 si hay conductor registrado. `tiene_personas` vale 1 si el siniestro aparece en el archivo de personas.

Luego medimos el cruce por año. En 2020 a 2024, el 100 % de los siniestros tiene filas de personas. El porcentaje con conductor registrado fue 97,3 % en 2020, 98,6 % en 2021, 99,3 % en 2022, 99,7 % en 2023 y 99,4 % en 2024. En total, 62 siniestros de 2020 a 2024 no tienen conductor registrado, y el 99,0 % sí lo tiene. En 2025 no hay personas, como se esperaba. Además, 211 accidentes del archivo de personas no aparecen en la tabla de siniestros.

**Por qué.** Un cruce uno a uno debe ser exacto: cada siniestro se une con un conductor y ningún siniestro se repite. Por eso la unión incluye una comprobación (`validate="one_to_one"`) que se detiene si la relación no es la esperada.

Usamos una unión por la izquierda. Esto significa que se conservan todos los siniestros aunque no tengan personas. Los 62 siniestros sin conductor quedan con `con_conductor = 0` y sus columnas de conductor vacías. Los 211 accidentes que no están en siniestros se documentan, pero no se imputan. Imputar significa rellenar un dato faltante con un valor estimado. Aquí no sería correcto, porque esos accidentes no tienen fecha, lugar ni hora en nuestra base.

**Qué cambia si no lo hiciéramos.** Si la unión permitiera varios conductores por siniestro, los siniestros se duplicarían. Si descartáramos los siniestros sin conductor, eliminaríamos justo los casos que tienen otra gravedad: en `03_preprocesamiento` vemos que tienen 6,5 % de graves, frente a 11,8 % de los que sí tienen conductor.

---

## Paso 7. Cargar la foto de OpenStreetMap

**Qué hicimos.** Leímos el archivo de OSM más reciente, descargado el 13 de noviembre de 2026. Contiene 13.730 vías con la etiqueta `highway`, que dice qué tipo de calle es cada una. Dejamos 12.105 vías que sirven para vehículos y descartamos las que son solo para personas, como sendas, escaleras, peatonales y ciclovías. También hay 177 puntos de interés: colegios, universidades y centros de salud. Agrupamos el tipo de vía en cinco clases: troncal, secundaria, local, servicio y camino rural.

**Por qué.** OSM es un mapa colaborativo que se edita en línea. En OSM, una **vía** es un tramo de calle representado como una línea formada por puntos. Un **punto de interés** (POI) es un lugar marcado en el mapa. Lo que usamos es una *foto* del mapa, tomada en una fecha. En esta etapa se llama *snapshot*.

Los siniestros son de 2020 a 2024, pero el mapa es de 2026. La red vial pudo cambiar en ese tiempo, y esa limitación se declara en el informe.

Descartamos las vías para personas porque, si las dejáramos, un siniestro en la calle podría asignarse a una vereda paralela. Agrupamos en cinco clases para evitar categorías con muy pocos casos. El uso de OSM sigue su licencia ODbL, que pide citar a los colaboradores del mapa: © OpenStreetMap contributors.

**Qué cambia si no lo hiciéramos.** Sin el filtro, la vía más cercana a un siniestro podría ser una vereda, y las variables de clase de vía quedarían contaminadas. Sin agrupar, habría tantas categorías con pocos casos que los porcentajes no serían confiables.

---

## Paso 8. Encontrar la vía más cercana a cada siniestro

**Qué hicimos.** Convertimos las coordenadas de grados a metros con una **proyección** llamada UTM zona 19 Sur (código EPSG:32719). Luego construimos un índice espacial con todas las vías y, para cada siniestro, buscamos la vía más cercana. Así se asignó una vía a los 7.673 siniestros, y comprobamos que el resultado sigue el mismo orden de las filas.

**Por qué.** Las coordenadas se expresan en grados de latitud y longitud. Un grado no equivale siempre a la misma distancia sobre la Tierra, así que para medir metros hace falta una proyección, que es una forma de representar la superficie en un plano. UTM 19 Sur cubre toda la región y es exacta a esta escala.

El **índice espacial** (un índice de la librería shapely llamado STRtree) funciona como un directorio ordenado. Permite encontrar la vía más cercana sin revisar una por una todas las calles. Si dos vías quedan igual de cerca, como en una esquina, el índice devuelve siempre una sola, así que el resultado es reproducible.

**Qué cambia si no lo hiciéramos.** Calcular distancias con grados daría resultados incorrectos en metros. Si el orden de las filas no coincidiera con el de las vías asignadas, cada siniestro recibiría los atributos de otra calle.

---

## Paso 9. Copiar los atributos de la vía y marcar las asignaciones dudosas

**Qué hicimos.** De la vía asignada copiamos cinco atributos: velocidad máxima, número de pistas, iluminación (`lit`), sentido único (`oneway`) y pavimento (`surface`). El pavimento lo resumimos en pavimentada o no pavimentada. La clase de vía viene de la etiqueta `highway`.

Marcamos con `via_baja_confianza = 1` los siniestros cuya vía está a más de 50 metros. En 2020 a 2024 hay 14 casos así: 13 urbanos y 1 rural. Entre los siniestros de esos años, las clases de vía quedaron así: secundaria 2.515, local 1.942, troncal 1.507, servicio 142 y camino rural 23. Las velocidades máximas registradas son valores estándar, de 20 a 100 km/h.

**Por qué.** Un siniestro a más de 50 metros de la vía asignada probablemente ocurrió en una calle no mapeada o con coordenadas imprecisas. En ese caso, los atributos de la vía asignada no son confiables.

Tampoco rellenamos los datos que OSM no tiene. Una calle sin la etiqueta de iluminación no es una calle sin luz: simplemente nadie la anotó. Además, en `03_preprocesamiento` veremos que faltar el dato sí se asocia con la gravedad, así que rellenarlo borraría esa señal. Los nulos se quedan como nulos y, en el paso 4 de `03_preprocesamiento`, pasan a una categoría explícita llamada "desconocido".

**Qué cambia si no lo hiciéramos.** Si rellenáramos la velocidad con el valor más frecuente, inventaríamos un límite para vías que no lo tienen mapeado. Si no marcáramos las vías lejanas, un siniestro podría quedarse con los atributos de una calle distinta.

---

## Paso 10. Distancia a colegios y centros de salud

**Qué hicimos.** Calculamos en metros la distancia de cada siniestro al colegio o universidad más cercano y al hospital o clínica más cercano. Usamos 159 puntos de colegios y universidades y 18 de centros de salud. Cuando un colegio o un centro está mapeado como un área, usamos su punto central.

Entre 2020 y 2024, la mediana de distancia al colegio es de 254 metros, y la del centro de salud, 768 metros. La **mediana** es el valor del medio cuando los datos se ordenan de menor a mayor. En zona urbana, la mediana de distancia a un centro de salud es 633 metros; en zona rural, 13.428 metros.

**Por qué.** Hay dos hipótesis razonables. La cercanía a colegios implica más tránsito peatonal. La cercanía a centros de salud podría influir en la gravedad, porque la atención llega antes.

Hay una limitación importante. OSM mapea pocos centros de salud, así que la variable mide la distancia al hospital o clínica mapeado, no al centro más cercano en la realidad. Los consultorios y los Cesfam (centros de atención primaria) pueden faltar en el mapa.

**Qué cambia si no lo hiciéramos.** Sin estas variables no podríamos comprobar las dos hipótesis que el proyecto plantea con OSM.

---

## Paso 11. Cobertura de los atributos de OSM y distancia a la vía

**Qué hicimos.** Medimos qué porcentaje de los siniestros de 2020 a 2024 tiene cada atributo de OSM, separado por zona urbana y rural:

| Atributo | Total | Urbana | Rural |
|---|---|---|---|
| Clase de vía | 100,0 % | 100,0 % | 100,0 % |
| Velocidad máxima | 62,5 % | 68,3 % | 33,8 % |
| Pistas | 96,0 % | 95,6 % | 97,7 % |
| Pavimento | 97,8 % | 97,5 % | 99,2 % |
| Sentido único | 75,1 % | 79,4 % | 53,6 % |
| Iluminación | 34,1 % | 40,4 % | 2,6 % |

También medimos la distancia a la vía asignada. La mediana es de 2,7 metros. El **percentil 90** es el valor por debajo del cual cae el 90 % de los casos, y para la distancia es 9,4 metros. El más lejano está a 218,6 metros. En 2025 hay 11 siniestros a más de 50 metros y 5 a más de 500 metros, probablemente porque sus coordenadas caen fuera del área que cubre OSM.

**Por qué.** Esta medición decide qué atributos de OSM sirven como predictores. Una variable casi siempre vacía no aporta información. Además, una etiqueta que falta de forma sistemática en zonas rurales podría llevar al modelo a confundir "sin dato" con "zona rural". Por esa razón la iluminación, el sentido único y el pavimento quedan fuera de las vistas que se usan en `03_preprocesamiento`.

**Qué cambia si no lo hiciéramos.** Usar variables casi vacías agregaría ruido al modelo. Ignorar que la falta de datos depende de la zona dejaría pasar un sesgo difícil de detectar después.

---

## Paso 12. Orden de las columnas

**Qué hicimos.** Fijamos el orden de las columnas de la base y las agrupamos por función:

- **identificador:** llaves y códigos de control.
- **resultado:** variables que definen o describen la gravedad.
- **base:** contexto del hecho, como el día, la hora o la comuna.
- **parte:** variables del parte policial.
- **conductor:** datos del conductor principal y la simetría vehicular, que usa a todos los conductores.
- **osm:** atributos de la vía y distancias.
- **calidad:** indicadores de cómo se hizo el cruce.

Luego comprobamos con una **aserción** (una comprobación que detiene el notebook si falla) que la base tiene exactamente las columnas de esa lista. La base tiene 40 columnas: 9 de contexto, 9 de OSM, 6 del parte, 5 identificadores, 4 de resultado, 5 del conductor (incluida la simetría vehicular) y 2 de calidad. La descripción de cada columna ya no se genera en el notebook: está en [`diccionario_datos.md`](diccionario_datos.md).

**Por qué.** El grupo es la herramienta para evitar la fuga de información. Todo lo que pertenece a `resultado` o a los identificadores queda fuera de los predictores. La etapa 2 puede probar conjuntos con y sin el parte. Una columna que no está en la lista es la forma más fácil de colar una variable con fuga, porque nadie revisa lo que no sabe qué es.

**Qué cambia si no lo hiciéramos.** Sin la lista y la aserción, una columna con el resultado podría entrar a un modelo sin que nadie lo notara. La aserción garantiza que ninguna columna queda fuera de la lista.

---

## Paso 13. Guardar los archivos

**Qué hicimos.** Guardamos dos archivos:

- `base_integrada.csv`, con los 6.129 siniestros de 2020 a 2024 y 40 columnas. De ellos, 4.903 son de entrenamiento y 1.226 de prueba.
- `extra_2025_siniestros.csv`, con los 1.544 siniestros de 2025 y 34 columnas. Quitamos las columnas de personas y de calidad del cruce, porque 2025 no las tiene.

Ambos quedaron en UTF-8 con BOM. El BOM es una marca al inicio del archivo que indica la codificación de caracteres, para que Excel y otros programas muestren bien las tildes y la eñe.

**Por qué.** Los siniestros de 2025 quedan guardados, pero aparte. No se mezclan con el análisis principal. Los CSV de `datos/procesados/` los generan los notebooks y nadie los edita a mano, así cualquiera puede reproducir el resultado ejecutando los notebooks en orden.

**Qué cambia si no lo hiciéramos.** Si los archivos se editaran a mano, no sabríamos de dónde salió cada cifra. Si 2025 se mezclara con 2020 a 2024, el análisis principal tendría siniestros sin personas, y los porcentajes de conductor se verían distintos.

---

## Reglas que quedan para los siguientes notebooks

- Los nulos de OSM siguen siendo nulos. No se imputan ni por moda ni por mediana.
- `grave`, `fallecidos`, `graves` y `total_lesionados` pertenecen al grupo `resultado`. Nunca son predictores.
- Hay que vigilar que `con_conductor = 0` (sin conductor registrado) no sea en sí una señal del resultado.

Siguiente documento: [`02_exploracion.md`](02_exploracion.md).
