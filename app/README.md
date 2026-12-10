# Aplicación web (Streamlit)

App pensada para vecinos, conductores y peatones: pocas palabras, gráficos simples y ninguna jerga técnica. Cada página responde una pregunta con los resultados de la clasificación, el clustering y las reglas, y con la comparación con el país. Describe siniestros registrados; no calcula el riesgo de nadie.

## Páginas

| Archivo | Pregunta | Datos que lee (`datos_app/`) |
|---|---|---|
| `Inicio.py` | Cifras generales, qué es «grave», menú de preguntas y límites de la app | `nacional/e05_region.csv` |
| `pages/1_Tipos.py` | ¿Qué tipos de siniestro terminan peor? | `nacional/e05_tipo_grupo.csv`, `e05_zona.csv` |
| `pages/2_Cuando.py` | ¿Cuándo pasan los más graves? | `nacional/e05_franja.csv`, `e05_hora_dia.csv` |
| `pages/3_Donde.py` | ¿Dónde se concentran? Mapa de hexágonos con selector de tipo (ver abajo) y cuatro «retratos» | `exploracion/hexagonos.csv`, `exploracion/hexagonos_100m.csv`, `nacional/e05_hexagonos_arica.csv`, `clustering/perfiles_kmeans.csv` |
| `pages/4_Combinaciones.py` | ¿Qué combinaciones suelen terminar mal? | `reglas/reglas_finales.csv`, `nacional/e05_region.csv` |
| `pages/5_Anticipar.py` | ¿Se puede saber qué siniestros serán graves? | `clasificacion/captura_prueba.csv` |
| `pages/6_Arica_y_Chile.py` | ¿Es Arica distinta del resto de Chile? | `nacional/e05_region.csv`, `e05_descomposicion.csv`, `e05_zona.csv` |

`comun.py` reúne la carga de datos, el formato en español, las barras, el mapa y las notas de cierre.

## Reglas de diseño

- Título en forma de pregunta, una cifra grande por página y una línea de «cómo leerlo» bajo cada gráfico.
- Rojo para «grave» y grises de asfalto para lo neutro; íconos Material monocromos (`:material/...:`), sin emojis. La paleta y la tipografía (Overpass, que se baja de Google Fonts) están en `.streamlit/config.toml`; el único CSS es el divisor de línea de eje en `comun.ESTILO`. Hay una prueba que falla si el texto lleva emojis de color.
- Sin nombres de algoritmos ni métricas. `tests/test_app.py` recorre el texto de cada página y falla si aparece alguno.
- Ninguna cifra de graves de un grupo con menos de 10 siniestros: dice «muy pocos casos». El mapa colorea por cantidad de siniestros y no muestra el % de graves por hexágono.

## Mapa de `3_Donde.py`

El control «Tipo de mapa» elige entre tres vistas; «Ciudad / Toda la región» sigue aparte.

| Opción | Qué dibuja |
|---|---|
| Cuántos siniestros (por defecto) | Hexágonos de 250 m de lado, en grises según la cantidad |
| Más detalle | Hexágonos de 100 m de lado, también por cantidad. Muestra más detalle, pero no ubicaciones exactas |
| Zonas que destacan | Los 250 m en gris y en rojo las 3 zonas que marca el análisis espacial |

Ningún mapa pinta el % de graves por hexágono, en ninguna resolución. `exploracion/hexagonos_100m.csv` lo genera `scripts/exportar_app.py` junto con el de 250 m (2 o más siniestros por celda, un solo período 2020-2024; el de 100 m no lleva `pct_grave` ni `graves`). Si el archivo falta, la página avisa y ofrece solo los otros dos mapas. Como un `hex_id` de 100 m puede coincidir como texto con uno de 250 m, `tests/test_privacidad.py` cruza cada tabla solo con la referencia de su misma resolución.

El visor de puntos exactos no está en la app: es local y aparte (ver `local/README.md`).

## Datos y privacidad

La app solo lee `app/datos_app/`, que genera `scripts/exportar_app.py` desde los resultados ya calculados. No entrena ni carga modelos ni lee `datos/`. `datos_app/` no lleva coordenadas por siniestro ni identificadores, y los hexágonos (de 250 m y de 100 m) tienen 2 o más siniestros.

No se publica ninguna fila por siniestro: todo son tablas agregadas (hay una prueba en `tests/test_privacidad.py` que lo verifica).

## Ejecutar en local

Desde `proyecto/`:

```bash
uv run --no-project --python 3.12 --with-requirements app/requirements.txt python -m streamlit run app/Inicio.py
```

Pruebas (desde `proyecto/`, nunca en la raíz del workspace):

```bash
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m pytest tests -q
```

## Publicarla (opcional)

Se presenta en local. Si el equipo la quiere publicar, Streamlit Community Cloud puede servir `app/Inicio.py` con `app/requirements.txt` y la carpeta `app/datos_app/`; no hace falta nada más.

## Fuentes

CONASET, a partir de registros de Carabineros (OS2). Mapas: © OpenStreetMap contributors (ODbL), fondo © CARTO.
