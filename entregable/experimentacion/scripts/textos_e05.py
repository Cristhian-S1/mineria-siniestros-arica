"""Texto de las celdas de markdown del notebook e05 (lo usa ``construir_e05.py``).

Toda cifra de estos textos sale de una celda ejecutada del notebook; si se
vuelve a ejecutar con otros datos, hay que revisarlas.
"""

TEXTOS: dict[str, str] = {}

TEXTOS[
    "P00"
] = """# e05. Análisis nacional y vistas para la ciudadanía

Este notebook responde, para Arica y Parinacota y para el país, tres preguntas que se hace un vecino: qué zonas, qué horarios y qué tipos de siniestro son más graves; cómo se ubica Arica frente al resto del país; y cómo cambió la situación entre 2020 y 2024. Al final deja las tablas que usaría una futura página ciudadana.

**Qué es y qué no es.** Es un análisis descriptivo sobre todas las filas de 2020 a 2024 (367.527 siniestros). Esta tarea no usa ni abre la prueba: no elige finalistas, no llama a `abrir_prueba` y la partición entrenamiento/prueba no interviene en ninguna tabla ni figura. La única excepción es la sección 12, que resume resultados de prueba de las tareas anteriores (que ya los abrieron) y no calcula nada nuevo con ellos. Un siniestro es *grave* si tuvo al menos un fallecido o un lesionado grave. Todo porcentaje es el de siniestros graves entre los siniestros **registrados**, con su intervalo de confianza de Wilson al 95 %.

**Cinco riesgos al leer estos porcentajes, y cómo se atienden aquí.**

1. *Sesgo de registro.* Los datos vienen de los partes de Carabineros: donde se registran menos los siniestros leves, el porcentaje de graves sube sin que haya más peligro. Por eso el denominador se llama siempre «siniestros registrados» y la sección de regiones calcula cuántos siniestros no graves sin registrar harían falta para borrar la diferencia de cada región.
2. *Grupos chicos y falsa precisión.* Cada porcentaje lleva su intervalo y su `n`. Solo se publican celdas con 10 siniestros o más (regla de privacidad), y solo se habla de «más grave» o «menos grave» con 30 siniestros o más en cada lado.
3. *Comparaciones múltiples.* Con decenas de celdas, algunas salen distintas por azar y la celda máxima casi siempre es una estimación ruidosa. Solo se marca lo que se separa con el intervalo de la diferencia sin el cero y con un valor q de Benjamini-Hochberg menor que 0,05. No se destaca una celda por ser la más alta. Además, con cientos de miles de siniestros casi toda diferencia del país sale «clara» aunque sea pequeña: la etiqueta dice que la diferencia existe, no que importe. Hay que mirar también su tamaño en puntos porcentuales.
4. *Tasa, conteo y riesgo.* Se muestran siempre `n` y porcentaje juntos. En los mapas, «más siniestros graves» (conteo) y «siniestros más graves» (porcentaje) se distinguen. La frase que acompaña a todo es: **mide la gravedad dado que hubo un siniestro, no la probabilidad de tenerlo**, porque no hay datos de tránsito.
5. *Mezcla de tipos.* Una zona puede parecer más grave solo porque tiene más atropellos. La sección 8 separa cuánto de la diferencia de Arica viene de la mezcla de tipos y cuánto de la gravedad dentro de cada tipo.

**Privacidad.** Ninguna tabla lleva coordenadas, identificadores ni fechas por siniestro. Cada tabla cubre todos los siniestros de su ámbito (Arica o país) y cada fila tiene `n` de 10 o más, de modo que ninguna fila oculta puede despejarse restando. Los mapas dibujan solo hexágonos ya publicados en la tarea 5; aquí no se calculó ninguna grilla nueva."""

TEXTOS[
    "P01"
] = """## 1. Datos

Se carga `base_nacional.csv` solo con las columnas necesarias (año, región, zona, tipo, hora, día y `grave`), con tipos `category`, `float32` y enteros chicos, después de comprobar que hay más de 1,5 GB libres. «País» significa las 16 regiones, con Arica incluida. Cuando se compara Arica con el resto, el grupo de comparación es el país **sin** Arica, para que los dos grupos sean independientes.

La celda crea además dos agrupaciones de la hora: ocho franjas de 3 horas y tres bloques (mañana, tarde, noche y madrugada). Los tres bloques se definieron *después* de ver que, con 56 celdas por día y franja, ninguna celda de Arica se separa del resto (sección 7). Son **descriptivos y post hoc**: sirven para leer el patrón, no para afirmar diferencias. Lo que se afirma sobre horarios se apoya en las franjas fijas de 3 horas."""

TEXTOS[
    "P02"
] = """## 2. Gravedad por región

Cada región se compara con las otras quince reunidas. Arica y Parinacota tiene 11,76 % de siniestros graves (IC 95 % 10,98 a 12,59), frente a 9,99 % en el resto del país: 1,78 puntos porcentuales más (IC 0,99 a 2,61). Es el puesto 3 de 16 por estimación puntual, detrás de Aysén (13,30 %) y de Ñuble (12,07 %), pero su intervalo se traslapa con los de Aysén, Ñuble, La Araucanía, O'Higgins, Biobío, Los Ríos y Atacama: Arica está entre las regiones con más graves, sin separarse de las que tiene cerca. Aysén tiene pocos siniestros (1.977) y por eso su intervalo es más ancho que el de la Región Metropolitana (104.145). La región con menos graves es Tarapacá (6,81 %).

**Sesgo de registro.** La última columna de la tabla dice cuántos siniestros no graves sin registrar, como porcentaje de los registrados, harían falta para que la región igualara al resto del país. En Arica serían 17,8 %: si se dejaran de registrar casi uno de cada seis siniestros leves, la diferencia desaparecería. No hay datos para saber si eso ocurre; la cifra solo dice qué tan frágil es la conclusión."""

TEXTOS[
    "P03"
] = """## 3. Zona urbana y rural

La zona es la primera variable que separa a Arica del país. En la zona **urbana**, Arica tiene 10,53 % de graves (IC 9,71 a 11,40) frente a 7,99 % en el resto del país: 2,54 puntos más (IC 1,72 a 3,42, q menor que 0,01). La diferencia tiene el mismo sentido en 2020-2022 y en 2023-2024. En la zona **rural**, Arica tiene 17,92 % (IC 15,69 a 20,38) frente a 17,25 % del resto del país: la diferencia de 0,67 puntos no se distingue de cero (IC -1,57 a 3,15).

Dentro de cada ámbito, lo rural es más grave que lo urbano: en el país 17,26 % frente a 8,03 %, y en Arica 17,92 % frente a 10,53 %. La brecha de Arica con el país está, entonces, en la ciudad y no en las rutas. Esto coincide con lo que ya mostró el informe: la brecha de Arica está en la zona urbana.

Las columnas `*_interno` comparan cada categoría con el resto de las categorías del mismo ámbito. Las columnas `*_arica` comparan Arica con el resto del país. `estable_periodos` dice si la diferencia de Arica tiene el mismo sentido en 2020-2022 y en 2023-2024; solo tiene sentido leerla cuando la etiqueta de la fila marca una diferencia clara."""

TEXTOS[
    "P04"
] = """## 4. Tipo de siniestro

El tipo es la variable que mejor separa la gravedad, y se parece mucho en Arica y en el país. En el país, el atropello es el tipo más grave (31,81 % de los atropellos son graves), después la volcadura (22,78 %); los choques son los menos graves (5,40 %). En Arica el orden es casi el mismo: atropello 35,19 % (IC 31,56 a 39,01, n = 628), volcadura 27,57 % (IC 23,79 a 31,71, n = 486), colisión 9,24 % y choque 4,86 %.

Frente al resto del país, ninguno de los cinco grandes tipos se separa con claridad (valores q entre 0,06 y 0,27). Arica no es más grave *en un tipo particular* con la evidencia de que se dispone: sus atropellos tienen un porcentaje algo más alto, pero su intervalo se traslapa con el del país. La volcadura es el caso límite: su intervalo (23,79 a 31,71) no toca el del país (22,26 a 23,32) y el de la diferencia excluye el cero (1,06 a 9,06), pero con la corrección por comparaciones múltiples el valor q queda apenas sobre 0,05 y no se marca. En el tipo detallado hay una sola diferencia clara: la «colisión» sin más precisión, con 12,99 % en Arica frente a 8,87 % en el resto del país (diferencia de 4,11 puntos, IC 1,40 a 7,41, q = 0,03).

Seis tipos poco frecuentes en Arica (caída, choque frente/frente, choque lado/frente, choque posterior/posterior, impacto con animal e incendio) tienen menos de 30 siniestros en Arica y se unen en «Otros tipos poco frecuentes» en Arica y en el país, para que ninguna celda quede con menos de 10 siniestros."""

TEXTOS[
    "P05"
] = """## 5. Figuras de tipo y zona

La primera figura ordena los tipos detallados por su porcentaje de graves y muestra, con el mismo eje, a Arica y al país con sus intervalos. El asterisco marca lo que se separa del resto del país. La segunda reúne el tipo (cinco grupos) y la zona. Los intervalos largos de Arica en los tipos con pocos siniestros recuerdan que el orden entre tipos parecidos no es confiable: lo claro es la diferencia grande entre los tipos más graves (atropello, volcadura) y los menos graves (choques)."""

TEXTOS[
    "P06"
] = """## 6. Horarios: tres bloques, franjas de 3 horas y días

En el **país** la noche es claramente más grave: 13,46 % de graves entre las 21 y las 5 h (IC 13,20 a 13,71) frente a cerca de 9,2 % en la mañana y en la tarde. Por franja, lo más grave es de 0 a 5 h (13,54 % y 14,19 %) y de 21 a 23 h (13,14 %); lo menos grave es el mediodía (12 a 14 h, 7,95 %). Los fines de semana son más graves: domingo 12,08 % y sábado 11,05 %, frente a 9,4 % a 9,6 % de lunes a viernes.

En **Arica**, noche y madrugada también es el bloque más grave: 13,93 % (IC 12,32 a 15,73), contra 10,76 % de la tarde. Pero esos tres bloques son descriptivos y post hoc (se definieron después de ver los resultados), así que no se usan para afirmar diferencias. Con las ocho franjas fijas de 3 horas, **lo único en que Arica se separa del resto del país es de 6 a 8 h**: 13,43 % frente a 10,15 %, una diferencia de 3,29 puntos (IC 1,15 a 5,75, q = 0,013). La tarde no se separa (15 a 17 h tiene q = 0,095 y 18 a 20 h, q = 0,15) y de noche Arica no se distingue del país. Los bloques post hoc, solo como referencia, dan mañana +2,26 puntos, tarde +1,57 y noche +0,49.

Por día, en el resto del país el fin de semana destaca; en Arica ningún día se separa de los demás, pero lunes (13,21 %), martes (12,21 %), jueves (12,19 %) y viernes (11,86 %) sí son más graves que los mismos días del resto del país (q entre 0,001 y 0,023), mientras que sábado y domingo no se distinguen del país. Con una franja de 3 horas el intervalo de Arica es ancho (por ejemplo, 00 a 02 h: 15,23 %, IC 12,22 a 18,83); solo la mañana de 6 a 8 h se separa del país."""

TEXTOS[
    "P07"
] = """## 7. Hora por día de la semana

Aquí se cruzan las 8 franjas de 3 horas con los 7 días: 56 celdas por ámbito. En Arica la celda más chica tiene 30 siniestros, así que todas se pueden mostrar con su intervalo. Es la sección donde más pesan las comparaciones múltiples.

**En Arica, ninguna de las 56 celdas se separa del resto de Arica** (con q menor que 0,05). La celda más alta del mapa es el lunes de 0 a 2 h, con 23,7 % de graves, pero tiene solo 59 siniestros: es la estimación más ruidosa, no un hallazgo, y no se marca. Esta es la forma honesta de leer el mapa de Arica: hay una tendencia a más gravedad de noche, pero con 6.129 siniestros no alcanza para señalar un día y una hora puntuales.

**En el país sí hay señal:** 26 celdas son más graves que el resto (sobre todo de noche y madrugada, de 21 a 5 h, y de 6 a 8 h los fines de semana), 18 son menos graves (sobre todo las horas de 9 a 17 h de los días hábiles) y 12 no se distinguen. La celda más alta es lunes de 3 a 5 h, con 16,47 % (n = 1.196). Comparadas una a una con la misma celda del resto del país, ninguna celda de Arica se separa con q menor que 0,05; las diferencias de Arica aparecen solo al agrupar (sección 6), y los bloques post hoc no deben leerse como un hallazgo."""

TEXTOS[
    "P08"
] = """## 8. ¿Arica es más grave por su mezcla de tipos o por cada tipo?

Un porcentaje general puede engañar: si Arica tuviera más atropellos, que son graves en todas partes, sería más grave aunque cada tipo fuera igual que en el país. La descomposición de Kitagawa separa la diferencia (Arica menos el resto del país) en dos partes: el **efecto de la mezcla** (Arica tiene otra proporción de cada tipo) y el **efecto de la gravedad** (cada tipo es más o menos grave en Arica). Las dos partes suman exactamente la diferencia, y los intervalos salen de 2.000 remuestreos de los conteos por grupo.

La diferencia total es de 1,78 puntos. Aquí su intervalo sale del remuestreo (0,96 a 2,55); en la sección 2 es el de Newcombe (0,99 a 2,61): son dos métodos para la misma diferencia. Con cinco tipos, la mezcla explica 0,92 puntos (IC 0,68 a 1,17) y la gravedad dentro de cada tipo 0,85 (IC 0,08 a 1,64): más o menos mitad y mitad. Pero Arica tiene más zona urbana que el país (83,2 % de sus siniestros frente a 78,5 %, cifras de la sección 3), y lo urbano es menos grave. Por eso la zona sola tiene un efecto de mezcla negativo (-0,40 puntos; la gravedad dentro de cada zona explica 2,18): con su mezcla de zonas, Arica sería *menos* grave. Al agregar la zona a la mezcla de tipos, el efecto de mezcla baja de 0,92 a 0,22. La lectura depende del nivel de detalle: con solo el tipo, la mezcla parece la mitad de la brecha; con tipo y zona, casi nada. Cuando se compara tipo y zona a la vez (diez grupos), la mezcla explica solo 0,22 puntos (IC -0,06 a 0,50) y la gravedad 1,55 (IC 0,78 a 2,37). Con el tipo detallado (19 grupos) son 0,75 y 1,03.

Lectura: la mezcla de tipos explica una parte pequeña de la brecha; la mayor parte viene de que, en igualdad de tipo y zona, un siniestro en Arica termina más veces en gravedad. Si Arica tuviera la mezcla de tipo y zona del país, tendría 11,54 % de graves en lugar de 11,76 %. Las diferencias claras por grupo están en los atropellos urbanos (33,73 % frente a 28,11 %, diferencia 5,62 puntos, IC 1,86 a 9,60, q = 0,02) y en las colisiones urbanas (8,26 % frente a 6,76 %, diferencia 1,50, IC 0,46 a 2,68, q = 0,02)."""

TEXTOS[
    "P09"
] = """## 9. Evolución 2020-2024

En el país el porcentaje de graves baja cada año: de 10,44 % en 2020 a 9,37 % en 2024, unos 0,26 puntos menos por año (prueba de tendencia de Cochran-Armitage, p menor que 0,0001). Al mismo tiempo, la mezcla de tipos casi no cambia (la colisión baja de 54,8 % a 53,6 % y el atropello sube de 6,7 % a 7,4 %).

En Arica no hay una tendencia clara de los cinco años (pendiente de -0,10 puntos por año, p = 0,73). El porcentaje sube a 13,07 % en 2022 y a 13,28 % en 2023, y baja a 10,13 % en 2024. En 2022 y 2023 Arica se separa del resto del país (diferencias de 3,08 y 3,41 puntos, con intervalos sin el cero); en 2020, 2021 y 2024 no. La baja de 2022 a 2024 (-1,48 puntos por año, p = 0,017) se calculó después de ver la figura y debe tomarse con cautela: un solo año bajo no es una tendencia.

La mezcla de tipos de Arica cambia más que la del país: el «otro tipo» baja de 6,4 % en 2020 a 1,3 % en 2024, y la colisión sube de 39,8 % a 44,6 %. El informe ya advertía un probable cambio de registro en 2023 (sobre todo en motos y bicicletas), así que parte de estos movimientos podría ser de registro y no de peligro. En 2020 y 2021 hay además menos tránsito por las restricciones de la pandemia."""

TEXTOS[
    "P10"
] = """## 10. Hexágonos peligrosos de Arica

Aquí no se calcula nada nuevo: se reutiliza la tabla de hexágonos de la tarea 5 (`e03_hot_spots_hex.csv`; el notebook lee su versión completa, que queda en `datos/` sin versionar), con hexágonos de 250 m y Gi* calculado solo con los 124 hexágonos de 10 siniestros o más. Esos 124 hexágonos reúnen 3.928 de los 4.903 siniestros del entrenamiento de Arica; el resto está en hexágonos con menos de 10 siniestros, que no tienen porcentaje publicado. En memoria se le agrega el intervalo de Wilson y la comparación de cada hexágono con el resto de los hexágonos, que dan la etiqueta; la tabla publicada deja solo el n, la etiqueta y las clases Gi*, sin graves ni porcentaje.

Hay **dos hexágonos calientes por porcentaje de graves** y **uno por conteo de graves**; el de conteo es uno de los dos anteriores. Cada uno tiene 37 siniestros y un intervalo ancho que incluye el promedio de los hexágonos: la prueba Gi* los marca por estar rodeados de hexágonos también altos, pero individualmente no se separan del resto. El único hexágono que sí se separa con claridad del resto es uno vecino, con 34 siniestros. De los 124 hexágonos, 74 tienen menos de 30 siniestros («pocos datos»), 49 no se distinguen y 1 es más grave.

Ojo con las columnas: `es_caliente_tasa` es verdadero para los dos hexágonos de Gi* aunque la `etiqueta` de cada uno diga «sin diferencia clara», porque Gi* mira también a los vecinos y la etiqueta mira solo al hexágono. Son criterios distintos; en una app habría que renombrar `es_caliente_tasa` (por ejemplo, «zona de concentración») para que no parezca contradecir la etiqueta. Que el mismo punto sea caliente por conteo y por porcentaje no es la regla: «donde hay más siniestros graves» y «donde los siniestros son más graves» son preguntas distintas. El mapa se recorta a la ciudad y no pinta el porcentaje de cada hexágono, porque con 10 a 29 siniestros sería sobre todo ruido: solo se colorean los dos hexágonos de la clase Gi* publicada (naranja) y el hexágono que se separa con intervalo (violeta); el resto va en gris, con un punto central proporcional a su n. Es una imagen de hexágonos, sin calles ni direcciones."""

TEXTOS[
    "P11"
] = """## 11. Hexágonos calientes en el país

La capa del país (hexágonos de 1 km, sin Arica) tiene 3.117 hexágonos con 10 siniestros o más; de ellos, 25 son calientes por porcentaje de graves y 294 por conteo de graves. No coinciden: la Región Metropolitana concentra 147 de los 294 calientes por conteo, pero solo 6 de los 25 calientes por porcentaje; Biobío tiene 14 de los 25 por porcentaje y 32 por conteo. Eso es lo esperado: donde hay muchos siniestros hay muchos graves, aunque la proporción de graves no sea mayor.

Para comparar regiones de distinto tamaño, la tabla incluye los hexágonos calientes por conteo cada 10.000 siniestros: la Región Metropolitana (14,11) y Antofagasta (12,72) son las más altas. Arica no entra en esta tabla porque su grilla es de 250 m y no es comparable con la de 1 km; no se publicó ninguna grilla nueva."""

TEXTOS[
    "P12"
] = """## 12. Lo que dejaron las tareas anteriores

Este notebook no vuelve a medir nada de las tareas anteriores: solo las resume, para que las vistas ciudadanas se lean con ellas. Las cifras «en la prueba» de esta sección son resultados de prueba de Arica que esas tareas ya abrieron; aquí no se vuelve a abrir la prueba.

- **Clasificación (e02).** Predecir qué siniestros serán graves es difícil. En la prueba de Arica, el modelo actual tiene PR-AUC de 0,38 (IC 0,30 a 0,46), el mejor modelo con datos de Arica 0,40 (IC 0,33 a 0,49) y los de datos nacionales con detalle del parte entre 0,41 y 0,42, frente a 0,117 de un modelo sin información (el porcentaje de graves de la prueba). Con solo variables de lugar y fecha del país (`nacional_base`), el valor baja a 0,17. La capacidad viene del parte policial (tipo y causa), que se conoce después del hecho.
- **Clustering (tarea 5).** La tipología mejora respecto de la de referencia: en la prueba de Arica el rango del % de graves entre grupos pasa de 7,0 a 30,6 puntos. Los perfiles más graves son atropellos: 31,8 % de graves en un grupo de 132 siniestros de tarde y 26,3 % en uno de 281 de mañana.
- **Reglas (tarea 6).** En lenguaje simple, la regla más fuerte es «atropello → 33 % graves» (IC 29 a 37 %, 2,8 veces la tasa base y más grave que el promedio en los cinco años). Siguen moto o bicicleta (31 %), volcadura de vehículo liviano (30 %) y volcadura de tarde (31 %). **En la prueba, tres de las cuatro reglas cayeron:** moto o bicicleta de 31 % a 19 % (n = 67), volcadura de vehículo liviano de 30 % a 19 % (n = 62) y volcadura de tarde de 31 % a 26 % (n = 35). Solo se sostiene la del atropello, que sube de 33 % a 44 % (n = 123). Las otras tres hay que leerlas como hipótesis y no como reglas confirmadas.

Lo que se sostiene en todas partes es el atropello: es la regla que resiste la prueba y el tipo más grave en Arica y en el país. El resto de las reglas y perfiles es menos firme de lo que parecía con el entrenamiento."""

TEXTOS[
    "P13"
] = """## 13. Comprobaciones de privacidad y de cobertura

Última comprobación antes de dejar las tablas en `experimentacion/resultados/`: la sensibilidad de Arica al registro; la suma de `n` de cada tabla por ámbito (debe dar el total de Arica y del país, sin filas ocultas); que ninguna fila tenga menos de 10 siniestros; y que ningún `e05_*.csv` tenga coordenadas, identificador ni fecha por fila. Si una tabla no cubriera todo su ámbito, alguien podría despejar un grupo oculto restando; por eso la prueba falla si no suma el total."""

TEXTOS[
    "P14"
] = """## 14. Qué responde este notebook y qué no

**Arica.** Los atropellos y las volcaduras son los tipos más graves (35,19 % y 27,57 %), y la zona rural es más grave que la urbana (17,92 % frente a 10,53 %). Por horario, noche y madrugada es el bloque más grave (13,93 %, descriptivo y post hoc), pero ninguna combinación de día y hora puntual se separa con claridad. En el mapa hay dos hexágonos vecinos marcados por Gi* y un tercero, también vecino, que se separa claramente del resto (n = 34); en los demás, 74 de 124 hexágonos tienen muy pocos siniestros para decir algo.

**Arica frente al país.** Arica está entre las regiones con más graves, en el puesto 3 de 16 por estimación puntual (11,76 % frente a 9,99 %), sin separarse de Ñuble ni de La Araucanía. La brecha está en la zona urbana (+2,54 puntos), en la franja de 6 a 8 h (+3,29), en los atropellos urbanos y en 2022 y 2023. De noche y en las rutas no se distingue del país. Cuánto explica la mezcla de tipos depende del detalle: 0,92 de 1,78 puntos con solo el tipo y 0,22 al agregar la zona.

**País.** Los atropellos (31,81 %) y las volcaduras (22,78 %) son los tipos más graves, la noche y la madrugada (13,46 %) el horario más grave, y los sábados y domingos los días más graves. El porcentaje de graves baja cada año, de 10,44 % a 9,37 %. Hay 25 hexágonos calientes por porcentaje y 294 por conteo, que no son los mismos lugares.

**Lo que no se puede decir.** Estos porcentajes miden la gravedad dado que hubo un siniestro, no la probabilidad de tenerlo ni el riesgo de una persona: no hay datos de tránsito ni de población. Son siniestros registrados y el registro puede variar entre regiones y años (en Arica, 17,8 % de siniestros leves sin registrar bastaría para igualar al país). Son asociaciones y no causas. Que un sector o un horario tenga un porcentaje alto no dice nada sobre quienes lo viven: hay que llamarlo «con más siniestros graves» o «con siniestros más graves», según la medida, y no «peligroso» sin más.

**Para la app.** Las tablas `e05_zona`, `e05_tipo_grupo`, `e05_tipo_detalle`, `e05_franja_gruesa`, `e05_franja`, `e05_dia_semana`, `e05_hora_dia`, `e05_region`, `e05_serie_anual`, `e05_descomposicion`, `e05_hexagonos_arica` y `e05_hexagonos_region` están listas para una página ciudadana. Todas traen `n`, porcentaje e intervalo juntos. Cada una de las primeras tablas lleva, para Arica, las dos etiquetas (frente al resto de Arica y frente al resto del país). La decisión de llevarlas a la app, o de dejar fuera el mapa de hexágonos, queda para el equipo."""
