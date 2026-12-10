Usando la skill **brainstorming** para estructurar la ideación, mientras leo los tres archivos de contexto en paralelo.
Leí los tres archivos. Dos supuestos antes de empezar: los nombres de las columnas de dimensión son propuestos, porque no tengo a la vista el esquema real de `base_nacional.csv`, y tomo "zona" en los dos sentidos que usa el contexto, urbana/rural y zonas geográficas (hexágonos).

## 1. Ideas para el notebook `e05`

**Privacidad, común a todas las tablas** (cada idea añade solo lo específico):

- Solo agregados: sin `lat`, `lon`, `x_utm_m`, `y_utm_m`, sin `id_siniestro`, sin direcciones en texto y sin fecha u hora exacta en los archivos con `hex_id`. La geometría de los hexágonos queda en `siniestros.privacidad.hexagonos` y la app la une por `hex_id`.
- `pct_grave` y sus límites van nulos si `n < 10`. Las categorías con `n < 10` no aparecen como fila: se fusionan en "Otros".
- Ningún archivo lleva el conteo de graves como columna; donde haga falta se deriva de `n` × `pct_grave` y solo con `n ≥ 30`.
- Cierre dentro de cada `ambito` (país o Arica): las filas de una tabla desagregada suman el `n` de la tabla agregada, con la misma definición de "Otros". Así, restar tablas nunca deja un grupo con `n < 10`. El "resto del país" nunca se publica.
- La app lee solo los `e05_*.csv`, nunca la tabla base.

Abrevio: **IC** son las columnas `pct_grave_lo` y `pct_grave_hi` (intervalo de confianza de Wilson); **dif** son `dif_pp`, `dif_lo` y `dif_hi` (intervalo de la diferencia entre dos proporciones).

1. **Gravedad por región**: `e05_region_wilson.csv` y `e05_fig_region_puntajes_ic.png`
   - Columnas: `region`, `n`, `pct_grave`, IC, dif contra el país, `q_valor`, `etiqueta`, `es_arica`.
   - Ciudadano: la figura ordena las 16 regiones con sus IC y la línea del país, y responde de un vistazo si Arica (11,8 %) está claramente por encima. También hace visible que la región más alta (Aysén, 13,3 %) puede tener un IC mucho más ancho que la Región Metropolitana.
   - Privacidad: 16 filas con miles de siniestros; sin desglose por comuna ni totales de graves en el archivo.

2. **Arica frente a comunas de tamaño similar**: `e05_comunas_parecidas.csv`
   - Columnas: `comuna`, `region`, `n`, `pct_grave`, IC, dif contra Arica, `es_arica`.
   - Ciudadano: comparar una ciudad con regiones enteras, que mezclan zonas rurales y otras ciudades, no es justo. Frente a comunas con un volumen parecido (por ejemplo, 3.000 a 12.000 siniestros en cinco años), la comparación sí lo es.
   - Privacidad: solo comunas con `n ≥ 1.000`; las más pequeñas no aparecen ni como fila "sin datos". El archivo no lleva totales regionales.

3. **Tipo de siniestro × zona urbana/rural**: `e05_tipo_zona_wilson.csv`, `e05_tipo_zona_diferencias.csv` y `e05_fig_tipo_arica_pais.png`
   - Columnas: `ambito`, `tipo_siniestro`, `zona`, `n`, `pct_grave`, IC. El archivo de diferencias añade, por tipo, la dif rural − urbana y la dif Arica − país.
   - Ciudadano: responde "en un siniestro de este tipo en una ruta rural, ¿qué tan probable es que sea grave?" y muestra en qué tipos Arica se parece al país. El tipo es la variable que mejor separa la gravedad (V de Cramér 0,29), así que es la tabla que más explica.
   - Privacidad: los tipos raros en Arica (incendio, caída) pueden tener `n < 10`; se fusionan en "Otros tipos" en todas las tablas de Arica, sin publicar totales por tipo por separado.

4. **Hora × día de la semana**: `e05_hora_dia_wilson.csv` y `e05_fig_hora_dia_calor.png`
   - Columnas: `ambito`, `dia_semana`, `franja_horaria`, `n`, `pct_grave`, IC, `pct_grave_base`, `lift` (porcentaje dividido por el promedio del ámbito), `etiqueta`.
   - Ciudadano: el mapa de calor, con un panel para el país y otro para Arica sobre la misma escala de color, responde qué días y a qué horas los siniestros son más graves. Las celdas grises dicen "sin datos suficientes".
   - Privacidad: en Arica, 24 × 7 celdas deja muchas con `n < 10`. Se usan franjas de 3 horas (56 celdas) y, si hace falta, días agrupados. Nunca se cruza con `hex_id`.

5. **Franjas horarias, Arica frente al país**: `e05_franjas_arica_vs_pais.csv` y `e05_fig_franjas_ic.png`
   - Columnas: `franja_horaria`, `n_pais`, `pct_pais`, IC, `n_arica`, `pct_arica`, IC, dif, `q_valor`, `etiqueta`, `graves_est_por_anio` (país y Arica).
   - Ciudadano: es la tabla de horarios que necesita la app: pocas filas, una etiqueta por franja ("más grave que el país", "sin diferencia clara", "menos grave") y un gráfico con IC. La columna de graves esperados por año evita leer un 25 % a las 3 de la mañana como "la hora con más graves", cuando a esa hora hay pocos siniestros.
   - Privacidad: 16 celdas grandes. `graves_est_por_anio` solo se publica con `n ≥ 30` y redondeado.

6. **Zonas peligrosas de Arica**: `e05_hexagonos_peligrosos_arica.csv` y `e05_fig_mapa_hexagonos_arica.png`
   - Columnas: `hex_id`, `criterio` (tasa, conteo o ambos), `z_score_gi`, `p_valor`, `n`, `pct_grave`, IC, `lift_vs_arica`, `etiqueta_sector`, `es_hot_tasa`, `es_hot_conteo`.
   - Ciudadano: es la vista de zonas. El mapa marca solo los hexágonos calientes (2 por tasa, 1 por conteo) sobre un fondo gris uniforme, y separa "donde hay más siniestros" de "donde los siniestros son más graves", que no son los mismos lugares.
   - Privacidad: solo el conjunto caliente, que ya tiene `n ≥ 10`. El CSV lleva `hex_id` y no geometría; las etiquetas son de sector ("centro", "borde costero"), no direcciones. La capa completa de hexágonos con `n ≥ 2` no entra en la app, y no hay filtros por año dentro de un hexágono.

7. **Concentración geográfica del país**: `e05_concentracion_pais_por_region.csv` y `e05_fig_mapa_calor_pais.png`
   - Columnas: `region`, `n`, `pct_grave`, IC, `hex_calientes_tasa`, `hex_calientes_conteo`, `hex_conteo_por_10k_siniestros`, `es_arica`.
   - Ciudadano: responde si en Arica el peligro está más o menos concentrado que en el resto (2 hexágonos calientes por tasa en 6.129 siniestros, frente a 25 en 367.527). El mapa nacional ubica los 25 por tasa y los 294 por conteo.
   - Privacidad: la tabla es por región. El mapa es una imagen fija con solo los hexágonos calientes; la capa de hexágonos del país no se publica.

8. **Perfiles de la tarea 4 con su gravedad**: `e05_perfiles_gravedad.csv` y `e05_fig_perfiles_lift.png`
   - Columnas: `perfil_id`, `etiqueta_perfil`, `franja_horaria`, `fin_de_semana`, `tipo_principal`, `n`, `pct_grave`, IC, `pct_base`, `lift`, dif.
   - Ciudadano: los perfiles (franja, fin de semana, tipo) se leen más fácil que 56 celdas: "sábado o domingo, 00 a 05 h, colisión", con su porcentaje y su IC. El gráfico de barras ordenado lleva la línea base 1,0.
   - Privacidad: un clúster puede quedar pequeño. Solo se publican perfiles con `n ≥ 30`; los demás se agrupan en "perfil minoritario". Nunca se publica la asignación de cada siniestro.

9. **Evolución 2020–2024**: `e05_serie_anual.csv` y `e05_fig_serie_anual.png`
   - Columnas: `ambito`, `anio`, `n`, `pct_grave`, IC, dif contra el país, y una columna con la proporción de cada tipo principal (`pct_atropello`, `pct_colision`, ...).
   - Ciudadano: responde si la situación mejora o empeora. La mezcla por tipo ayuda a explicar los cambios, sobre todo en 2020 y 2021, cuando las restricciones de pandemia redujeron el tránsito.
   - Privacidad: diez celdas grandes. El año no se cruza con `hex_id` ni con hora × tipo en Arica.

10. **¿Mezcla de tipos o gravedad dentro de cada tipo?**: `e05_descomposicion_arica_pais.csv`
    - Columnas: `pct_obs_arica`, `pct_obs_pais`, `pct_arica_estandarizada` (tasas de Arica con la mezcla de tipo × zona del país), `efecto_composicion_pp`, `efecto_tasas_pp`, y sus límites por remuestreo.
    - Ciudadano: explica por qué Arica se aparta del país: cuántos puntos vienen de tener más siniestros del tipo más grave y cuántos de que cada tipo sea más grave en Arica.
    - Privacidad: son agregados de toda Arica. Las celdas tipo × zona del cálculo cumplen `n ≥ 10`.

11. **Posición de Arica en cada categoría**: `e05_arica_ranking_dimensiones.csv` y `e05_fig_arica_percentiles.png`
    - Columnas: `dimension`, `categoria`, `pct_arica`, `n_arica`, `pct_pais`, `posicion_arica`, `n_regiones`, `pct_min`, `pct_mediana`, `pct_max`.
    - Ciudadano: una tabla responde dónde se ubica Arica por tipo, zona y horario (por ejemplo, tercera de 16 regiones en atropellos). La tira de puntos con las 16 regiones evita reducirlo al primer puesto.
    - Privacidad: una fila solo entra si Arica y las regiones incluidas tienen `n ≥ 10`. `n_regiones` dice cuántas entraron.

12. **Reglas de asociación en lenguaje ciudadano** (cuando cierre la tarea 6): `e05_reglas_ciudadanas.csv`
    - Columnas: `regla_id`, `condicion` (texto), `n`, `confianza` (es el `pct_grave`) con IC, `soporte`, `lift` con IC.
    - Ciudadano: frases del tipo "cuando ocurre X, la proporción de graves es Y veces la de Arica". El IC del lift separa las reglas reales de las que salen del azar.
    - Privacidad: solo reglas con `n ≥ 30`, porque una regla con soporte bajo describe siniestros individuales.

**Para `test_resultados_privados`**: el brief pide cuatro comprobaciones. Añadiría cuatro para que estas tablas no se publiquen si rompen alguna regla:
- los límites del IC van nulos donde `pct_grave` es nulo;
- no existe una columna con el conteo de graves;
- no hay `fecha` ni `hora` junto a `hex_id`;
- cierre entre tablas del mismo `ambito`, con una lista explícita de pares padre–hijo en el test.

Si algún CSV de tareas anteriores no las cumple, se acotan a `e05_*.csv`.

## 2. Cinco riesgos al mostrar los porcentajes y cómo mitigarlos

1. **Sesgo de registro.** Los datos de CONASET provienen de registros de Carabineros, y los siniestros leves se registran menos donde hay menos fiscalización. Una zona con muchos leves sin registrar parece más grave sin serlo. La clasificación de "grave" puede variar entre regiones, y 2020–2021 cambiaron el volumen de siniestros.
   - **Mitigación:** decir en la app que el denominador son "siniestros registrados". Añadir a cada zona o franja una columna de sensibilidad: cuántos leves sin registrar harían falta para que se iguale al promedio. Mostrar los siniestros por año y evitar conclusiones sobre la tendencia de 2020–2021.

2. **Grupos pequeños y falsa precisión.** Con 12 siniestros y 3 graves, el 25 % tiene un IC de Wilson de aproximadamente 9 % a 53 %. El mínimo de `n ≥ 10` es una regla de privacidad, no de precisión; con él, el ordenamiento de zonas y horas lo domina el ruido.
   - **Mitigación:** mostrar siempre el IC y `n`. Exigir `n ≥ 30` para ordenar o etiquetar como "más peligroso". Fusionar categorías. Para los ordenamientos, usar estimaciones encogidas hacia el promedio de Arica (Bayes empírico) en vez del porcentaje crudo. Pintar "sin datos" en vez de 0 %.

3. **Comparaciones múltiples.** Con cientos de celdas al 95 % de confianza, hasta 1 de cada 20 aparece "distinta" por azar. Además, la celda más peligrosa es el máximo de muchas estimaciones ruidosas, así que en el periodo siguiente casi siempre baja.
   - **Mitigación:** declarar de antemano las comparaciones principales (Arica frente al país por tipo, zona y franja). Corregir el resto con Benjamini–Hochberg y publicar `q_valor`. Marcar como "estable" solo lo que se mantiene al partir el periodo en 2020–2022 y 2023–2024. Mostrar mapas de calor completos en vez de listas con los tres primeros.

4. **Confundir tasa con conteo, y tasa con riesgo.** Son tres cosas distintas: cuántos siniestros hay, cuántos son graves y qué proporción son graves. En el país hay 294 hexágonos calientes por conteo y 25 por tasa, y no son los mismos lugares. Además, no hay datos de tránsito, así que el porcentaje de graves no es la probabilidad de accidentarse.
   - **Mitigación:** mostrar `n` y `pct_grave` juntos en todas las tablas. Etiquetar los mapas con "zonas con más siniestros" y "zonas con siniestros más graves", nunca solo "peligrosas". Mantener una frase fija: "mide la gravedad dado que hubo siniestro, no la probabilidad de tenerlo".

5. **Mezcla de tipos y lectura causal.** Una zona u hora puede tener más graves solo porque allí hay más atropellos o más ruta rural. Como el tipo es la variable que más separa, agregar puede invertir la impresión (paradoja de Simpson). Un porcentaje zonal tampoco dice nada sobre el riesgo de una persona, y llamar "peligroso" a un barrio invita a culpar a quienes lo habitan.
   - **Mitigación:** publicar junto al porcentaje crudo el ajustado por tipo (idea 10). Presentar las tablas principales estratificadas por tipo. Usar lenguaje asociativo ("se observa") y definir "peligroso" en la app como "proporción de graves alta, con al menos 30 siniestros". Nombrar los hexágonos por sector o vía, no por población.

**Encaje en la app**: hoy no hay una página ciudadana. Las ideas 4 a 6 son las tablas de horarios y zonas que pide el brief y caben en una nueva página `6_Zonas_horarios_tipos.py`; las ideas 1, 2, 10 y 11 resumen la posición de Arica y pueden ir en `5_Conclusiones.py`.
