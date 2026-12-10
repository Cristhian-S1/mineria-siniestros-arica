TEXTOS = [
    # 0. Introducción
    """
# 05. Clustering: tipologías de siniestros y zonas de concentración (RQ2)

Este cuaderno responde la pregunta RQ2: qué tipologías de siniestros existen en Arica y Parinacota, dónde se concentran y cómo se distribuye la gravedad en cada una. Usa los 6.129 siniestros de 2020 a 2024 y la vista `vista_clustering.csv`, que dejó lista el cuaderno 03.

El análisis tiene dos partes. La primera busca tipologías con k-means sobre la hora, las distancias a colegios y centros de salud, el fin de semana y el tipo, la zona, la clase de vía y la velocidad máxima. La segunda busca concentraciones espaciales con DBSCAN y HDBSCAN sobre las coordenadas en metros. Ninguna de las dos usa `grave` para formar los grupos: la gravedad solo sirve para describirlos.

k-means se ajusta con el entrenamiento (4.903 siniestros) y los siniestros de la prueba (1.226) se asignan a los grupos con los centroides del entrenamiento. DBSCAN y HDBSCAN no tienen una regla de asignación para casos nuevos, así que se ajustan con los 6.129 siniestros. Como los resultados son zonas descriptivas y no un modelo, esto no introduce fuga hacia la clasificación.

Las zonas se publican agregadas en hexágonos de 250 m con 2 o más siniestros, nunca como puntos.
""",
    # 1. Después de cargar los datos
    """
Las listas de columnas se reconstruyen de forma explícita con el mismo criterio del cuaderno 03: 4 variables numéricas escaladas, `fin_semana` y 18 indicadoras, que suman 23 columnas de k-means; `x_utm_m` e `y_utm_m` quedan para los métodos de densidad. Una comprobación impide que alguna columna prohibida (`grave`, coordenadas geográficas, identificadores) entre a k-means.

La proporción de graves es 11,77 % en el entrenamiento y 11,75 % en la prueba, y 11,76 % en el total. Ese 11,76 % es la referencia para calcular el lift de cada grupo.
""",
    # 2. Después de la selección de k
    """
La tabla compara k de 2 a 10 con cuatro criterios internos (inercia o codo, silueta, Davies-Bouldin y Calinski-Harabasz) y agrega un quinto, la estabilidad: el ARI medio entre el ajuste completo y 50 ajustes sobre muestras bootstrap del entrenamiento. La silueta se calcula en una muestra de 3.000 siniestros con semilla 42.

Con k = 2 las tres métricas internas son las mejores: silueta 0,379, Davies-Bouldin 1,147 y Calinski-Harabasz 2.090,6. Desde k = 3 la silueta baja a 0,171 y queda entre 0,120 y 0,153 para k de 4 a 10, mientras Davies-Bouldin se mueve entre 1,963 y 2,192. Es decir, hay una estructura fuerte y simple, y después no hay una separación clara entre grupos: los grupos de k mayor que 2 se tocan.

La inercia cae 10,6 % al pasar de 2 a 3 grupos y 7,6 % de 3 a 4; desde ahí la mejora es menor (4,7 % de 4 a 5 y entre 2,3 % y 4,1 % después).
""",
    # 3. Después de fig14
    """
La figura 14 resume los seis criterios. El codo es ambiguo: la inercia cae de forma suave (10,6 %, 7,6 %, 4,7 % y 4,1 % al pasar de 2 a 3, 4, 5 y 6 grupos) y no marca un valor nítido, así que no se usa como argumento independiente.

La estabilidad separa mejor los candidatos. Con k = 2 el ARI medio es 0,985; con k = 3 es 0,917, pero el peor ajuste bootstrap llega a 0,251, de modo que en alguna muestra la partición cambia por completo. Con k = 4 el ARI medio es 0,958 y el mínimo 0,849. Desde k = 5 el ARI medio ya es 0,803 o menos y baja hasta 0,580 con k = 10.

**Decisión: k = 4.** Las métricas de calidad prefieren k = 2, pero ese corte reproduce la variable `zona` (el grupo pequeño tiene 96,2 % de siniestros rurales y el grande solo 1,6 %) y no entrega tipologías nuevas; no se puede decir que k = 2 y k = 4 tengan igual calidad, así que la regla de elegir el k más chico no lo favorece por sí sola. Entre los valores que sí permiten tipologías, k = 4 es el mayor k con una partición estable (ARI medio sobre 0,95 y mínimo sobre 0,84). La sensibilidad al peso que se mide más adelante muestra que la estructura firme son tres grupos (rural, vía local urbana y vía secundaria urbana) y que k = 4 añade una división por hora que no resiste ese cambio; k = 3 se descartó por su ARI mínimo de 0,251, aunque su ARI medio es 0,917. Además, la silueta de 0,153 indica una estructura débil: las tipologías son descripciones útiles y no grupos bien separados. Es una decisión de criterio y no un óptimo de las métricas; la tabla completa queda en `seleccion_k.csv`.
""",
    # 4. Después del ajuste
    """
El ajuste final usa k = 4 sobre el entrenamiento. Los grupos se numeran de mayor a menor tamaño, y la prueba cae en ellos por distancia a los centroides del entrenamiento. Los cuatro grupos tienen entre 945 y 1.825 siniestros, y la prueba se reparte casi en la misma proporción que el entrenamiento.

Los centroides ya muestran el contenido de cada grupo. El grupo 3 concentra lo rural: 98 % en zona rural, con distancias a colegios y a salud cerca de 1,8 desviaciones sobre la media. Los otros tres son urbanos. El grupo 1 reúne las vías locales con velocidad desconocida; los grupos 0 y 2 son vías secundarias de 40 a 50 km/h y se distinguen sobre todo por la hora (centroides de `hora_sin` y `hora_cos` de signo opuesto).
""",
    # 5. Después de la estabilidad
    """
Se miden tres tipos de estabilidad. Primero, el remuestreo: el ARI entre el ajuste completo y cada uno de los 50 ajustes bootstrap tiene media 0,958 (desviación 0,045 y mínimo 0,849), y entre los 1.225 pares de ajustes bootstrap la media es 0,934 (mínimo 0,776). Los grupos casi no cambian al quitar o repetir siniestros.

Segundo, la prueba: al asignar la prueba con los centroides del entrenamiento y comparar con un k-means ajustado solo con la prueba, el ARI es 0,872. Es menor, probablemente porque la prueba tiene solo 1.226 siniestros, pero indica que la estructura de grupos reaparece en siniestros que no participaron del ajuste.
""",
    # 6. Después del peso
    """
La vista tiene una mezcla desigual de variables: las cuatro numéricas aportan 55,3 % de la varianza total en el entrenamiento y las 19 variables 0/1 aportan el resto (44,7 %). Para medir cuánto depende la solución de ese reparto, se multiplican las 19 variables 0/1 por 1,112, el factor que iguala la varianza del bloque 0/1 con la del bloque numérico, y se repite el ajuste con k = 4.

La partición cambia bastante: el ARI con la versión base es 0,535 en el entrenamiento y 0,521 en la prueba. El cruce muestra qué cambia y qué no. El grupo rural se conserva (762 de los 763 siniestros del grupo 3 quedan juntos en un solo grupo nuevo) y el grupo de vías locales también se reconoce (1.319 de 1.357). En cambio, los dos grupos de vías secundarias, que la versión base separaba por hora, quedan mezclados: cada uno se reparte casi por mitades entre dos grupos nuevos. Con el otro peso la gravedad sigue siendo alta solo en el grupo rural (18,1 % frente a 10,1 % a 10,9 % en los otros tres).

La conclusión es que dos separaciones, rural frente a urbano y vía local frente a vía principal, resisten el cambio de peso, y que la separación por hora entre los grupos 0 y 2 depende de cuánto pese la hora frente a las variables 0/1. Por eso la estructura firme son tres grupos (rural, vía local urbana y vía secundaria urbana); el cuarto grupo, que divide la vía secundaria por hora, no debe presentarse como una tipología firme.
""",
    # 7. Después de perfiles
    """
La tabla de perfiles resume cada grupo con su porcentaje de graves, el intervalo de Wilson del 95 %, el lift frente al 11,76 % global y las categorías dominantes.

- **Grupo 0** (1.825 siniestros): urbano (99,2 %), colisión (50,7 %), vía secundaria (51,0 %), velocidad de 40 a 50 km/h (89,3 %) y franja de mañana (59,4 %). Tiene 9,26 % de graves (IC 8,01 % a 10,68 %) y lift 0,79.
- **Grupo 1** (1.700): urbano (96,2 %), choque (43,8 %), vía local (59,1 %), velocidad máxima desconocida en OSM (89,7 %) y franja de tarde (41,4 %). Tiene 11,12 % de graves (IC 9,71 % a 12,70 %) y lift 0,95.
- **Grupo 2** (1.659): urbano (98,6 %), colisión (51,8 %), vía secundaria (52,3 %), 40 a 50 km/h (93,1 %) y franja de tarde (46,0 %). Tiene 11,57 % de graves (IC 10,12 % a 13,20 %) y lift 0,98.
- **Grupo 3** (945): rural (98,0 %), volcadura como tipo más frecuente (27,6 %), vía troncal (55,7 %) y velocidad máxima desconocida (66,8 %). Tiene 18,10 % de graves (IC 15,77 % a 20,68 %) y lift 1,54.

La gravedad difiere entre los grupos (chi cuadrado 48,26, p = 1,9e-10). Pero la diferencia viene casi toda del grupo rural: su intervalo no se solapa con el de ningún otro. Entre los tres grupos urbanos los intervalos se solapan y solo el del grupo 0 queda por completo bajo el 11,76 % global. El porcentaje de graves del entrenamiento y el de la prueba difieren entre 1,0 y 1,6 puntos en cada grupo (en el grupo 3, 18,35 % y 17,03 %), y el grupo rural es el más alto en ambas particiones.
""",
    # 8. Después de fig15
    """
La figura 15 muestra a la izquierda el porcentaje de graves con su intervalo y a la derecha la composición de cada grupo. El grupo 3 se separa en todas las filas relacionadas con lo rural (zona, volcadura, otro tipo, velocidad de 80 km/h o más), y los grupos 0 y 2 casi no se diferencian salvo en la franja horaria.

Los grupos describen contextos y no causas. Que los siniestros rurales tengan más graves puede deberse a la velocidad, a la distancia al centro de salud o a otras diferencias entre la ruta y la ciudad; estos datos no permiten separar esas explicaciones.
""",
    # 9. Después del codo de DBSCAN
    """
Para DBSCAN se usan `min_samples = 10` y las coordenadas en metros. El valor de `eps` sale del codo del gráfico de distancia al 10.º vecino, como se fijó en el diseño. Las distancias van de 0 a más de 10 km, así que el codo se busca en escala logarítmica, como el punto más alejado de la recta que une los extremos de la curva. Resulta `eps` = 273 m, en el percentil 85,6 de la curva. En escala lineal el codo cae en el percentil 94,8 y da `eps` = 1.998 m, un valor que fija la cola de siniestros aislados y no la masa de la curva; esa comparación llevó a usar la escala logarítmica. El 10.º vecino se cuenta sin el propio punto, como pide el diseño, mientras que en `min_samples` de DBSCAN el punto sí cuenta. Además, 1.642 siniestros tienen distancia 0 al 10.º vecino porque comparten coordenadas con otros, lo que sugiere que muchos siniestros se georreferencian en la misma esquina.

La sensibilidad a `eps` es grande. Con 100 m hay 112 zonas, 30,3 % de ruido y la zona mayor reúne solo 14,7 % de los siniestros; con 273 m hay 21 zonas, 12,9 % de ruido y la zona mayor reúne 81,6 %; con 1.000 m quedan 14 zonas y 6,1 % de ruido. Desde 273 m el número de zonas baja despacio (de 21 a 14 con 1.000 m), pero con valores menores la zona de la ciudad se rompe en trozos (con 150 m la zona mayor reúne 56,4 %).
""",
    # 10. Después de DBSCAN
    """
Con `eps` = 273 m, DBSCAN encuentra 21 zonas y marca 788 siniestros como ruido (12,9 %). La zona 0 es la ciudad de Arica: 5.000 siniestros (81,6 %), solo 1,2 % rurales y 10,4 % de graves (IC 9,5 % a 11,2 %). Las otras 20 zonas son pequeñas (entre 10 y 39 siniestros), 16 rurales o mixtas y solo 4 urbanas; sus porcentajes de graves van de 0 % a 33,3 %, con intervalos muy anchos.

El ruido es lo más distinto: 20,4 % de graves (161 de 788; IC 17,8 % a 23,4 %), con 92,5 % de siniestros rurales. En total, los siniestros dentro de zonas tienen 10,5 % de graves y los de ruido el doble. Dos zonas pequeñas tienen el límite inferior del intervalo sobre el 11,76 % global (las zonas 8 y 13, ambas urbanas, con 18 y 15 siniestros y 33,3 % de graves cada una), pero son muy pocos casos para tratarlas como hallazgos.

Con este `eps`, DBSCAN separa la ciudad, que forma una sola masa conectada, de los siniestros aislados en el territorio rural. No distingue concentraciones dentro de la ciudad.
""",
    # 11. Después de HDBSCAN
    """
HDBSCAN con `min_cluster_size = 15` no necesita fijar `eps` y detecta zonas de densidad distinta. Encuentra 132 zonas, con una mediana de 26 siniestros (entre 15 y 113), y deja 36,1 % de los siniestros como ruido. El porcentaje de graves por zona tiene media 11,7 % y va de 0 % a 39,1 %. Dentro de zonas el porcentaje de graves es 11,41 % y en el ruido 12,39 %: a diferencia de DBSCAN, aquí el ruido no es más grave.

Doce zonas tienen el límite inferior del IC sobre el 11,76 % global. Siete son urbanas (porcentaje rural de 0 % a 4,3 %) y cinco rurales, con entre 15 y 113 siniestros y entre 18,6 % y 39,1 % de graves. Hay que leerlas con cuidado: con 132 zonas, por azar se esperarían unas 3,3, y las zonas se eligieron después de mirar los resultados. Son candidatas para estudiar con más datos, no zonas peligrosas confirmadas. De las 46 zonas con 30 o más siniestros, 20 superan el 11,76 %.

El contraste con DBSCAN es grande (ARI de 0,025). La zona mayor de DBSCAN, con 5.000 siniestros, contiene 108 zonas de HDBSCAN y un 37,4 % de siniestros que HDBSCAN deja como ruido. HDBSCAN además asigna a una zona al 60,0 % del ruido de DBSCAN. DBSCAN con el `eps` del codo ve una ciudad y HDBSCAN ve cientos de núcleos pequeños dentro de ella; ninguna de las dos es la «correcta», responden a escalas distintas.
""",
    # 12. Después de la tabla de hexágonos
    """
Para publicar las zonas sin dar ubicaciones exactas, cada siniestro se asigna a su hexágono de 250 m (con `privacidad.hexagonos`) y se conservan solo los hexágonos con 2 o más siniestros. Una comprobación confirma que los conteos propios coinciden con los de `privacidad.hexagonos`.

Quedan 355 hexágonos que cubren 5.911 de los 6.129 siniestros (96,4 %). El porcentaje de graves solo se publica en los 138 hexágonos con 10 o más siniestros; en los demás el campo queda vacío para que una celda pequeña no permita deducir el resultado de un siniestro individual. Entre esos 138, 10 tienen 0 % de graves y ninguno 100 %: algunas celdas de 10 o más siguen mostrando 0 % o 100 %, y se acepta porque es un agregado de al menos 10 siniestros y la fuente (CONASET) es pública. Cada hexágono trae la zona de DBSCAN y de HDBSCAN que domina y el grupo de k-means dominante, con 166 hexágonos del grupo 3 (rural), 96 del grupo 1, 51 del grupo 0 y 42 del grupo 2. El hexágono más denso tiene 157 siniestros y 4,5 % de graves. Las coordenadas del archivo son los centros de las celdas, convertidas a latitud y longitud, y no puntos de siniestros.
""",
    # 13. Después del mapa
    """
La figura 17 muestra la ciudad de Arica. El mapa incluye 166 de los 355 hexágonos y 5.012 de los 5.911 siniestros agrupados; el resto es rural o periférico y no cabe en el recuadro. A la izquierda se ve que la densidad es mayor en el sector suroeste del recuadro y baja hacia el norte. En el centro, el porcentaje de graves (de 0,0 % a 45,5 % en los hexágonos con 10 o más siniestros) no sigue la densidad: los ocho hexágonos más densos tienen entre 2,9 % y 13,4 %, y la correlación de Spearman entre el número de siniestros y el porcentaje es -0,32 (138 hexágonos, p = 0,00015), es decir, las celdas con más siniestros tienden a tener menos graves. A la derecha, DBSCAN pinta casi toda la ciudad como una sola zona.

Estos porcentajes por celda se basan en pocos siniestros y no se corrigen por tránsito o población, así que sirven para explorar, no para clasificar calles como seguras o peligrosas.
""",
    # 14. Después de guardar
    """
## Conclusiones para RQ2

**Tipologías.** k-means con k = 4 separa un grupo rural (945 siniestros, 18,1 % de graves) y tres grupos urbanos: vías locales con velocidad desconocida (1.700, 11,1 %) y dos grupos de colisiones en vías secundarias de 40 a 50 km/h que se distinguen por la hora (1.825, 9,3 % de graves, de mañana; 1.659, 11,6 %, de tarde). Los grupos son estables frente al remuestreo (ARI 0,958) y razonablemente estables frente a la prueba (0,872). La separación rural frente a urbano y la de vía local frente a vía principal resisten el cambio de peso de las variables 0/1; la separación por hora no (ARI 0,535 con el peso igualado).

**Gravedad.** La gravedad se diferencia sobre todo entre lo rural y lo urbano. Entre los grupos urbanos las diferencias son pequeñas y los intervalos se solapan, salvo que el grupo 0 queda por debajo del 11,76 % global.

**Concentraciones espaciales.** Con el `eps` del codo, DBSCAN distingue la ciudad (81,6 % de los siniestros, 10,4 % de graves) de los siniestros aislados, que concentran el doble de graves (20,4 %). HDBSCAN encuentra 132 zonas pequeñas, de las que 12 tienen una gravedad claramente superior al 11,76 %, aunque con solo 15 a 113 siniestros cada una y sin ajustar por haber mirado muchas zonas. Los hexágonos más densos de la ciudad no son los de mayor porcentaje de graves.

**Límites.** k = 4 es una elección de criterio, porque las métricas internas prefieren k = 2, y su silueta (0,153) indica estructura débil; la estructura que resiste el cambio de peso son tres grupos. Las tipologías dependen del peso de las variables 0/1 y no incluyen al conductor. Las zonas de densidad dependen de `eps` y de `min_cluster_size`, la velocidad máxima de OSM falta en buena parte de los siniestros y la ubicación de muchos siniestros es una esquina repetida. Todo describe siniestros registrados, no riesgo por habitante ni causas.

Los resultados quedan en `resultados/clustering/` y las figuras 14 a 17 en `informe/figuras/`.
""",
]
