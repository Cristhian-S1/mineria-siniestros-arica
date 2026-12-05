# Aplicación Streamlit

Aplicación del proyecto «Siniestros de tránsito en Arica y Parinacota, 2020-2024». Presenta los resultados de la exploración, la clasificación, el clustering y las reglas de asociación a personas que no son especialistas. No entrena ni carga modelos: solo lee resultados ya calculados.

## Estructura

| Archivo | Contenido |
|---|---|
| `Inicio.py` | Punto de entrada: navegación (`st.navigation`) y página de inicio (problema, objetivo, fuentes y RQ1-RQ3) |
| `pages/1_Exploracion.py` | Filtros por año, comuna, zona y tipo; % de graves con IC 95 %; cruces; valores faltantes; mapa de hexágonos; contexto nacional |
| `pages/2_Clasificacion.py` | Comparación de modelos, curvas PR, aporte de cada fuente (8 conjuntos), prueba, errores e importancia (RQ1) |
| `pages/3_Clustering.py` | Elección de k, perfiles de los grupos, estabilidad y mapa de zonas densas (RQ2) |
| `pages/4_Reglas.py` | Tabla de reglas filtrable por lift y por condición, embudo de filtros y lift por año (RQ3) |
| `pages/5_Conclusiones.py` | Respuestas a RQ1-RQ3, contexto nacional, recomendaciones y limitaciones |
| `pages/6_Peligro_por_tipo_zona_horario.py` | % de siniestros registrados que fueron graves por tipo, zona, franja y día × hora, con Arica y el país lado a lado (IC 95 % y n), y mapa de clases Gi* (señal débil, sin pintar el %) |
| `pages/7_Arica_y_el_pais.py` | Arica frente al resto del país: las 16 regiones y la descomposición de la brecha (mezcla de tipos y gravedad dentro de cada grupo) en tres niveles de detalle |
| `comun.py` | Carga con `st.cache_data`, intervalo de Wilson, formato en español, mapas y textos de fuentes y limitaciones |
| `datos_app/` | Únicos datos que lee la app. Los genera `scripts/exportar_app.py` |
| `requirements.txt` | Dependencias mínimas para Streamlit Community Cloud |
| `runtime.txt` | Versión de Python (3.12) |
| `.streamlit/config.toml` | Tema y opciones del cliente. Es copia de `.streamlit/config.toml` de la raíz del repositorio |

**Tema de Streamlit.** Streamlit busca `.streamlit/` en el directorio desde donde se lanza la app, y Community Cloud la ejecuta desde la raíz del repositorio (aquí `proyecto/`), no desde `app/`. Por eso el tema está en `.streamlit/config.toml` de la raíz y también en `app/.streamlit/config.toml`. Si cambias uno, copia el cambio al otro.

## Datos y privacidad

`datos_app/` se genera desde `proyecto/` con:

```
uv run --no-project --python 3.12 --with-requirements requirements.txt python scripts/exportar_app.py
```

El script lee `datos/procesados/` y `resultados/`, borra la versión anterior de `datos_app/` y comprueba al final que:

- ningún CSV lleva `lat`, `lon`, `x_utm_m`, `y_utm_m` ni `id_siniestro`;
- todo hexágono publicado tiene 2 o más siniestros, y su % de graves queda vacío si tiene menos de 10;
- ninguna tabla publica graves, porcentajes, intervalos, soporte, confianza ni lift de un grupo con menos de 10 siniestros (`siniestros.privacidad.violaciones`); los notebooks 05 y 06 ya escriben esas celdas vacías en `resultados/` y el script se detiene si alguna tabla lo incumple;
- la carpeta pesa menos de 50 MB (hoy, 1,4 MB) y no incluye `modelo_final.joblib`.

`datos_app/nacional/` son copias de `experimentacion/resultados/e05_*.csv` (todas con n de 30 o más, salvo el mapa, con 10 o más). En `e05_hexagonos_arica.csv` se quitan el % y los graves de cada hexágono y se renombran las clases Gi* (`vecindario_caliente_gi`, `vecindario_caliente_conteo_gi`, `vecindario_frio_gi`): el nombre original `es_caliente_tasa` era verdadero aunque la etiqueta dijera «sin diferencia clara». Desde la revisión final, ni `e05_hexagonos_arica.csv` ni `e03_hot_spots_hex.csv` de `experimentacion/resultados/` traen graves ni %: cuentan solo el entrenamiento y, restados del % de `exploracion/hexagonos.csv` (todos los siniestros), despejarían los graves de la parte de prueba.

**Excepción declarada:** `exploracion/siniestros.csv` es una fila por siniestro y queda fuera de la regla de n mínimo 10 (el microdato no lleva coordenadas y deriva de datos abiertos de CONASET, que ya se publican fila a fila). Está listado como excepción explícita en `tests/test_privacidad.py`.

En `reglas/reglas_por_anio.csv`, si de una regla queda oculto un solo año, sus graves se despejarían restando los demás años del total de entrenamiento de `reglas_finales.csv`. Por eso se oculta también el año visible de menor n (supresión complementaria): cada regla tiene 0 o al menos 2 años ocultos.

La tabla por siniestro (`exploracion/siniestros.csv`) no trae fecha exacta, coordenadas ni identificador, y sus filas están barajadas. Los mapas usan solo el centro de cada hexágono de 250 m. Hay que volver a correr el script cada vez que cambien los resultados de los notebooks.

## Ejecutar en local

Desde `proyecto/`:

```
uv run --no-project --python 3.12 --with-requirements app/requirements.txt python -m streamlit run app/Inicio.py
```

Las pruebas están en `tests/test_app.py`:

```
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m pytest tests/test_app.py -q
```

## Publicar en Streamlit Community Cloud

El despliegue se hace a mano desde la cuenta de GitHub que tiene acceso al repositorio privado.

1. Comprobar que en la rama `master` de `Cristhian-S1/mineria-siniestros-arica` están `app/` completa, incluida `app/datos_app/` y `app/.streamlit/config.toml`, y en la raíz `.streamlit/config.toml`. `datos/procesados/` no se sube (está en `.gitignore`) y la app no la necesita.
2. Entrar a <https://share.streamlit.io> con esa cuenta de GitHub. La primera vez, autorizar a Streamlit el acceso a repositorios privados cuando lo pida.
3. Pulsar **Create app** y elegir **Deploy a public app from GitHub** (o «Yup, I have an app»).
4. Completar:
   - **Repository**: `Cristhian-S1/mineria-siniestros-arica`
   - **Branch**: `master`
   - **Main file path**: `app/Inicio.py`
   - **App URL**: el subdominio que se quiera, por ejemplo `siniestros-arica`.
5. Abrir **Advanced settings** y elegir **Python 3.12**. Community Cloud toma la versión de este menú; `runtime.txt` queda como referencia. Para cambiarla después hay que borrar la app y volver a desplegarla. No hace falta configurar secretos.
6. Pulsar **Deploy**. Community Cloud instala `app/requirements.txt` (el que está junto al archivo principal) y ejecuta la app desde la raíz del repositorio; las rutas de la app son relativas a `app/`, así que funcionan igual. El tema se lee de `app/.streamlit/config.toml`.
7. Si el repositorio es privado, la app queda visible solo para quien se invite. Para compartirla con el curso, ir a **Settings → Sharing** y elegir «This app is public and searchable» o invitar por correo.
8. Copiar la URL publicada y agregarla al README del proyecto y al informe (sección de la aplicación).

Cada `git push` a `master` vuelve a desplegar la app automáticamente.

## Fuentes y atribución

- CONASET, Base de Siniestros y Base de Personas y Vehículos, a partir de registros de Carabineros (OS2), ArcGIS Hub, descarga del 10-11-2026.
- © OpenStreetMap contributors, licencia ODbL.
- Fondo de los mapas: © CARTO.

Cada mapa muestra estas atribuciones en el cuerpo de la página, debajo del mapa.
