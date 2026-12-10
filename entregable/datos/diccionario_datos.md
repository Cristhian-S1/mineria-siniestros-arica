# Diccionario de datos

Definición de cada columna de los archivos que generan los notebooks en `datos/procesados/`. Los términos técnicos están en [glosario.md](glosario.md).

## base_integrada.csv

Una fila por siniestro de Arica y Parinacota, 2020-2024 (6.129 filas). Lo genera `01_integracion.ipynb`. El porcentaje de nulos es sobre 2020-2024.

| Columna | Grupo | Tipo | Nulos | Descripción |
|---|---|---|---|---|
| `id_siniestro` | identificador | int64 | 0,0 % | ID del siniestro (único con anio) |
| `anio` | identificador | int64 | 0,0 % | Año |
| `fecha` | identificador | str | 0,0 % | Fecha AAAA-MM-DD |
| `particion` | identificador | str | 0,0 % | entrenamiento (80 % de 2020-2024) o prueba (20 %), estratificadas por año y gravedad con semilla 42; extra_2025 en el archivo de 2025 |
| `osm_way_id` | identificador | int64 | 0,0 % | ID OSM de la vía más cercana |
| `dia_semana` | base | str | 0,0 % | Día de la semana |
| `mes` | base | int32 | 0,0 % | Mes (1-12) |
| `hora` | base | int64 | 0,0 % | Hora aproximada (0-23) |
| `periodo_covid` | base | int64 | 0,0 % | 1 si 2020-2021 |
| `comuna` | base | str | 0,0 % | Comuna |
| `zona` | base | str | 0,0 % | URBANA o RURAL |
| `en_ruta` | base | int64 | 0,0 % | 1 si ocurre en una ruta numerada |
| `lat` | base | float64 | 0,0 % | Latitud (WGS84) |
| `lon` | base | float64 | 0,0 % | Longitud (WGS84) |
| `tipo_siniestro` | parte | str | 0,0 % | Tipo CONASET (colisión, choque…) |
| `causa` | parte | str | 0,0 % | Causa basal CONASET |
| `ubicacion` | parte | object | 0,0 % | Tramo recto, curva, cruce o rotonda |
| `atropello` | parte | int64 | 0,0 % | 1 si hubo atropello |
| `bicicleta` | parte | int64 | 0,0 % | 1 si participó una bicicleta |
| `motocicleta` | parte | int64 | 0,0 % | 1 si participó una motocicleta |
| `grave` | resultado | int64 | 0,0 % | 1 si hay fallecidos o graves (variable objetivo) |
| `fallecidos` | resultado | int64 | 0,0 % | N.º de fallecidos |
| `graves` | resultado | int64 | 0,0 % | N.º de lesionados graves |
| `total_lesionados` | resultado | int64 | 0,0 % | N.º total de lesionados |
| `con_conductor` | conductor | int64 | 0,0 % | 1 si hay conductor registrado |
| `sexo_conductor` | conductor | str | 1,0 % | Sexo del conductor principal |
| `edad_conductor` | conductor | float64 | 11,3 % | Edad del conductor principal (999 pasa a nulo) |
| `vehiculo_conductor` | conductor | str | 1,0 % | Tipo de vehículo |
| `simetria_vehicular` | conductor | str | 0,0 % | Vehículos de los conductores: un_conductor, multiple_con_vulnerable, multiple_con_pesado, multiple_livianos o sin_conductor |
| `clase_via` | osm | str | 0,0 % | troncal, secundaria, local, servicio o camino_rural |
| `surface` | osm | str | 2,2 % | pavimentada o no_pavimentada |
| `maxspeed` | osm | float64 | 37,5 % | Velocidad máxima (km/h) |
| `lanes` | osm | float64 | 4,0 % | N.º de pistas |
| `lit` | osm | str | 65,9 % | Iluminada (si/no) |
| `oneway` | osm | str | 24,9 % | Sentido único |
| `dist_via_m` | osm | float64 | 0,0 % | Metros a la vía más cercana |
| `dist_colegio_m` | osm | float64 | 0,0 % | Metros al colegio o universidad más cercano |
| `dist_salud_m` | osm | float64 | 0,0 % | Metros al hospital o clínica más cercano |
| `tiene_personas` | calidad | int64 | 0,0 % | 1 si hay filas en personas |
| `via_baja_confianza` | calidad | int64 | 0,0 % | 1 si la vía está a más de 50 m |

Las columnas `fallecidos`, `graves` y `total_lesionados` solo sirven para construir `grave`. Nunca se usan como predictores.

## Vistas por técnica

Las genera `03_preprocesamiento.ipynb`. El rol indica para qué se usa la columna. El conjunto indica a qué grupo de variables pertenece en la comparación de la etapa 2: `base` (se conoce al ocurrir el siniestro), `parte` (tipo, causa y ubicación del parte policial), `conductor` (atributos del conductor y simetría vehicular, conocidos después del hecho) y `osm` (atributos de la vía y distancias a colegios y centros de salud).

### vista_clasificacion.csv

| Columna | Rol | Conjunto | Tipo | Descripción |
|---|---|---|---|---|
| `id_siniestro` | control | - | int64 | ID del siniestro (único con anio) |
| `anio` | control | - | int64 | Año |
| `particion` | control | - | str | entrenamiento (80 % de 2020-2024) o prueba (20 %), estratificadas por año y gravedad con semilla 42; extra_2025 en el archivo de 2025 |
| `dist_via_cat` | control | - | str | Distancia a la vía: <=10m, 10-50m, >50m |
| `grave` | objetivo | - | int64 | 1 si hay fallecidos o graves (variable objetivo) |
| `hora` | predictor | base | int64 | Hora aproximada (0-23) |
| `mes` | predictor | base | int64 | Mes (1-12) |
| `dia_semana` | predictor | base | str | Día de la semana |
| `zona` | predictor | base | str | URBANA o RURAL |
| `comuna_grupo` | predictor | base | str | Comuna (Putre y General Lagos = Parinacota) |
| `en_ruta` | predictor | base | int64 | 1 si ocurre en una ruta numerada |
| `periodo_covid` | predictor | base | int64 | 1 si 2020-2021 |
| `tipo_grupo` | predictor | parte | str | Tipo (raros = OTRO TIPO) |
| `causa_grupo` | predictor | parte | str | Causa (las de menos de 1 % = OTRAS CAUSAS) |
| `ubicacion_grupo` | predictor | parte | str | Ubicación (raras = OTRA) |
| `bicicleta` | predictor | parte | int64 | 1 si participó una bicicleta |
| `motocicleta` | predictor | parte | int64 | 1 si participó una motocicleta |
| `con_conductor` | predictor | conductor | int64 | 1 si hay conductor registrado |
| `sexo_conductor` | predictor | conductor | str | Sexo del conductor principal |
| `edad_conductor` | predictor | conductor | float64 | Edad (nula = mediana de entrenamiento) |
| `edad_desconocida` | predictor | conductor | int64 | 1 si la edad es nula o 999 |
| `vehiculo_grupo` | predictor | conductor | str | Familia del vehículo del conductor: liviano, pesado, dos_ruedas, fuga_u_otro o sin_conductor |
| `simetria_vehicular` | predictor | conductor | str | Vehículos de los conductores: un_conductor, multiple_con_vulnerable, multiple_con_pesado, multiple_livianos o sin_conductor |
| `clase_via` | predictor | osm | str | troncal, secundaria, local, servicio o camino_rural |
| `maxspeed_cat` | predictor | osm | object | Velocidad máxima en 4 tramos o desconocido |
| `lanes_cat` | predictor | osm | str | Pistas: 1, 2, 3_o_mas o desconocido |
| `dist_colegio_m` | predictor | osm | float64 | Metros al colegio o universidad más cercano |
| `dist_salud_m` | predictor | osm | float64 | Metros al hospital o clínica más cercano |

### vista_clustering.csv

| Columna | Rol | Conjunto | Tipo | Descripción |
|---|---|---|---|---|
| `id_siniestro` | control | - | int64 | ID del siniestro (único con anio) |
| `particion` | control | - | str | entrenamiento (80 % de 2020-2024) o prueba (20 %), estratificadas por año y gravedad con semilla 42; extra_2025 en el archivo de 2025 |
| `grave` | perfilado | - | int64 | 1 si hay fallecidos o graves (variable objetivo) |
| `lat` | referencia (mapas) | - | float64 | Latitud (WGS84) |
| `lon` | referencia (mapas) | - | float64 | Longitud (WGS84) |
| `x_utm_m` | agrupamiento (DBSCAN) | - | float64 | Este en metros (UTM 19S, sin escalar), para DBSCAN |
| `y_utm_m` | agrupamiento (DBSCAN) | - | float64 | Norte en metros (UTM 19S, sin escalar), para DBSCAN |
| `fin_semana` | agrupamiento (k-means) | - | int64 | 1 si sábado o domingo |
| `hora_sin` | agrupamiento (k-means) | - | float64 | Seno de la hora (escalado y dividido por raíz de 2) |
| `hora_cos` | agrupamiento (k-means) | - | float64 | Coseno de la hora (escalado y dividido por raíz de 2) |
| `dist_colegio_z` | agrupamiento (k-means) | - | float64 | log1p de dist. al colegio (escalado) |
| `dist_salud_z` | agrupamiento (k-means) | - | float64 | log1p de dist. a salud (escalado) |
| `tipo_grupo=ATROPELLO` | agrupamiento (k-means) | parte | int64 | Tipo (raros = OTRO TIPO) = ATROPELLO |
| `tipo_grupo=CHOQUE` | agrupamiento (k-means) | parte | int64 | Tipo (raros = OTRO TIPO) = CHOQUE |
| `tipo_grupo=COLISION` | agrupamiento (k-means) | parte | int64 | Tipo (raros = OTRO TIPO) = COLISION |
| `tipo_grupo=OTRO TIPO` | agrupamiento (k-means) | parte | int64 | Tipo (raros = OTRO TIPO) = OTRO TIPO |
| `tipo_grupo=VOLCADURA` | agrupamiento (k-means) | parte | int64 | Tipo (raros = OTRO TIPO) = VOLCADURA |
| `zona=RURAL` | agrupamiento (k-means) | base | int64 | URBANA o RURAL = RURAL |
| `zona=URBANA` | agrupamiento (k-means) | base | int64 | URBANA o RURAL = URBANA |
| `clase_via=camino_rural` | agrupamiento (k-means) | osm | int64 | troncal, secundaria, local, servicio o camino_rural = camino_rural |
| `clase_via=desconocido` | agrupamiento (k-means) | osm | int64 | troncal, secundaria, local, servicio o camino_rural = desconocido |
| `clase_via=local` | agrupamiento (k-means) | osm | int64 | troncal, secundaria, local, servicio o camino_rural = local |
| `clase_via=secundaria` | agrupamiento (k-means) | osm | int64 | troncal, secundaria, local, servicio o camino_rural = secundaria |
| `clase_via=servicio` | agrupamiento (k-means) | osm | int64 | troncal, secundaria, local, servicio o camino_rural = servicio |
| `clase_via=troncal` | agrupamiento (k-means) | osm | int64 | troncal, secundaria, local, servicio o camino_rural = troncal |
| `maxspeed_cat=30_o_menos` | agrupamiento (k-means) | osm | int64 | Velocidad máxima en 4 tramos o desconocido = 30_o_menos |
| `maxspeed_cat=40-50` | agrupamiento (k-means) | osm | int64 | Velocidad máxima en 4 tramos o desconocido = 40-50 |
| `maxspeed_cat=60-70` | agrupamiento (k-means) | osm | int64 | Velocidad máxima en 4 tramos o desconocido = 60-70 |
| `maxspeed_cat=80_o_mas` | agrupamiento (k-means) | osm | int64 | Velocidad máxima en 4 tramos o desconocido = 80_o_mas |
| `maxspeed_cat=desconocido` | agrupamiento (k-means) | osm | int64 | Velocidad máxima en 4 tramos o desconocido = desconocido |

### transacciones_reglas.csv

| Columna | Rol | Conjunto | Tipo | Descripción |
|---|---|---|---|---|
| `id_siniestro` | control | - | int64 | ID del siniestro (único con anio) |
| `particion` | control | - | str | entrenamiento (80 % de 2020-2024) o prueba (20 %), estratificadas por año y gravedad con semilla 42; extra_2025 en el archivo de 2025 |
| `n_items` | control | - | int64 | N.º de ítems |
| `items` | transacción | - | str | Ítems atributo=valor, con ; |
