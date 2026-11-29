# 07. Contexto nacional

Este documento explica el notebook [`07_contexto_nacional.ipynb`](../notebooks/07_contexto_nacional.ipynb). Cubre el objetivo 5 del proyecto: comprobar si los patrones de gravedad de Arica y Parinacota se repiten en el Norte, en el Centro-Sur y en el país. El notebook no entrena modelos. Solo cuenta siniestros y compara porcentajes.

Todas las cifras de este documento salen de las celdas ejecutadas del notebook y de `resultados/contexto/`.

---

## Qué se comparó

Se usa el archivo nacional de siniestros (`siniestros_nacional_2020_2025.csv`) con los años 2020 a 2024. Hay 367.527 siniestros en 16 regiones, y 6.129 son de Arica, con 721 graves. Esas dos cifras de Arica coinciden con las de la fase 1, y el notebook se detiene si no coinciden.

Un siniestro es **grave** si tiene al menos un fallecido o un lesionado grave, igual que en `01_integracion`.

Se comparan cuatro **ámbitos**:

| Ámbito | Qué incluye |
|---|---|
| Arica y Parinacota | La región. |
| Norte | Arica y Parinacota, Tarapacá, Antofagasta, Atacama y Coquimbo. |
| Centro-Sur | Las otras once regiones. |
| País | Las 16 regiones. Es la suma del Norte y el Centro-Sur. |

Arica queda dentro del Norte y del país. La fase 1 solo la había contrastado con el país. El Norte y el Centro-Sur son una definición propia de este notebook.

Cada ámbito se compara de tres maneras: por año, por tipo de siniestro (`ATROPELLO`, `CHOQUE`, `COLISION`, `VOLCADURA` y `OTRO TIPO`, agrupados igual que `tipo_grupo` en la vista de clasificación) y por zona (urbana o rural).

## Cómo se mide la diferencia

- **Porcentaje grave** = siniestros graves / siniestros, en escala de 0 a 100.
- **Intervalo de Wilson al 95 %.** Es el rango en que probablemente cae el porcentaje real. Se usa porque funciona bien con muestras pequeñas, y las de Arica lo son: entre 896 y 1.412 siniestros por año. Si dos intervalos no se cruzan, la diferencia entre los porcentajes no es un asunto de azar.
- **Prueba chi cuadrado** de Pearson sobre una tabla de 2×2 (graves y no graves, Arica y comparador). Responde si la diferencia entre dos porcentajes es más grande de lo que se esperaría por azar.
- **Resto del país.** Arica forma parte del país. Si se la comparara con el país entero, se compararía consigo misma. Por eso el comparador principal es el resto del país (país menos Arica). También se hace la prueba frente al resto del Norte y frente al Centro-Sur.
- **Corrección de Bonferroni.** Con varias pruebas, alguna puede salir significativa solo por suerte. Dentro de cada grupo de pruebas (cinco años, cinco tipos o dos zonas) se multiplica el valor p por el número de pruebas del grupo. El total del periodo es una sola prueba y no se corrige.

## Qué salió

| Ámbito | % grave 2020-2024 | IC 95 % |
|---|---|---|
| Arica y Parinacota | 11,76 | 10,98 a 12,59 |
| Norte | 9,72 | 9,47 a 9,99 |
| Centro-Sur | 10,06 | 9,96 a 10,17 |
| País | 10,02 | 9,92 a 10,11 |

- **Total del periodo.** Arica queda sobre los otros tres ámbitos, y su intervalo no se cruza con ninguno. Frente al resto del país la diferencia es de 1,78 puntos porcentuales (11,76 % frente a 9,99 %; p = 4,26e-06).
- **Por año.** Arica queda sobre el país los cinco años, pero la diferencia solo es significativa en 2022 (13,07 %) y 2023 (13,28 %). En 2020, 2021 y 2024 los intervalos se cruzan.
- **Por zona.** La brecha está en zona urbana: 10,53 % en Arica frente a 7,99 % en el resto del país (p ajustado = 7,34e-11). En zona rural no hay diferencia (17,92 % frente a 17,25 %).
- **Por tipo.** Arica supera al país en atropellos (35,19 % frente a 31,72 % en el resto del país), volcaduras (27,57 % frente a 22,68 %) y colisiones. Ninguna diferencia por tipo es significativa tras la corrección. La más cercana es la de volcaduras (p ajustado = 0,055).
- **Mezcla de tipos.** Arica tiene más atropellos (10,2 % de sus siniestros, frente a 6,9 % en el país) y menos colisiones. Con su mezcla de tipos y los porcentajes por tipo del país, Arica tendría 10,91 % de graves en lugar de 11,76 %. La mezcla explica cerca de la mitad de la diferencia con el país.

## Cómo leer el archivo `comparacion_nacional.csv`

Está en formato largo: una fila por ámbito, dimensión, categoría y año.

| Columna | Contenido |
|---|---|
| `dimension` | `total`, `tipo` o `zona`. |
| `categoria` | `todos` en la dimensión total, o el tipo o la zona. |
| `ambito` | Uno de los cuatro ámbitos. |
| `anio` | Un año, o `2020-2024` para la fila que resume todo el periodo. |
| `n`, `graves` | Siniestros y siniestros graves. |
| `pct`, `ic_inf`, `ic_sup` | Porcentaje grave y límites del intervalo de Wilson, de 0 a 100. |

Las filas por tipo y por zona solo existen para el periodo completo (`anio = 2020-2024`). Para sumar a Arica sin contar dos veces, hay que excluir la fila `2020-2024` de la dimensión `total`: los cinco años suman 6.129 y la fila del periodo vale lo mismo.

`pruebas_arica.csv` guarda las pruebas: contraste, porcentajes de Arica y del comparador, diferencia en puntos porcentuales, chi cuadrado, valor p y valor p con Bonferroni.

Las figuras son `fig20_porcentaje_grave_por_ambito.png` (por año y total del periodo) y `fig21_porcentaje_grave_tipo_zona.png`.

## Limitaciones

- **Registro.** Los siniestros los registra Carabineros, y el criterio para anotar a un lesionado como grave o leve, o para registrar un siniestro sin lesionados, puede diferir entre regiones. Un registro más completo de los siniestros leves baja el porcentaje grave aunque el riesgo sea el mismo. Por eso la diferencia de Arica no se interpreta como que sus calles sean más peligrosas.
- **Ámbitos que se solapan.** Las pruebas restan a Arica del comparador, pero los intervalos de las figuras usan el Norte y el país completos.
- **Muestras pequeñas.** Los intervalos de Arica por año y por tipo son anchos, y las pruebas detectan solo diferencias grandes.
- **Solo descriptivo.** No se controla por hora, vía ni condiciones. Solo se calculó, de forma indirecta, cuánto explican la mezcla de tipos y la de zonas.
- **Macrozonas.** El Norte y el Centro-Sur son una decisión del equipo. Con otra frontera, el Norte cambiaría.

Fuente: CONASET, Base de Siniestros, a partir de registros de Carabineros (OS2), ArcGIS Hub, descarga del 10-11-2026.
