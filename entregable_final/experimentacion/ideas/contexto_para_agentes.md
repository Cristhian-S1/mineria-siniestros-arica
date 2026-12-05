# Contexto para agentes externos: ronda de ideas de la experimentación

Proyecto de curso de Minería de Datos (en español). Siniestros de tránsito de CONASET
(Carabineros, OS2) + OpenStreetMap, Arica y Parinacota y Chile, 2020-2024. Variable
objetivo `grave = 1` si hay fallecidos o graves. Todo lo que ves son **métricas
agregadas**: no hay filas, coordenadas ni tablas por hexágono. No busques ni abras datos.

## Qué leer (todo está en esta carpeta)

- `docs/superpowers/specs/2026-11-29-experimentacion-design.md`: el diseño. Mira sobre
  todo la sección 5 (protocolo) y 5.3 (replanteamiento, bullet «Prioridad»).
- `exp/vistas.py`: las vistas (conjuntos de variables) actuales y las nuevas.
- `exp/base_nacional.py` y `exp/protocolo.py`: cómo se arma la base nacional (367.527
  siniestros) y el protocolo de validación (CV de 5 pliegues, bootstrap pareado, candado
  de la prueba).
- `siniestros/`: configuración, evaluación y reglas de la etapa anterior.
- `docs/diccionario_datos.md`: definición de cada columna.

## Restricciones que no se negocian

- Sin fuga: nunca como predictor `FALLECIDOS`, `GRAVES`, `MENOS_GRAV`, `LEVES`,
  `TOTAL_LESI`, `Siniestro`, ni nada derivado, ni conteos de pasajeros o personas por
  siniestro (se registran más cuando hay lesionados). Solo atributos del conductor.
- La prueba de Arica (1.226 siniestros, 144 graves) se abre una vez, solo para finalistas
  fijados antes. Toda selección es con CV en el entrenamiento (4.903 siniestros, 577
  graves). Todo remuestreo va dentro del pliegue.
- OSM solo existe para Arica (snapshot posterior). La base nacional no tiene OSM.
- Cómputo: Ryzen 7 (16 hilos), 13,8 GB de RAM; sin SMOTENC con datos nacionales.
- Librerías disponibles: scikit-learn, imbalanced-learn, lightgbm, catboost, xgboost,
  interpret (EBM), kmodes, pysubgroup, esda/libpysal, optuna, mlxtend.

## Resultado clave previo (análisis del equipo)

El desbalance NO es la causa del techo: con PR-AUC (no depende del umbral) los pesos de
clase quedan dentro del ruido y SMOTENC 50/50 empeora de forma sistemática. Donde se pierde
rendimiento es en COLISIÓN y CHOQUE: de 75 graves no detectados en la prueba, 53 son
colisiones y choques (0 de 15 choques), mientras el modelo encuentra el 76 % de los
atropellos y el 74 % de las volcaduras. Hipótesis: faltan variables que separen un choque
grave de uno leve (tipo y causa detallados, composición de los vehículos de todos los
conductores, contexto e interacciones, modelos segmentados).

## Lo que pedimos

Propón vistas, algoritmos, tratamientos del desbalance y alternativas de clustering y
reglas que mejoren de verdad estos resultados **sin fuga**. Marca qué esperas que funcione
y por qué, y qué descartarías. Puntos concretos:

1. Clasificación: variables nuevas para separar colisiones y choques graves de leves
   (con qué columnas de `exp/vistas.py` o cuáles faltarían), algoritmos y modelos
   segmentados; cómo usar los datos nacionales; qué bloque de desbalance mínimo basta
   (10-15 configuraciones, 1-2 algoritmos).
2. Clustering: vistas más simples, algoritmos para datos mixtos, criterios que midan
   cuánto separan la gravedad los grupos, hot spots sobre hexágonos.
3. Reglas: umbrales (con confianza 0,25 el filtro de lift queda inactivo), subgroup
   discovery, reglas Arica vs. país, reglas como clasificador.
4. Trampas de fuga o sobreajuste de la prueba que veas en el diseño.

Entrega: respuesta en español, en markdown, ordenada por prioridad, con una tabla
`idea | etapa | por qué debería funcionar | riesgo` y una lista de «descartaría». No
modifiques archivos (sandbox de solo lectura).

# Métricas agregadas actuales (de `resultados/`)

### CV (5 pliegues, entrenamiento de Arica), algoritmo x tratamiento (23 variables)

| modelo        | tratamiento   |   pr_auc |   pr_auc_sd |   roc_auc |   recall |   brier |   segundos |
|:--------------|:--------------|---------:|------------:|----------:|---------:|--------:|-----------:|
| dummy         | sin_corregir  |    0.118 |       0     |     0.5   |    0     |   0.104 |        0   |
| dummy         | class_weight  |    0.118 |       0     |     0.5   |    0     |   0.104 |        8   |
| dummy         | smotenc       |    0.118 |       0     |     0.5   |    0     |   0.25  |       12.5 |
| logistica     | sin_corregir  |    0.353 |       0.053 |     0.776 |    0.095 |   0.09  |        8.6 |
| logistica     | class_weight  |    0.35  |       0.05  |     0.775 |    0.667 |   0.183 |        5.2 |
| logistica     | smotenc       |    0.278 |       0.034 |     0.717 |    0.489 |   0.158 |       47.9 |
| arbol         | sin_corregir  |    0.305 |       0.034 |     0.753 |    0.163 |   0.095 |        4   |
| arbol         | class_weight  |    0.296 |       0.035 |     0.757 |    0.718 |   0.197 |        3.8 |
| arbol         | smotenc       |    0.231 |       0.016 |     0.699 |    0.461 |   0.18  |       33.7 |
| random_forest | sin_corregir  |    0.375 |       0.057 |     0.789 |    0.043 |   0.089 |       61.7 |
| random_forest | class_weight  |    0.365 |       0.064 |     0.789 |    0.679 |   0.18  |       50.6 |
| random_forest | smotenc       |    0.289 |       0.033 |     0.752 |    0.484 |   0.15  |      123.4 |
| hgb           | sin_corregir  |    0.376 |       0.049 |     0.788 |    0.057 |   0.089 |       56.6 |
| hgb           | class_weight  |    0.364 |       0.041 |     0.779 |    0.669 |   0.163 |       61.4 |
| hgb           | smotenc       |    0.296 |       0.024 |     0.729 |    0.374 |   0.13  |      100.1 |

### CV, conjuntos de variables (HGB y logistica, sin corregir)

| modelo    | conjunto                 |   n_variables |   pr_auc |   pr_auc_sd |   roc_auc |   brier |
|:----------|:-------------------------|--------------:|---------:|------------:|----------:|--------:|
| hgb       | base                     |             7 |    0.172 |       0.009 |     0.581 |   0.103 |
| hgb       | base+conductor           |            13 |    0.254 |       0.028 |     0.708 |   0.097 |
| hgb       | base+osm                 |            12 |    0.194 |       0.01  |     0.618 |   0.102 |
| hgb       | base+conductor+osm       |            18 |    0.266 |       0.018 |     0.715 |   0.097 |
| hgb       | base+parte               |            12 |    0.377 |       0.062 |     0.782 |   0.089 |
| hgb       | base+conductor+parte     |            18 |    0.373 |       0.045 |     0.779 |   0.09  |
| hgb       | base+osm+parte           |            17 |    0.383 |       0.054 |     0.789 |   0.089 |
| hgb       | base+conductor+osm+parte |            23 |    0.376 |       0.049 |     0.788 |   0.089 |
| logistica | base                     |             7 |    0.182 |       0.015 |     0.559 |   0.102 |
| logistica | base+conductor           |            13 |    0.255 |       0.036 |     0.698 |   0.098 |
| logistica | base+osm                 |            12 |    0.179 |       0.02  |     0.552 |   0.103 |
| logistica | base+conductor+osm       |            18 |    0.248 |       0.018 |     0.693 |   0.098 |
| logistica | base+parte               |            12 |    0.363 |       0.064 |     0.776 |   0.09  |
| logistica | base+conductor+parte     |            18 |    0.356 |       0.054 |     0.778 |   0.09  |
| logistica | base+osm+parte           |            17 |    0.359 |       0.067 |     0.774 |   0.09  |
| logistica | base+conductor+osm+parte |            23 |    0.353 |       0.053 |     0.776 |   0.09  |

### Prueba de Arica (modelo actual, abierta una vez)

| modelo   | conjunto       |   umbral |   siniestros |   graves |   pr_auc |   pr_auc_ic_inf |   pr_auc_ic_sup |   roc_auc |   recall |   precision |   brier |   vp |   fp |   fn |   vn |
|:---------|:---------------|---------:|-------------:|---------:|---------:|----------------:|----------------:|----------:|---------:|------------:|--------:|-----:|-----:|-----:|-----:|
| hgb      | base+osm+parte |    0.213 |         1226 |      144 |    0.375 |           0.302 |           0.461 |     0.816 |    0.479 |       0.369 |   0.088 |   69 |  118 |   75 |  964 |

### Comprobacion temporal (2020-2023 -> 2024)

| modelo   | conjunto       |   siniestros_entrenamiento |   siniestros |   graves |   pr_auc |   pr_auc_ic_inf |   pr_auc_ic_sup |   roc_auc |
|:---------|:---------------|---------------------------:|-------------:|---------:|---------:|----------------:|----------------:|----------:|
| hgb      | base+osm+parte |                       4717 |         1412 |      143 |    0.353 |           0.285 |           0.442 |     0.814 |

### Errores en la prueba, por tipo de siniestro (solo agregados)

| tipo_grupo   |   siniestros |   graves |   verdaderos_positivos |   falsos_negativos |   falsos_positivos |   predichos_graves |   recall |
|:-------------|-------------:|---------:|-----------------------:|-------------------:|-------------------:|-------------------:|---------:|
| ATROPELLO    |          123 |       54 |                     41 |                 13 |                 40 |                 81 |    0.759 |
| CHOQUE       |          403 |       15 |                      0 |                 15 |                  1 |                  1 |    0     |
| COLISION     |          546 |       47 |                      9 |                 38 |                 19 |                 28 |    0.191 |
| OTRO TIPO    |           52 |        5 |                      2 |                  3 |                  0 |                  2 |    0.4   |
| VOLCADURA    |          102 |       23 |                     17 |                  6 |                 58 |                 75 |    0.739 |

### Clustering: seleccion de k (k-means, entrenamiento)

|   k |   silueta |   davies_bouldin |   calinski_harabasz |   ari_bootstrap_medio |   ari_bootstrap_minimo |   grupo_mas_chico |
|----:|----------:|-----------------:|--------------------:|----------------------:|-----------------------:|------------------:|
|   2 |     0.379 |            1.147 |            2090.58  |                 0.985 |                  0.968 |               795 |
|   3 |     0.171 |            2.054 |            1461.35  |                 0.917 |                  0.251 |               765 |
|   4 |     0.153 |            2     |            1188.77  |                 0.958 |                  0.849 |               763 |
|   5 |     0.149 |            1.963 |             995.664 |                 0.803 |                  0.482 |               753 |
|   6 |     0.139 |            2.105 |             871.92  |                 0.668 |                  0.41  |               692 |
|   7 |     0.125 |            2.187 |             785.744 |                 0.717 |                  0.39  |               377 |
|   8 |     0.12  |            2.184 |             721.709 |                 0.636 |                  0.464 |               362 |
|   9 |     0.127 |            2.056 |             675.516 |                 0.692 |                  0.341 |               353 |
|  10 |     0.122 |            2.192 |             626.993 |                 0.58  |                  0.426 |               362 |

### Clustering: perfiles de los 4 grupos elegidos (k=4)

|   grupo_kmeans |    n |   graves |   pct_grave |   ic95_inferior |   ic95_superior |   lift_grave | tipo_dominante   | zona_dominante   | franja_dominante   | clase_via_dominante   |
|---------------:|-----:|---------:|------------:|----------------:|----------------:|-------------:|:-----------------|:-----------------|:-------------------|:----------------------|
|              0 | 1825 |      169 |       9.26  |           8.015 |          10.677 |        0.787 | COLISION         | URBANA           | manana             | secundaria            |
|              1 | 1700 |      189 |      11.118 |           9.71  |          12.7   |        0.945 | CHOQUE           | URBANA           | tarde              | local                 |
|              2 | 1659 |      192 |      11.573 |          10.122 |          13.202 |        0.984 | COLISION         | URBANA           | tarde              | secundaria            |
|              3 |  945 |      171 |      18.095 |          15.771 |          20.677 |        1.538 | VOLCADURA        | RURAL            | tarde              | troncal               |

### Reglas: conteo por filtro

| paso                                      |   reglas | tipo        |
|:------------------------------------------|---------:|:------------|
| Conjuntos frecuentes (soporte >= 0,005)   |    78548 | filtro      |
| Reglas con confianza >= 0,25              |   302026 | filtro      |
| Consecuente exactamente grave=1           |      482 | filtro      |
| Sin 'grave=' ni solo desconocidos         |      482 | filtro      |
| Confianza >= 0,25                         |      482 | filtro      |
| Lift >= 1,5                               |      482 | filtro      |
| Sin redundancia                           |      186 | filtro      |
| Fisher con q de Benjamini-Hochberg < 0,05 |      186 | filtro      |
| Se repiten (lift > 1 en 4 de 5 años)      |      186 | filtro      |
| Finales (cobertura distinta, hasta 15)    |       15 | filtro      |
| Lift > 1 en la prueba                     |      177 | informativo |
| Lift >= 1,5 en la prueba                  |      155 | informativo |

### Reglas finales (n_antecedente >= 10)

| antecedente                                                                         |   n_antecedente |   soporte |   confianza |   lift |   confianza_prueba |   lift_prueba |   anios_lift_mayor_1 | se_repite   |
|:------------------------------------------------------------------------------------|----------------:|----------:|------------:|-------:|-------------------:|--------------:|---------------------:|:------------|
| franja=madrugada + sexo=MASCULINO + tipo=ATROPELLO                                  |              43 |     0.006 |       0.674 |  5.731 |              0.444 |         3.784 |                    5 | True        |
| causa=IMPRUDENCIA_DEL_PEATON + dist_colegio=>300m + tipo=ATROPELLO                  |              63 |     0.008 |       0.587 |  4.991 |              0.643 |         5.473 |                    5 | True        |
| causa=IMPRUDENCIA_DEL_PEATON + simetria=un_conductor + ubicacion=TRAMO_DE_VIA_RECTA |              95 |     0.011 |       0.568 |  4.83  |              0.524 |         4.46  |                    5 | True        |
| causa=IMPRUDENCIA_DEL_PEATON + maxspeed=desconocido + tipo=ATROPELLO                |              47 |     0.005 |       0.532 |  4.52  |              0.667 |         5.676 |                    5 | True        |
| causa=IMPRUDENCIA_DEL_PEATON + clase_via=local + simetria=un_conductor              |              50 |     0.005 |       0.5   |  4.249 |              0.667 |         5.676 |                    5 | True        |
| clase_via=troncal + sexo=MASCULINO + tipo=ATROPELLO                                 |              79 |     0.007 |       0.443 |  3.765 |              0.5   |         4.257 |                    5 | True        |
| franja=manana + motocicleta=1 + sexo=MASCULINO                                      |              58 |     0.005 |       0.431 |  3.663 |              0.455 |         3.87  |                    5 | True        |
| motocicleta=1 + tipo=COLISION + vehiculo=liviano                                    |              70 |     0.006 |       0.429 |  3.642 |              0.444 |         3.784 |                    5 | True        |
| edad=25-44 + maxspeed=desconocido + tipo=ATROPELLO                                  |              60 |     0.005 |       0.417 |  3.541 |              0.294 |         2.504 |                    5 | True        |
| dia=Domingo + tipo=ATROPELLO                                                        |              60 |     0.005 |       0.417 |  3.541 |              0.467 |         3.973 |                    5 | True        |
| dia=Sábado + tipo=ATROPELLO                                                         |              65 |     0.006 |       0.415 |  3.53  |              0.478 |         4.072 |                    5 | True        |
| franja=noche + sexo=MASCULINO + tipo=ATROPELLO                                      |              85 |     0.007 |       0.412 |  3.499 |              0.545 |         4.644 |                    5 | True        |
| dist_colegio=>300m + vehiculo=dos_ruedas                                            |              71 |     0.006 |       0.408 |  3.471 |              0.267 |         2.27  |                    5 | True        |
| dia=Lunes + sexo=MASCULINO + tipo=ATROPELLO                                         |              67 |     0.006 |       0.403 |  3.424 |              0.286 |         2.433 |                    5 | True        |
| dist_colegio=>300m + tipo=ATROPELLO + ubicacion=TRAMO_DE_VIA_RECTA                  |             103 |     0.008 |       0.398 |  3.382 |              0.5   |         4.257 |                    5 | True        |