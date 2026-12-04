"""Textos markdown del notebook 06_reglas; se vuelcan a textos_06.json."""

import json
from pathlib import Path

T = {}

T["m0"] = """# 06. Reglas de asociación hacia siniestros graves (RQ3)

Este cuaderno busca combinaciones de condiciones del siniestro que se asocian con que sea grave (`grave=1`). Responde la pregunta de investigación 3: qué reglas del tipo «si ocurre A y B, el siniestro suele ser grave» aparecen en el entrenamiento, qué pasa con ellas en la prueba y si se repiten entre 2020 y 2024.

Usamos `transacciones_reglas.csv`, donde cada siniestro es una lista de ítems del tipo `atributo=valor`. Las reglas se minan y se seleccionan solo con el entrenamiento. La prueba se usa una vez, para medir de nuevo cada regla, y no descarta ni ordena ninguna. Los años sirven para ver si la asociación es estable.

Genera cuatro tablas en `resultados/reglas/` y dos figuras en `informe/figuras/`."""

T["m1"] = """### 1. Carga y partición

El archivo de transacciones no trae el año. Lo unimos con la vista de clasificación por `id_siniestro`, con la condición de que cada siniestro aparezca una sola vez en ambos archivos. Luego separamos entrenamiento y prueba con la partición que ya define la base."""

T["m2"] = """### 2. Matriz de ítems

Cada siniestro quedó con sus datos en la partición correcta y todos tienen año. El entrenamiento tiene 4.903 siniestros, repartidos entre 717 en 2020 y 1.129 en 2024. La prueba tiene 1.226.

Ahora convertimos el texto de ítems en una matriz de verdadero y falso, con una columna por ítem. La columna `grave=1` queda aparte como variable objetivo. También revisamos qué ítems corresponden a fuga y a dos ruedas, porque el registro de esos datos cambió en 2023 y sus reglas se marcarán."""

T["m3"] = """### 3. FP-Growth

La matriz tiene 74 ítems además de `grave=0` y `grave=1`, y la tasa de graves en entrenamiento es 11,77 %. Con un soporte mínimo de 0,005 sobre los 4.903 siniestros del entrenamiento, un conjunto necesita al menos 25 siniestros para ser frecuente. Como el consecuente es `grave=1`, una regla necesita entonces 25 siniestros graves que cumplan el antecedente. El soporte mínimo y el largo máximo de 4 ítems se fijaron antes de minar.

Los ítems de fuga son solo `vehiculo=fuga_u_otro`. Marcamos como de dos ruedas `vehiculo=dos_ruedas` y `motocicleta=1`. No incluimos `bicicleta=1`.

FP-Growth encuentra los conjuntos frecuentes y de ahí se generan las reglas con confianza de al menos 0,25."""

T["m4"] = """### 4. Reglas que terminan en grave

FP-Growth devolvió 78.548 conjuntos frecuentes: 74 de un ítem, 1.797 de dos, 15.628 de tres y 61.049 de cuatro. De ellos salen 302.026 reglas con confianza de al menos 0,25, casi todas con otros consecuentes.

Ahora dejamos solo las reglas con consecuente exactamente `grave=1`, sin `grave=` en el antecedente y sin antecedentes formados solo por valores desconocidos. Después aplicamos la confianza mínima de 0,25 y el lift mínimo de 1,5, y contamos las reglas tras cada paso."""

T["m5"] = """### 5. Redundancia

Quedaron 482 reglas con consecuente `grave=1`. Los filtros de estructura, de confianza y de lift no quitaron ninguna más: no había reglas de antecedente solo desconocido, y el lift mínimo entre ellas es 2,12. Con una tasa base de 11,77 %, una confianza de 0,25 ya implica un lift cercano a 2,1, por eso el umbral de lift 1,5 no actúa. Tienen uno, dos o tres ítems en el antecedente: 7, 113 y 362 reglas.

Muchas de estas reglas repiten la misma información con un ítem de más. Descartamos una regla si otra con un subconjunto propio de su antecedente tiene un lift igual o mayor."""

T["m6"] = """### 6. Significancia: Fisher y Benjamini-Hochberg

La redundancia dejó 186 reglas: 7 con un ítem, 56 con dos y 123 con tres. Se descartaron 296.

Para cada una armamos la tabla 2×2 del entrenamiento (antecedente presente o no, siniestro grave o no) y aplicamos la prueba exacta de Fisher unilateral, que pregunta si los graves son más frecuentes cuando el antecedente está presente. Como probamos muchas reglas a la vez, corregimos los valores p con Benjamini-Hochberg y exigimos q menor que 0,05. También recalculamos soporte y confianza para comprobar que coinciden con los de mlxtend."""

T["m7"] = """### 7. Prueba: solo se reporta

La confianza recalculada coincide con la de mlxtend. Las 186 reglas tienen q menor que 0,05; el mayor es 1,18e-04. Con al menos 25 casos y una confianza de 0,25 o más frente a una tasa de 11,77 %, no sorprende que todas pasen. De las 186 reglas, 27 usan ítems de fuga o de dos ruedas y quedan marcadas.

Ahora medimos cada regla en la prueba, contra la tasa de graves de la prueba. Esta medida es solo informativa: no descarta ni ordena ninguna regla, porque la selección se hace solo con el entrenamiento."""

T["m8"] = """### 8. Estabilidad por año

Las 186 reglas tienen casos en la prueba, cuya tasa de graves es 11,75 %. De ellas, 177 mantienen un lift mayor que 1 y 9 no se replican, con lift entre 0,00 y 0,95. En 155 el lift en prueba sigue siendo de al menos 1,5. Las nueve que no se replican se listan arriba: cuatro incluyen `motocicleta=1`, tres incluyen `tipo=VOLCADURA` y dos tienen lift 0,00 en grupos de 10 y 14 siniestros. Es un resultado de la medición y no un filtro: esas reglas siguen en el análisis. La mediana de la confianza baja de 33,4 % en entrenamiento a 26,5 % en prueba, como se espera cuando las reglas se eligen en el mismo conjunto en que se minan.

Para la pregunta de repetición calculamos soporte, confianza y lift de cada una de las 186 reglas en cada año de 2020 a 2024, con los datos de entrenamiento. Usamos solo el entrenamiento para que la prueba no influya en la elección. Una regla se repite si su lift es mayor que 1 en al menos 4 de los 5 años."""

T["m9"] = """### 9. Cómo elegir las reglas finales

Las 186 reglas se repiten: 170 tienen lift mayor que 1 en los cinco años y 16 en cuatro. Cada regla tiene en mediana 22 casos por año, por lo que el lift anual es ruidoso. Algún año tiene lift 0,00, aunque esa regla cumple el criterio en los otros cuatro. Como el criterio de repetición no separa reglas, hace falta otro para quedarnos con unas 15 que se puedan interpretar.

Ordenamos las reglas por lift en entrenamiento. Tomar las 15 primeras daría reglas casi iguales entre sí. La alternativa es recorrer la lista y conservar una regla solo si su similitud de Jaccard con las ya elegidas, medida sobre los siniestros que cubre, es menor que un umbral. Ese umbral no se fijó antes de minar: es una decisión posterior, por eso comparamos la lista sin diversificar con los umbrales 0,3, 0,5 y 0,9 y vemos cuánto depende de él."""

T["m10"] = """### 11. Reglas finales

Quedaron 15 reglas finales y las 15 se repiten. Tres usan ítems de fuga o de dos ruedas. De las 186 reglas, las tres con menor q son `tipo=ATROPELLO` solo (505 siniestros, confianza 33,1 %, lift 2,81 en entrenamiento y 3,74 en prueba), esa misma regla con `sexo=MASCULINO` y la combinación de atropello con imprudencia del peatón. Son más generales que las finales, que se ordenaron por lift y favorecen grupos pequeños. Todas están en `reglas_candidatas.csv`.

En las 15 finales, 10 incluyen `tipo=ATROPELLO`, 4 incluyen `causa=IMPRUDENCIA_DEL_PEATON` y 12 tienen al menos una de las dos. A continuación se muestran con su soporte, confianza, lift, q y los mismos valores en la prueba. El soporte es el porcentaje de siniestros que cumplen el antecedente y son graves."""

T["m11"] = """### 12. Lift en entrenamiento y en prueba

En entrenamiento, el lift de las finales va de 3,38 a 5,73 y la confianza de 39,8 % a 67,4 %. En prueba, entre las reglas con 10 o más casos, la confianza va de 26,7 % a 64,3 %. Los antecedentes cubren entre 9 y 26 siniestros y, con menos de 10, no se publican la confianza ni el lift (son 4 de las 15). Con tan pocos casos, el lift en prueba varía mucho de una regla a otra.

La figura 18 compara el lift de cada regla en los dos conjuntos. Las reglas con ítems de fuga o de dos ruedas llevan un asterisco."""

T["m12"] = """### 13. Lift por año

En la figura 18, las 15 reglas finales superan el lift 1 en la prueba. De las dos de motocicleta, una tiene lift 3,87; la otra tiene menos de 10 casos en la prueba y su lift no se publica. La más baja es `dist_colegio=>300m + vehiculo=dos_ruedas`, con 2,27, y entre las de atropello hay valores de 2,43 y 2,50 (`dia=Lunes + sexo=MASCULINO + tipo=ATROPELLO` y `edad=25-44 + maxspeed=desconocido + tipo=ATROPELLO`).

La figura 19 muestra el lift anual de cada regla final en entrenamiento. Sirve para ver si la asociación aparece cada año o depende de uno solo."""

T["m13"] = """### 14. Resumen de filtros

El cálculo muestra que las 15 reglas finales superan el lift 1 en los cinco años. La figura 19 no dibuja los años con menos de 10 casos del antecedente ni, en las reglas con un solo año así, el año visible de menor tamaño, para que no se puedan despejar los graves por diferencia con el total. De lo que sí se dibuja, el lift mínimo anual es 1,99, en `dist_colegio=>300m + tipo=ATROPELLO + ubicacion=TRAMO_DE_VIA_RECTA` en 2021, con 23 casos del antecedente ese año. Con 22 casos por regla y año en mediana, y hasta 4 en algún año, las diferencias entre años no deben leerse como tendencias.

La tabla siguiente reúne cuántas reglas quedan tras cada filtro, desde los conjuntos frecuentes hasta las 15 finales. Las dos últimas filas, sobre la prueba, son informativas y no forman parte de la cadena de filtros."""

T["m14"] = """### 15. Conclusiones para RQ3

De 302.026 reglas con confianza de al menos 0,25, solo 482 terminan en `grave=1`. Tras quitar redundancias quedan 186, y todas superan la prueba de Fisher con q menor que 0,05. Las 186 se repiten en al menos 4 de los 5 años. Con este criterio el filtro por año no descarta ninguna, así que es una condición débil y habría que exigir, por ejemplo, un lift mínimo anual mayor.

En la prueba, que no se usó para elegir, 177 reglas mantienen un lift mayor que 1 y 9 no se replican: cuatro incluyen `motocicleta=1` y tres `tipo=VOLCADURA`. Esas nueve son las asociaciones menos confiables. Las 15 reglas finales sí se replican en la prueba, con lift de 2,27 a 5,47 (sin contar las cuatro con menos de 10 casos en la prueba, cuyo lift no se publica).

Las reglas finales giran sobre dos ideas. La primera es el atropello, solo o con imprudencia del peatón, que concentra 12 de las 15 y los lifts más altos. La segunda es la motocicleta o el vehículo de dos ruedas, con 3 reglas, que dependen de ítems cuyo registro cambió en 2023 y se interpretan con cuidado. Estas reglas describen asociaciones y no demuestran causas.

Limitaciones. Los grupos que cubren las reglas finales son pequeños: entre 9 y 26 casos en la prueba. Las reglas se ordenaron por lift en el mismo conjunto en que se minaron, así que el lift de entrenamiento tiende a exagerar. La lista de 15 depende del umbral de Jaccard: con 0,3 coinciden 12 reglas y con 0,9 coinciden 8. Dos ruedas y fuga se marcaron con el cambio de registro de 2023 como motivo, pero no medimos ese cambio aquí."""

T["m9b"] = """### 10. Selección con diversificación

Sin diversificar, las 15 primeras por lift incluyen 6 con `tipo=ATROPELLO`, las 15 son de atropello o imprudencia del peatón y cubren en conjunto 175 siniestros del entrenamiento. Solo 4 coinciden con las elegidas. Con el umbral 0,5 también hay 15 reglas, 10 con `tipo=ATROPELLO`, 12 de atropello o imprudencia del peatón y 528 siniestros cubiertos, unas tres veces más. Entran así reglas de otros temas, como la motocicleta.

La lista depende del umbral: con 0,3 coinciden 12 de las 15 y con 0,9 coinciden 8. El umbral 0,3 cubre más siniestros (585) y solo 10 reglas son de atropello o imprudencia del peatón. Elegimos 0,5 como punto intermedio, que evita reglas casi duplicadas sin eliminar variantes útiles. Es una elección razonable y no la única, así que las conclusiones se apoyan en los temas que se repiten (atropello y motocicleta) y no en cada regla por separado."""

(Path(__file__).resolve().parent / "textos_06.json").write_text(
    json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8"
)
