# Validación externa de Codex (tarea 8)

Comando (lanzado por el controlador desde el directorio de envío `/tmp/envio_t8`, con solo `PREGUNTA.md`, `spec.md`, `exp/` de cinco módulos, `resultados/` con métricas agregadas y `decisiones_y_desviaciones.md`; sin filas ni tablas por hexágono):

```
codex exec -m gpt-6-luna -c model_reasoning_effort=high -s read-only --skip-git-repo-check -C <directorio_de_envio> -o <salida> "Lee PREGUNTA.md y responde lo que pide, revisando los demás archivos de este directorio."
```

codex-cli 0.172.0, modelo `gpt-6-luna`, esfuerzo de razonamiento `high`, sandbox de solo lectura. La pregunta (`PREGUNTA.md`) pide buscar fugas, sobreajuste a la prueba, comparaciones injustas y conclusiones que las cifras no sostienen. Terminó con éxito. Abajo, la respuesta íntegra (con la única edición que se indica abajo); después, la consulta de seguimiento. La evaluación de cada objeción está en `experimentacion/REPORTE.md`, parte 6.

Única edición del texto: el valor de la métrica K12 de prueba antes de fusionar clases aparece como «[valor previo omitido]». Con los totales publicados, ese valor despeja los graves de una clase de la prueba con n = 8, y la regla de privacidad del proyecto lo impide (ver la decisión de la tarea 5).

---

## Respuesta 1: validación general

## Objeciones

- **Importante — la prueba de clustering se abrió más de una vez y cambió una métrica.** `decisiones_y_desviaciones.md:43–52` registra una doble ejecución con la prueba abierta; luego autoriza otra ejecución si `finalistas.json` permanece idéntico. También documenta que la métrica de K12 cambió de [valor previo omitido] a 0,085 tras fusionar grupos pequeños. La tabla actual `resultados/e03_prueba_arica.csv` muestra 0,0848. Esto no demuestra que se escogiera el modelo mirando la prueba, pero sí que la evaluación dejó de ser una confirmación única e intacta. **Corregiría** presentando las aperturas y ambos resultados, marcando la cifra posterior como análisis exploratorio y reservando otra muestra para una confirmación independiente.

- **Importante — la auditoría de fugas en las variables queda incompleta con los archivos entregados.** `exp/ronda2.py:84` importa `VISTAS` de `exp.vistas`; `exp/reglas_exp.py:40` importa `exp.base_nacional`; y `exp/agrupamiento.py:30` importa `exp.registro`. Ninguno de esos tres módulos está en `exp/`. En particular, falta el archivo que define las columnas de cada vista, así que no se puede comprobar su construcción ni descartar transformaciones derivadas del resultado. En el código visible, `ronda2.py:925–934` sí excluye `grave` de las columnas que ve el modelo. **Corregiría** incluyendo los módulos faltantes y verificando cada vista contra la lista de variables prohibidas de `spec.md:72–76`.

- **Importante — la búsqueda corta pudo dejar fuera candidatos antes del afinado.** El registro de decisiones (`decisiones_y_desviaciones.md:23–24`) reconoce búsquedas de menos de 20 combinaciones en algunos candidatos de la primera ronda; el protocolo fija del orden de 20–40 (`spec.md:117–121`). Los finalistas recibieron luego 60 combinaciones, según `resultados/finalistas.json`, pero eso no recupera alternativas que la primera ronda pudo haber excluido. **Limitaría** la conclusión a los candidatos que llegaron a la lista final; si se busca sostener que se encontró el mejor rendimiento posible, repetiría la criba con un presupuesto comparable para todos.

- **Menor — seis finalistas implican varias comparaciones con el mismo conjunto de prueba.** El diseño limita la lista a seis y pide comparar contra el modelo actual (`spec.md:153–160`). Los intervalos pareados de `resultados/e02_prueba_arica.csv` no muestran una mejora clara: por ejemplo, C03 tiene diferencia +0,0265 con IC [−0,0054; 0,0574] y C24 +0,0389 con IC [−0,0186; 0,0940]. Como ningún intervalo excluye cero, no veo una mejora positiva declarada que parezca producto de la multiplicidad. **Corregiría** predefiniendo un contraste principal y etiquetando las demás comparaciones como exploratorias, especialmente si se reanaliza la prueba.

- **Menor — el diagnóstico de 92 filas de prueba es post hoc.** `decisiones_y_desviaciones.md:65` autoriza contar la zona de esas filas sin consultar gravedad ni calcular métricas. El registro es transparente y no indica que se cambiara el modelo, pero ese diagnóstico no sirve como confirmación independiente de una hipótesis surgida después de abrir la prueba. **Lo presentaría** como exploratorio y no como evidencia confirmatoria.

- **Menor — no se pueden comparar directamente las PR-AUC de Arica y del país como si midieran el mismo caso.** Las tablas `resultados/e02_prueba_arica.csv` y `resultados/e02_prueba_nacional.csv` corresponden a poblaciones y prevalencias distintas; por ejemplo, C24 obtiene 0,414 en Arica y 0,404 en la prueba nacional. El protocolo correctamente pide reportarlas por separado (`spec.md:165–175`). **Mantendría** esa separación y evitaría interpretar la similitud numérica como equivalencia de rendimiento.

## Conclusiones que sí están sostenidas

- En la prueba de Arica, **ningún finalista de clasificación muestra una mejora clara de PR-AUC frente al modelo actual** según los intervalos pareados publicados. El modelo «antes del hecho» R2_C27 rinde claramente peor: diferencia −0,2089, IC [−0,2856; −0,1330] (`resultados/e02_prueba_arica.csv`).

- Los resultados temporales tampoco muestran una mejora clara de los finalistas sobre el modelo actual: los intervalos de C03 y C24 incluyen cero (`resultados/e02_temporal.csv`).

- Las reglas mejoraron entre rondas en CV: F2_R07 subió 0,0269, IC [0,0116; 0,0418] (`resultados/e04_ronda2_vs_ronda1.csv`). Aun así, como clasificador queda por debajo de C01 en CV: diferencia −0,0892, IC [−0,1189; −0,0600] (`resultados/e04_comparativo.csv`). Su utilidad descriptiva puede ser distinta de su rendimiento predictivo.

- En clustering, K03 y K05 muestran mayor asociación con la gravedad que la referencia en la prueba, según sus diferencias de V de Cramér corregido e intervalos (`resultados/e03_prueba_arica.csv`). Eso respalda una **asociación descriptiva** entre las tipologías y gravedad; no demuestra causalidad ni capacidad de anticipar el resultado.

- La descomposición nacional de la diferencia de gravedad entre Arica y el resto del país es descriptiva y trae intervalos (`resultados/e05_descomposicion.csv`). Por ejemplo, para tipo, la diferencia es 1,78 puntos porcentuales, IC [0,96; 2,55]. No la interpretaría como efecto causal.

**Límite de esta revisión:** `exp/vistas.py`, `exp/base_nacional.py` y `exp/registro.py` no están en el directorio, y `respuesta_codex.md` y `respuesta_opencode_raw.md` están vacíos. Por eso no puedo verificar aquí la construcción completa de predictores ni corroborar una validación externa sustantiva. No modifiqué archivos.
---

## Respuesta 2: seguimiento sobre fugas en las vistas

Codex avisó que el primer paquete no traía `exp/vistas.py`, `exp/base_nacional.py` ni `exp/registro.py`. Se hizo una sola consulta corta de seguimiento desde un directorio de envío nuevo (`/tmp/envio_t8_fugas`) con esos tres módulos, `siniestros/config.py` (define `GRUPOS` y `CONJUNTOS`, que `vistas.py` importa), la spec y una `PREGUNTA.md` nueva. No llevaba filas de datos ni resultados.

Comando:

```
codex exec -m gpt-6-luna -c model_reasoning_effort=high -s read-only --skip-git-repo-check -C <directorio_de_envio_fugas> -o <salida> "Lee PREGUNTA.md y responde lo que pide, revisando los demás archivos de este directorio."
```

La pregunta: ¿alguna vista de `VISTAS`, o alguna columna que construye `base_nacional.py`, usa directa o indirectamente una variable prohibida por la spec (conteos de víctimas, derivados de ellos, conteos de pasajeros o de personas por siniestro)? En particular `n_vehiculos`, `n_conductores_hombres`, `simetria_vehicular`, `asimetria_masa` y `categoria_detalle`. Respuesta en menos de 400 palabras.

Respuesta íntegra (los enlaces apuntan al directorio de envío temporal; las líneas corresponden a los archivos del repositorio en el commit 1a39fc0):

**Sí: hay dos entradas que conviene corregir o aclarar antes de usar las vistas.** No encontré que las cinco variables destacadas incorporen pasajeros, peatones o lesiones.

- **Importante — `bicicleta` y `motocicleta`.** [vistas.py](</C:/Users/ALUMNO~1.LAP/AppData/Local/Temp/envio_t8_fugas/exp/vistas.py:32>) las incluye en `PARTE` y varias vistas. [base_nacional.py](</C:/Users/ALUMNO~1.LAP/AppData/Local/Temp/envio_t8_fugas/exp/base_nacional.py:60>) las mapea desde `Bicicleta` y `Motociclet` de la tabla de siniestros, y las copia a la base en las líneas 435–436. El código no demuestra que sean conteos de víctimas, pero tampoco que se limiten a conductores. La spec permite presencia de vehículos calculada desde conductores. **Corregiría** esas vistas para usar `hay_bici` y `hay_moto`, que sí se derivan de categorías de conductores, o excluiría las columnas originales hasta confirmar su definición.

- **Menor, interpretación estricta — `con_conductor`.** [config.py](</C:/Users/ALUMNO~1.LAP/AppData/Local/Temp/envio_t8_fugas/siniestros/config.py:31>) lo incluye en las vistas con conductor. [base_nacional.py](</C:/Users/ALUMNO~1.LAP/AppData/Local/Temp/envio_t8_fugas/exp/base_nacional.py:343>) lo fija en 1 cuando hay filas de conductor y en 0 cuando no las hay (líneas 441–443). No cuenta pasajeros ni lesiones, pero codifica la presencia de personas registradas; si la prohibición cubre también indicadores derivados de ese conteo, lo quitaría.

**Las cinco variables consultadas sí son de conductores:** `n_vehiculos` y `n_conductores_hombres` agregan filas filtradas por `Calidad == "CONDUCTOR"`; `simetria_vehicular`, `asimetria_masa` y `categoria_detalle` se construyen con esas mismas filas ([base_nacional.py](</C:/Users/ALUMNO~1.LAP/AppData/Local/Temp/envio_t8_fugas/exp/base_nacional.py:270>), líneas 308–339 y 347–397). Esto coincide con la excepción explícita de la spec 5.3. `grave` sí se calcula con fallecidos y graves, pero queda como objetivo, no predictor: las listas de `VISTAS` no lo incluyen. La metodología de CONASET distingue bases de accidentes, personas y vehículos, así que confirmar el origen de las dos columnas originales es relevante. [CONASET](https://www.conaset.gob.cl/wp-content/uploads/2025/07/Informe-nacional-de-siniestros-en-Chile-2024.pdf#page=4)