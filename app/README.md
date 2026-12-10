# Aplicación web (Streamlit)

App pensada para vecinos, conductores y peatones: pocas palabras, gráficos simples y ninguna jerga técnica. Cada página responde una pregunta con los resultados de la clasificación, el clustering y las reglas, y con la comparación con el país. Describe siniestros registrados; no calcula el riesgo de nadie.

## Páginas

| Archivo | Pregunta | Datos que lee (`datos_app/`) |
|---|---|---|
| `Inicio.py` | Cifras generales, qué es «grave», menú de preguntas y límites de la app | `nacional/e05_region.csv` |
| `pages/1_Tipos.py` | ¿Qué tipos de siniestro terminan peor? | `nacional/e05_tipo_grupo.csv`, `e05_zona.csv` |
| `pages/2_Cuando.py` | ¿Cuándo pasan los más graves? | `nacional/e05_franja.csv`, `e05_hora_dia.csv` |
| `pages/3_Donde.py` | ¿Dónde se concentran? Mapa de hexágonos por cantidad de siniestros, zonas destacadas y cuatro «retratos» | `exploracion/hexagonos.csv`, `nacional/e05_hexagonos_arica.csv`, `clustering/perfiles_kmeans.csv` |
| `pages/4_Combinaciones.py` | ¿Qué combinaciones suelen terminar mal? | `reglas/reglas_finales.csv`, `nacional/e05_region.csv` |
| `pages/5_Anticipar.py` | ¿Se puede saber qué siniestros serán graves? | `clasificacion/captura_prueba.csv` |
| `pages/6_Arica_y_Chile.py` | ¿Es Arica distinta del resto de Chile? | `nacional/e05_region.csv`, `e05_descomposicion.csv`, `e05_zona.csv` |

`comun.py` reúne la carga de datos, el formato en español, las barras, el mapa y las notas de cierre.

## Reglas de diseño

- Título en forma de pregunta, una cifra grande por página y una línea de «cómo leerlo» bajo cada gráfico.
- Rojo para «grave» y gris para lo neutro; siempre los mismos iconos.
- Sin nombres de algoritmos ni métricas. `tests/test_app.py` recorre el texto de cada página y falla si aparece alguno.
- Ninguna cifra de graves de un grupo con menos de 10 siniestros: dice «muy pocos casos». El mapa colorea por cantidad de siniestros y no muestra el % de graves por hexágono.

## Datos y privacidad

La app solo lee `app/datos_app/`, que genera `scripts/exportar_app.py` desde los resultados ya calculados. No entrena ni carga modelos ni lee `datos/`. `datos_app/` no lleva coordenadas por siniestro ni identificadores, y los hexágonos de 250 m tienen 2 o más siniestros.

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
