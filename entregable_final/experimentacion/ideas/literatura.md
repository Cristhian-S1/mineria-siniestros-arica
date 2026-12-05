# Literatura y buenas prácticas (búsqueda web del 29-11-2026)

Búsqueda con Exa (`web_search_exa` y `web_fetch_exa`). Las cifras son las que
declaran los autores en el texto o la tabla de cada artículo; no las verificamos
con sus datos. Donde no pudimos recuperar la URL, la fila lo dice (`⚠️ verificar`).

## 1. Cifras típicas en clasificación de gravedad

| # | Referencia | Cifra o idea útil | Qué hacemos con ella |
|---|---|---|---|
| 1 | *Safety-oriented and explainable machine learning for KSI crash risk prediction: Evidence from the United Kingdom*, PLOS One. https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0347873 | Seis modelos (LR, RF, XGBoost, LightGBM, EBM, CatBoost) sobre STATS19 con reponderación y búsqueda aleatoria optimizando PR-AUC. CatBoost: PR-AUC 0,351, ROC-AUC 0,771, recall 0,491. LightGBM: PR-AUC 0,322, ROC-AUC 0,757. Los fallecidos y graves (KSI) son una minoría. | Nuestro HGB (PR-AUC 0,375 y ROC-AUC 0,816 en prueba) cae en el mismo rango que un estudio con 6 modelos y datos del parte. Es el contexto para decir «techo de los datos» sin exagerar. Confirma probar CatBoost y EBM. |
| 2 | *Toward Safer Roads: Predicting the Severity of Traffic Accidents in Montreal Using Machine Learning*. URL no recuperada por Exa: `⚠️ verificar` | LightGBM con ROC-AUC 0,664. Citan que los estudios de gravedad en condiciones reales reportan ROC-AUC de 0,60 a 0,72. SMOTE y pesos de clase como alternativas. | Un ROC-AUC de 0,82 con datos del parte no es raro. Un ROC-AUC alto sin datos del parte sería sospechoso: revisar fuga. |
| 3 | Tahfim y Chen (2024), *Comparison of Cluster-Based Sampling Approaches for Imbalanced Data of Crashes Involving Large Trucks*, Information 15(3):145. https://doi.org/10.3390/info15030145 | Submuestreo de la clase mayoritaria por clusters con k-prototypes, luego ADASYN, NearMiss-2 o SMOTETomek, con LR, RF, GBDT y MLP. Concluyen que importa la combinación de modelo, muestreo y razón. | Respalda un bloque de desbalance corto pero con razones distintas (1:1 a 1:8), y probar submuestreo informado en una sola familia de modelos. |

## 2. Segmentar antes de modelar

| # | Referencia | Cifra o idea útil | Qué hacemos con ella |
|---|---|---|---|
| 4 | *Analysis of Severe Injuries in Crashes Involving Large Trucks Using K-Prototypes Clustering-Based GBDT Model*, Electronics 13(15):3036. https://www.mdpi.com/2079-9292/13/15/3036 | Segmentan los siniestros en 3 grupos con k-prototypes y entrenan un GBDT por grupo. Dos de los tres modelos por grupo mejoran de forma significativa frente al modelo único. Con SHAP aparecen variables nuevas en cada grupo. | Respalda los modelos segmentados (colisiones + choques por separado) y el uso de k-prototypes como segmentador. |
| 5 | Tahfim y Chen (2022), *A Cluster-Based Approach for Analysis of Injury Severity in Interstate Crashes Involving Large Trucks*, Sustainability 14(21):14342. https://www.mdpi.com/2071-1050/14/21/14342 | k-prototypes más logit mixto sobre 6 años de siniestros de Pensilvania. La heterogeneidad cambia los efectos de los factores entre grupos. | Respalda el clustering de datos mixtos (k-prototypes) y comparar efectos por grupo. |

No encontramos una fuente breve y citable sobre Gower en siniestros. Para Gower
más HDBSCAN o jerárquico nos quedamos con la documentación de las librerías y lo
tratamos como idea propia a probar, sin respaldo de la literatura.

## 3. Zonas peligrosas con Getis-Ord Gi*

| # | Referencia | Cifra o idea útil | Qué hacemos con ella |
|---|---|---|---|
| 6 | Wang et al. (2022), *Applying OHSA to Detect Road Accident Blackspots*, IJERPH 19(24):16970. https://doi.org/10.3390/ijerph192416970 | Aplican Optimized Hot Spot Analysis (Gi* con parámetros elegidos de los datos) para detectar puntos negros. | Soporte de que Gi* es el método habitual de puntos negros. |
| 7 | Esri, *Optimized Hot Spot Analysis* (ArcGIS Pro). https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-statistics/optimized-hot-spot-analysis.html | El campo `Gi_Bin` viene corregido por FDR y por dependencia espacial. Las bandas +/-3, +/-2 y +/-1 son confianza de 99, 95 y 90 %. En la herramienta no optimizada, el z y el p no traen FDR. Con coordenadas geográficas usa distancias cordales. | Hay que aplicar FDR sobre los p de los hexágonos, y declararlo. Fijar la banda de distancia con el entrenamiento. |
| 8 | TechnicalGIS, *Hot spot analysis in Python (Getis-Ord Gi\*)*. https://www.technicalgis.com/tutorials/hot-spot-analysis-getis-ord-python/ | Receta con `esda.G_Local(..., star=True, permutations=...)` y `esda.fdr(p, alpha)`. En su ejemplo, una alternativa bilateral dejó 0 hexágonos significativos tras FDR: con pocos hexágonos con datos, Gi* puede no encontrar nada. | Es nuestro camino (`esda` ya está en requirements). Anticipar que en Arica puede salir poco; el país tendrá más potencia. |
| 9 | Esri Learn, *Determine the most dangerous roads for drivers*. https://learn.arcgis.com/en/projects/determine-the-most-dangerous-roads-for-drivers/ | Estandariza los conteos por longitud de vía (siniestros por milla y año), porque las vías largas acumulan más siniestros. | Para zonas peligrosas, normalizar por exposición cuando haya longitud de vía por hexágono (solo Arica con OSM); en el país, declarar que sin exposición se mide frecuencia. |

## 4. Subgroup discovery en seguridad vial

| # | Referencia | Cifra o idea útil | Qué hacemos con ella |
|---|---|---|---|
| 10 | Lavrač et al. (2004), *Subgroup Discovery with CN2-SD*, JMLR 5. https://www.jmlr.org/papers/v5/lavrac04a.html | CN2-SD reduce el número de reglas, sube su cobertura y significancia y mejora levemente el área bajo la curva ROC frente a CN2. Lo validan con 23 conjuntos UCI y un conjunto grande de siniestros del Reino Unido. | Justifica subgroup discovery frente a reglas de asociación: menos reglas, más cobertura. |
| 11 | *Comparison of Association Rule Learning and Subgroup Discovery for Mining Traffic Accident Data* (Pusan National University). URL no recuperada: `⚠️ verificar` | Con una variable objetivo combinada, subgroup discovery encuentra buenas reglas con mucho menos esfuerzo de ajuste que el aprendizaje de reglas de asociación. | Respalda probar `pysubgroup` contra nuestro Apriori con filtros. |
| 12 | `pysubgroup`. https://flemmerich.github.io/pysubgroup/ | Función de calidad WRAcc (`WRAccQF`), algoritmos Apriori, SD-Map, DFS y búsqueda en haz, con filtro de significancia. | Herramienta ya incluida en `requirements.txt`. Usar WRAcc con objetivo `grave=1` y soporte mínimo en conteo. |

## Lo que sacamos para el plan

- El rango de nuestro modelo (ROC-AUC 0,82 y PR-AUC 0,375) es normal para clasificación de gravedad con datos del parte. No esperamos saltos grandes; esperamos mejoras modestas y bien medidas.
- Los estudios que mejoran lo hacen segmentando (fila 4) y ajustando el muestreo con cuidado (fila 3), no con un SMOTE grande.
- Gi* necesita FDR y, con pocos hexágonos con datos, puede no encontrar nada (filas 7 y 8).
- Subgroup discovery es la alternativa estándar a las reglas de asociación para gravedad (filas 10 a 12).
