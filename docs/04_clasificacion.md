# 04. Clasificación de la gravedad

Este documento explica el notebook [`04_clasificacion.ipynb`](../notebooks/04_clasificacion.ipynb) paso a paso, en el mismo orden de sus celdas. Clasificar significa enseñarle a un modelo a separar los siniestros graves de los que no lo son, a partir de sus características. El notebook responde la primera pregunta de investigación:

> **RQ1.** ¿Qué atributos del siniestro, del conductor y de la vía se asocian a que un siniestro sea grave, y cuánto mejora la clasificación al sumar la información del parte policial, del conductor y de OSM?

Cada paso tiene tres partes: qué hicimos, por qué y qué cambiaría si no lo hubiéramos hecho. Los resultados quedan en `resultados/clasificacion/` y las figuras en `informe/figuras/fig10_*` a `fig13_*`.

## Antes de empezar: tres ideas

**Validación cruzada.** Para comparar modelos sin usar la prueba, el entrenamiento (4.903 siniestros, 577 graves) se divide en 5 partes o pliegues. Cada modelo se entrena 5 veces, cada vez con 4 pliegues, y se evalúa con el pliegue que dejó fuera. El resultado es el promedio de las 5 evaluaciones y su desviación. Los pliegues son estratificados: cada uno tiene la misma proporción de graves.

**PR-AUC.** Solo el 11,8 % de los siniestros es grave. Un modelo que dijera siempre «no grave» acertaría el 88 % de las veces y no serviría de nada. Por eso la métrica principal es la PR-AUC, el área bajo la curva de precisión y recall. El recall es qué parte de los graves encuentra el modelo; la precisión, qué parte de sus alertas son realmente graves. Un modelo al azar tiene una PR-AUC igual a la proporción de graves, 0,118, y uno perfecto, 1.

**Prueba de una sola vez.** La partición de prueba (1.226 siniestros, 144 graves) se guardó desde el cuaderno 03 y no se mira hasta el final. Si se usara para elegir el modelo o el umbral, su resultado sería optimista.

---

## Paso 1. Datos y conjuntos de variables

**Qué hicimos.** Cargamos `vista_clasificacion.csv`, con 6.129 siniestros y 23 predictores en cuatro grupos: `base` (hora, mes, día, zona, comuna, ruta y pandemia), `parte` (tipo, causa, ubicación y si participó una bicicleta o una motocicleta), `conductor` (sexo, edad, vehículo y combinación de vehículos) y `osm` (clase de vía, velocidad, pistas y distancia a colegios y centros de salud). Con ellos armamos 8 conjuntos, todos con `base`. Comprobamos que ninguno incluye columnas prohibidas.

**Por qué.** Los conjuntos permiten medir cuánto aporta cada fuente, que es la segunda mitad de RQ1.

**Qué cambia si no lo hiciéramos.** Con un solo conjunto sabríamos qué tan bien clasifica el modelo, pero no qué fuente de información lo hace posible.

## Paso 2. Pipelines y búsqueda de hiperparámetros

**Qué hicimos.** Cada modelo es un pipeline: primero codifica las categorías en columnas 0/1 (one-hot), escala las numéricas en la logística y después clasifica. Probamos cinco modelos (Dummy, logística, árbol, Random Forest y HistGradientBoosting o HGB) y tres formas de tratar el desbalance: no corregirlo, dar más peso a los graves (`class_weight="balanced"`) o crear graves sintéticos con SMOTENC. Para cada combinación probamos 20 juegos de hiperparámetros al azar (`RandomizedSearchCV`) y nos quedamos con el de mayor PR-AUC.

**Por qué.** Si el one-hot o SMOTENC se ajustaran antes de dividir en pliegues, el pliegue de validación influiría en ellos y la evaluación sería optimista. Dentro del pipeline se ajustan solo con los pliegues de entrenamiento. SMOTENC recibe las columnas de texto y las binarias como categóricas, para que los siniestros sintéticos tengan valores reales.

**Qué cambia si no lo hiciéramos.** Con hiperparámetros por defecto, algunos modelos quedarían en desventaja y la comparación sería injusta.

## Paso 3. Línea base

**Qué hicimos.** Evaluamos el Dummy, que asigna a todos los siniestros la proporción de graves.

**Qué salió.** PR-AUC 0,118, igual a la proporción de graves, y ROC-AUC 0,5.

**Por qué.** Es el piso: un modelo que no lo supere no aprendió nada.

## Paso 4. Comparación (a): modelos y desbalance

**Qué hicimos.** Comparamos los 5 modelos con los 3 tratamientos usando las 23 variables.

**Qué salió.**

| Modelo | Sin corregir | `class_weight` | SMOTENC |
|---|---|---|---|
| Dummy | 0,118 | 0,118 | 0,118 |
| Logística | 0,353 ± 0,053 | 0,350 ± 0,050 | 0,278 ± 0,034 |
| Árbol | 0,305 ± 0,034 | 0,296 ± 0,035 | 0,231 ± 0,016 |
| Random Forest | 0,375 ± 0,057 | 0,365 ± 0,064 | 0,289 ± 0,033 |
| HGB | **0,376 ± 0,049** | 0,364 ± 0,041 | 0,296 ± 0,024 |

HGB y Random Forest quedan empatados arriba, la logística muy cerca y el árbol más atrás. Corregir el desbalance no ayuda: con pesos queda igual y con SMOTENC empeora.

En `metricas_cv.csv`, el F1 y el recall de cada fila se calcularon con el umbral 0,5, que usa scikit-learn por defecto, y no con el umbral final del paso 7. La columna `umbral_f1_recall` lo indica. Por eso no se comparan con los de la prueba.

**Por qué no ayuda corregir el desbalance.** La PR-AUC mide si el modelo ordena bien los siniestros, de más a menos riesgoso. Dar más peso a los graves sube todas las probabilidades, pero casi no cambia el orden. SMOTENC inventa graves mezclando vecinos, y con tantas categorías esos casos inventados confunden al modelo. Para encontrar más graves basta con bajar el umbral de decisión (paso 7).

**Qué cambia si no lo hiciéramos.** Si solo probáramos SMOTENC, que es lo más común en los cursos, concluiríamos que los modelos son peores de lo que son.

## Paso 5. Curvas precisión-recall

**Qué hicimos.** Dibujamos la curva de cada modelo con predicciones fuera de pliegue: cada siniestro lo predice un modelo que no lo vio ([fig10](../informe/figuras/fig10_curvas_pr_modelos.png)).

**Qué salió.** Las curvas de HGB, Random Forest y la logística casi se superponen. Para encontrar la mitad de los graves, la precisión es de 0,31 a 0,35 según el modelo (0,351 en Random Forest, 0,341 en HGB): unas dos de cada tres alertas serían falsas. Una precisión de 0,5 o más solo se logra con recall bajo, hasta 0,25 en Random Forest y 0,18 en HGB.

## Paso 6. Comparación (b): cuánto aporta cada fuente

**Qué hicimos.** Entrenamos HGB (el mejor modelo) y la logística con los 8 conjuntos.

**Qué salió.**

| Conjunto | HGB | Logística |
|---|---|---|
| base | 0,172 | 0,182 |
| base+conductor | 0,254 | 0,255 |
| base+osm | 0,194 | 0,179 |
| base+conductor+osm | 0,266 | 0,248 |
| base+parte | 0,377 | 0,363 |
| base+conductor+parte | 0,373 | 0,356 |
| base+osm+parte | **0,383** | 0,359 |
| base+conductor+osm+parte | 0,376 | 0,353 |

El parte policial es lo que más aporta: duplica la PR-AUC de `base`. El conductor ayuda si no está el parte (de 0,17 a 0,25), pero cuando el parte está no suma nada, porque el parte ya dice si participó una moto o una bicicleta y qué tipo de siniestro fue. OSM aporta poco: 0,006 junto al parte, menos que la variación entre pliegues ([fig11](../informe/figuras/fig11_pr_auc_por_conjunto.png)).

**Por qué.** Esta tabla es la respuesta numérica a RQ1.

## Paso 7. Modelo elegido y umbral

**Qué hicimos.** Elegimos la fila de mayor PR-AUC de la comparación (b): HGB sin corregir con `base+osm+parte` (17 variables). Con sus predicciones fuera de pliegue buscamos el umbral que maximiza el F1 (el equilibrio entre precisión y recall): 0,213. Lo guardamos en `umbral.json` antes de mirar la prueba.

**Por qué.** El modelo entrega una probabilidad. El umbral decide desde qué probabilidad se llama «grave» a un siniestro. Como los graves son pocos, el umbral óptimo queda muy por debajo de 0,5.

**Qué cambia si no lo hiciéramos.** Con el umbral 0,5, HGB encuentra solo el 6 % de los graves.

## Paso 8. Prueba

**Qué hicimos.** Reentrenamos el modelo con todo el entrenamiento, predijimos los 1.226 siniestros de prueba una sola vez y calculamos intervalos de confianza con 1.000 remuestreos (bootstrap).

**Qué salió.**

| Métrica | Valor | IC 95 % |
|---|---|---|
| PR-AUC | 0,375 | 0,302-0,461 |
| ROC-AUC | 0,816 | 0,781-0,852 |
| F1 | 0,417 | 0,346-0,486 |
| Recall de grave | 0,479 | 0,394-0,569 |
| Precisión | 0,369 | 0,294-0,440 |
| Brier | 0,088 | 0,076-0,099 |

El modelo detecta 69 de los 144 graves y da 118 falsas alarmas. Los resultados coinciden con la validación cruzada, así que el modelo no se sobreajustó a los pliegues. Los intervalos son anchos porque hay pocos graves.

## Paso 9. Comprobación temporal

**Qué hicimos.** Entrenamos el mismo modelo con todos los siniestros de 2020-2023 y lo evaluamos con todos los de 2024.

**Qué salió.** PR-AUC 0,353 (0,285-0,442) y ROC-AUC 0,814: ordena los siniestros de 2024 casi igual de bien. Con el umbral fijo, el recall sube a 0,615 y la precisión baja a 0,340: el modelo da más alertas en un año con menos graves (10,1 %, frente a 13 % en 2022 y 2023). En 2024 marca como graves al 18,3 % de los siniestros, frente al 15,3 % en la prueba. Además, en 2024 fue grave el 23,6 % de los siniestros con motocicleta, frente a 36,8-39,4 % en los años anteriores, y desde 2023 se registran muchas más fugas y vehículos de dos ruedas del conductor.

**Por qué.** La partición de prueba mezcla los años. Esta comprobación muestra qué pasaría al aplicar el modelo a un año nuevo.

## Paso 10. Importancia por permutación

**Qué hicimos.** Desordenamos al azar una variable a la vez y medimos cuánto cae la PR-AUC, dentro de cada pliegue.

**Qué salió.** El tipo de siniestro domina (caída de 0,195). Le siguen la participación de una motocicleta (0,054), la causa (0,045), la hora (0,035) y la distancia al colegio más cercano (0,027). Una hipótesis es que esta distancia indica que el siniestro ocurrió fuera de la ciudad.

**Por qué.** Un HGB no tiene coeficientes que se puedan leer; la permutación muestra qué variables usa realmente.

## Paso 11. Coeficientes de la logística

**Qué hicimos.** Leímos los coeficientes de la logística con las 23 variables como razones de odds. Una razón de odds mayor que 1 indica más chance de grave.

**Qué salió.** Atropello 4,02, Camarones 2,49, imprudencia del peatón 2,04, curva 1,50, volcadura 1,44, velocidad 1,42, conductor dado a la fuga 1,40 y alcohol 1,28 aumentan la chance de grave. Choque 0,47, «otro tipo» 0,37, distracción del conductor 0,63 y varios vehículos livianos 0,68 la disminuyen. El sexo y la edad del conductor casi no influyen ([fig12](../informe/figuras/fig12_importancia_y_odds.png)).

## Paso 12. Errores

**Qué hicimos.** Separamos los aciertos y los errores de la prueba por tipo de siniestro ([fig13](../informe/figuras/fig13_errores_prueba.png)).

**Qué salió.** El modelo encuentra el 76 % de los atropellos graves y el 74 % de las volcaduras graves, pero solo el 19 % de las colisiones graves y ninguno de los 15 choques graves. Colisiones y choques suman 53 de los 75 graves no detectados. Son siniestros comunes en que los graves son raros, y las variables no permiten distinguirlos.

## Respuesta a RQ1

- **Qué atributos se asocian a la gravedad:** el tipo de siniestro (atropello y volcadura), la participación de una motocicleta, la causa (imprudencia del peatón, velocidad y alcohol), la hora, la comuna (Camarones) y la distancia al colegio más cercano, que podría reflejar la lejanía de la ciudad. Del conductor, solo la fuga y el tipo de vehículos involucrados.
- **Cuánto aporta cada fuente:** el parte policial duplica la PR-AUC (de 0,17 a 0,38). El conductor solo ayuda si falta el parte. OSM casi no aporta.
- **Qué tan bien clasifica:** el mejor modelo encuentra la mitad de los graves con una precisión cercana al 37 %. Es útil para describir qué siniestros son graves, no para predecirlos antes de que ocurran, porque el parte se escribe después.

## Limitaciones

- El tipo, la causa y la ubicación se conocen después del siniestro: los modelos describen, no anticipan.
- La mediana de edad (37 años) y la agrupación de categorías raras se calcularon en el cuaderno 03 con todo el entrenamiento, no dentro de cada pliegue. Es una fuga pequeña y aceptada.
- Con 144 graves en prueba, los intervalos son anchos y las diferencias entre los mejores modelos no son significativas.
- La PR-AUC de validación cruzada del modelo elegido (0,383) es algo optimista, porque se eligió como la mejor entre muchas combinaciones medidas en los mismos pliegues. La cifra honesta es la de prueba (0,375).
- El registro de fugas y vehículos de dos ruedas cambió en 2023.
- OSM es un snapshot posterior a los siniestros.
