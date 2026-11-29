# PROYECTO DE CURSO - MINERÍA DE DATOS
## ORIENTACIONES PARA LA ELABORACIÓN DEL INFORME Y PRODUCTO FINAL

---

## 1. DESCRIPCIÓN GENERAL DEL PROYECTO

El Proyecto de Curso tiene como principal objetivo que los estudiantes desarrollen un proceso de descubrimiento de conocimiento a partir de fuentes de datos reales, aplicando las diferentes etapas del proceso de minería de datos estudiadas durante el semestre. A través de este proyecto, los estudiantes deberán demostrar su capacidad para identificar una problemática, comprender y preparar fuentes de datos, seleccionar y aplicar técnicas de minería de datos, evaluar los resultados obtenidos e interpretar el conocimiento descubierto.

El Proyecto de Curso debe desarrollarse con un enfoque de investigación aplicada, procurando que los resultados obtenidos puedan constituir la base para la elaboración de un artículo científico susceptible de ser presentado en congresos especializados del área de computación, ciencia de datos o inteligencia artificial, o eventualmente en revistas científicas.

En consecuencia, el informe final deberá elaborarse siguiendo la estructura y los criterios de calidad propios de un manuscrito científico.

Los equipos deberán identificar claramente la problemática de investigación, formular preguntas que orienten el estudio, revisar trabajos científicos relacionados, justificar las decisiones metodológicas y desarrollar experimentos que permitan obtener y validar resultados.

Se deberá prestar especial atención a la identificación de la contribución del trabajo, entendida como el conocimiento nuevo que se obtiene a partir del análisis de los datos y que representa un aporte para comprender o abordar la problemática estudiada.

El proyecto de curso debe contribuir en estas dimensiones:

* **Investigación:** Generar conocimiento mediante experimentación científica.
* **Innovación:** Construir aplicaciones interactivas con Streamlit.
* **Impacto Social:** Democratizar el conocimiento y apoyar decisiones informadas.

Asimismo, los resultados deberán ser discutidos considerando investigaciones anteriores, identificando coincidencias, diferencias, limitaciones y posibles implicaciones.

El desarrollo de la aplicación web mediante Streamlit constituirá un componente tecnológico complementario a la investigación. Su propósito será facilitar la exploración, visualización y comunicación de los resultados obtenidos durante el desarrollo del proyecto, permitiendo que usuarios no especializados puedan consultar los resultados y utilizarlos como apoyo para la toma de decisiones. El propósito de esta aplicación será poner el conocimiento descubierto a disposición de potenciales usuarios, especialmente de la ciudadanía, facilitando la consulta y comprensión de los análisis realizados y proporcionando información que contribuya a una toma de decisiones mejor fundamentada.

Finalmente, los proyectos deberán desarrollarse procurando la reproducibilidad de los experimentos, documentando las fuentes de datos, los procedimientos aplicados, las configuraciones de los algoritmos y los recursos necesarios para ejecutar los análisis.

Los trabajos que destaquen por su rigor metodológico, calidad de resultados y contribución científica podrán ser seleccionados para continuar su desarrollo y preparación como artículos científicos, con miras a su eventual presentación en congresos o revistas especializadas.

Lo verdaderamente importante es que cada equipo aprenda a formular una pregunta investigable, diseñar experimentos rigurosos, interpretar críticamente los resultados y defender una contribución.

Por tanto, el proyecto tendrá dos componentes fundamentales:

1. **Un informe con la estructura de un artículo científico**, donde se documente el problema de investigación, la metodología, los experimentos, los resultados y las contribuciones.
2. **Una aplicación web en Streamlit**, que materialice los resultados obtenidos y permita a terceros explorar el conocimiento descubierto. La idea es que permita a los usuarios consultar y explorar los resultados obtenidos, mediante visualizaciones, indicadores, filtros y explicaciones comprensibles.

La aplicación sería un artefacto tecnológico que complementa la investigación, pero no reemplaza la contribución científica.

Hay una diferencia fundamental que conviene transmitir:
* Un proyecto académico puede demostrar que se aplicó correctamente un algoritmo a un conjunto de datos.
* Un trabajo científico debe demostrar qué conocimiento nuevo se obtuvo, qué pregunta de investigación se respondió, cómo se validaron los resultados y cuál es el aporte del trabajo respecto al conocimiento existente.

Por tanto, no basta con aplicar Random Forest, K-Means, Apriori o cualquier otro algoritmo y presentar sus resultados. Es necesario formular una pregunta de investigación que justifique su aplicación.

---

## 2. ASPECTOS GENERALES A CONSIDERAR EN EL DESARROLLO DEL PROYECTO

Durante el desarrollo del proyecto se deberán considerar los siguientes aspectos:

1. **Contextualización de la problemática:** describir el contexto en el que se desarrolla el problema, su relevancia y la necesidad de obtener conocimiento a partir de los datos disponibles.
2. **Formulación de Preguntas de Investigación:** Cada equipo debe formular al menos una Pregunta de Investigación. Por ejemplo, para el proyecto *Análisis de factores asociados al abandono académico universitario*:
   * **RQ1:** ¿Qué características de los estudiantes presentan mayor asociación con el abandono académico?
   * **RQ2:** ¿Qué capacidad predictiva presentan diferentes algoritmos de clasificación para identificar estudiantes en riesgo de abandono?
   * **RQ3:** ¿Qué patrones pueden identificarse mediante técnicas de clustering en los perfiles de estudiantes?  
   Las preguntas deben ser respondibles utilizando los datos disponibles y las técnicas seleccionadas. Esto permitirá que el trabajo tenga un hilo conductor científico.
3. **Descripción de las fuentes de datos:** identificar el origen de los datos, sus formatos, atributos, tipos de datos, cantidad de registros y demás características relevantes.
4. **Definición de objetivos:** establecer un único objetivo general y los objetivos específicos necesarios para orientar el desarrollo del proyecto.
5. **Definición del alcance:** establecer los límites de la investigación y los resultados que se espera alcanzar.
6. **Resultados esperados:** identificar el tipo de conocimiento que se pretende descubrir y las técnicas de minería de datos que se considera aplicar.
7. **Revisión del estado del arte:** Realizar una revisión bibliográfica que permita identificar:
   * Qué investigaciones se han realizado sobre la problemática.
   * Qué fuentes de datos han utilizado otros investigadores.
   * Qué técnicas de minería de datos se han aplicado.
   * Qué resultados han obtenido.
   * Qué limitaciones presentan los trabajos existentes.
   * Qué aspecto todavía no ha sido suficientemente estudiado.  
   La idea es que puedan identificar un vacío o una oportunidad de investigación. Una contribución científica puede consistir en una nueva aplicación de técnicas conocidas a un contexto poco estudiado, una comparación experimental rigurosa o el descubrimiento de patrones relevantes en un dominio específico.
8. **Desarrollo de las etapas del proceso de minería de datos:** describir las actividades realizadas en cada etapa, justificando las decisiones adoptadas y presentando las evidencias y resultados correspondientes. Se debe documentar no solamente qué algoritmo utilizaron, sino también cómo realizaron los experimentos.
   * **En clasificación:**
     * Estrategia de particionamiento de los datos.
     * Proporción de entrenamiento, validación y prueba.
     * Validación cruzada, cuando corresponda.
     * Configuración de hiperparámetros.
     * Métricas seleccionadas y justificación.
     * Comparación entre modelos.
     * Análisis de errores.
     * Control de fuga de información (*data leakage*).
   * **En clustering:**
     * Justificación de los atributos seleccionados.
     * Selección del número de grupos o parámetros.
     * Métricas de evaluación interna.
     * Caracterización e interpretación de los grupos.
     * Análisis de estabilidad, cuando corresponda.
   * **En reglas de asociación:**
     * Justificación de los umbrales de soporte, confianza y lift.
     * Cantidad de reglas generadas.
     * Estrategia de selección de reglas relevantes.
     * Interpretación contextual de los patrones.  
   La exigencia debe depender del tipo de problema y de la técnica utilizada.
9. **Implementación de la aplicación web:** desarrollar una aplicación utilizando Streamlit, que permita consultar y explorar los resultados obtenidos mediante una interfaz amigable e intuitiva.
10. **Interpretación de resultados:** explicar el significado de los patrones, relaciones, modelos o comportamientos identificados, relacionándolos con la problemática estudiada.
11. **Conclusiones y recomendaciones:** establecer los principales aportes del proyecto, las limitaciones encontradas y las posibles aplicaciones del conocimiento descubierto.

Es importante destacar que todas las decisiones adoptadas durante el desarrollo del proyecto deberán estar debidamente justificadas. No será suficiente con describir las técnicas o algoritmos utilizados; se deberá explicar por qué fueron seleccionados, cómo se aplicaron y qué resultados se obtuvieron.

Por ejemplo, si se aplican tres técnicas de minería de datos diferentes y cada una requiere un tratamiento particular de los datos, se deberán documentar los procesos de preprocesamiento correspondientes, justificando las decisiones adoptadas y presentando los resultados obtenidos.

---

## 3. INFORME FINAL DEL PROYECTO

El informe final deberá documentar integralmente el trabajo realizado durante el proyecto. Deberá describir las diferentes etapas desarrolladas, las decisiones metodológicas adoptadas, las técnicas de minería de datos aplicadas y los resultados obtenidos. Se deberá mantener coherencia entre la problemática identificada, los objetivos planteados, las técnicas seleccionadas, los resultados obtenidos y las funcionalidades implementadas en la aplicación web.

Como se tiene pensado presentar los trabajos resultantes como artículos científicos a congresos o revistas de la especialidad, se les recomienda seguir la siguiente estructura para presentar el informe final:

| Sección | Contenido |
| :--- | :--- |
| **Título** | Representativo del problema y la contribución. |
| **Resumen** | Problema, objetivo, metodología, resultados principales y contribución. |
| **Palabras clave** | Entre 4 y 6 términos. |
| **1. Introducción** | Contexto, problema, motivación, preguntas de investigación y contribuciones. |
| **2. Trabajos relacionados** | Estado del arte y brecha de investigación. |
| **3. Materiales y métodos** | Fuentes de datos, preparación, metodología, técnicas y diseño experimental. En un artículo científico, otro investigador debería poder comprender y reproducir los experimentos. |
| **4. Resultados** | Resultados cuantitativos y cualitativos de los experimentos. |
| **5. Discusión** | Interpretación, comparación con trabajos anteriores e implicaciones. |
| **6. Aplicación web** | Arquitectura, módulos y funcionalidades de la solución Streamlit. |
| **7. Limitaciones** | Restricciones de los datos, metodología y generalización. |
| **8. Conclusiones y trabajo futuro** | Contribuciones, respuestas a las preguntas de investigación y nuevas líneas. |
| **Referencias** | Bibliografía científica. |

### Qué debería presentarse en cada sección:

#### 3.1. Resumen y palabras clave
El resumen debe redactarse una vez finalizado el trabajo. Debe contener:
* Contexto y problemática.
* Objetivo principal.
* Fuentes de datos utilizadas.
* Metodología y técnicas aplicadas.
* Principales resultados cuantitativos.
* Contribución y relevancia del trabajo.

Se recomienda entre 150 y 250 palabras, en un único párrafo, y entre 4 y 6 palabras clave. Es importante que incluya resultados reales, no solamente lo que se pretende realizar. Se recomienda un resumen autocontenido y que destaque los hallazgos y la singularidad del trabajo.

#### 3.2. Introducción
La introducción debería seguir una estructura argumentativa:
1. Contextualización general del problema.
2. Importancia y relevancia de la problemática.
3. Antecedentes científicos que permiten comprender el problema.
4. Identificación de una brecha o necesidad de investigación.
5. Preguntas de investigación.
6. Objetivo del trabajo.
7. Principales contribuciones. Redactar un párrafo final donde queden explícitas las contribuciones del trabajo.

*Ejemplo:*
> "Las principales contribuciones de este trabajo son: (i) una caracterización exploratoria de los patrones presentes en los datos de [...] en el contexto de [...]; (ii) una evaluación comparativa de diferentes técnicas de clasificación para [...]; y (iii) el desarrollo de una aplicación web interactiva que facilita la consulta y visualización del conocimiento descubierto."

Este ejemplo ilustrativo deberá adaptarse a la contribución real de cada equipo.

#### 3.3. Trabajos relacionados
Esta sección no debe ser una recopilación de definiciones de algoritmos. Los estudiantes deben comparar investigaciones relacionadas con su problema. Incorporar referencias científicas recientes (al menos 10 referencias bibliográficas, priorizando artículos publicados en congresos y revistas del área, preferentemente de los últimos cinco años). Incorporar trabajos clásicos cuando sean relevantes para fundamentar las técnicas o algoritmos utilizados.

La sección debe finalizar explicando qué diferencia el trabajo de los estudiantes respecto de las investigaciones existentes.

#### 3.4. Materiales y métodos
Esta sección debe ser una de las más rigurosas. Dividirla en los siguientes apartados:

* **3.4.1. Descripción de las fuentes de datos:** Procedencia, período de recopilación, cantidad de registros, número de atributos, descripción de variables, licencia y restricciones de utilización.
* **3.4.2. Metodología de trabajo:** Identificar la metodología utilizada (por ejemplo, KDD o CRISP-DM), justificando su elección y describiendo cómo se adaptó al proyecto.
* **3.4.3. Preprocesamiento de los datos:** Describir las transformaciones, decisiones y justificaciones.
* **3.4.4. Técnicas y algoritmos aplicados:** Explicar las técnicas utilizadas, sus configuraciones y los parámetros relevantes.
* **3.4.5. Diseño experimental:** Describir cómo se evaluaron las técnicas y cómo se garantizaron condiciones adecuadas de comparación.
* **3.4.6. Herramientas y entorno de desarrollo:** Indicar bibliotecas, versiones, lenguajes, recursos computacionales y herramientas utilizadas. Si comparan algoritmos, deben intentar que la comparación sea metodológicamente justa (por ejemplo, utilizar los mismos conjuntos de prueba y criterios de evaluación cuando corresponda).

#### 3.5. Resultados
Los resultados deben estar organizados de acuerdo con las preguntas de investigación. No se recomienda presentar una sucesión de capturas de pantalla de Python o Google Colab. Deberán incluir tablas, gráficos y métricas que permitan evaluar los resultados.

Por ejemplo:
* Comparación de algoritmos.
* Matrices de confusión.
* Curvas ROC y Precision-Recall, cuando correspondan.
* Métricas de clustering.
* Caracterización de grupos.
* Reglas de asociación relevantes.
* Distribución y comportamiento de anomalías.
* Resultados de experimentos con diferentes configuraciones.

Cada resultado deberá estar relacionado con una pregunta de investigación y acompañado de una explicación objetiva.

#### 3.6. Discusión
Esta sección debe ser especialmente valorada. Deben explicar qué significan los resultados, cómo se relacionan con investigaciones anteriores y cuál es su relevancia.

Pueden guiarse por las siguientes preguntas:
* ¿Cómo se interpretan los resultados obtenidos?
* ¿Son coherentes con los resultados de investigaciones anteriores?
* ¿Qué resultados fueron inesperados?
* ¿Qué aportes representan?
* ¿Qué limitaciones afectan su interpretación?
* ¿En qué contextos podrían utilizarse los resultados?
* ¿Qué hemos aprendido sobre la problemática que no conocíamos antes de realizar este estudio? (Esta pregunta les ayudará a centrar la discusión en el conocimiento descubierto y no en el funcionamiento de los algoritmos).

#### 3.7. Aplicación web desarrollada
El artículo no debería explicar detalladamente cada línea de código. Debería presentar la arquitectura conceptual de la solución, sus funcionalidades y su relación con los resultados científicos.

Presentar:
* Arquitectura general de la aplicación.
* Descripción de los módulos.
* Tecnologías y bibliotecas utilizadas.
* Integración de los resultados de minería de datos.
* Ejemplos de visualizaciones relevantes.
* Mecanismos de interacción.
* Enlace de acceso a la aplicación, cuando esté publicada.

Si no realizan esta evaluación, podrán afirmar que la aplicación fue diseñada para facilitar la exploración y comprensión de los resultados, pero no que demostraron una mejora efectiva en la toma de decisiones.

#### 3.8. Limitaciones y amenazas a la validez
Discutir las limitaciones relacionadas con:
* Limitaciones de las fuentes de datos (sesgos potenciales, tamaño y representatividad, calidad de las fuentes).
* Los supuestos de los algoritmos y la sensibilidad a los parámetros.
* Validez de las métricas utilizadas.
* La posibilidad de generalizar los resultados.
* Los sesgos que puedan afectar las conclusiones.

#### 3.9. Conclusiones y trabajo futuro
Las conclusiones deberán responder explícitamente las preguntas de investigación. También deben sintetizar las contribuciones científicas y tecnológicas, reconocer las limitaciones y proponer líneas concretas de trabajo futuro.

#### 3.10. Referencias y anexos
Incluir las referencias bibliográficas y las fuentes de datos utilizadas, además de los anexos que permitan complementar la documentación del proyecto.

**Reproducibilidad del trabajo:** Cada equipo debe entregar:
* Código fuente de los experimentos.
* Código fuente de Streamlit.
* Datos originales y procesados, cuando las condiciones de uso lo permitan.
* Configuraciones y parámetros de los algoritmos.
* Versiones de las bibliotecas utilizadas.
* Instrucciones para reproducir los experimentos.
* Modelos entrenados, cuando corresponda.

Se recomienda utilizar un repositorio GitHub por equipo. La reproducibilidad es un aspecto clave que se considera en los procesos de evaluación de artefactos científicos en congresos y revistas.

---

## 4. PRODUCTO FINAL: APLICACIÓN WEB DESARROLLADA CON STREAMLIT

Como parte fundamental del Proyecto de Curso, cada equipo deberá desarrollar una aplicación web utilizando Streamlit, que permita poner a disposición de los usuarios los análisis y resultados obtenidos durante el desarrollo del proyecto.

La aplicación deberá estar orientada a usuarios que no necesariamente posean conocimientos especializados en minería de datos. Por tanto, deberá priorizar la facilidad de uso, la claridad de las visualizaciones y la interpretación de los resultados.

La aplicación no deberá limitarse a presentar gráficos o métricas de los algoritmos. Deberá proporcionar información que permita comprender qué se analizó, qué resultados se obtuvieron y qué conocimiento puede extraerse de ellos.

### 4.1. Estructura mínima de la aplicación

La aplicación deberá organizarse en módulos o secciones independientes, de acuerdo con las características del proyecto. Como mínimo, deberá contemplar los siguientes módulos:

* **Módulo 1. Presentación del proyecto:** Deberá proporcionar información general sobre el proyecto, incluyendo: nombre y descripción, problemática que se pretende abordar, objetivos del análisis, fuentes de datos utilizadas y su procedencia, y principales preguntas que se pretende responder.
* **Módulo 2. Análisis exploratorio de los datos:** Deberá permitir explorar las características de las fuentes de datos utilizadas antes de aplicar las técnicas de minería de datos. Se espera incorporar: estadísticas descriptivas, distribución de los atributos, visualizaciones de las variables más relevantes, relaciones y correlaciones, distribución de las clases, identificación de valores nulos y problemas de calidad, e interacción mediante filtros.
* **Módulos 3 en adelante. Aplicación de técnicas de minería de datos:** Se deberá implementar un módulo independiente para cada técnica o enfoque de minería de datos aplicado (por ejemplo, clasificación, clustering, reglas de asociación). Cada módulo deberá presentar: descripción de la técnica y propósito, resultados obtenidos, visualizaciones de los patrones/modelos, métricas de evaluación, interpretación contextual de resultados y filtros interactivos.
* **Módulo final. Conclusiones y recomendaciones:** Deberá presentar una síntesis de los principales hallazgos del proyecto, destacando el conocimiento descubierto, su utilidad para comprender la problemática, posibles decisiones o acciones a fundamentar y las principales limitaciones de los análisis realizados.

### 4.2. Consideraciones de diseño y usabilidad

La aplicación deberá cumplir con las siguientes características:
* Interfaz intuitiva y amigable.
* Organización clara de los módulos y funcionalidades.
* Visualizaciones apropiadas para el tipo de información presentada.
* Títulos, etiquetas y descripciones comprensibles.
* Uso de filtros y elementos interactivos cuando aporten valor al análisis.
* Explicaciones que faciliten la interpretación de los resultados por usuarios no especializados.
* Identificación de las fuentes de datos utilizadas.
* Presentación de las limitaciones relevantes de los resultados.

---

## 5. ENTREGA PARCIAL DEL PROYECTO

Como parte del proceso de retroalimentación, se pretende que en una primera entrega parcial del proyecto se presente un informe y presentación donde se tengan en cuenta los elementos de la **Sección 2 (Aspectos generales a considerar en el desarrollo del proyecto, puntos 1 al 6)**. Además, deben presentar toda la etapa de preprocesamiento realizada a la(s) fuentes de datos y la justificación de cada decisión tomada.

---

## 6. ENTREGA FINAL DEL PROYECTO

Cada equipo deberá entregar los siguientes elementos:

### 6.1. Informe final
Documento que describa integralmente el desarrollo del proyecto, siguiendo la estructura establecida en estas orientaciones.

### 6.2. Aplicación web desarrollada en Streamlit
Se deberá entregar la aplicación funcional, junto con el código fuente necesario para su ejecución. Cuando sea posible, se deberá proporcionar un enlace de acceso a la aplicación publicada en un servicio de alojamiento web.

#### Diagrama de arquitectura general recomendada (Streamlit):

```
+-----------------------------------------------------------------------+
|        Aplicación de análisis y descubrimiento de conocimiento        |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
|                                Inicio                                 |
|            Contexto, problemática, objetivos y fuentes de datos       |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
|                    Análisis exploratorio de datos                     |
|           Estadísticas, distribuciones, calidad y relaciones          |
+-----------------------------------------------------------------------+
                                   |
       +---------------------------+---------------------------+
       |                                                       |
       v                                                       v
+-----------------------------+         +------------------------------+
|          Técnica 1          |         |          Técnica 2           |
|  Clasificación, por ejemplo |         |    Clustering, por ejemplo   |
| Resultados e interpretación |         |  Resultados e interpretación |
+-----------------------------+         +------------------------------+
       |                                                       |
       v                                                       v
+-----------------------------+         +------------------------------+
|          Técnica 3          |         |        Otras técnicas        |
|    Reglas de asociación     |         |     Según cada proyecto      |
| Resultados e interpretación |         |  Resultados e interpretación |
+-----------------------------+         +------------------------------+
       |                                                       |
       +---------------------------+---------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
|               Conclusiones y conocimiento descubierto                 |
|             Hallazgos, recomendaciones y limitaciones                 |
+-----------------------------------------------------------------------+
```

### 6.3. Archivos del proyecto
Se deberán adjuntar los archivos necesarios para reproducir y ejecutar el proyecto:
* Fuentes de datos originales o enlaces de acceso.
* Fuentes de datos resultantes del preprocesamiento.
* Código fuente de los análisis y algoritmos implementados.
* Código fuente de la aplicación Streamlit.
* Modelos entrenados y archivos auxiliares, cuando corresponda.
* Archivo `requirements.txt` con las bibliotecas necesarias.
* Instrucciones para instalar y ejecutar la aplicación.

Los equipos deberán respetar las condiciones de uso y las licencias de las fuentes de datos utilizadas. Cuando los datos no puedan distribuirse por restricciones de acceso o privacidad, deberán proporcionar las instrucciones o mecanismos autorizados para acceder a ellos.

---

## 7. EXPOSICIÓN Y PRESENTACIÓN FINAL

Cada equipo deberá realizar una exposición final del proyecto en la fecha establecida en la intranet de la asignatura. Durante la presentación se deberá explicar brevemente la problemática abordada, las fuentes de datos utilizadas, las etapas del proceso de minería de datos, las técnicas aplicadas y los principales resultados obtenidos.

Asimismo, será obligatorio realizar una demostración funcional de la aplicación web desarrollada en Streamlit, mostrando sus diferentes módulos y explicando cómo un usuario puede explorar los datos y consultar los resultados de los análisis.

La presentación deberá poner especial énfasis en el conocimiento descubierto, su interpretación y su utilidad para comprender la problemática y apoyar la toma de decisiones.

Se valorará tanto el dominio de los aspectos técnicos del proyecto como la capacidad de comunicar los resultados de manera clara y comprensible.

La fecha de entrega del informe, los archivos del proyecto y la exposición final se encuentra definida en la intranet de la asignatura.