# Validación externa de opencode (tarea 8)

Comando, lanzado por el controlador (forma reconstruida a partir del registro de la sesión; desde el directorio de envío `/tmp/envio_t8`, con solo `PREGUNTA.md`, `spec.md`, `exp/` de cinco módulos, `resultados/` con métricas agregadas y `decisiones_y_desviaciones.md`; sin filas ni tablas por hexágono):

```
cd <directorio_de_envio> && opencode run -m opencode-go/deepseek-v4-pro "Lee PREGUNTA.md y responde lo que pide, revisando los demás archivos de este directorio."
```

opencode 2.4.2, modelo `opencode-go/deepseek-v4-pro`. La pregunta (`PREGUNTA.md`) pide buscar fugas, sobreajuste a la prueba, comparaciones injustas y conclusiones que las cifras no sostienen. Terminó con éxito.

Las trazas de lectura de la consola («→ Read …», «> build · deepseek-v4-pro», con códigos ANSI) quedaron en la salida de error y no se incluyen. El texto de la respuesta va íntegro, con la única edición que se indica abajo. Nota: según esas trazas, opencode también leyó `respuesta_codex.md` del mismo directorio; ese archivo venía de una corrida anterior detenida y estaba vacío cuando opencode lo leyó (la última traza de opencode es de las 05:17 y Codex escribió su respuesta a las 05:21). La respuesta no cita a Codex. La evaluación de cada objeción está en `experimentacion/REPORTE.md`, parte 6.

Única edición del texto: el valor de la métrica K12 de prueba antes de fusionar clases aparece como «[valor previo omitido]». Con los totales publicados, ese valor despeja los graves de una clase de la prueba con n = 8, y la regla de privacidad del proyecto lo impide (ver la decisión de la tarea 5).

---

He revisado `PREGUNTA.md`, `spec.md`, `decisiones_y_desviaciones.md`, los CSV de `resultados/` y el código de `exp/`. Abajo está la validación externa solicitada. No modifiqué ningún archivo.

Antes de las objeciones, una limitación importante de esta revisión: `exp/ronda2.py` importa `exp.vistas`, `exp.ronda1`, `exp.modelos` y `exp.base_nacional`, que **no están en el directorio** (solo hay `agrupamiento.py`, `nacional.py`, `protocolo.py`, `reglas_exp.py`, `ronda2.py`). Por tanto no puedo verificar la definición exacta de cada vista (`VISTAS`) ni las columnas que entran como predictoras; las fugas se evalúan sobre lo que sí está versionado aquí.

---

## Objeciones

### 1. (Crítica) La «mejora clara» de los modelos nacionales no se sostiene en la prueba

- **Gravedad:** crítica (es el hallazgo central de toda la etapa).
- **Archivo/línea:** `resultados/registro_experimentos.csv` líneas 25–27, 49–51 (nota «mejora clara»); contrastar con `resultados/e02_prueba_arica.csv` líneas 2–8 y `resultados/e02_temporal.csv` líneas 2–11.
- **Evidencia:** En CV la mejora sí es clara: `R2_C24 vs_C01 = +0,0519 [+0,0215; +0,0781]`. Pero en la prueba, la diferencia frente al modelo actual **no excluye 0** en ningún finalista:
  - `R2_C24`: PR-AUC 0,414 vs 0,375 → dif +0,039 **[−0,019; +0,094]** (incluye 0).
  - `R2_C26`: +0,042 **[−0,010; +0,091]** (incluye 0).
  - `R2_C03`: +0,027 **[−0,005; +0,057]**; `R2_C09`: +0,029 **[−0,005; +0,062]** (incluyen 0).
  - `R2_C14`: −0,011 **[−0,060; +0,037]** (punto estimado negativo).
  - El único resultado «claro» en prueba es `R2_C27` (antes del hecho) que **empeora** claramente (−0,209).
  - La comprobación temporal (entrena 2020–2023, predice 2024) da `clara=False` para todos los nacionales (`e02_temporal.csv`: +0,007 a +0,014, IC que incluyen 0).
- **Qué corregir:** Aplicar la regla que el propio protocolo fija en `spec.md` §5 (regla 4) y §5.2 («una mejora se declara solo si es consistente: CV **y** prueba con IC que excluya 0; si el IC se solapa con el actual, decir “sin diferencia clara”»). Declarar: «mejora clara en CV (+0,05), no confirmada en la prueba (IC incluye 0, test de 144 graves poco potente, ±0,08); se necesita una prueba mayor o un periodo adicional». Cualquier redacción del informe que diga «mejora clara en la prueba» o «el modelo nacional supera claramente al actual» no la sostienen las cifras.

### 2. (Importante) `n_vehiculos` y `n_conductores_hombres` son conteos de personas, contra el anti-objetivo

- **Gravedad:** importante.
- **Archivo/línea:** `spec.md` línea 76 (anti-objetivo: «conteos de pasajeros o de personas por siniestro: se registran más cuando hay lesionados») vs. línea 237 (autorización de «número de vehículos (conductores registrados…)»). Vista en `resultados/finalistas.json` líneas 58 (R2_C24 `nacional_detalle+composicion`); variables en `exp/agrupamiento.py` líneas 119–125 (`n_vehiculos`, `n_conductores_hombres`).
- **Evidencia:** `n_conductores_hombres` es literalmente un conteo de personas (conductores varones) derivado de la tabla `personas`; `n_vehiculos` es un conteo de conductores. El anti-objetivo de la spec los prohíbe como «conteos de personas». La mitigación existe: `SENS_R2_C24` (registro línea 52) quita esas dos columnas y **aun así** sigue «mejora clara» (+0,0505 [+0,021; +0,077]). Por eso no es crítica: la conclusión principal sobrevive sin ellas.
- **Qué corregir:** Reescribir el anti-objetivo para distinguir explícitamente «conductores/vehículos» (permitidos, se registran parejo) de «pasajeros/personas totales» (prohibidos), y declarar en el informe que (a) la mejora persiste al quitar `n_vehiculos`/`n_conductores_hombres` y (b) el valor absoluto de PR-AUC (0,414) puede estar algo inflado si esos conteos correlacionan con la gravedad.

### 3. (Importante) La prueba se abrió/recalculó varias veces

- **Gravedad:** importante.
- **Archivo/línea:** `decisiones_y_desviaciones.md` líneas 42–45 (Task 5: «doble ejecución con prueba abierta», «tercera apertura»), línea 49 (la métrica de prueba K12 **cambió** [valor previo omitido] → 0,085 por una fusión posterior), línea 63 (Task 6: «2.ª apertura»).
- **Evidencia:** El protocolo (`spec.md` §5) dice que la prueba se mira **una sola vez** con finalistas congelados. En clustering la métrica de prueba cambió por un arreglo post-apertura, y en reglas se declaró una segunda apertura. Aunque se argumenta que `finalistas.json` queda byte-idéntico y determinista, el riesgo de «elegir con la prueba» (anti-objetivo de la spec) queda comprometido.
- **Qué corregir:** Congelar las métricas de prueba calculadas la primera vez y no recalcular celdas posteriores a `abrir_prueba`; toda re-ejecución debe registrarse como apertura adicional y quedar documentada, no solo «declarada» en el ledger interno.

### 4. (Importante) Las reglas no generalizan: 88 % de F2_R07 fuera del IC de entrenamiento

- **Gravedad:** importante.
- **Archivo/línea:** `resultados/e04_prueba_arica.csv` línea 3 (F2_R07) y línea 2 (F1_R03); reglas en `resultados/finalistas.json` líneas 341–567.
- **Evidencia:** F2_R07 (25 reglas): lift mediano cae de 2,46 (entrenamiento) a **1,82** (prueba), confianza de 0,289 a 0,214, y `pct_conf_dentro_ic = 12 %` (solo 3 de 25 reglas tienen la confianza de prueba dentro del IC de entrenamiento). F1_R03: `25 %`. Es una señal clara de sobreajuste/sobreselección de las reglas a la muestra de entrenamiento.
- **Qué corregir:** Presentar las reglas como descriptivas con advertencia explícita de que su confianza en prueba cae sistemáticamente y la mayoría no se reproduce dentro de su IC; no afirmar que son «robustas» ni que se repiten de forma estable (el `pct_se_repite=100` se refiere a años de *entrenamiento*, no a la prueba).

### 5. (Importante) La comparación de clustering omite la línea base «agrupar por tipo», que supera a las tipologías

- **Gravedad:** importante.
- **Archivo/línea:** `resultados/e03_comparativo.csv` líneas 77–78 (BASE_TIPO V corr 0,291; BASE_TIPO_FRANJA 0,319) vs. líneas 66–67 (R2_K03 0,173; R2_K05 0,145); `resultados/e03_prueba_arica.csv` (solo compara contra REF = k-means k=4).
- **Evidencia:** La línea base trivial «un grupo por tipo de siniestro» separa la gravedad **más** que cualquier tipología finalista (V de Cramér corregido 0,291 vs 0,173/0,145). En la prueba (`e03_prueba_arica.csv`) la comparación es contra `REF` (k-means k=4, V 0,055), que es una referencia débil; la línea base por tipo no aparece en la prueba. El equipo lo reconoció (`decisiones_y_desviaciones.md` línea 43 I1 y línea 47), pero la tabla de prueba no refleja la comparación más exigente.
- **Qué corregir:** Incluir la línea base por tipo en la comparación de prueba (o declarar explícitamente en el reporte que las tipologías **no** superan agrupar por tipo y que su valor es descriptivo). Si el REPORTE presenta el clustering como hallazgo de «tipologías» sin ese contraste, es una comparación injusta.

### 6. (Importante) El Brier rotulado «diferencia clara en la prueba» no lo sostienen los IC dados

- **Gravedad:** importante (o menor si es solo un rótulo).
- **Archivo/línea:** `decisiones_y_desviaciones.md` línea 37 («Brier de C26 se rotula “diferencia clara en la prueba”»); `resultados/e02_prueba_arica.csv` línea 2 (ACTUAL) y línea 8 (R2_C26).
- **Evidencia:** ACTUAL Brier 0,0876 [0,0761; 0,0987]; R2_C26 0,0840 [0,0730; 0,0951]; R2_C24 0,0847 [0,0732; 0,0960]. Los IC marginales se solapan ampliamente, así que «diferencia clara» no se sostiene con las cifras aportadas (no hay IC pareado de Brier en los resultados entregados).
- **Qué corregir:** O bien calcular un IC pareado de Brier que excluya 0, o rotular «sin diferencia clara en Brier». No afirmar «diferencia clara» apoyándose en IC marginales solapados.

### 7. (Menor) `pr_auc_cv_sin_privacidad` erróneo en `finalistas.json`

- **Gravedad:** menor.
- **Archivo/línea:** `resultados/finalistas.json` líneas 241 (F1_R03 = 0,232649) y 322 (F2_R07 = 0,274722); `registro_experimentos.csv` líneas 88 (R03_mejor_sin_privacidad = 0,275) y 91 (R07_mejor_sin_privacidad = 0,292).
- **Evidencia:** El campo «sin privacidad» duplica el valor «con privacidad» en lugar del valor real sin privacidad (0,275 / 0,292). Fue detectado (decisión línea 62) pero queda sin corregir en el JSON.
- **Qué corregir:** Corregir el valor o eliminar la clave; no dejar una métrica errónea en un archivo versionado que se usa para el reporte.

### 8. (Menor) El desempate «menos columnas» eligió C03 y dejó fuera de la prueba el mejor CV y el «antes del hecho» con OSM de Arica

- **Gravedad:** menor.
- **Archivo/línea:** `resultados/finalistas.json` líneas 4–26 (R2_C03 ganador CV 0,389) vs. 101–124 (R2_C09 segundo CV 0,391); `exp/ronda2.py` líneas 766–830 (`elegir_finalistas`).
- **Evidencia:** En la prueba, R2_C09 (0,404, recall 0,69) supera a R2_C03 (0,402, recall 0,51), aunque el empate en CV se resolvió a favor de C03 por tener menos columnas. Además C16 (antes del hecho **con OSM de Arica**, CV 0,181) quedó fuera de los 6 finalistas y la prueba del escenario «antes del hecho» solo muestra el nacional R2_C27 (0,166), no el modelo Arica+OSM.
- **Qué corregir:** Revisar si el criterio «más simple» es el adecuado cuando la diferencia de CV es tan pequeña y el recall importa para la app; documentar que el escenario «antes del hecho» de Arica con OSM no se evaluó en prueba.

### 9. (Menor) La comprobación temporal usa hiperparámetros seleccionados con 2024 incluido

- **Gravedad:** menor.
- **Archivo/línea:** `exp/ronda2.py` líneas 402–458 (`ajustar_pais_r2`: partición 80/20 del país **sin restringir año**) y líneas 538–540 (`validacion_temporal` 2020–2023 → 2024).
- **Evidencia:** Para los modelos nacionales, los hiperparámetros se eligen con un 80/20 que incluye 2024 (del país, no de Arica), y luego se «comprueba» entrenando 2020–2023. La comprobación temporal queda parcialmente viciada por esa selección.
- **Qué corregir:** Seleccionar los hiperparámetros del nacional solo con años ≤ 2023 para la comprobación temporal, o declarar explícitamente la limitación.

---

## Conclusiones que sí están bien sostenidas

1. **El desbalance no es la causa principal del techo.** El bloque C28–C40 (`registro_experimentos.csv` líneas 29–41) muestra que SMOTENC, oversampling, submuestreo 1:1 e *instance hardness* son «sin diferencia clara» o claramente peores (−0,098 para instance hardness); como PR-AUC no depende del umbral, los pesos de clase quedan dentro del ruido. Bien sostenido.

2. **«Antes del hecho» (solo lugar/fecha/hora/vía) es inservible para anticipar gravedad.** R2_C27 0,166 en prueba (IC [0,131; 0,219]) y C16 0,181 CV, apenas por encima del dummy 0,118 y muy por debajo del actual 0,375. Bien sostenido y honesto.

3. **Las colisiones/choques concentran el error.** PR-AUC en ese subgrupo es ~0,23–0,27 (frente a ~0,39 global) y el nacional lo sube a 0,264 en prueba (recall 0,31 vs 0,15 del actual). Sostenido, aunque la mejora ahí es modesta.

4. **El clustering no supera agrupar por tipo (resultado negativo/descriptivo).** BASE_TIPO 0,291 vs R2_K03 0,173 (en entrenamiento). Es una conclusión honesta y está declarada.

5. **Ninguna regla alcanza al clasificador C01.** Todas las `dif_vs_c01` son negativas (F2_R07 −0,089). Las reglas tienen valor descriptivo, no competitivo. Sostenido.

6. **Más datos nacionales reales ayudan en CV.** C24/C25/C26 superan a C01/C02 por ~+0,05 con IC que excluye 0 **en CV** (y la comparación se hace contra los controles correctos, con y sin OSM, y contra `detalle+composicion` de Arica). Sostenido *en CV*, con la reserva de la objeción 1 (no confirmado en prueba).

7. **La privacidad de los hexágonos está bien tratada al final.** Los graves/% solo se publican con n ≥ 10 y el Gi* se restringe a celdas publicables (`exp/agrupamiento.py` líneas 1248–1287; `decisiones` líneas 44 y 50). Fue un problema crítico detectado (línea 43) y corregido.

---

**Resumen de prioridades:** el punto que más importa corregir es el **1** (la mejora es clara en CV pero *no* en la prueba ni en la temporal; el informe debe decirlo con esa distinción). Le siguen el **2** (conteos de personas como predictores) y el **3** (reaperturas de la prueba). Las objeciones 7–9 son de integridad de datos y de detalle metodológico.
