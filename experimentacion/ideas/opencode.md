# Ideas de opencode

Comando (desde el mismo directorio de envío con solo código, spec y métricas agregadas):

```
cd <directorio_de_envio> && opencode run "<prompt>"
```

opencode 2.4.2, modelo por defecto de la instalación (`seaglass-alpha-free`). Terminó con éxito. Abajo, la respuesta íntegra y sin editar. Nota de calidad: a partir de la tabla de ideas el modelo llena muchas celdas con listas de palabras clave sueltas; el plan solo usa las ideas que se entienden y se pueden verificar contra el código.

---

Usando brainstorming para estructurar la propuesta de mejoras sobre las vistas, algoritmos, desbalance, clustering y reglas, sin fuga de información.
## Respuesta

**No modifico archivos.** La sandbox es de solo lectura. No abro datos crudos ni busco datasets; la recomendación se basa en `contexto_para_agentes.md`, la especificación `docs/superpowers/specs/2026-11-29-experimentacion-design.md`, `exp/vistas.py`, `exp/base_nacional.py`, `exp/protocolo.py`, `siniestros/` y `docs/diccionario_datos.md`. **No puedo verificar con estos agregados qué categorías originales contiene `TIPO_SINIE` / `CAUSA_SINI`, ni si alguna variable de calidad tiene correlación empírica con `grave`; no invento categorías ni métricas.**

### Lectura previa

- Objetivo: `grave = 1` si hay fallecidos o graves.
- Actual mejor en CV de Arica, `base+osm+parte`, HGB, sin corregir: **PR-AUC 0,383**; `base+parte` sin OSM: **0,377**; `base+osm+parte` en prueba de Arica: **PR-AUC 0,375 [0,302; 0,461]**, ROC-AUC 0,816, Brier 0,088, recall 0,479, precisión 0,369 con umbral 0,213; dummy PR-AUC 0,118.
- Comprobación temporal interna 2020–2023 → 2024: PR-AUC 0,353 [0,285; 0,442], ROC-AUC 0,814.
- El error no está repartido igual: `ATROPELLO` recall 0,759; `VOLCADURA` 0,739; `COLISION` 0,191; `CHOQUE` 0,000. De 75 graves no detectados en prueba, **53 son colisiones y choques**; en `CHOQUE`, 0 de 15 graves son detectados.
- El desbalance no parece el cuello principal: con PR-AUC, `class_weight` queda dentro del ruido; `SMOTENC 50/50` empeora sistemáticamente; el Brier empeora; el tiempo sube. El margen está en **variables que separen colisión/choque grave de leve**, no en generar más datos sintéticos.
- `OSM` solo existe para Arica; las vistas nacionales no tienen OSM. `anio`, `id_siniestro`, `fecha`, `particion`, coordenadas exactas y todo derivado de víctimas quedan fuera de predictores.
- `siniestros.config.PROHIBIDAS` es útil, pero no debe tratarse como lista completa frente a las restricciones más estrictas del proyecto.

---

## Recomendación priorizada

| idea | etapa | por qué debería funcionar | riesgo |
|---|---|---|---|
| **P1.** Añadir detalle original del parte: `tipo_detalle`, `causa_detalle`, `ubicacion_detalle` (`TIPO_SINIE`, `CAUSA_SINI`, `UBICACION`), sobre todo dentro de `COLISION+CHOQUE`, sin dejar de usar `tipo_grupo`, `causa_grupo`, `ubicacion_grupo`. Usar `DETALLE_PARTE`. | clasificación | `tipo_grupo` y `causa_grupo` comprimen diferencias entre colisión frontal/lateral, choque simple, causas específicas y ubicaciones; justo donde se pierde recall. `exp/base_nacional.py` ya conserva el detalle sin agrupar y la spec lo pide. | Categorías raras, nueva `OTRA`, `OTRO TIPO`, `OTRAS CAUSAS`, `SIN DATO`, `CAUSAS NO DETERMINADAS`, `desconocido`; riesgo de sobreajuste. Agrupar con vocabulario aprendido dentro del pliegue; regularizar; no inventar categorías. `tipo` y `causa` son post-hecho, no sirven para `antes_del_hecho`. |
| **P2.** Modelo segmentado propio para `COLISION+CHOQUE`, más experto separado para `ATROPELLO`/`VOLCADURA`, o `gate + experts` por `tipo_grupo`. `COLISION+CHOQUE` primero. | clasificación | 53/75 no detectados son colisiones/choques; `CHOQUE` tiene 0/15. Un experto puede aprender interacciones propias de esa población; hay más graves reales en el país. | El segmento se elige por `tipo_grupo` conocido, no por `grave`. No comparar PR-AUC global con PR-AUC dentro del segmento; comparar contra el modelo global restringido a las mismas filas. `PR-AUC` y recall dentro de `COLISION+CHOQUE`, obligatorio. Base rate distinta; `n` menor. |
| **P3.** Reportar `PR-AUC` y recall de graves dentro de `COLISION+CHOQUE`, además de `PR-AUC` global, en CV y prueba. `exp.protocolo.metricas_subgrupo`. | clasificación / validación | Evita que una mejora global esconda que siguen fallando `CHOQUE` y `COLISION`; ataca el fallo real. | No usar `grave` para definir el segmento; no seleccionar en prueba; no comparar PR-AUC entre poblaciones distintas sin decirlo. `n` y `graves` del segmento. `nan` si falta una clase. |
| **P4.** Añadir composición de vehículos de **todos los conductores**: `n_vehiculos`, `hay_pesado`, `hay_bus`, `hay_moto`, `hay_bici`, `servicio_grupo`, `vehiculo_grupo`, `simetria_vehicular`, `edad_conductor_min`, `edad_conductor_max`, `edad_conductor`, `sexo_conductor`, `con_conductor`. `COMPOSICION`. | clasificación | Un choque grave suele depender de asimetría masa/velocidad; `n_vehiculos=1` vs múltiple con pesado/vulnerable; pesado, bus, moto, bici; particular/público/carga; conductor principal no basta. `resumir_conductores` construye esto solo con `Calidad == CONDUCTOR`. | No usar conteos de víctimas ni pasajeros; `n_vehiculos` es número de vehículos/conductores registrados, no víctimas. No usar `n_conductores_hombres` si se interpreta estrictamente la prohibición de conteos de personas; preferir presencia 0/1 por vehículo. `con_conductor`, `sin_conductor`, `unknown`, `edad_desconocida`, `Edad=999`, `Dado a la fuga`, `fuga`, `Triciclo`, cambio de registro 2023, `fuga_u_otro`, `dos_ruedas`. No sumar víctimas tras join. |
| **P5.** Derivar asimetría masa, `un_conductor`, `multiple_livianos`, `multiple_con_pesado`, `multiple_con_vulnerable`, `sin_conductor`, presencia `pesado`, `bus`, `moto`, `bici`, `vulnerable`, `carga`, `publico`, `particular`, `emergencia_fiscal`, `fuga`; servicio de todos los conductores con prioridad. | clasificación | Variables de severidad física plausibles sin fuga; `FAMILIAS_VEHICULO`, `VEHICULOS_*`, `GRUPOS_SERVICIO`, `PRIORIDAD_SERVICIO`. | `simetria_vehicular` ya resume pero puede perder detalle; `n_vehiculos` no es número de víctimas; no usar `Sexo`, `Edad`, `Categoria`, `Servicio` de peatones/pasajeros; solo `CONDUCTOR`. `Servicio` puede tener registro incompleto; `unknown`. |
| **P6.** Interacciones tipo × contexto: `tipo_grupo × zona`, `tipo_grupo × en_ruta`, `tipo_detalle × causa`, `moto × en_ruta`, `pesado × tipo`, `hora × dia`, `COLISION+CHOQUE × velocidad`, `COLISION+CHOQUE × clase_via`, `n_vehiculos × tipo`. | clasificación | La gravedad de una colisión depende del contexto; los árboles aprenden splits pero interacciones explícitas ayudan a logística, GAM/EBM y modelos pequeños. | No crear todas las interacciones; explota dimensión; overfitting. Seleccionar dentro de CV; regularizar; no usar `anio`; no mezclar `antes_del_hecho` con variables post-hecho. |
| **P7.** `LightGBM` o `CatBoost` con categóricas nativas; `XGBoost enable_categorical` como alternativa; `HistGradientBoosting` actual como referencia. `categorical_feature`, `cat_features`, `max_cat_to_onehot`, `min_data_in_leaf`, `cat_smooth`, `l2`, `num_leaves`, `max_depth`, `learning_rate`, `min_child_samples`, `early stopping`, `feature_fraction`, `bagging`, regularización; `CatBoost ordered_boosting`. | algoritmos | Datos mixtos; reduce one-hot; aprovecha `tipo`, `causa`, `zona`, `comuna`, `servicio`, `clase_via`, `simetria`; probablemente mejor que HGB si las categóricas dominan. | No todo LightGBM/CatBoost mejora; `native categorical` no corrige fuga; categorías raras; `unknown`; `n` pequeño; early stopping y categóricas dentro de cada pliegue; `categorical` no es target encoding test. Comparar con HGB por CV pareada. |
| **P8.** EBM (`interpret`), GAM, logística regularizada con interacciones, splines para `hora`, `edad`, distancias, `log1p` para `dist_colegio`, `dist_salud`, `dist_via`. `EBM interactions`, `max_bins`, `max_rounds`, `learning_rate`, `L1/L2`, one-hot dentro del pipeline. | algoritmos / interpretable | `base+parte` ya supera `base`; EBM puede acercarse a boosting con explicaciones por variable e interacciones; `finalista interpretable`. Útil para app y revisión. | EBM/GAM pueden perder rendimiento; `n` pequeño; `comuna` raro; calibrar; no confundir explicación global con causalidad; `PR-AUC` no mejora automáticamente. |
| **P9.** `Naive Bayes` solo como baseline rápido. | algoritmos | Rápido; útil para ver cuánto aportan interacciones. | Independencia falsa; `motocicleta`, `bicicleta`, `n_vehiculos`, `tipo`, `causa`, `simetria`, `hora`, `dia`, `comuna`, `clase_via`, `maxspeed`, `n_conductores` no son independientes; calibración mala. No como finalista esperable. |
| **P10.** `stacking` con meta-learner entrenado en predicciones out-of-fold **dentro del entrenamiento**, no en prueba; base `HGB`, `LightGBM`, `EBM`, modelo nacional, modelo `COLISION+CHOQUE`. | algoritmos | Puede combinar fortalezas; modelo nacional + Arica + interpretable. | Complejidad; `stacking` con filtración meta-learner es fuga; nested CV; no sobreajustar CV pequeña; calibrar después; no usar `prueba`. |
| **P11.** Usar datos nacionales sin OSM: `nacional_base`, `nacional_base+parte`, `nacional_base+conductor+parte`, `nacional_detalle+composicion`; `nacional_detalle+composicion` primero. `BASE_NACIONAL`, `VISTAS_NACIONALES`. | nacional | ~367.527 siniestros 2020–2024; decenas de miles de graves reales; `COLISION+CHOQUE` tiene más ejemplos; no sintéticos. `construir_base_nacional`, `personas_vehiculos`, `Calidad==CONDUCTOR`, `AÑO+ID` / `Año+Idaccidente`. | Nacional no tiene OSM; no combinar como si tuviera OSM; `base+parte` sin OSM compara contra 0,377 y actual 0,383; base rate regional distinta; `region`/`comuna`, `periodo_covid`, `Putre`, `General Lagos`, `Parinacota`, `Arica y Parinacota`; `unknown`. |
| **P12.** `cv_arica(X_extra=nacional, y_extra=nacional)` con `país sin Arica` y `país + entrenamiento de Arica`; siempre evaluar en pliegue de Arica; `national` extra solo en fit. `no Arica prueba`. | nacional / validación | Más datos reales; comparación limpia contra `nacional` vs `nacional + Arica`. `X_extra`, `y_extra`, `anio_extra`. | `prueba Arica` nunca entrena; `resto país` 80/20 estratificado `anio×grave`, semilla 42; `national prueba` separada; no mezclar CV nacional con CV Arica; no comparar PR-AUC entre base rates sin decirlo. `national` + OSM imposible salvo `unknown`; no `SMOTENC` nacional. |
| **P13.** `país + train Arica`, `país sin Arica`, calibración en Arica, `sample weights` para parecido con Arica, `comuna`/`region` target encoding dentro del pliegue con suavizado, `unknown comuna`, `region`, `comuna_grupo`, `nacional` no OSM. | nacional | Corrige distribución Arica vs país; no inventa OSM; `hierarchical shrinkage`. | Target encoding test leakage; `comuna` raro; `anio` no predictor; `periodo_covid` sí; no usar `prueba` para estimar pesos/calibración; no usar `anio` para hacer target encoding. |
| **P14.** `submuestreo de no graves nacionales` para velocidad, conservar todos los graves, `corregir probabilidad por cambio de tasa base`, `calibrar`, `no SMOTENC`. | nacional / desbalance | Nacional tiene más no graves; `RUS` dentro pliegue acelera; más graves reales reemplazan sintéticos. | Si `q` es fracción de no graves conservada, `π_s = π / [π + (1-π)q]`; corregir `p = p_s / [p_s + (1-p_s)/q]`; `threshold` después; `no SMOTENC nacional`; `no` usar no graves de Arica prueba. |
| **P15.** `antes del hecho` separado: `antes_del_hecho`, `nacional_base`; solo lugar, fecha, hora, vía; sin `tipo`, `causa`, `conductor`, `n_vehiculos`, `motocicleta`, `bicicleta`, `simetria`. | clasificación / app | App que anticipa zonas/horarios; no finge saber el tipo. `BASE_ARICA + OSM`, `BASE_TEMPORAL`, `hora`, `mes`, `dia_semana`, `zona`, `comuna`, `en_ruta`, `periodo_covid`, `clase_via`, `maxspeed`, `lanes`, `surface`, `lit`, `oneway`, `dist_via`. | Métricas no comparables con `base+parte`; `OSM` snapshot posterior; `OSM` no nacional; `tipo`/`causa` no disponibles antes; `conductor` no antes; `n_vehiculos` post-hecho. |
| **P16.** `hora` cíclica + franjas; `hora_sin`, `hora_cos`, `franja=madrugada/manana/tarde/noche`, `fin_semana`, `dia_semana`, `mes`, `periodo_covid`, `en_ruta`, `clase_via`, `maxspeed_cat`, `lanes_cat`, `surface`, `lit`, `oneway`, `dist_via`, `dist_colegio`, `dist_salud`. | codificación | Hora circular no salta 23→0; `vista_clustering` ya usa `hora_sin`,`hora_cos`; reglas usan `franja`,`dia`,`madrugada`,`manana`,`tarde`,`noche`. | `anio` no; `periodo_covid` no sustituye `anio`; `OSM` snapshot; `maxspeed`, `lanes`, `surface`, `lit`, `oneway` no necesariamente históricos; `unknown`; `dist_via` calidad; `dist_via_cat` no predictor. |
| **P17.** `comuna`/`region` cuidadoso, `comuna_grupo`, `n_antecedente`, `n`, `unknown`, `small cells`, `n≥10`, `n≥2`, `privacy`. | nacional / privacidad | `comuna`, `region`, `zona` mejoran; `Putre`,`General Lagos`,`Parinacota`. | `comuna` raro; `target encoding` inside fold; `no exact coords`; `hex n≥2`, `pct grave n≥10`; `no coordinates in versioned output`; `osm_way_id` no; `n` por grupo. |
| **P18.** Calibración + umbral separados de PR-AUC: `CalibratedClassifierCV`, `sigmoid`, `isotonic`, `Brier`, reliability, `umbral_max_f1` dentro de CV, `precision_a_recall=0.60`, umbral fijado antes de prueba. `siniestros.evaluacion`, `exp.protocolo`. | desbalance / validación | `class_weight`, `SMOTE`, `RUS`, `focal`, `scale_pos_weight`, `BalancedRandomForest`, `EasyEnsemble` cambian score; `PR-AUC` no arregla calibración; `threshold` dentro de CV. | No calibrar con prueba; no `isotonic` con `n` pequeño; no `Brier` perfecto si ranking malo; `max F1` no es `PR-AUC`; `precision@recall` no es `PR-AUC`. |
| **P19.** Bloque mínimo de desbalance 10–15 configuraciones, 1–2 algoritmos. | desbalance | `desbalance no es causa principal`; `SMOTENC 50/50` peor; `class_weight` ~ ruido; `RUS`, `SMOTE`, `focal`, `cost-sensitive`, `EasyEnsemble`, `BalancedRandomForest` pueden dar recall/calibración pero no `PR-AUC` garantizado. | Todo remuestreo dentro de pliegue; no remuestrear validación/prueba; `n`; `no SMOTENC nacional`; no comparar solo recall; no seleccionar por prueba. |
| **P20.** `SMOTE`/`SMOTENC` parcial `sampling_strategy=0.2`/`0.4`, `k_neighbors`, no 50/50, no nacional, dentro pliegue, vista reducida a pocas numéricas o sin numéricas. | desbalance | `SMOTENC` u oversampling aleatorio parcial; `SMOTE-NC`; menos sobrecorrección que 0,118→0,5. | `SMOTENC` categóricas; sintéticos; `Brier`; `n`; `no SMOTENC` con 367k; `no SMOTENC` si no mejora; no usar `grave` en vecinos. |
| **P21.** `RUS` 1:1, 1:2, 1:4, 1:8; `Tomek`, `ENN`, `One-Sided Selection`, `NearMiss`, `ClusterCentroids`, `InstanceHardnessThreshold`; `SMOTE+Tomek`, `SMOTE+ENN`, `BalancedBagging`, `RUSBoost`, `BalancedRandomForest`, `EasyEnsemble`, `cost-sensitive`. | desbalance | `5.3`; `imbalanced-learn`; `national` `RUS`; `BalancedRandomForest`/`EasyEnsemble`. | `NearMiss`/`ClusterCentroids`/`InstanceHardness` no son primer intento con datos mixtos; requiere numérico/codificado; limpieza puede borrar `grave` informativo; dentro pliegue; `RUS` no corrige base rate si no se calibra; `BalancedRandomForest` probabilidades no necesariamente calibradas. |
| **P22.** `focal loss` / `scale_pos_weight`, `class_weight`, `sample_weight`, matriz de costos explícita. | desbalance / cost-sensitive | `LightGBM`, `XGBoost`, `scale_pos_weight`, `class_weight`, `focal`, `alpha`, `gamma`, `cost`; `recall`/`precision` trade-off. | `focal` no asegura `PR-AUC`; `scale_pos_weight=n0/n1` sobrecorrige; moderado; calibrar; `no class_weight=balanced` como verdad; `no accuracy`. |
| **P23.** Clustering con vistas más simples: `solo tiempo+tipo`, `solo lugar+vía`, `tipo+contexto`, `conductor/vehículo`, `lugar+vía`, `tipo+causa`, `comuna` nacional. | clustering | k=4 profiling vs k=2; `k=2` gana silueta/DB/CH; `k=4` produce grupos más ricos; vistas simples reducen ruido. | `grave` no es feature; no elegir k por prueba; `n`; `unknown`; `OSM`; `no grave` en clustering. |
| **P24.** `k-prototypes` / `k-modes`, Gower + clustering jerárquico + `HDBSCAN`, `kmodes.KPrototypes`, `kmodes.KModes`, `scipy.cluster.hierarchy`, `GaussianMixture`, clases latentes, `min_cluster_size`, `min_samples`, `cluster_selection_epsilon`, pesos de variables. | clustering | Datos mixtos/categóricos; `hora_sin/cos`, 0/1, `unknown`; `k-means` actual no ideal; `GMM` solo si numérico adecuado. | `k-means` escalado; `unknown`; `one-hot` pesado; `n`; `noise`; `GMM` no para categóricas; `k-modes` pierde orden; `Gower` `n`; `HDBSCAN` params inside training. |
| **P25.** `k` y vista con `silueta`, `Davies-Bouldin`, `Calinski-Harabasz`, bootstrap `ARI`, **separación de gravedad**. | clustering | `silueta/DB/CH` no garantizan `grave`; `k=4` vs `k=2`. `ARI`. `p_c`, `n_c`, `Wilson`, `CI`, `lift`, `Cramér V`, `mutual information`. | `grave` no feature; `n≥10`; `IC`; `test` confirma; no reemplazar `k` solo por `grave`; `n_c`. `k=4` no automático. |
| **P26.** `S = Σ n_c (p_c-p̄)^2 / Σ n_c`, `max p_c - min p_c`, `lift=p_c/p̄`, `Wilson`, bootstrap `CI`, `Cramér V`, `NMI`; `p̄` global; `n_c`. | clustering | Mide dispersión `%graves`; `k=4` grupo `VOLCADURA RURAL` lift 1,538; `n`. | No usar `grave` para formar clústeres; `n_c` pequeño; `IC` solapados; `test` no selección; `n≥10`. |
| **P27.** `k=2` vs `k=4`, más `k=3`,`k=5`; `k=4` solo si separa gravedad estable y útil para app; `k=2` si app ciudadana simple. | clustering | `k=4` profiles; `k=2` metrics. `n=4`. `simpler wins tie`. | `k=4` no prueba mejora; `ARI`; `n_c`; `no raw`. |
| **P28.** `fit clustering train`, `assign test`, `k`,`eps`,`pesos`,`hex size`,`min_cluster_size`,`min_support`,`n` dentro train; `prueba confirma`. | clustering | No leakage; `protocolo 5`. | `comuna`, `region`, `OSM`, `spatial autocorrelation`, `temporal`; no elegir k por prueba. |
| **P29.** `nacional comuna` tipología; `region`,`comuna`,`n`; `grave` no input; `n≥10`, `privacy`, `unknown`; `OSM` no nacional. | clustering / nacional | `tipología de comunas`; perfiles no gravedad como input; `n`. | `comuna` pequeña; `n`; `no coordinates`; `no grave`; `no exact locations`; `not causal`. |
| **P30.** Hot spots sobre hexágonos: `siniestros.privacidad.hexagonos`, `lado_m`, `x_utm_m`,`y_utm_m`, UTM 19S, `Getis-Ord Gi*`, `KDE`, `HDBSCAN`, `libpysal`,`esda`, `Moran`, `LISA`, `BH`. | clustering / app | Zonas peligrosas; `hex`, `n≥2`, `n≥10`; `Gi*`,`KDE`; `n`,`p`; `OSM`. | `raw counts` ≠ risk; necesita `n` exposure; `spatial autocorrelation`; `multiple testing`; `no raw coords`; `no grave` como feature si evalúa; `test` no selección; `n≥2`, `pct n≥10`; `OSM`. |
| **P31.** `hex size` 100/250/500/1000m, `eps`, `min_samples`, `n≥2`, `n≥10`, `unknown`, `privacy`, `n` `Wilson`. | clustering / privacidad | `hexagonos`, `lado_m=250`, `minimo=2`; `n`; `p`; `IC`. | `no publish` small cells; `no exact`; `n_c`; `test`. |
| **P32.** Reglas más exigentes y estables: `min_support`, `min_conf`, `min_lift`, `max_len`, `n_antecedente`, `n_ambos`, `n_total`, `Fisher`, `BH q`, `4/5`, `non-redundancy`, `Jaccard`, `unknown`, `not grave in antecedent`, `consecuente exactly grave=1`, `max`. | reglas | `min_conf=0.25`+`lift=1.5` inactivo; `min_support=.005` insuficiente; `Fisher`; `repetition`; `diversificar`. `hacia_grave`,`sin_redundancia`,`metricas_de_regla`,`fisher_bh`,`metricas_por_anio`. | No `grave=1` antecedente; no `grave=0`; no derivadas; `unknown`; `n_antecedente>=10`, `n_ambos`, `q`, `CI`, `n`, `test` no selección. `min_lift` depende base. |
| **P33.** Umbrales por percentiles inside train; `n_antecedente>=10/30/50`; `n_ambos`; `support count`; `confidence>=.35-.5`; `lift>=2-3`; `max_len=2/3`; `q_bh<.05`; `repeat 4/5`; `leave-one-year-out`. | reglas | `0.25` lift inactivo; `Fisher`; `n`; `anios`. | No `anio` predictor; `anio` para estabilidad; `no test`; `no lift test filter`; `n`; `unknown`. |
| **P34.** `subgroup discovery` `pysubgroup`; `WRAcc`, `lift`, `Cramér`, `Chi2`, `binomial`, `simple`, `n`, `coverage`, `max_depth`, `unknown`; target `grave`. | reglas | `5.3`; conjunciones simples; `COLISION+CHOQUE`; `moto`, `pesado`, `ruta`, `madrugada`, `noche`, `fin`, `clase_via`, `maxspeed`. | No más reglas sin `PR-AUC`; no `target-derived`; `n`; `unknown`; no `anio`; no test. |
| **P35.** `CBA` / clasificador basado en reglas o `RIPPER`/`RuleFit` si disponible; `mlxtend` + `pysubgroup` + greedy; `confidence`,`support`,`n`,`order`,`fallback base`,`threshold` inside CV. `PR-AUC`. | reglas / clasificación | `reglas como clasificador`, medido con misma `PR-AUC`; `CBA`; `subgroup`. `fallback`. | No comparar reglas por `lift` solamente; `threshold` inside; `no stacking test`; `n`; `calibration`; `no test`; `simplicity`. |
| **P36.** `Arica vs país`: reglas `lift_arica`, `lift_pais`, `confianza`, `n_antecedente`, `CI`, `shrinkage`, `log ratio`, `base rate`, `periodo`, `region`, `comuna`, `no Arica test`. `marca_registro_2023`, `fuga`,`dos_ruedas`, `Putre`, `Parinacota`, `OSM`, `national` no OSM. | reglas / nacional | Reglas que en Arica pesan más; nacional más soporte; `Arica` vs `nacional`. `metricas_por_anio`, `Fisher`, `BH`. | No comparar `lift` sin `n`/base; `base rate`; `n_antecedente`; `unknown`; `test` no selección; `OSM` no nacional; `anio` no. `marca_registro_2023`, `fuga`, `dos_ruedas`, `2023`. |
| **P37.** `reglas como flags` dentro de `HGB`/`LightGBM`, `CBA`, `fallback`, `shrunk confidence`, `base`, `threshold`, `calibration`. | reglas / clasificación | Aunque `CBA` no gane `PR-AUC`, puede explicar; `rules+model`. | `no claim` si no mejora; `no leakage`; `no test`. |
| **P38.** `no fuga` estricto + `PROHIBIDAS` extendido + tests. | validación | `grave` no predictor; `no victim counts`; `no passenger counts`; `no derived`; `no IDs`; `no coords`; `no OSM test`. `test_vistas_sin_prohibidas`. | `PROHIBIDAS` insuficiente; normalizar nombres; `FALLECIDOS`,`GRAVES`,`MENOS_GRAV`,`LEVES`,`TOTAL_LESI`,`Siniestro`,`Fallecidos`,`Lesionados_total`,`Graves`,`Menos_Graves`,`Leves`,`Pres_falle`,`fallecidos`,`graves`,`total_lesionados`; `lat`,`lon`,`lat_geometria`,`lon_geometria`,`x_utm_m`,`y_utm_m`,`osm_way_id`,`anio`,`fecha`,`particion`,`id_siniestro`. |
| **P39.** `nested CV`, `cv_arica`, `StratifiedKFold(5, shuffle=True, random_state=42)`, `remuestreo inside fold`, `hyperparams`,`threshold`,`calibration`,`target encoding`,`feature selection`,`k`,`eps`,`hex`,`reglas`,`hot spots` inside train. `temporal`, `bootstrap_pareado`, `Wilson`, `IC`, `not test`. | validación | No sobreajustar; `selección solo CV train`; `temporal 2024`; `not prueba`; `n`. | `no test`; `no finalistas after test`; `no clear difference` if `IC` overlaps; `no re-tune`; `no cluster`; `no rule mining test`. |
| **P40.** `finalistas.json` antes `abrir_prueba`, max 6 clasificación, max 3 clustering, max 2 reglas; `best after`, `best antes`, `national`, `interpretable`; `PR-AUC`, `IC`, `Brier`, `recall`, `precision`, `PR-AUC COLISION+CHOQUE`, `temporal`, `no clear difference`. | validación | `protocolo`, `abrir_prueba`, `finalistas`, `one test`. | No abrir prueba sin finalistas; no añadir después; no seleccionar por prueba; `n=144`, `IC ±.08`, no claims sin `clara`. |
| **P41.** `privacidad`: no publicar filas, coords, `n<10`, `hex n≥2`, `pct n≥10`, `comuna` pequeña, `n`. `siniestros.privacidad`, `reglas`, `spec anti-objetivo`. | privacidad | App confiable. | No `raw`, no `exact`, no `n<10`, no `n_antecedente<10`, no `hex n<2`, no `pct` con `n<10`, no `osm_way_id`. |
| **P42.** OSM como contexto actual, no histórico; `OSM solo Arica`, snapshot posterior; `surface`,`lit`,`oneway`,`maxspeed`,`lanes`,`clase_via`,`dist_via`,`dist_colegio`,`dist_salud`; `unknown`; `via_baja_confianza`; `auditar_coordenadas`; `RANGO_LAT`,`RANGO_LON`,`DISCREPANCIA`,`PARES_COORDENADAS`. | validación / nacional | `OSM snapshot 2026-11-13`, `no OSM national`. | `maxspeed` actual no necesariamente en accidente; `no target`; `no coords`; `no OSM test selection`; `no national OSM`; `unknown`. |
| **P43.** `periodo_covid`, `2020-2021`, no `anio`, `2023`, `2024`, `2020-2024`, `2025`, `Arica`, `nacional`, `temporal`. | validación | `anio` prohibido; `periodo_covid` permitido; `temporal check`; `anio` solo split. | `anio` no predictor; `periodo_covid` no sustituye `anio`; `2023 registration`; `fuga`,`dos_ruedas`; `marca_registro_2023`; `no test`. |

---

## 1. Clasificación: qué variables concretas

### Columnas ya existentes en `exp/vistas.py`

`BASE_ARICA`, `PARTE`, `CONDUCTOR`, `OSM`, `BASE_NACIONAL`, `BASE_TEMPORAL`, `DETALLE_PARTE`, `COMPOSICION`, `VISTAS`, `VISTAS_NACIONALES`. `siniestros.config.GRUPOS`, `CONJUNTOS`, `PROHIBIDAS`. `vista_clasificacion`. 

**Arica base:** `hora`, `mes`, `dia_semana`, `zona`, `comuna_grupo`, `en_ruta`, `periodo_covid`. **Parte:** `tipo_grupo`, `causa_grupo`, `ubicacion_grupo`, `bicicleta`, `motocicleta`. **Conductor:** `con_conductor`, `sexo_conductor`, `edad_conductor`, `edad_desconocida`, `vehiculo_grupo`, `simetria_vehicular`. **OSM:** `clase_via`, `maxspeed_cat`, `lanes_cat`, `dist_colegio_m`, `dist_salud_m`. **Nacional base:** `hora`, `mes`, `dia_semana`, `zona`, `region`, `comuna`, `en_ruta`, `periodo_covid`. **Detalle:** `tipo_detalle`, `causa_detalle`, `ubicacion_detalle`. **Composición:** `n_vehiculos`, `hay_pesado`, `hay_bus`, `hay_moto`, `hay_bici`, `servicio_grupo`, `edad_conductor_min`, `edad_conductor_max`, `n_conductores_hombres`. **Arica + detalle + composición:** `arica_detalle+composicion`. **Nacional + detalle + composición:** `nacional_detalle+composicion`.

### Vistas propuestas

- `arica_detalle+composicion`: `BASE_ARICA + PARTE + DETALLE_PARTE + CONDUCTOR + COMPOSICION`. Añadir `atropello`, `franja`, `hora_sin`, `hora_cos`, `fin_semana`, `log1p(dist_*)`, `surface`, `lit`, `oneway`, `dist_via`, `dist_via_cat`, `via_baja_confianza`, `ubicacion` reagrupada, `unknown`. 
- `COLISION+CHOQUE`: `tipo_grupo in {COLISION,CHOQUE}`; dentro, no usar `tipo_grupo` constante; `tipo_detalle`, `causa_detalle`, `ubicacion_detalle`, `zona`, `en_ruta`, `clase_via`, `maxspeed`, `n_vehiculos`, `simetria`, `hay_pesado`, `hay_vulnerable`, `hay_moto`, `hay_bici`, `hora`, `dia`, `noche`, `ruta`, `troncal`. 
- `nacional_detalle+composicion`: `nacional_base + parte + detalle + conductor + composicion`, sin OSM. 
- `nacional_base+parte`, `nacional_base+conductor+parte`, `nacional_base`. 
- `antes_del_hecho`, `nacional_base`, `BASE_TEMPORAL`. 
- `minima_parte`, `solo_conductor`, `solo_osm`, `base`, `base+parte`, `base+osm+parte`, `base+conductor+osm+parte`. 

### Fuga: qué no usar como predictor

Nunca `FALLECIDOS`, `GRAVES`, `MENOS_GRAV`, `LEVES`, `TOTAL_LESI`, `Siniestro`, `grave`, nada derivado, conteos de pasajeros, conteos de víctimas, `Fallecidos`, `Lesionados_total`, `Graves`, `Menos_Graves`, `Leves`, `Pres_falle`, `fallecidos`, `graves`, `total_lesionados`, `tiene_personas` si no está garantizado como no-resultado, `n_conductores_hombres` si se interpreta estrictamente prohibición de conteos de personas. **`grave` solo etiqueta / target.** `fallecidos`/`graves` nacional solo construyen `grave`, se descartan. No usar `anio`, `fecha`, `id_siniestro`, `particion`, `lat`, `lon`, `lat_geometria`, `lon_geometria`, `x_utm_m`, `y_utm_m`, `osm_way_id`, `Siniestro`, `dist_via_cat` si es control. **Solo atributos del conductor.** No usar `Sexo`, `Edad`, `Categoria_CONASET`, `Servicio` de peatones/pasajeros; no sumar víctimas. `n_vehiculos` es número de vehículos/conductores registrados, no víctimas, permitido por spec; no es conteo de pasajeros. `con_conductor` es atributo, no `tiene_personas`. 

`CAUSA_NUEV`, `CAUSA_SINI`, `TIPO__CONA`, `TIPO_SINIE`, `UBICACION`. `tipo_detalle`, `causa_detalle`, `ubicacion_detalle`. `CAUSA_SINI` detalle, `CAUSA_NUEV` agrupado. `unknown`, `desconocido`, `sin_dato`, `OTRA`, `OTRO TIPO`, `OTRAS CAUSAS`, `SIN DATO`, `CAUSAS NO DETERMINADAS`. 

---

## 2. Algoritmos

1. **HGB actual** referencia; `class_weight`, early stopping. 
2. **LightGBM** `categorical`, `native`, `min_data_in_leaf`, `cat_smooth`, `cat_l2`, `num_leaves`, `max_depth`, `learning_rate`, `n_estimators`, `lambda_l1`, `lambda_l2`, `min_child_samples`, `max_bin`, `feature_fraction`, `bagging`, `scale_pos_weight`, `class_weight`, `focal`. 
3. **CatBoost** `cat_features`, `ordered_boosting`, `depth`, `l2_leaf_reg`, `learning_rate`, `iterations`, `auto_class_weights`, `class_weights`, `eval_set` dentro train. 
4. **XGBoost** `enable_categorical`, `scale_pos_weight`, `max_depth`, `min_child_weight`, `subsample`, `colsample_bytree`, `reg_alpha`, `reg_lambda`, `eval_set`. 
5. **EBM** `interpret`, `interactions`, `max_bins`, `max_interaction_bins`, `max_rounds`, `learning_rate`, `L1/L2`, `feature_types`. 
6. **GAM** / **logística regularizada** `splines`, `hora_sin/cos`, `log1p`, `interacciones`, `L1/L2`, `C`, `max_iter`. 
7. **`COLISION+CHOQUE` expert** + **gate** `tipo_grupo` + `tipo_detalle`. 
8. **`BalancedRandomForest`**, **`EasyEnsemble`**, **`BalancedBagging`**, **`RUSBoost`** dentro pliegue; probabilidades calibradas. 
9. **`stacking`** nested. 
10. **`NaiveBayes`** baseline. 
11. **`CBA`/rule classifier** como O3, no asumir O1. 

**Expectativa honesta:** lo más probable que funcione es `nacional_detalle+composicion` + `LightGBM/CatBoost native categorical` + `COLISION+CHOQUE` segmentado + `national+Arica` + `calibration` + `umbral`. **Pero no prometo `PR-AUC` mayor**: hay que ver `CV pareada` con `IC`, `COLISION+CHOQUE`, `temporal`, `prueba` once. `EBM` interpretable cercana. `Naive Bayes` no. `stacking` solo si nested. `SMOTENC` no. `k=4` no. `CBA` no necesariamente.

---

## 3. Desbalance: bloque mínimo

`PR-AUC` no depende de umbral pero sí de ranking; `class_weight` no corrige falta de señal; `recall` solo no. `Brier` y calibration separadas. `threshold` dentro CV. `max F1` actual; `precision@recall=0.60`. `no test`. `remuestreo` dentro pliegue. `no SMOTENC nacional`. 

**Bloque propuesto: 14 configuraciones, 1–2 algoritmos (`LightGBM`; `HGB` referencia; no añadir tercero; si se usa `BalancedRandomForest`, no mezclar en el mismo `1-2`).** `vista`, `seed=42`, `CV=5`, `threshold`, `calibration` fijos o dentro. `n`, `seconds`, `PR-AUC`, `PR-AUC sd`, `Brier`, `recall`, `precision`, `precision@recall=.60`, `PR-AUC COLISION+CHOQUE`. 

1. `sin_corregir` + sin remuestreo. 
2. `sin_corregir` + solo `umbral max F1` dentro CV. 
3. `class_weight=balanced`. 
4. `class_weight` moderado `sqrt(n0/n1)` o peso positivo `≈2–4`, no inverso completo. 
5. `scale_pos_weight=sqrt(n0/n1)`. 
6. `scale_pos_weight=n0/n1`. 
7. `focal_loss` `gamma=1`, `alpha` moderado + calibración. 
8. `sin_corregir + calibración sigmoid`. 
9. `sin_corregir + calibración isotonic`, si `n` suficiente y nested. 
10. `random undersample 1:1`. 
11. `random undersample 1:2`. 
12. `random undersample 1:4`. 
13. `random undersample 1:8`. 
14. `SMOTENC sampling_strategy=0.2` (o `SMOTE` si no hay categóricas; dentro pliegue; pocas numéricas). 

Opcionalmente `SMOTENC=0.4`, `SMOTE+Tomek`, `SMOTE+ENN`, `SMOTE`, `random oversample`, `BalancedBagging`, `RUSBoost`, `EasyEnsemble`, `BalancedRandomForest`, `cost-sensitive`, `Tomek`, `ENN`, `One-Sided Selection`, `NearMiss`, `ClusterCentroids`, `InstanceHardnessThreshold` en Ronda 2. **No `SMOTENC 50/50`.** 

`RUS` nacional `q`, `π`, `π_s`, `corregir`, `calibrar`, `threshold`. 

---

## 4. Clustering

**Vistas simples.** 
- `tiempo_tipo`: `tipo_grupo`, `hora`, `hora_sin`, `hora_cos`, `dia_semana`, `fin_semana`, `franja`, `mes`, `periodo_covid`. 
- `lugar_via`: `zona`, `en_ruta`, `clase_via`, `ubicacion_grupo`, `comuna_grupo`, `region`, `comuna`, `maxspeed_cat`, `lanes_cat`, `surface`, `lit`, `oneway`, `dist_via`, `dist_colegio`, `dist_salud`. 
- `tipo_contexto`: `tipo_grupo`, `causa_grupo`, `ubicacion_grupo`, `zona`, `clase_via`, `en_ruta`. 
- `conductor_vehiculo`: `n_vehiculos`, `hay_pesado`, `hay_moto`, `hay_bici`, `simetria`, `vehiculo`, `servicio`. 
- `nacional_comuna`: `region`,`comuna`,`n`,`tipo`,`causa`,`zona`,`hora`,`dia`,`vía`, no `grave`; `n≥10`. 
- **No `grave`.** `grave` solo evaluación. `anio` no. `unknown`. 

**Algoritmos.** `k=2`,`k=4`,`k=3`,`k=5`; `k-prototypes`; `k-modes`; Gower + hierarchical; `HDBSCAN`; `GMM`; latent classes; `scipy`; `kmodes`. `k-means` actual como baseline. `HDBSCAN` `min_cluster_size`,`min_samples`,`cluster_selection_epsilon`. `weights`. `n`. `seed`. 

**Criterios.** `silueta`, `Davies-Bouldin`, `Calinski-Harabasz`, `ARI bootstrap`, `n`, **separación gravedad** `p_c`, `Wilson`, `lift`, `S`, `Cramér V`, `NMI`, `CI`. `k=2` vs `k=4`. `k=4` no. `test` confirma. `no test k`. `simplicity`. `n≥10`. `n≥2`. 

**Hot spots.** `hexagonos`, `UTM 19S`, `x_utm_m`,`y_utm_m`, `lado_m`, `n`, `n≥2`, `pct n≥10`, `Gi*`, `KDE`, `HDBSCAN`, `Moran`, `LISA`, `BH`, `exposure`, `n`, `unknown`, no `raw`, no `n<10`, no `exact`. `grave` numerador; `n` denominador; `no grave feature`. `test`. `OSM`. 

---

## 5. Reglas

**Mantener.** `grave=1` consecuente; `no grave=` antecedente; `no target-derived`; `no unknown-only`; `no redundancia`; `Fisher` `BH`; `4/5`; `Jaccard`; `n_antecedente>=10`; `n_ambos`; `n`; `unknown`. `transacciones` no `grave`. `no anio` predictor. `hacia_grave`, `sin_redundancia`, `metricas_de_regla`, `fisher_bh`, `metricas_por_anio`, `diversificar`, `marca_registro_2023`. 

**Endurecer.** `min_support`, `min_conf`, `min_lift`, `max_len`, `n_antecedente`, `n_ambos`, `q_bh`, `repeat`, `nonredundancy`, `Jaccard`, `max`, `unknown`, `percentiles train`. **No `min_conf=0.25`+`min_lift=1.5` inactivo**; no `min_support=.005` solo; no `Fisher test`; no `lift test selection`; no `Arica test`. `min_lift` depende `p̄`. 

**Subgroup.** `pysubgroup`, `WRAcc`, `lift`, `n`, `max_depth`, `unknown`, `COLISION+CHOQUE`, `moto`, `pesado`, `ruta`, `madrugada`, `noche`, `fin`, `clase_via`, `maxspeed`. No `grave` inside. 

**CBA.** `CBA`/`RIPPER`/`RuleFit`, `mlxtend`, `pysubgroup`, `confidence`, `support`, `n`, `fallback`, `threshold`, `PR-AUC`, `calibration`. No claim. 

**Arica vs país.** `national`, `no Arica test`, `no OSM national`, `lift`, `base`, `n`, `CI`, `shrinkage`, `periodo`, `2023`, `fuga`, `dos_ruedas`, `Putre`, `Parinacota`, `OSM`, `unknown`. 

---

## 6. Trampas de fuga y sobreajuste de la prueba

### Fuga absoluta
- **`grave` no predictor.** `grave` no en `antecedente`, no clustering feature. 
- `FALLECIDOS`, `GRAVES`, `MENOS_GRAV`, `LEVES`, `TOTAL_LESI`, `Siniestro`. 
- `Fallecidos`, `Lesionados_total`, `Graves`, `Menos_Graves`, `Leves`, `Pres_falle`. 
- `fallecidos`, `graves`, `total_lesionados`. 
- Nada derivado de víctimas; no `grave=...`; no `n_grave`, no `pct_grave` como input; no `n_ambos`, `soporte`, `confianza`, `lift`, `p_fisher`, `q_bh` como predictores salvo reglas aprendidas dentro pliegue. 
- Conteos de pasajeros, conteos de víctimas, `tiene_personas`, `n_conductores_*` si cuentan personas; solo atributos del conductor; `Calidad==CONDUCTOR`; `no sumar víctimas`. `n_vehiculos` no es víctimas pero no pasajeros. 
- `anio`, `fecha`, `id_siniestro`, `Siniestro`, `particion`, `lat`, `lon`, `lat_geometria`, `lon_geometria`, `x_utm_m`, `y_utm_m`, `osm_way_id`, `PROHIBIDAS`. `x_utm_m`,`y_utm_m` solo clustering, no predictor. `lat/lon` referencia/mapas, no entrenamiento. 
- `anio` no predictor aunque `periodo_covid` sí; `anio` solo `temporal split`, `stability`, `national`. `2025` fuera. `2024` test. `2020-2023`. `2020-2024`. 
- **`Arica prueba` nunca entrena**, ni nacional. `national extra` solo fit. `resto país` `80/20`, `stratify anio×grave`, `seed=42`. `no Arica test in national`. `no national prueba` mezcla. 

### Sin sobreajustar
- **Selección solo CV train.** `no` hiperparams, `no` tratamiento, `no` umbral, `no` calibración, `no` `comuna` target encoding, `no` feature selection, `no` categorías, `no` `k`, `no` `eps`, `no` `hex`, `no` `min_support`, `no` `min_conf`, `no` `min_lift`, `no` `n_antecedente`, `no` `max_len`, `no` `Jaccard`, `no` `Fisher`, `no` `4/5`, `no` `hot spot`, `no` `stacking`, `no` `CBA`, `no` `segmented`, `no` `national`, `no` `OSM`, `no` `no clear`. 
- `remuestreo` dentro pliegue. `nested CV` recomendable. `no` remuestrear validación/prueba. `SMOTE` dentro. `target encoding` dentro. `calibration` inner. `early stopping` inner. `threshold` inner. `national` inner. `CV` `StratifiedKFold(5, shuffle=True, random_state=42)`. 
- **`finalistas` antes `prueba`.** `abrir_prueba`. `finalistas.json`. max. **Prueba una vez.** `no re-tune`. `no abrir` raw. 
- **Mejora clara:** `CV + prueba`; `paired bootstrap` `IC95` `excludes 0`; `no clear difference` si solapan. `CV IC difference`. `n=144`, `graves=144`, `CI ±.08`. `no claims` sin `n`. `Wilson`. `Brier`. `PR-AUC COLISION+CHOQUE`. 
- **Métricas:** `PR-AUC`, `ROC-AUC`, `recall`, `precision`, `threshold`, `Brier`, `precision@recall=.60`, `PR-AUC subgroup`, `no accuracy`, `no F1 only`, `no recall only`. `threshold` no `PR-AUC` test. `no PR-AUC` cross-population. 
- **`temporal`:** `2020-2023 -> 2024`, `no test`. `OSM snapshot` no histórico. `periodo_covid`. `2023 registration`. `fuga`. `dos_ruedas`. `marca_registro_2023`. `no `anio`. 
- **Spatial:** no `exact`; no `n<10`; `hex n≥2`; `pct n≥10`; `spatial CV` diagnóstico no reemplaza protocolo; `no test hot spot`. 
- **OSM:** `OSM solo Arica`, `snapshot posterior`, `no OSM national`, `maxspeed`,`lanes`,`surface`,`lit`,`oneway`,`dist_via`,`dist_colegio`,`dist_salud`,`clase_via`,`unknown`,`via_baja_confianza`, `auditar_coordenadas`, `no `dist_via_cat`. `OSM` no `grave`. 
- **`comuna`/`region`.** `comuna_grupo`, `Putre`, `General Lagos`, `Parinacota`, `unknown`, `n`, `target encoding`, `small cells`. 
- **Calibración/resampling.** `class_weight`, `scale_pos_weight`, `SMOTE`, `RUS`, `focal`, `Balanced*`, `EasyEnsemble` no calibran automáticamente; `Brier`. `national downsampling` `correction`. `no class_weight=balanced` claim. `SMOTENC` no national. 
- **No fuga en `PROHIBIDAS`.** `siniestros.config.PROHIBIDAS` no lista todo; `COLUMNAS_SALIDA` tiene `grave`, `lat`, `lon`, `anio`, `id`, `fecha`, `lat_geometria`, `lon_geometria`; filtrar. `test_vistas_sin_prohibidas`. 

---

## 7. ¿Qué espero que funcione? 

**Más probable, no garantizado:**
1. `nacional_detalle+composicion` + `COLISION+CHOQUE`. 
2. `tipo_detalle`, `causa_detalle`, `ubicacion_detalle`, `TIPO_SINIE`, `CAUSA_SINI`. 
3. `n_vehiculos`, `simetria`, `pesado`, `vulnerable`, `moto`, `bici`, `servicio`, `edad/sexo` por conductor. 
4. `LightGBM/CatBoost native categorical`. 
5. `national`. 
6. `EBM` interpretable. 
7. `calibration` + `threshold` + `PR-AUC COLISION+CHOQUE`. 
8. `k=2` clustering simple; `k=4` solo si grave separation; `k-prototypes`/`Gower`; `Gi*` `KDE` `HDBSCAN` hot spots. 
9. `reglas` simples, `n`, `lift`, `Fisher`, `repeat`, `subgroup`, `CBA`. 
10. `no imbalance principal`. 

**No espero ganancia clara:** `SMOTENC 50/50`, `SMOTE+...` no calibrado, `class_weight=balanced` principal, `Naive Bayes`, `k-means` mixed sin tratamiento, `CBA` sin `PR-AUC`, reglas `min_conf=.25` sin `n`, `k=4` por `silueta`, `national` sin calibración, `OSM` nacional. 

---

## 8. Descartaría

- `SMOTENC 50/50`; `SMOTE 50/50`; `SMOTENC` nacional; `no SMOTENC` con 367k; oversampling completo; synthetic como reemplazo de señal. 
- `class_weight=balanced` / `scale_pos_weight=n0/n1` como objetivo final sin calibración; full inverse; `recall` solo; `accuracy`. 
- `focal loss` sin calibración; `scale_pos_weight` sin corregir `Brier`. 
- `RUS` sin corregir base rate / sin calibración. 
- `SMOTE+Tomek`, `SMOTE+ENN`, `Tomek`, `ENN`, `One-Sided Selection`, `NearMiss`, `ClusterCentroids`, `InstanceHardnessThreshold` como primer intento con datos mixtos; requiere numérico/codificado; limpieza puede borrar casos `grave`; probar dentro pliegue. 
- `BalancedRandomForest`/`EasyEnsemble` sin calibración y sin `PR-AUC`/`Brier`. 
- `SMOTENC` si no mejora `CV pareada`. 
- `stacking` sin nested CV; `CBA` sin `PR-AUC`; `EBM` si no interpretabilidad ni rendimiento. 
- `Naive Bayes` final; `GMM` sobre categóricas; `k-means` mixed sin escalar/tratar; `k=means` sobre `grave`. 
- `k=4` si no `grave separation` estable; `k=4` por `silueta`. `k=2` no automático. 
- `hot spots` raw counts sin `n`, `exposure`, `spatial autocorrelation`, `BH`, privacy. 
- `raw coords`; `n<10`; `hex n<2`; `n_antecedente<10`; `n_ambos<10`. 
- `OSM` nacional; `OSM` como histórico; `maxspeed`,`lanes`,`surface`,`lit`,`oneway`,`dist_via`,`dist_colegio`,`dist_salud` sin `unknown`/`quality`. 
- `n_conductores_hombres` si viola prohibición de conteos; `tiene_personas`; `conteos pasajeros`; `n_vehiculos` no como víctimas pero no como pasajeros. 
- `FALLECIDOS`, `GRAVES`, `MENOS_GRAV`, `LEVES`, `TOTAL_LESI`, `Siniestro`, `grave`, derivados, `Fallecidos`, `Lesionados_total`, `Graves`, `Menos_Graves`, `Leves`, `Pres_falle`, `fallecidos`, `graves`, `total_lesionados`. 
- `anio`, `fecha`, `id_siniestro`, `particion`, `lat`, `lon`, `lat_geometria`, `lon_geometria`, `x_utm_m`, `y_utm_m`, `osm_way_id`, `dist_via_cat` si control. 
- `anio` como predictor; `anio` sí solo split/stability. `comuna` sin suavizado/small cell. 
- `grave=1` antecedente; `grave=0`; `target-derived` items; `unknown-only`; redundantes. 
- `min_conf=0.25` + `min_lift=1.5` inactivo; `min_support` solo; `lift test`; `Fisher test`; `q test`. `CBA` sin `PR-AUC`. 
- `OSM snapshot` `2026-11-13`. `periodo_covid` no. 
- `prueba` para elegir; `finalistas` después; `no clear` claims. `no raw`. 

**Conclusión:** el grueso del presupuesto debe ir a **señal sin fuga**, especialmente `COLISION+CHOQUE`, detalle `TIPO_SINIE`/`CAUSA_SINI`, composición vehicular de conductores, contexto, interacciones y **más datos reales nacionales**, con `LightGBM/CatBoost` nativo o EBM. **El desbalance queda como bloque pequeño y calibrado, no como causa principal.** Clustering simpler + grave separation + hot spots. Reglas simples, estables, `n`, `lift`, `Fisher`, `BH`, no redundantes, `subgroup`, `CBA`, `Arica vs país`. **Sin fuga, `CV` interna, `temporal`, `nested`, `paired bootstrap`, `IC`, `finalistas`, `prueba una vez`, `privacy`.**
