"""Textos markdown de ``notebooks/04_clasificacion.ipynb``.

Hay un texto antes de cada celda de código y uno al final. Las cifras salen de
las salidas de la ejecución del notebook.
"""

TEXTOS = [
    # 0. Antes de la celda 1 (carga).
    """
# 04. Clasificación de la gravedad (RQ1)

Este cuaderno responde la primera pregunta de investigación:

> **RQ1.** ¿Qué atributos del siniestro, del conductor y de la vía se asocian a que un siniestro sea grave, y cuánto mejora la clasificación al sumar la información del parte policial, del conductor y de OSM?

Un siniestro es grave si tiene al menos un fallecido o un lesionado grave. Los modelos se entrenan con la partición de entrenamiento (4.903 siniestros, 577 graves) y se comparan con validación cruzada estratificada de 5 pliegues dentro de ella. La partición de prueba (1.226 siniestros, 144 graves) se usa una sola vez, al final, con el modelo y el umbral ya fijados. Aparte, una comprobación temporal entrena con 2020-2023 y evalúa con 2024.

El diseño se fijó antes de ejecutar:

| Elemento | Valor |
|---|---|
| Modelos | Dummy (`prior`), regresión logística, árbol de decisión, Random Forest y HistGradientBoosting (HGB) |
| Preprocesamiento | `OneHotEncoder` en las categóricas y `StandardScaler` en las numéricas (solo en la logística), dentro del pipeline |
| Desbalance | sin corregir, `class_weight="balanced"` y SMOTENC dentro del pipeline |
| Búsqueda | `RandomizedSearchCV` con 20 combinaciones, PR-AUC y 5 pliegues estratificados (semilla 42) |
| Comparaciones | (a) 5 modelos × 3 tratamientos con todas las variables; (b) el mejor modelo y la logística con los 8 conjuntos de variables |
| Métrica principal | PR-AUC (media ± desviación en los 5 pliegues); también ROC-AUC, F1, recall de grave y Brier |
| Umbral | máximo F1 sobre las predicciones fuera de pliegue del modelo elegido |
| Prueba | una celda, con intervalos bootstrap de 1.000 réplicas |

La PR-AUC (área bajo la curva precisión-recall) es la métrica principal porque solo el 11,8 % de los siniestros es grave. Con clases tan desbalanceadas, la exactitud y la ROC-AUC pueden verse bien aunque el modelo encuentre pocos graves. Un clasificador al azar tiene una PR-AUC igual a la proporción de graves.

### Paso 1. Datos y conjuntos de variables

Se carga `vista_clasificacion.csv`, que ya trae los 23 predictores limpios del cuaderno 03, y se separan las dos particiones. Los predictores están en cuatro grupos (`config.GRUPOS`): `base` (cuándo y dónde, 7 variables), `parte` (tipo, causa, ubicación y participación de bicicleta o motocicleta, 5), `conductor` (6) y `osm` (la vía y la distancia a colegios y centros de salud, 5). Los 8 conjuntos combinan `base` con los otros tres grupos. Antes de seguir se comprueba que ningún conjunto incluye columnas prohibidas: conteos de víctimas, identificadores, año, partición ni coordenadas.
""",
    # 1. Después de la carga, antes de las definiciones.
    """
La proporción de graves es 11,77 % en entrenamiento (577 de 4.903) y 11,75 % en prueba (144 de 1.226). Los conjuntos van de 7 variables (`base`) a 23 (`base+conductor+osm+parte`).

### Paso 2. Pipelines, espacios de búsqueda y validación

Cada modelo es un pipeline completo que recibe la tabla original. Así, el codificador, el escalador y SMOTENC se ajustan dentro de cada pliegue, solo con las filas de ajuste, y la fila de validación no influye en ellos. Con SMOTENC, el sobremuestreo va antes del `ColumnTransformer` y recibe como categóricas las columnas de texto y las binarias 0/1. De este modo los siniestros sintéticos tienen categorías reales y no valores como 0,4 en `motocicleta`. SMOTENC solo actúa al ajustar: al predecir, el pipeline lo omite.

El Dummy no acepta `class_weight`, así que su fila «class_weight» es igual a la «sin_corregir». El Random Forest usa 300 árboles fijos y se buscan su profundidad, el tamaño mínimo de las hojas y la fracción de variables por división. En el HGB se buscan la tasa de aprendizaje, el número de iteraciones, las hojas y la regularización. En la logística se busca `C`. La búsqueda elige la combinación con mayor PR-AUC media. El F1 y el recall de la búsqueda se calculan con el umbral 0,5, que no es el umbral final. La columna `umbral_f1_recall` de `metricas_cv.csv` lo deja registrado.
""",
    # 2. Después de las definiciones, antes de la línea base.
    """
### Paso 3. Línea base

Antes de comparar modelos conviene saber cuánto vale no aprender nada. El Dummy con estrategia `prior` asigna a todos los siniestros la proporción de graves del entrenamiento. Su PR-AUC debe coincidir con esa proporción, y cualquier modelo útil tiene que superarla.
""",
    # 3. Después de la línea base, antes de la comparación (a).
    """
La PR-AUC del Dummy es 0,118, igual a la prevalencia de graves (0,1177), con ROC-AUC 0,500 y recall 0: nunca predice un grave con el umbral 0,5. Su Brier, 0,104, es el error cuadrático de predecir siempre la prevalencia.

### Paso 4. Comparación (a): modelos y tratamientos del desbalance

Se comparan los 5 modelos con los 3 tratamientos del desbalance, todos con el conjunto completo de 23 variables. Son 15 búsquedas de 20 combinaciones en 5 pliegues.
""",
    # 4. Después de la comparación (a), antes de las curvas PR.
    """
Los cuatro modelos superan con holgura al Dummy. Los mejores son HGB (PR-AUC 0,376 ± 0,049) y Random Forest (0,375 ± 0,057), ambos sin corregir el desbalance, seguidos por la logística (0,353 ± 0,053) y el árbol (0,305 ± 0,034). Las diferencias entre HGB, Random Forest y la logística son menores que la desviación entre pliegues. La ROC-AUC da el mismo panorama: 0,788 en HGB, 0,789 en Random Forest, 0,776 en la logística y 0,753 en el árbol.

Corregir el desbalance no mejora la PR-AUC. Con `class_weight` queda casi igual (HGB 0,364; Random Forest 0,365; logística 0,350) y con SMOTENC empeora en todos los modelos (HGB 0,296; Random Forest 0,289; logística 0,278). La PR-AUC depende del orden de las probabilidades, y ponderar las clases apenas cambia ese orden. Lo que cambia es la escala: con `class_weight` las probabilidades suben, el recall con el umbral 0,5 pasa de 0,057 a 0,669 en HGB y el Brier empeora de 0,089 a 0,163. SMOTENC, en cambio, inventa siniestros graves interpolando entre vecinos, y con categorías tan mezcladas esos siniestros sintéticos confunden más de lo que ayudan. Como el umbral se ajusta después, no hace falta corregir el desbalance para recuperar recall: basta con bajar el umbral.

El mejor tratamiento de los cuatro modelos es «sin_corregir». El mejor modelo distinto de la logística es HGB, que pasa a la comparación (b) junto con la logística.

### Paso 5. Curvas precisión-recall fuera de pliegue

Para ver la forma de cada curva se predice cada siniestro del entrenamiento con un modelo que no lo vio (predicción fuera de pliegue) y se dibuja la curva de cada modelo con su mejor tratamiento. La PR-AUC de la leyenda se calcula sobre todas las predicciones juntas, por eso no coincide exactamente con la media de los 5 pliegues.
""",
    # 5. Después de las curvas, antes de la comparación (b).
    """
Las curvas de HGB (PR-AUC 0,357), Random Forest (0,358) y la logística (0,340) casi se superponen, y la del árbol (0,299) queda debajo. Ningún modelo separa bien los graves. La tabla bajo la figura resume cada curva con dos cifras: la mejor precisión cuando el recall es al menos 0,5 y el mayor recall con precisión de al menos 0,5. Para encontrar la mitad de los graves, la precisión es 0,351 en Random Forest, 0,341 en HGB, 0,331 en la logística y 0,309 en el árbol, es decir, cerca de dos de cada tres alertas serían falsas. Una precisión de 0,5 o más solo se logra con recall bajo: hasta 0,25 en Random Forest, 0,18 en HGB y 0,06 en la logística. El árbol nunca llega a 0,5.

![Curvas PR](../informe/figuras/fig10_curvas_pr_modelos.png)

### Paso 6. Comparación (b): cuánto aporta cada fuente

Esta es la respuesta cuantitativa de RQ1. HGB y la logística, cada uno con su mejor tratamiento, se entrenan con los 8 conjuntos de variables. Cada búsqueda vuelve a elegir sus hiperparámetros. La columna `delta_vs_base` es la ganancia de PR-AUC respecto del conjunto `base`.
""",
    # 6. Después de la comparación (b), antes de la figura.
    """
Con solo `base` (hora, mes, día, zona, comuna, ruta y pandemia), la PR-AUC es 0,172 en HGB y 0,182 en la logística, apenas sobre el 0,118 del azar. Cada fuente aporta de forma distinta:

- **Parte policial.** Es la fuente que más aporta. `base+parte` llega a 0,377 en HGB (+0,204) y 0,363 en la logística (+0,181). Con el parte, el modelo duplica la PR-AUC de `base`.
- **Conductor.** Sin el parte aporta bastante: `base+conductor` sube a 0,254 en HGB (+0,081) y 0,255 en la logística (+0,073). Con el parte ya incluido no suma: `base+conductor+parte` da 0,373 y 0,356, igual o algo menos que `base+parte`. Lo que dice el conductor (por ejemplo, si iba en moto) ya está en el parte, en `motocicleta`, `bicicleta` y el tipo de siniestro.
- **OSM.** Aporta poco. `base+osm` da 0,194 en HGB (+0,021) y 0,179 en la logística (-0,002). Junto al parte, HGB pasa de 0,377 a 0,383 (`base+osm+parte`), una diferencia de 0,006, muy inferior a la desviación entre pliegues (0,054).

El conjunto completo no es el mejor: HGB obtiene 0,376 y la logística 0,353. El mejor resultado de la tabla es HGB con `base+osm+parte` (0,383 ± 0,054), aunque está a menos de una desviación de `base+parte` y del conjunto completo. Las 16 filas de (b) y las 15 de (a) se guardan en `metricas_cv.csv`.
""",
    # 7. Después de la figura, antes del umbral.
    """
La figura muestra el salto que produce el parte: los cuatro conjuntos con `parte` quedan juntos entre 0,35 y 0,38, y los cuatro sin él quedan entre 0,17 y 0,27. Las barras de una desviación de los conjuntos con parte se superponen entre sí.

![PR-AUC por conjunto](../informe/figuras/fig11_pr_auc_por_conjunto.png)

### Paso 7. Modelo elegido y umbral

La regla, fijada antes de ejecutar, es elegir la fila de la comparación (b) con mayor PR-AUC media. Con sus predicciones fuera de pliegue se busca el umbral que maximiza el F1 (`evaluacion.umbral_max_f1`). El umbral se guarda en `umbral.json` antes de tocar la prueba.
""",
    # 8. Después del umbral, antes de la prueba.
    """
El modelo elegido es HGB sin corregir el desbalance con el conjunto `base+osm+parte` (17 variables), con tasa de aprendizaje 0,022, 141 iteraciones, 10 hojas por árbol y al menos 17 siniestros por hoja. El umbral de máximo F1 es 0,213, bastante menor que 0,5 porque solo 1 de cada 8 siniestros es grave. Con ese umbral, las predicciones fuera de pliegue tienen F1 0,421, recall 0,508 y precisión 0,360.

### Paso 8. Evaluación en la prueba (una sola vez)

La siguiente celda es la única que evalúa el modelo elegido en la partición de prueba; la comprobación temporal del paso 9 reutiliza esas filas aparte, después de fijar todo. Reajusta el pipeline elegido con todo el entrenamiento, predice los 1.226 siniestros de prueba y calcula las métricas con el umbral fijado. Los intervalos de confianza al 95 % se obtienen con 1.000 réplicas bootstrap (`evaluacion.intervalo_bootstrap`). La celda guarda `metricas_prueba.csv`, la curva de prueba en `curvas_pr.csv` y el modelo en `modelo_final.joblib`.
""",
    # 9. Después de la prueba, antes de la comprobación temporal.
    """
En la prueba, el modelo obtiene PR-AUC 0,375 (IC 95 %: 0,302-0,461) y ROC-AUC 0,816 (0,781-0,852). Con el umbral 0,213 detecta 69 de los 144 graves: recall 0,479 (0,394-0,569), precisión 0,369 (0,294-0,440) y F1 0,417 (0,346-0,486). Hay 118 falsos positivos y 75 falsos negativos, y el modelo marca como graves al 15,3 % de los siniestros. El Brier es 0,088 (0,076-0,099), menor que el 0,104 del Dummy.

Las cifras de prueba coinciden con las de la validación cruzada (PR-AUC 0,383 en los pliegues, F1 0,421 fuera de pliegue), así que no hay señales de sobreajuste a los pliegues. Los intervalos son anchos porque la prueba tiene solo 144 graves.

### Paso 9. Comprobación temporal: 2020-2023 → 2024

La partición estratificada mezcla los años. Esta comprobación aparte entrena el mismo pipeline, con los mismos hiperparámetros y el mismo umbral, con todos los siniestros de 2020 a 2023 (incluida su parte de prueba) y lo evalúa con todos los de 2024. Mide si lo aprendido en años anteriores sirve para un año nuevo. No reemplaza la evaluación del paso 8: los siniestros de 2024 del entrenamiento sí participaron en la elección de hiperparámetros y umbral.

También se cuenta, por año, cuántos conductores principales figuran como dados a la fuga (`fuga_u_otro`) y cuántos siniestros tienen vehículos de dos ruedas. El cuaderno 03 mostró que su registro cambió desde 2023.
""",
    # 10. Después de la comprobación temporal, antes de la importancia.
    """
Entrenado con 4.717 siniestros de 2020-2023, el modelo obtiene en los 1.412 de 2024 (143 graves) una PR-AUC de 0,353 (0,285-0,442) y una ROC-AUC de 0,814 (0,776-0,848), muy cerca de la prueba (0,375 y 0,816). La capacidad de ordenar los siniestros se mantiene de un año a otro.

Con el umbral fijo cambia el equilibrio entre recall y precisión: el recall sube a 0,615 (0,531-0,692) y la precisión baja a 0,340 (0,281-0,400). En 2024 el modelo marca como graves al 18,3 % de los siniestros, frente al 15,3 % de la prueba, aunque 2024 tiene menos graves (10,1 %) que 2022 (13,1 %) y 2023 (13,3 %). El Brier baja a 0,077, en parte porque hay menos graves que acertar. El modelo aprendió con años en que los graves eran más frecuentes y, con el umbral fijo, marca más alertas en un año con menos graves: encuentra más graves, pero con más falsas alarmas.

El registro también cambió. Los conductores dados a la fuga pasan de 7-16 por año en 2020-2022 a 33 en 2023 y 55 en 2024, y los conductores en vehículos de dos ruedas, de 30-39 a 84 y 87. El modelo elegido no usa las variables del conductor, así que ese cambio no entra directamente en sus predicciones. Sí usa `motocicleta` del parte. Los siniestros con motocicleta no aumentaron en 2024 (55, frente a 65 y 66 en 2022 y 2023), pero cambió su gravedad: en 2024 es grave el 23,6 % de ellos, frente a entre 36,8 % y 39,4 % en 2020-2023. El modelo aprendió que una motocicleta eleva mucho la probabilidad de grave, y en 2024 esa relación se debilitó. Con un solo año no se puede saber si es un cambio real o del registro.

### Paso 10. Importancia por permutación

Para saber qué variables usa el modelo elegido se mide cuánto cae su PR-AUC al desordenar al azar los valores de una variable. Se hace dentro de la validación cruzada: en cada pliegue se ajusta el pipeline con las filas de ajuste y se permuta cada variable 10 veces en las de validación. La importancia de una variable es la caída media en los 5 pliegues. Se permuta la variable original, antes del one-hot, así que todas las categorías de `tipo_grupo` se evalúan juntas.
""",
    # 11. Después de la importancia, antes de los coeficientes.
    """
El tipo de siniestro domina: al permutarlo, la PR-AUC cae 0,195 en promedio. Le siguen `motocicleta` (0,054), la causa (0,045), la hora (0,035) y la distancia al colegio más cercano (0,027). Estas cinco variables y `bicicleta` (0,009) bajan la PR-AUC en los 5 pliegues. El resto tiene importancias cercanas a cero, y en varias el signo cambia entre pliegues.

Por grupos, las variables del parte suman 0,303, las de `base` 0,042 y las de OSM 0,034. La distancia al colegio es la única variable de OSM con efecto estable. Una hipótesis es que indica que el siniestro ocurrió lejos de la ciudad, donde las velocidades son mayores, más que un efecto de los colegios.

### Paso 11. Coeficientes de la logística

La logística permite leer la dirección de cada efecto. Se usa la logística sin corregir con el conjunto completo (23 variables), ajustada con todo el entrenamiento en la comparación (a), para ver también el conductor. La razón de odds es la exponencial del coeficiente. Como las categóricas se codifican con todas sus categorías y la regularización L2 reparte el efecto, una razón de odds mayor que 1 indica que la categoría tiene más chance de grave que el promedio de su variable, no que una categoría de referencia. En las numéricas, que están estandarizadas, la razón de odds corresponde a una desviación estándar.
""",
    # 12. Después de los coeficientes, antes de los errores.
    """
Los efectos más grandes de la logística (C = 0,42) coinciden con la importancia del HGB. El atropello tiene la mayor razón de odds (4,02), y la volcadura también la eleva (1,44). El choque (0,47) y «otro tipo» (0,37) la reducen. Por causa, la imprudencia del peatón (2,04), la velocidad imprudente (1,42) y el alcohol (1,28) se asocian a más gravedad, y la distracción del conductor (0,63), a menos. Camarones tiene una razón de odds de 2,49, frente a 0,85 de Arica, y la ubicación en curva (1,50) y la vía sin dato de OSM (1,51) también suben la probabilidad.

La segunda tabla muestra los términos citados que no están entre los 12 primeros. Del conductor, la razón de odds es mayor que 1 cuando se dio a la fuga (1,40) o cuando participa un vehículo vulnerable (`multiple_con_vulnerable`, 1,36), y menor que 1 cuando todos los vehículos son livianos (0,68). Su sexo y su edad casi no influyen: la razón de odds del sexo masculino es 1,15 y la de la edad, 1,01 por desviación estándar.

![Importancia y razones de odds](../informe/figuras/fig12_importancia_y_odds.png)

### Paso 12. Errores en la prueba

Se analizan las predicciones de prueba ya obtenidas en el paso 8, sin volver a predecir. La matriz de confusión y los falsos negativos (graves que el modelo no detecta) se separan por tipo de siniestro. Ninguna tabla incluye coordenadas ni identificadores.
""",
    # 13. Final.
    """
Los errores no se reparten por igual. En atropellos el modelo detecta 41 de 54 graves (recall 0,76) y en volcaduras 17 de 23 (0,74). En colisiones detecta solo 9 de 47 (0,19), y en choques ninguno de 15. Colisiones y choques suman 53 de los 75 falsos negativos. Son los tipos más frecuentes y en ellos los graves son pocos: 47 de 546 colisiones y 15 de 403 choques. El modelo les asigna una probabilidad baja a casi todos, porque las variables disponibles no distinguen a los pocos graves del resto. Los falsos positivos se concentran en volcaduras (58) y atropellos (40), los tipos de mayor riesgo, donde el modelo marca como graves 75 de 102 volcaduras y 81 de 123 atropellos.

![Errores en la prueba](../informe/figuras/fig13_errores_prueba.png)

## Conclusiones para RQ1

1. **Qué atributos se asocian a la gravedad.** El tipo de siniestro es el factor principal: los atropellos y las volcaduras son mucho más graves que los choques y las colisiones. Le siguen la participación de una motocicleta, la causa (imprudencia del peatón, velocidad y alcohol), la hora y la distancia al colegio más cercano, que podría reflejar la lejanía de la ciudad. Del conductor solo pesan la fuga y la presencia de vehículos vulnerables o livianos; su sexo y su edad casi no influyen.
2. **Cuánto aporta cada fuente.** Con solo la hora, la fecha y el lugar, la PR-AUC es 0,17-0,18, poco más que el azar (0,118). El parte policial la duplica, a 0,36-0,38. El conductor sube a 0,25 si falta el parte, pero no agrega nada cuando el parte está. OSM aporta poco: 0,006 en HGB junto al parte, dentro del ruido entre pliegues.
3. **Desempeño.** El modelo elegido por la regla, HGB con `base+osm+parte` (empatado dentro de una desviación con `base+parte` y el conjunto completo), obtiene en la prueba PR-AUC 0,375 (0,302-0,461) y ROC-AUC 0,816, y con el umbral 0,213 detecta 48 % de los graves con 37 % de precisión. La logística queda cerca (0,353 en validación cruzada con el conjunto completo), con la ventaja de que sus coeficientes se interpretan directamente. Corregir el desbalance con pesos o SMOTENC no mejora la PR-AUC; ajustar el umbral basta.
4. **Estabilidad en el tiempo.** Entrenado con 2020-2023, el modelo mantiene su capacidad de ordenar en 2024 (PR-AUC 0,353, ROC-AUC 0,814). Con el umbral fijo marca más alertas, en un año con menos graves, más fugas registradas y siniestros con motocicleta menos graves que antes. Conviene revisar el umbral cada año.

## Limitaciones

- **Los modelos describen, no anticipan.** El tipo, la causa y la ubicación provienen del parte policial, que se redacta después del siniestro. Sirven para explicar qué siniestros son graves, no para predecir antes de que ocurran.
- **Fuga residual aceptada.** La mediana de edad (37 años) que reemplaza los nulos y la agrupación de categorías raras se calcularon en el cuaderno 03 con todo el entrenamiento, no dentro de cada pliegue. Cada pliegue ve un poco de información de las filas de validación, pero son una mediana y unos umbrales de frecuencia, así que el efecto es mínimo.
- **Pocos graves.** La prueba tiene 144 graves, y los intervalos de confianza son anchos: la PR-AUC de prueba puede estar entre 0,30 y 0,46. Las diferencias entre HGB, Random Forest y la logística, y entre los conjuntos con parte, son menores que la variación entre pliegues.
- **Cambio de registro.** Desde 2023 se registran más fugas y vehículos de dos ruedas. Los patrones de esas variables mezclan cambios reales con cambios en el registro.
- **OSM es posterior.** La red vial y los puntos de interés son de un snapshot posterior a 2020-2024, y la vía asignada puede no ser la del siniestro. Esto puede explicar en parte el bajo aporte de OSM.
- **Selección algo optimista.** La PR-AUC de validación cruzada del modelo elegido (0,383) es la media de la mejor de 20 combinaciones, en el mejor de 16 conjuntos, medida en los mismos pliegues que sirvieron para elegirla. Por eso supera a la PR-AUC fuera de pliegue (0,363) y a la de prueba (0,375). La cifra honesta es la de prueba.
- **Asociación, no causa.** Las importancias y las razones de odds muestran asociaciones con la gravedad registrada. Las tasas por conductor son condicionales a que el conductor esté registrado.
""",
]
