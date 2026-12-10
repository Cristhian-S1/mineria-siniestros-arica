# Explicación del proyecto: resumen

Este resumen cuenta qué estudiamos, de dónde vienen los datos y qué decisiones tomamos hasta ahora, con su motivo. Para el detalle paso a paso, ver [`README.md`](README.md) de esta carpeta.

## 1. ¿Qué estamos estudiando?

Los choques de tránsito en Arica y Parinacota entre 2020 y 2024. Queremos saber qué se asocia con que un choque sea **grave**: alguien muere o queda herido de gravedad.

"Se asocia" no es "causa". Solo buscamos patrones.

Las preguntas de investigación, aprobadas por el equipo el 16-11-2026, son:

1. **RQ1:** ¿Qué atributos del siniestro, del conductor y de la vía se asocian a que un siniestro sea grave, y cuánto mejora la clasificación al sumar la información del parte policial, del conductor y de OSM?
2. **RQ2:** ¿Qué tipologías de siniestros existen en Arica y Parinacota, dónde se concentran y cómo se distribuye la gravedad en cada una?
3. **RQ3:** ¿Qué combinaciones de condiciones (tipo, causa, horario, zona, vía y conductor) se asocian con que un siniestro sea grave, y cuáles de ellas se repiten en los distintos años del período 2020-2024?

El 28-11-2026 el equipo quitó «con validación temporal» de RQ1. La validación es ahora una partición estratificada 80/20 por año y gravedad, con validación cruzada de 5 pliegues dentro del entrenamiento y una comprobación temporal aparte (entrenar con 2020-2023 y probar con 2024).

## 2. Las tres fuentes y cómo se unen

| Fuente | Qué trae | Una fila es... |
|---|---|---|
| **CONASET, siniestros** | Qué pasó, cuándo, dónde, tipo y causa del choque, y cuántas víctimas hubo | un siniestro |
| **CONASET, personas y vehículos** | Quién iba involucrado: rol (conductor, pasajero, peatón), sexo, edad, tipo de vehículo | una persona o vehículo |
| **OpenStreetMap (OSM)** | Mapa libre de las calles, con colegios y centros de salud | una calle o un punto |

Los datos de CONASET vienen de los partes de Carabineros. OSM es un mapa que cualquiera puede editar.

- Siniestros y personas se unen con una **llave**: columnas que indican qué filas van juntas (`AÑO + ID`).
- OSM no tiene llave común con los siniestros. Por eso lo unimos por **cercanía**: a cada siniestro le buscamos la calle más cercana.

## 3. El camino de los datos, en tres notebooks

Los notebooks se ejecutan en orden. Cada uno usa lo que dejó el anterior.

1. **[`01_integracion`](../notebooks/01_integracion.ipynb).** Une las tres fuentes, crea la variable `grave` y documenta cada columna. Deja `base_integrada.csv`, con 6.129 siniestros de 2020 a 2024 y 40 columnas. Explicación: [`01_fuentes_e_integracion.md`](01_fuentes_e_integracion.md).
2. **[`02_eda`](../notebooks/02_eda.ipynb).** Cuenta, grafica y revisa huecos. No entrena nada. Deja 9 figuras en `informe/figuras/` y la tabla `resumen_eda.csv`. Explicación: [`02_exploracion.md`](02_exploracion.md).
3. **[`03_preprocesamiento`](../notebooks/03_preprocesamiento.ipynb).** Prepara los datos para cada técnica y quita lo que no puede entrar a un modelo. Deja tres tablas: una para clasificar, una para agrupar y una para buscar reglas. Explicación: [`03_preprocesamiento.md`](03_preprocesamiento.md).

Todavía no hay modelos. Eso empieza en la etapa 2.

### La metodología: CRISP-DM

El proyecto sigue CRISP-DM, un modelo de proceso con seis fases: entender el problema, entender los datos, prepararlos, modelar, evaluar y desplegar. Esta fase 1 cubre las tres primeras. Los tres notebooks son la comprensión y la preparación de los datos; el capítulo II del informe (contexto, preguntas y objetivos) es la comprensión del problema.

Antes el informe usaba KDD (Fayyad et al., 1996). Lo cambiamos por CRISP-DM por cuatro motivos:

- **Empieza por el problema.** KDD parte de seleccionar los datos; CRISP-DM tiene una fase para entender el problema, que es donde van las preguntas de investigación.
- **Separa evaluar de modelar.** Eso calza con nuestra forma de evaluar: elegir todo con 2023 y medir una sola vez en 2024.
- **Termina en el despliegue.** La guía de CRISP-DM dice que el despliegue puede ser un simple informe o una herramienta de uso continuo. El nuestro es la aplicación Streamlit para la ciudadanía. KDD termina en la interpretación y no habla de entregar los resultados.
- **Es el más usado.** Una revisión de 2021 (Schröer et al.) lo llama el estándar de hecho en minería de datos, en cualquier sector.

CRISP-DM permite volver atrás, y eso nos pasó: algunos cortes y descartes del preprocesamiento salieron de lo que vimos en la exploración. La Tabla 3 del informe muestra qué parte del proyecto cubre cada fase.

## 4. Decisiones principales y su porqué

**Región y período**
- **Decidimos** estudiar solo Arica y Parinacota, porque es la región que elegimos y tiene poca investigación. El archivo nacional se usa solo para comparar.
- **Decidimos** usar 2020-2024 como período principal, porque en esos años cada siniestro tiene personas registradas.
- **Decidimos** guardar 2025 aparte, sin borrarlo, porque no tiene personas y usa otro rango de `ID`.

**Unidad de análisis y personas**
- **Decidimos** que cada fila sea un siniestro, porque lo que queremos explicar es si el choque fue grave.
- **Decidimos** usar solo al conductor, porque los ilesos casi no se registran. Si contáramos pasajeros, el dato ya diría el resultado.
- **Decidimos** elegir un solo conductor por siniestro con una regla fija (el de menor `ObjectId`), porque 3.850 de los 6.067 siniestros con conductor en la base (63,5 %) tienen dos o más conductores. La regla es arbitraria: no significa que ese conductor sea el culpable. Por eso la simetría vehicular mira a todos los conductores.

**Variable objetivo y fuga de información**
- **Decidimos** que `grave = 1` si hay fallecidos o lesionados graves, porque necesitamos una definición clara de lo que queremos predecir. Con ella, el 11,76 % de los siniestros (721 de 6.129) son graves.
- **Decidimos** dejar fuera de los predictores los conteos de víctimas y las lesiones de cada persona, porque usarlos sería hacer trampa. Es como predecir si un alumno aprobará el curso usando su nota final.

**Partición en el tiempo**
- **Decidimos** separar por años, no al azar, porque el modelo se usará para predecir el futuro.
- **Decidimos** separar al azar el 20 % de los siniestros como prueba, cuidando que cada año y la proporción de graves queden iguales en ambas partes. La prueba es un examen que el modelo no vio antes, y la validación se hace con validación cruzada dentro del 80 % restante. Antes separábamos por años (2020-2022, 2023 y 2024), pero así `periodo_covid` no se podía evaluar y la proporción de graves cambiaba entre partes. Para ver si los resultados se sostienen en el tiempo, la etapa 2 también entrena con 2020-2023 y prueba con 2024.

**Calles, distancias y tipo de siniestro**
- **Decidimos** dejar "desconocido" cuando OSM no tiene un dato, en vez de rellenarlo, porque una calle sin la etiqueta de iluminación no es una calle sin luz. Por ejemplo, en el 65,9 % de los siniestros falta el dato de iluminación.
- **Decidimos** agrupar las distancias en rangos, porque las distancias tienen una cola muy larga y las reglas de asociación necesitan categorías. Para colegios usamos menos de 100 m, 100-300 m y más de 300 m. Para centros de salud usamos cortes propios (500 m, 1,5 km y 5 km), porque con los del colegio el 82,8 % de los siniestros caía en el tramo más lejano y la variable no separaba nada.
- **Decidimos** marcar tipo, causa y ubicación como variables "del parte", porque se anotan después del choque y podrían depender de si hubo víctimas. La etapa 2 compara modelos con y sin ellas.

**Vehículos y simetría vehicular**
- **Decidimos** agrupar los vehículos del conductor en cinco familias (liviano, pesado, dos ruedas, fuga u otro y sin conductor), en lugar de un corte por frecuencia del 1 %. Un corte así mezclaba vehículos de perfil opuesto. Con conductor en dos ruedas, el 28,2 % de los siniestros es grave; con conductor liviano, el 10,7 %.
- **Decidimos** medir la simetría vehicular con todos los conductores del siniestro, porque el conductor principal no muestra si había otro vehículo. Los siniestros con un vehículo vulnerable entre varios conductores tienen 26,5 % de graves; los de solo livianos, 5,3 %.
- **Decidimos** no crear una clase para la fuga dentro de la simetría, porque en el entrenamiento solo hay 8 siniestros de ese tipo.

**Vistas para cada técnica**
- **Decidimos** quitar de la vista de clasificación las columnas que repetían información (`atropello` y las distancias en tramos), porque duplicaban el tipo de siniestro y las distancias en metros.
- **Decidimos** ajustar el escalado del clustering solo con el entrenamiento, para medir la estabilidad de los grupos en la prueba. Las coordenadas salen de k-means: en metros (UTM) para DBSCAN, y en grados solo para los mapas.
- **Decidimos** dividir el seno y el coseno de la hora por raíz de 2, para que la hora pese lo mismo que una variable de distancia.
- **Decidimos** agregar `motocicleta=1` y `bicicleta=1` a las reglas solo cuando valen 1. Un ítem `=0` estaría en casi todos los siniestros y no aportaría nada.
- **Decidimos** no aplicar cuatro sugerencias de la revisión externa: una clase para vías sin clasificar, recuperar la iluminación de OSM, tratar los empates en las esquinas y una clase para la fuga en la simetría. El motivo está en la sección final de [`03_preprocesamiento`](03_preprocesamiento.md).

**Comparación con el país y desbalance**
- **Decidimos** mostrar el país solo como comparación. Arica queda sobre el país todos los años (11,76 % frente a 10,02 % en 2020-2024), pero eso puede deberse a cómo se registra, no a que Arica sea más peligrosa.
- **Decidimos** no corregir todavía la proporción de graves, solo planificarla. Por cada grave hay unos 7 no graves. Un modelo que diga siempre "no grave" acierta casi el 90 % y no sirve. En la etapa 2 probaremos pesos de clase y SMOTE, pero solo con el entrenamiento.

**Fuentes y datos personales**
- **Decidimos** dejar fuera las fuentes de datos.gob de feriados, colegios y urgencias, porque OSM ya trae colegios y centros de salud.
- **Decidimos** no guardar la calle ni la dirección exacta, porque no aportan al análisis y no queremos publicar direcciones.

## 5. Qué encontramos: respuestas a las preguntas

El detalle está en [`04_clasificacion.md`](04_clasificacion.md), [`05_clustering.md`](05_clustering.md), [`06_reglas.md`](06_reglas.md) y [`07_contexto_nacional.md`](07_contexto_nacional.md). El informe final está en [`informe/informe.md`](../informe/informe.md); la copia del informe de la entrega parcial quedó en `entregable_fase1/informe_fase1.docx`.

- **RQ1.** Lo que más se asocia a que un siniestro sea grave es el tipo (atropello y volcadura), que participe una motocicleta, la causa (imprudencia del peatón, velocidad, alcohol) y la hora. El parte policial es la fuente que más aporta: con él la PR-AUC sube de 0,17 a 0,38. El conductor ayuda solo si falta el parte, y OSM casi no suma. El mejor modelo (HGB) encuentra 69 de los 144 graves de la prueba con una precisión de 0,37. Sirve para describir, no para anticipar, porque el parte se escribe después del choque.
- **RQ2.** Hay un grupo rural (volcaduras en vías troncales) con 18,1 % de graves y tres grupos urbanos con 9 % a 12 %, que casi no se diferencian. La ciudad de Arica es una sola gran zona de concentración, y los siniestros aislados del campo tienen el doble de graves. Las celdas con más siniestros tienden a tener menos graves.
- **RQ3.** Quedaron 186 reglas que terminan en grave y se repiten casi todos los años. De las 15 finales, 12 hablan de atropellos o de la imprudencia del peatón (de noche, de madrugada, en fin de semana) y 3 de motocicletas.
- **Contexto nacional.** Arica tiene más graves que el resto del país (11,76 % frente a 9,99 %), pero la diferencia está solo en la zona urbana, y cerca de la mitad se explica porque Arica tiene más atropellos. En todos los ámbitos los atropellos y las volcaduras son los tipos más graves, el choque el menos grave, y la zona rural tiene más graves que la urbana.

La aplicación se presenta en local (`streamlit run app/Inicio.py`); publicarla en Streamlit Community Cloud es opcional.

## 6. ¿Dónde está cada cosa?

- Documentación detallada: [`README.md`](README.md) · [`01_fuentes_e_integracion.md`](01_fuentes_e_integracion.md) · [`02_exploracion.md`](02_exploracion.md) · [`03_preprocesamiento.md`](03_preprocesamiento.md) · [`diccionario_datos.md`](diccionario_datos.md) · [`glosario.md`](glosario.md)
- Reglas del proyecto: [`SKILL.md`](../../.claude/skills/proyecto-siniestros/SKILL.md)
- Cómo reproducir todo: [`README.md`](../README.md)
- Notebooks, en orden: [`01_integracion`](../notebooks/01_integracion.ipynb) · [`02_eda`](../notebooks/02_eda.ipynb) · [`03_preprocesamiento`](../notebooks/03_preprocesamiento.ipynb)
- Datos crudos (no se editan): [`datos/crudos/`](../datos/crudos/)
- Datos procesados: [`base_integrada.csv`](../datos/procesados/base_integrada.csv), [`extra_2025_siniestros.csv`](../datos/procesados/extra_2025_siniestros.csv), [`vista_clasificacion.csv`](../datos/procesados/vista_clasificacion.csv), [`vista_clustering.csv`](../datos/procesados/vista_clustering.csv), [`transacciones_reglas.csv`](../datos/procesados/transacciones_reglas.csv)
- Diccionario de datos (columnas de la base y de las vistas): [`diccionario_datos.md`](diccionario_datos.md)
- Figuras del EDA: [`informe/figuras/`](../informe/figuras/)
- Scripts de descarga: [`descargar_siniestros.py`](../scripts/descargar_siniestros.py), [`descargar_osm.py`](../scripts/descargar_osm.py)
- Enunciado del curso: [`proyecto_de_curso_miner_a_de_datos.md`](../proyecto_de_curso_miner_a_de_datos.md)
- Referencia técnica de los datos: [`comparacion_datasets_conaset.docx`](../referencias/comparacion_datasets_conaset.docx)

## 7. Copia congelada para el seminario

El seminario (ex taller 6, [`seminario/`](../../seminario/)) no lee `proyecto/datos/procesados/`. Usa una copia congelada de las cuatro vistas (clasificación, agrupamiento, reglas y diccionario), en [`seminario/datos_congelados/`](../../seminario/datos_congelados/). Esa copia se tomó el 16-11-2026, antes de las mejoras del preprocesamiento.

Por eso las cifras del seminario corresponden a la versión anterior: por ejemplo, 72 ítems distintos en las reglas, en lugar de los 77 de este documento. La copia no se actualiza sola. Si el seminario debe usar la versión nueva, hay que decidirlo y registrarlo, y no basta con regenerar las vistas.
