# 02. Exploración de los datos (EDA)

Este documento explica el notebook [`02_eda.ipynb`](../notebooks/02_eda.ipynb) paso a paso, en el mismo orden de sus celdas. La sigla EDA viene del inglés *exploratory data analysis* y significa mirar los datos con tablas y gráficos antes de modelar. Este notebook no entrena ningún modelo ni afirma relaciones de causa. Su trabajo es describir.

Cada paso tiene tres partes: qué hicimos, por qué y qué cambiaría si no lo hubiéramos hecho. Al final, el notebook genera 9 figuras en `informe/figuras/` y la tabla `datos/procesados/resumen_eda.csv`.

## Antes de empezar

**Porcentaje de graves.** Es la proporción de siniestros graves dentro de un grupo. Si un grupo tiene 200 siniestros y 20 son graves, su porcentaje de graves es 10 %. Lo calculamos como graves dividido entre total, multiplicado por 100.

**Clase minoritaria.** Cuando una de las dos respuestas (grave o no grave) aparece mucho menos, se dice que es la clase minoritaria. En nuestros datos, la clase grave es la minoritaria.

**Cómo se escriben los números.** En español, el punto separa los miles y la coma separa los decimales. Por eso escribimos 6.129 siniestros y 11,76 %.

---

## Paso 1. Cargar la base integrada

**Qué hicimos.** Leímos `base_integrada.csv` con los datos de 2020 a 2024 (6.129 siniestros y 40 columnas) y `extra_2025_siniestros.csv` (1.544 siniestros y 34 columnas). De los 6.129 siniestros, 721 son graves, es decir, el 11,76 %.

**Por qué.** Todo el análisis principal usa 2020 a 2024. Los datos de 2025 aparecen solo como referencia en el gráfico del desbalance del objetivo, porque no tienen personas y usan otro rango de ID. Así no mezclamos años con información distinta.

**Qué cambia si no lo hiciéramos.** Si el análisis incluyera 2025 sin distinguirlo, las proporciones tendrían un denominador distinto. Además, el resultado de 2025 se calcularía con variables de personas que no existen para ese año.

---

## Paso 2. Estilo común de las figuras

**Qué hicimos.** Fijamos una paleta de colores sobria: azul (`#0072B2`), rojo anaranjado (`#D55E00`), naranja (`#E69F00`), gris (`#8C8C8C`) y un gris oscuro para el texto (`#333333`). El fondo es claro, sin bordes arriba ni a la derecha, con una rejilla suave y sin recuadro en las leyendas. Los títulos van en español, los números usan punto de miles y coma decimal, y las figuras se guardan a 150 ppp (puntos por pulgada).

El azul representa "Arica" o "no grave". El rojo anaranjado representa "grave". El gris representa "referencia", como el total del país o un promedio.

**Por qué.** Queríamos que todas las figuras se vieran como un conjunto. Si cada gráfico usa colores distintos para lo mismo, el lector tiene que reaprender el código de colores en cada figura. La paleta sigue la propuesta de Okabe e Ito, pensada para que las personas con daltonismo distingan los colores. Una combinación típica de rojo y verde se confunde para ellas, y en cambio azul y naranja se distinguen bien.

Los 150 ppp son suficientes para leer las figuras en pantalla y en el informe sin que el archivo pese demasiado.

**Qué cambia si no lo hiciéramos.** Con colores distintos entre figuras, el lector podría confundir el rojo de "grave" con el de otra categoría. Con rojo y verde, parte de los lectores no vería la diferencia.

---

## Paso 3. Dos funciones de ayuda

**Qué hicimos.** Escribimos dos funciones pequeñas que se reutilizan en todo el notebook:

- `tasa()` calcula, para cada categoría, el número de siniestros (`n`), el número de graves y el porcentaje de graves. Esta tabla se guarda después en `resumen_eda.csv`.
- `barras()` dibuja el porcentaje de graves como barras. Escribe el `n` sobre cada barra y agrega una línea punteada con el promedio de Arica.

Las categorías con menos de 30 casos no se dibujan, aunque sí quedan en la tabla.

**Por qué.** Un porcentaje sin su tamaño de muestra engaña. Si una categoría tiene 10 casos, puede mostrar 30 % o 0 % por puro azar. Por eso el `n` aparece en cada barra. El umbral de 30 casos es una regla práctica para evitar barras que cambian mucho por azar.

**Qué cambia si no lo hiciéramos.** Sin el `n`, un 0 % en una categoría con 4 casos parecería un hallazgo cuando en realidad no dice casi nada.

---

## Paso 4. Contexto nacional: Arica frente al país

**Qué hicimos.** Leímos el archivo nacional de siniestros solo con cuatro columnas: año, región, fallecidos y graves. Calculamos `grave` con la misma definición que en la base de Arica y comparamos por año. El archivo nacional pesa 162 MB, así que leímos solo lo necesario y únicamente para esta comparación.

Entre 2020 y 2024 hay 367.527 siniestros en el país, repartidos en 16 regiones, y 6.129 en Arica. El porcentaje de graves es 11,76 % en Arica y 10,02 % en el país.

| Año | País: siniestros | País: % graves | Arica: siniestros | Arica: % graves |
|---|---|---|---|---|
| 2020 | 58.823 | 10,44 % | 896 | 11,50 % |
| 2021 | 78.405 | 10,35 % | 1.247 | 10,91 % |
| 2022 | 82.953 | 10,04 % | 1.347 | 13,07 % |
| 2023 | 75.303 | 9,93 % | 1.227 | 13,28 % |
| 2024 | 72.043 | 9,37 % | 1.412 | 10,13 % |

Arica queda por encima del total del país en los cinco años, por entre 0,6 y 3,4 **puntos porcentuales**. Un punto porcentual es la diferencia directa entre dos porcentajes. Pasar de 10 % a 11 % es un aumento de un punto porcentual, aunque en términos relativos sea un aumento de 10 %.

**Por qué.** Una cifra aislada no dice si es alta o baja. Para eso sirve la comparación con el país. Hay que tener en cuenta dos advertencias. El total del país incluye a Arica. Además, la diferencia puede deberse a cómo se registra cada siniestro (por ejemplo, a cuántos leves se anotan) y no a que Arica sea realmente más peligrosa. Por eso esta comparación se presenta como descriptiva y no como un hallazgo.

**Qué cambia si no lo hiciéramos.** Sin esta comparación, el 11,76 % de Arica no tendría referencia. Si presentáramos la diferencia como un hallazgo, podríamos estar confundiendo un problema de registro con un problema de seguridad vial.

---

## Paso 5. Siniestros por año (figura 1)

**Qué hicimos.** Dibujamos barras apiladas. Cada barra muestra los siniestros de un año, con la parte no grave en azul y la parte grave en rojo anaranjado. Los siniestros por año fueron 896 en 2020, 1.247 en 2021, 1.347 en 2022, 1.227 en 2023 y 1.412 en 2024. Los graves van de 103 en 2020 a 176 en 2022.

**Por qué.** Esta figura muestra a la vez el volumen de siniestros y la parte que es grave. Si solo mostráramos el porcentaje, no veríamos si un cambio se debe a que hubo más siniestros o a que hubo más graves. El total de 2020 es bajo, probablemente por las restricciones de movilidad de la pandemia. Por eso existe la variable `periodo_covid`.

**Qué cambia si no lo hiciéramos.** Sin la figura, la caída de 2020 podría interpretarse como una mejora en la seguridad vial, cuando puede deberse a que había menos viajes.

---

## Paso 6. Porcentaje de graves por año (figura 2)

**Qué hicimos.** Dibujamos dos líneas: una para Arica y otra para el total del país, con el porcentaje de graves por año. Agregamos una nota al pie que recuerda que es una comparación descriptiva.

En Arica, el porcentaje oscila entre 10,1 % (2024) y 13,3 % (2023). En el país baja de forma pareja, desde 10,4 % en 2020 hasta 9,4 % en 2024.

**Por qué.** Esta figura pone en contexto el nivel de gravedad de Arica. Como cada año tiene entre 896 y 1.412 siniestros, variaciones de uno o dos puntos porcentuales pueden deberse al azar. El azar aquí significa que, aunque la situación real no cambie, los números suben y bajan un poco de un año a otro.

**Qué cambia si no lo hiciéramos.** Sin la línea del país, no sabríamos si el 13 % de 2023 es algo especial o forma parte de la variación normal.

---

## Paso 7. Hora del día y día de la semana (figura 3)

**Qué hicimos.** Dibujamos tres gráficos. El primero muestra cuántos siniestros ocurren en cada hora. El segundo muestra el porcentaje de graves por franja horaria: madrugada (0 a 6 h), mañana (7 a 12 h), tarde (13 a 19 h) y noche (20 a 23 h). El tercero muestra el porcentaje de graves por día de la semana.

Hay más siniestros de día. Las horas con más casos son las 17, 19, 8 y 18 h, y hay pocos entre la 1 y las 6 h. Sin embargo, el porcentaje de graves es más alto de madrugada (14,3 %) y de noche (13,5 %) que de mañana (11,0 %) o de tarde (10,5 %). Por día de la semana, el porcentaje va de 9,2 % (miércoles) a 13,2 % (lunes). Con entre 770 y 970 siniestros por día, esa diferencia es modesta y puede ser azar.

**Por qué.** La hora y el día se conocen en el momento del hecho, así que son candidatas a predictores. Las agrupamos en franjas porque el porcentaje de cada una de las 24 horas tendría muy pocos casos.

Esta figura ilustra una diferencia importante: la cantidad de siniestros no es lo mismo que la gravedad. Hay menos siniestros de noche, pero una proporción mayor de ellos resulta grave.

**Qué cambia si no lo hiciéramos.** Si mirásemos solo el número de siniestros por hora, concluiríamos que de noche el problema es menor, cuando la proporción de graves dice algo distinto.

---

## Paso 8. Tipo de siniestro, zona y comuna (figura 4)

**Qué hicimos.** Dibujamos el porcentaje de graves según tres variables: el tipo de siniestro (clasificación de CONASET), la zona (urbana o rural) y la comuna. Solo se dibujan las categorías con al menos 30 siniestros. Quedaron fuera los tipos caída (17 casos) e incendio (4 casos), y la comuna General Lagos (17 casos).

El tipo de siniestro es lo que más separa. El atropello tiene 35,2 % de graves y la volcadura, 27,6 %. En cambio, la colisión tiene 9,2 % y el choque, 4,9 %. Por zona, el porcentaje es 17,9 % en la rural y 10,5 % en la urbana. Por comuna, Camarones tiene 39,3 % (112 casos) y Putre, 14,8 %, ambas por encima de Arica con 11,1 %. Comuna y zona se confunden entre sí, así que no sabemos cuál de las dos explica la diferencia.

**Por qué.** El tipo de siniestro viene del parte policial, así que se anota después del hecho. La zona y la comuna describen el lugar. Las categorías con pocos casos se dejan fuera del gráfico, porque un solo caso cambiaría el porcentaje de forma exagerada.

**Qué cambia si no lo hiciéramos.** Sin el filtro de 30 casos, un tipo con 4 incidentes podría mostrar un porcentaje extremo sin que eso signifique nada. Sin recordar que el tipo viene del parte, podríamos usar como causa algo que en realidad se registró después del choque.

---

## Paso 9. Variables de OpenStreetMap (figura 5)

**Qué hicimos.** Dibujamos el porcentaje de graves según tres variables de OSM: la clase de vía, la velocidad máxima etiquetada y el número de pistas. Los valores sin etiqueta se muestran como una categoría propia, llamada "sin dato".

Las vías troncales tienen 14,7 % de graves, frente a 10,4 % de las locales y 11,3 % de las secundarias. Las vías con velocidad máxima de 80 km/h o más tienen 23,6 % de graves (208 casos), contra 8,9 % y 10,1 % en las de 50 km/h o menos. El número de pistas separa poco, entre 6,9 % y 12,3 %. Los siniestros sin dato de velocidad (2.296) tienen 13,2 % de graves.

El 98 % de las vías de 80 km/h o más y el 35 % de las troncales están en zona rural. Por eso la clase de vía, la velocidad y la zona se confunden. Ninguna de las tres explica la gravedad por sí sola.

**Por qué.** Estas son las variables de OSM candidatas para los modelos. Dejar "sin dato" como categoría permite compararlo con el resto. Si se comporta distinto, dice más sobre cómo se mapea la vía que sobre la vía en sí.

**Qué cambia si no lo hiciéramos.** Si tratáramos el "sin dato" como si fuera un valor real, podríamos atribuir a la vía un efecto que viene del mapa. Si ignoráramos la confusión con la zona rural, atribuiríamos a la velocidad lo que en realidad viene del entorno.

---

## Paso 10. Preparar el mapa

**Qué hicimos.** Leímos la red vial de OSM para dibujarla de fondo. Recortamos los siniestros urbanos al recuadro de la ciudad de Arica. Ese recuadro cubre 5.075 de los 5.102 siniestros urbanos, y dentro de él hay 534 graves. La red dibujada tiene 5.638 tramos.

**Por qué.** Un mapa con un punto por siniestro mostraría ubicaciones exactas. Por eso preferimos agregar los puntos, y el paso siguiente los muestra dentro de hexágonos. Los siniestros rurales corresponden a rutas largas que no caben en un mapa de la ciudad, así que quedan fuera de este mapa.

**Qué cambia si no lo hiciéramos.** Un punto por siniestro sería ilegible con miles de casos, y además revelaría ubicaciones demasiado precisas. Como no publicamos direcciones exactas, la agregación también protege ese criterio.

---

## Paso 11. Mapa de densidad (figura 6)

**Qué hicimos.** Dibujamos dos mapas lado a lado sobre la red vial. El de la izquierda cuenta todos los siniestros urbanos y el de la derecha solo los graves. Cada hexágono se colorea según cuántos casos contiene, y no dibujamos hexágonos con menos de 2 casos. La figura cita a OpenStreetMap como fuente de la red vial.

Los siniestros se concentran en el centro-poniente de la ciudad, cerca de los 70,31° de longitud oeste y los 18,48° de latitud sur, y a lo largo de las vías principales. Los graves están más dispersos y no siempre coinciden con los hexágonos de más siniestros.

**Por qué.** Esta figura es una lectura visual. Muestra dónde se concentran los siniestros y anticipa el análisis de agrupamiento espacial de la etapa 3. El hexágono es una forma de contar: el mapa divide la ciudad en celdas hexagonales y cuenta cuántos puntos caen en cada una.

**Qué cambia si no lo hiciéramos.** Sin el mapa, el agrupamiento de la etapa 3 no tendría una referencia visual con la que comparar sus resultados.

---

## Paso 12. Nulos y valores atípicos

**Qué hicimos.** Medimos el porcentaje de nulos (datos vacíos) de cada variable de la base integrada. También leímos la edad cruda de los conductores de Arica desde el archivo de personas.

Hay 1.050 conductores con edad 999 de un total de 10.537, es decir, el 10,0 %. Las edades válidas van de 1 a 87 años. Una edad de 1 año es imposible para un conductor, así que hay algunos errores de digitación. No los corregimos.

Los nulos de la base son: iluminación 65,9 %, velocidad máxima 37,5 %, sentido único 24,9 %, edad del conductor 11,3 %, pistas 4,0 %, pavimento 2,2 % y sexo o vehículo del conductor 1,0 %.

**Por qué.** Los nulos de OSM significan "esa vía no tiene la etiqueta", no "dato perdido al azar". Los nulos del conductor significan que no hay conductor registrado o que la edad vale 999. Un valor atípico es un dato muy alejado del resto. El 999 es un código de "no informada" y distorsionaría cualquier promedio si no se trata como nulo.

**Qué cambia si no lo hiciéramos.** Si promediáramos la edad incluyendo el 999, el promedio subiría de forma artificial. Si tratáramos los nulos de OSM como si fueran datos reales, los modelos aprenderían de las etiquetas que faltan y no de las vías.

---

## Paso 13. Figura de nulos y edad del conductor (figura 7)

**Qué hicimos.** Dibujamos dos gráficos. El de la izquierda muestra el porcentaje de nulos de cada variable, en azul las de OSM y en naranja las del conductor. El de la derecha muestra la distribución de la edad de los conductores, sin contar el código 999, que se anota en el gráfico como "sin dato".

**Por qué.** Esta figura es la evidencia para el tratamiento de nulos que se aplica en `03_preprocesamiento`. Se ve que `lit` (65,9 %) y `maxspeed` (37,5 %) son las variables con más nulos. Esos nulos no aparecen al azar: dependen de qué vías están bien mapeadas en OSM. Además, la edad de los conductores se concentra entre los 20 y los 55 años aproximadamente.

De esta figura salen tres decisiones. `lit` y `oneway` no se usarán como predictores. `maxspeed` sí se usará, con la categoría "desconocido". La edad del conductor combina el código 999 y los siniestros sin conductor, así que se tratará con una bandera que marque cuándo la edad falta.

**Qué cambia si no lo hiciéramos.** Sin la figura, la elección de qué variables usar y cómo tratar sus nulos quedaría sin justificación visible. Una bandera es una columna de 0 y 1 que indica si un dato era real o fue rellenado.

---

## Paso 14. Desbalance del objetivo (figura 8)

**Qué hicimos.** Dibujamos, para cada partición, la proporción de siniestros graves y no graves. Las particiones son entrenamiento (80 % de 2020-2024) y prueba (20 %), estratificadas por año y gravedad. Como referencia agregamos 2025.

La clase grave es minoritaria en todas las particiones. Es 11,8 % en entrenamiento (577 de 4.903) y 11,7 % en prueba (144 de 1.226). En 2025 es 9,7 %.

**Por qué.** Con una clase minoritaria, un modelo que siempre diga "no grave" acierta casi siempre, pero no sirve para nada. En prueba, ese modelo acertaría cerca del 90 % y no detectaría ningún grave. Por eso en la etapa 2 usaremos métricas como PR-AUC (el área bajo la curva de precisión y recall, que refleja bien la clase minoritaria) y el recall de la clase grave. Para corregir el desbalance probaremos pesos de clase y SMOTE, pero solo dentro del entrenamiento. Este notebook no aplica ninguna corrección.

La proporción cambia entre particiones. Por eso las métricas que dependen de ella no son comparables en bruto entre 2023 y 2024.

**Qué cambia si no lo hiciéramos.** Si reportáramos solo la exactitud (el porcentaje de aciertos), un modelo inútil parecería bueno. Si aplicáramos SMOTE antes de separar el entrenamiento, los casos sintéticos se mezclarían con la prueba y la evaluación quedaría contaminada.

---

## Paso 15. Conductor y simetría vehicular (figura 9)

**Qué hicimos.** Calculamos el porcentaje grave por sexo del conductor, por tramo de edad, por familia del vehículo del conductor principal y por simetría vehicular. Las dos últimas se dibujan en la figura 9: a la izquierda, la simetría; a la derecha, la familia. Las familias son liviano (automóvil, camioneta, jeep y furgón), pesado (camión, bus y minibús), dos ruedas (motocicleta, bicicleta y patín motorizado) y fuga u otro. Los 62 siniestros sin conductor forman su propia categoría.

Las cifras, con su número de casos entre paréntesis, son estas:

- **Sexo del conductor:** masculino 12,5 % (4.942), femenino 8,6 % (1.125) y sin dato 6,5 % (62).
- **Edad del conductor:** menor de 25, 13,3 % (714); de 25 a 44, 11,5 % (2.933); de 45 a 64, 12,2 % (1.431); de 65 o más, 16,1 % (361); sin dato, 8,1 % (690).
- **Familia del vehículo:** dos ruedas 28,2 % (277), pesado 13,7 % (556), fuga u otro 15,1 % (119), liviano 10,7 % (5.115) y sin conductor 6,5 % (62).
- **Simetría vehicular:** un conductor 17,9 % (2.217), con vulnerable 26,5 % (452), con pesado 10,1 % (396), solo livianos 5,3 % (3.002) y sin conductor 6,5 % (62).

La simetría se superpone con el tipo de siniestro. Con un solo conductor, 26,9 % de los siniestros son atropellos y 15,0 % volcaduras. Entre los de solo livianos, hay 0,4 % de atropellos y 1,3 % de volcaduras. Cuando hay un conductor vulnerable entre varios, 23,0 % son volcaduras.

**Por qué.** Estas variables vienen de la base de personas, así que se conocen después del hecho. La simetría resume lo que el conductor principal no muestra, como se explicó en `01_integracion`. La familia de vehículo justifica los grupos que se usan en la etapa 1: la diferencia entre dos ruedas (28,2 %) y livianos (10,7 %) es de más de dos veces y media. Las diferencias por sexo y edad son moderadas, y no se ajustan por tipo de vehículo ni de siniestro. Las cifras describen los siniestros y no atribuyen responsabilidad a nadie.

**Qué cambia si no lo hiciéramos.** Sin la figura, la diferencia entre choques con vulnerables y choques de solo livianos quedaría sin evidencia visible, y no sabríamos que la familia de vehículo y el tipo de siniestro van juntos. Sin esa advertencia, un lector podría atribuir a la familia lo que en parte viene del tipo de siniestro.

## Paso 16. Causa, ubicación y distancias

**Qué hicimos.** Calculamos el porcentaje grave por causa, por ubicación en la vía y por tramos de distancia al colegio y al centro de salud, con los mismos cortes que usa `03_preprocesamiento` para las reglas. Las tablas completas van a `resumen_eda.csv`. En el cuaderno se muestran las categorías con al menos 30 casos. Quedaron fuera 6 causas (51 siniestros) y 13 ubicaciones (48 siniestros).

Por causa, la imprudencia del peatón tiene 50,3 % de graves (181 casos), la velocidad imprudente 17,7 % (632), la fatiga 17,5 % (57) y la distracción del conductor 9,5 % (1.743). Por ubicación, las curvas verticales tienen 31,1 % (61 casos), las horizontales 26,0 % (146), el tramo recto 12,4 % (3.132), el cruce con semáforo 7,1 % (581) y las rotondas 4,2 % (118). Por distancia al colegio, el porcentaje es 10,0 % a menos de 100 m, 9,3 % entre 100 y 300 m y 15,5 % a más de 300 m. Por distancia al centro de salud, 10,1 % hasta 500 m, 10,4 % entre 500 y 1.500 m, 14,1 % entre 1,5 y 5 km y 18,4 % a más de 5 km.

**Por qué.** La causa y la ubicación vienen del parte policial, así que se anotan después del hecho. Las distancias crecen con la gravedad, pero se confunden con la zona: son rurales el 38,6 % de los siniestros a más de 300 m de un colegio y el 98,4 % de los que están a más de 5 km de un centro de salud. El paso 17 separa ese efecto.

**Qué cambia si no lo hiciéramos.** Sin el filtro de 30 casos, una causa con 4 siniestros podría mostrar 100 % y parecer un hallazgo. Sin los mismos cortes que usa el preprocesamiento, el EDA y las reglas describirían cosas distintas.

## Paso 17. Cruces dentro de la zona

**Qué hicimos.** Calculamos el porcentaje grave por zona y velocidad máxima, y por zona y clase de vía. Las celdas con menos de 30 casos no muestran porcentaje. En `resumen_eda.csv`, la categoría queda escrita como "zona | valor".

| Velocidad máxima | Rural (n, % grave) | Urbana (n, % grave) |
|---|---|---|
| 30 o menos | 24, sin porcentaje | 212, 9,9 % |
| 40-50 | 39, 17,9 % | 3.158, 10,0 % |
| 60-70 | 80, 10,0 % | 112, 15,2 % |
| 80 o más | 204, 24,0 % | 4, sin porcentaje |
| sin dato | 680, 17,6 % | 1.616, 11,3 % |

| Clase de vía | Rural (n, % grave) | Urbana (n, % grave) |
|---|---|---|
| troncal | 526, 19,0 % | 981, 12,3 % |
| secundaria | 410, 17,1 % | 2.105, 10,2 % |
| local | 69, 17,4 % | 1.873, 10,1 % |
| servicio | 7, sin porcentaje | 135, 8,1 % |
| camino rural | 15, sin porcentaje | 8, sin porcentaje |

**Por qué.** En el paso 9 vimos que la velocidad, la clase de vía y la zona se confunden, porque casi todas las vías rápidas son rurales. Cruzarlas separa los efectos. Dentro de la zona urbana, las vías de 60-70 km/h tienen 15,2 % de graves frente a 10,0 % en las de 40-50. En la rural, las de 80 km/h o más tienen 24,0 %. Dentro de cada zona, la diferencia entre clases de vía se reduce: en la rural, troncales y secundarias están en 19,0 % y 17,1 %; en la urbana, en 12,3 % y 10,2 %. Buena parte de la brecha del total (14,7 % en troncales) viene de que el 35 % de las troncales es rural. La lectura es descriptiva y no causal.

**Qué cambia si no lo hiciéramos.** Sin el cruce, atribuiríamos a la velocidad lo que viene del entorno rural, o a la troncal lo que viene de la zona. Las celdas con pocos casos, como las 39 de la rural a 40-50 km/h o las 4 de la urbana a 80 km/h o más, no se interpretan.

## Paso 18. Tabla resumen

**Qué hicimos.** Reunimos todas las tablas del EDA en un solo CSV largo, `resumen_eda.csv`, con las columnas `tema`, `categoria`, `n`, `n_graves`, `pct_graves` y `pct_nulos`. Tiene 169 filas y 24 temas. Además del país por año, la hora, el tipo de siniestro, la comuna y las variables de OSM, incluye el sexo y la edad del conductor, la familia y la simetría vehicular, la causa, la ubicación, las distancias, los cruces dentro de la zona, el desbalance, los nulos y los valores atípicos.

Las conclusiones descriptivas, que no son causales, son estas:

- El 11,76 % de los siniestros de 2020 a 2024 es grave (721 de 6.129). La clase positiva es minoritaria, así que hay que cuidar el desbalance.
- Arica queda sobre el país en los cinco años (11,76 % frente a 10,02 %). Es una diferencia descriptiva que puede deberse a la completitud del registro.
- Los atropellos (35,2 %) y las volcaduras (27,6 %) concentran la gravedad. Son variables del parte policial.
- La zona rural (17,9 %), las vías troncales (14,7 %) y las vías de 80 km/h o más (23,6 %) tienen más graves, pero estas tres variables se confunden entre sí.
- La madrugada y la noche tienen más siniestros graves que el día, aunque ocurren menos siniestros.
- Los nulos de OSM no son aleatorios (lit 65,9 %, maxspeed 37,5 %), y el código 999 afecta al 10,0 % de los conductores. Estos casos se tratan en `03_preprocesamiento`.
- Dentro de la zona urbana, las vías de 60-70 km/h tienen 15,2 % de graves, frente a 10,0 % en las de 40-50 km/h. Separar la zona de la velocidad cambia la lectura del total.
- Los siniestros con conductor principal en dos ruedas (28,2 %) o con un vulnerable entre varios conductores (26,5 %) tienen más graves que los de solo vehículos livianos (5,3 %). La información viene de la base de personas y se conoce después del hecho.
- La imprudencia del peatón (50,3 %) y las curvas (26,0 % y 31,1 %) concentran la gravedad, mientras que las rotondas tienen 4,2 %.

**Por qué.** El informe y la aplicación pueden citar las cifras desde este archivo, en lugar de copiarlas a mano. Copiar a mano abre la puerta a errores de transcripción.

**Qué cambia si no lo hiciéramos.** Sin la tabla, cada cifra del informe tendría que verificarse contra los datos de nuevo, y un error de copia pasaría desapercibido.

---

Documento anterior: [`01_fuentes_e_integracion.md`](01_fuentes_e_integracion.md). Siguiente documento: [`03_preprocesamiento.md`](03_preprocesamiento.md).
