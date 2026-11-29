# 06. Reglas de asociación hacia siniestros graves

Este documento explica el notebook [`06_reglas.ipynb`](../notebooks/06_reglas.ipynb) paso a paso. Responde la pregunta de investigación 3: qué combinaciones de condiciones se asocian con que un siniestro sea grave (`grave=1`) y si esas asociaciones se repiten entre 2020 y 2024.

Una **regla de asociación** tiene la forma «si ocurre A y B, entonces grave». Se mide con tres números:

- **Soporte**: proporción de siniestros que cumplen la regla completa (antecedente y grave).
- **Confianza**: de los siniestros que cumplen el antecedente, qué proporción es grave.
- **Lift**: cuántas veces es más frecuente lo grave cuando se cumple el antecedente que en el total. Un lift de 1 significa que no hay asociación.

## Datos y partición

Se usa `transacciones_reglas.csv`: 6.129 siniestros, cada uno con una lista de ítems `atributo=valor` (franja horaria, tipo, causa, vía, edad, vehículo, etc.) y el ítem `grave=0` o `grave=1`. El archivo no trae el año, así que se une por `id_siniestro` con `vista_clasificacion.csv`.

Las reglas se minan **solo con el entrenamiento** (4.903 siniestros, 11,77 % graves). La prueba (1.226 siniestros, 11,75 % graves) se usa una vez para volver a medir cada regla.

## Umbrales fijados antes de minar

| Umbral | Valor | Significado |
|---|---|---|
| `min_support` | 0,005 | al menos 25 siniestros del entrenamiento (4.903) |
| `max_len` | 4 | antecedente de hasta 3 ítems |
| `min_conf` | 0,25 | cerca del doble de la tasa base |
| `min_lift` | 1,5 | |
| q de Benjamini-Hochberg | menor que 0,05 | |

## Pasos

1. **Matriz de ítems.** `reglas.a_matriz` convierte el texto con ítems separados por `;` en una matriz de verdadero y falso. Hay 74 ítems además de `grave=0` y `grave=1`.
2. **FP-Growth.** Encuentra 78.548 conjuntos frecuentes de hasta cuatro ítems y de ahí salen 302.026 reglas con confianza de al menos 0,25.
3. **Reglas hacia grave.** `reglas.hacia_grave` deja las que terminan exactamente en `grave=1`, sin `grave=` en el antecedente y sin antecedentes solo desconocidos: quedan 482. Esos tres filtros y el lift mínimo no quitaron ninguna más, porque una confianza de 0,25 ya implica un lift cercano a 2,1.
4. **Redundancia.** `reglas.sin_redundancia` descarta una regla si otra con un subconjunto propio de su antecedente tiene un lift igual o mayor. Pasan de 482 a 186.
5. **Significancia.** Prueba exacta de Fisher unilateral por regla, con corrección de Benjamini-Hochberg. Las 186 tienen q menor que 0,05.
6. **La prueba solo se reporta.** Se recalculan confianza y lift contra la tasa de graves de la prueba, pero no descartan ni ordenan ninguna regla. 177 de las 186 mantienen un lift mayor que 1 y 155 mantienen al menos 1,5. Las 9 que no se replican (4 con `motocicleta=1`, 3 con `tipo=VOLCADURA`) se listan en el notebook.
7. **Estabilidad por año.** Se calcula el lift de cada una de las 186 reglas en cada año con los datos de entrenamiento. Una regla «se repite» si su lift es mayor que 1 en al menos 4 de los 5 años. Las 186 se repiten (170 en los cinco años y 16 en cuatro), así que este filtro no separa reglas.
8. **Reglas finales.** Se ordenan por lift en entrenamiento y se eligen hasta 15 que cubren siniestros distintos (similitud de Jaccard menor que 0,5). El umbral es una decisión posterior al minado. Sin diversificar, las 15 primeras cubren 175 siniestros y todas son de atropello o imprudencia del peatón; con 0,5 cubren 528 y entran reglas de motocicleta. Con 0,3 coinciden 12 de las 15 finales y con 0,9 coinciden 8.

## Fuga y dos ruedas

Las reglas con ítems de fuga (`vehiculo=fuga_u_otro`) o de dos ruedas (`vehiculo=dos_ruedas`, `motocicleta=1`) se marcan en la columna `marca_registro_2023`, porque el registro de esos datos cambió en 2023. Son 27 de las 186 reglas y 3 de las 15 finales. `bicicleta=1` no se incluye en esta marca.

## Resultados

- Tras cada filtro quedan: 78.548 conjuntos frecuentes, 302.026 reglas, 482 hacia grave, 186 sin redundancia, 186 significativas, 186 que se repiten y 15 finales. Los conteos sobre la prueba (177 con lift mayor que 1 y 155 con al menos 1,5) son informativos.
- 12 de las 15 finales incluyen `tipo=ATROPELLO` o `causa=IMPRUDENCIA_DEL_PEATON`. Las otras tres incluyen motocicleta o dos ruedas.
- Las reglas más generales y de menor q, como `tipo=ATROPELLO` (505 siniestros, confianza 33,1 %, lift 2,81), están en `reglas_candidatas.csv`.

## Archivos generados

En `resultados/reglas/`:

- `reglas_candidatas.csv`: las 186 reglas tras quitar la redundancia, con p de Fisher y q.
- `reglas_finales.csv`: las 15 reglas finales con sus métricas en entrenamiento y prueba, los años con lift mayor que 1 y la marca de 2023.
- `reglas_por_anio.csv`: soporte, confianza y lift de las reglas finales en cada año.
- `conteo_filtros.csv`: reglas que quedan tras cada paso, con una columna que distingue los filtros de los conteos informativos.

En `informe/figuras/`: `fig18_reglas_lift_entrenamiento_prueba.png` y `fig19_reglas_lift_por_anio.png`.

## Limitaciones

- Las reglas finales cubren entre 9 y 26 siniestros en la prueba, así que su lift en prueba es muy variable.
- La lista de 15 depende del umbral de Jaccard.
- Se ordenaron por lift en el mismo conjunto en que se minaron, por lo que el lift de entrenamiento tiende a ser optimista.
- Con una mediana de 22 casos por regla y año, las diferencias entre años no son tendencias.
- Las reglas describen asociaciones, no causas.
