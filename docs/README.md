# Documentación del proyecto

Esta carpeta explica, en lenguaje sencillo, qué hicimos con los datos de siniestros de tránsito en Arica y Parinacota y por qué. El informe y los notebooks tienen la redacción académica. Aquí está el detalle pedagógico.

## Qué hay en cada archivo

| Archivo | Qué contiene | Cuándo leerlo |
|---|---|---|
| [`explicacion.md`](explicacion.md) | Resumen de una o dos páginas: qué estudiamos, de dónde vienen los datos y las decisiones principales. | Primero, para tener la visión general. |
| [`01_fuentes_e_integracion.md`](01_fuentes_e_integracion.md) | Explicación paso a paso de [`01_integracion.ipynb`](../notebooks/01_integracion.ipynb): cómo se unen las tres fuentes. | Segundo. |
| [`02_exploracion.md`](02_exploracion.md) | Explicación paso a paso de [`02_eda.ipynb`](../notebooks/02_eda.ipynb): qué muestran los datos antes de modelar. | Tercero. |
| [`03_preprocesamiento.md`](03_preprocesamiento.md) | Explicación paso a paso de [`03_preprocesamiento.ipynb`](../notebooks/03_preprocesamiento.ipynb): cómo se preparan los datos para cada técnica. | Cuarto. |
| [`04_clasificacion.md`](04_clasificacion.md) | Explicación paso a paso de [`04_clasificacion.ipynb`](../notebooks/04_clasificacion.ipynb): comparación de clasificadores y aporte de cada fuente (RQ1). | Quinto. |
| [`05_clustering.md`](05_clustering.md) | Explicación paso a paso de [`05_clustering.ipynb`](../notebooks/05_clustering.ipynb): tipologías con k-means y zonas de concentración con DBSCAN y HDBSCAN (RQ2). | Sexto. |
| [`06_reglas.md`](06_reglas.md) | Explicación paso a paso de [`06_reglas.ipynb`](../notebooks/06_reglas.ipynb): reglas de asociación hacia los siniestros graves y su repetición entre años (RQ3). | Séptimo. |
| [`07_contexto_nacional.md`](07_contexto_nacional.md) | Explicación de [`07_contexto_nacional.ipynb`](../notebooks/07_contexto_nacional.ipynb): comparación de Arica con el Norte, el Centro-Sur y el país. | Octavo. |
| [`diccionario_datos.md`](diccionario_datos.md) | Definición de cada columna de `base_integrada.csv` y de las tres vistas. | Cuando necesites saber qué significa una columna o para qué se usa. |
| [`glosario.md`](glosario.md) | Definiciones de los términos técnicos que usamos. | Cuando aparezca una palabra que no conozcas. |

## Orden de lectura

1. `explicacion.md` para entender el problema y las decisiones.
2. Los siete documentos de los notebooks, en el orden de los números (01 a 03 para la preparación de los datos y 04 a 07 para las técnicas y el contexto nacional).
3. `glosario.md` como consulta.

Cada documento de notebook sigue el mismo orden de sus celdas. Cada paso se explica en tres partes: qué hicimos, por qué y qué cambiaría si no lo hiciéramos.

## Fuentes de las cifras

Todas las cifras de estos documentos salen de los notebooks ejecutados o del informe. Si un notebook cambia, hay que volver a verificar las cifras que cita este documento.

Las fuentes de datos son CONASET (siniestros, y personas y vehículos, a partir de registros de Carabineros) y © OpenStreetMap contributors (ODbL).

## Dónde buscar los cambios recientes

- Las mejoras que salieron de la revisión externa, y las sugerencias que no se aplicaron, están explicadas en la sección final de [`03_preprocesamiento.md`](03_preprocesamiento.md).
- El seminario del taller 6 usa una copia congelada de las vistas, anterior a esas mejoras. Está explicado en la sección 7 de [`explicacion.md`](explicacion.md).

## Qué no está aquí

- El informe académico: [`../informe/informe.md`](../informe/informe.md).
- La aplicación Streamlit: [`../app/README.md`](../app/README.md).
- Las reglas de trabajo del proyecto: [`../../.claude/skills/proyecto-siniestros/SKILL.md`](../../.claude/skills/proyecto-siniestros/SKILL.md).
- Cómo reproducir todo: [`../README.md`](../README.md).
