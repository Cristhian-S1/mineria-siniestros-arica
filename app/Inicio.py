"""Punto de entrada de la aplicación: navegación y página de inicio.

Ejecutar desde ``proyecto/``:
    streamlit run app/Inicio.py
"""

import sys
from pathlib import Path

import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402


def pagina_inicio() -> None:
    comun.barra_lateral()
    siniestros = comun.cargar_siniestros()
    nacional = comun.cargar_csv("contexto/comparacion_nacional.csv")

    total = len(siniestros)
    graves = int(siniestros["grave"].sum())
    pct_graves = 100.0 * graves / total
    por_zona = comun.tasa_graves(siniestros, "zona").set_index("zona")
    pais = nacional[
        (nacional["dimension"] == "total")
        & (nacional["ambito"] == "País")
        & (nacional["anio"] == "2020-2024")
    ].iloc[0]
    anios = sorted(siniestros["anio"].unique())

    st.title("Siniestros de tránsito en Arica y Parinacota")
    st.markdown(
        f"**Qué condiciones se asocian a los siniestros graves, "
        f"{anios[0]}-{anios[-1]}.** Proyecto del curso de Minería de Datos "
        f"({comun.AUTORES})."
    )

    columnas = st.columns(3)
    columnas[0].metric("Siniestros registrados", comun.numero(total))
    columnas[1].metric("Siniestros graves", comun.numero(graves))
    columnas[2].metric("% de graves", comun.porcentaje(pct_graves, 2))
    st.caption(
        "Un siniestro es **grave** si dejó al menos un fallecido o un lesionado "
        "grave."
    )

    st.header("El problema")
    st.markdown(
        f"""
Arica y Parinacota es la región más al norte de Chile. Entre {anios[0]} y
{anios[-1]} Carabineros registró en ella {comun.numero(total)} siniestros de
tránsito, el {comun.porcentaje(100.0 * total / pais["n"], 2)} de los
{comun.numero(pais["n"])} del país. De ellos, {comun.numero(graves)}
({comun.porcentaje(pct_graves, 2)}) fueron graves.

La gravedad no se reparte igual: en la zona rural fue grave el
{comun.porcentaje(por_zona.loc["RURAL", "pct"])} de los siniestros y en la
urbana el {comun.porcentaje(por_zona.loc["URBANA", "pct"])}. Saber qué
condiciones acompañan a los siniestros graves ayuda a orientar la
fiscalización, el diseño de las vías y la información a la ciudadanía.

Los datos son públicos, pero están dispersos: CONASET publica por separado
los siniestros y las personas o vehículos involucrados, y ninguna de las dos
tablas describe la vía. Este proyecto las une entre sí y con la red vial de
OpenStreetMap.
"""
    )

    st.header("Objetivo")
    st.markdown(
        """
Identificar y caracterizar, mediante clasificación, clustering y reglas de
asociación, los factores asociados a la gravedad de los siniestros de tránsito
en Arica y Parinacota (2020-2024), integrando la base de siniestros y la de
personas y vehículos de CONASET con la red vial de OpenStreetMap, y ponerlos a
disposición de la ciudadanía en esta aplicación. El total nacional se usa solo
como contexto.
"""
    )

    st.header("Preguntas de investigación")
    for clave, pregunta in comun.RQ.items():
        st.markdown(f"**{clave}.** {pregunta}")
    st.info(
        "Ninguna pregunta busca causas ni riesgo por habitante: no hay datos "
        "de población ni de tránsito. Todo lo que muestra la aplicación son "
        "asociaciones entre siniestros registrados."
    )

    st.header("Fuentes de datos")
    st.markdown(
        """
| Fuente | Qué aporta | Procedencia y licencia |
|---|---|---|
| Base de Siniestros (CONASET) | Fecha, hora, comuna, zona, tipo, causa, ubicación y número de víctimas de cada siniestro | CONASET, a partir de registros de Carabineros (OS2), ArcGIS Hub. Descarga del 10-11-2026. No se encontró una licencia explícita; se atribuye a la institución. |
| Base de Personas y Vehículos (CONASET) | Sexo, edad y vehículo del conductor | Mismo servicio y misma atribución. Se usa solo el conductor, porque los ilesos casi no se registran. |
| OpenStreetMap | Clase de vía, velocidad máxima, pistas y distancia a colegios y centros de salud | © OpenStreetMap contributors, licencia ODbL. Captura de 2026. |
"""
    )
    st.caption(
        "Los mapas usan además el fondo cartográfico de CARTO (© CARTO). "
        "Ningún mapa muestra la ubicación exacta de un siniestro: se agrupan "
        "en hexágonos de 250 m con 2 o más casos."
    )

    st.header("Cómo recorrer la aplicación")
    st.markdown(
        """
1. **Exploración**: filtra los siniestros por año, comuna, zona y tipo; mira
   el % de graves con su intervalo de confianza, los valores faltantes y el
   mapa.
2. **Clasificación** (RQ1): qué tan bien se separan los siniestros graves y
   cuánto aporta cada fuente de datos.
3. **Clustering** (RQ2): tipologías de siniestros y zonas donde se
   concentran.
4. **Reglas** (RQ3): combinaciones de condiciones asociadas a la gravedad y
   si se repiten cada año.
5. **Conclusiones**: respuestas a las tres preguntas, recomendaciones y
   limitaciones.
6. **Tipo, zona y horario**: el % de siniestros registrados que fueron graves
   según el tipo, la zona y la hora, con Arica y el país lado a lado, y un
   mapa donde la señal es débil.
7. **Arica y el país**: cuánto más grave es la región que el resto del país y
   de dónde viene la diferencia.
"""
    )

    with st.expander("Limitaciones que conviene tener presentes"):
        st.markdown(
            "\n".join(f"- {limitacion}" for limitacion in comun.limitaciones())
        )

    comun.fuentes_pagina()


st.set_page_config(
    page_title="Siniestros de tránsito en Arica y Parinacota",
    page_icon=":material/traffic:",
    layout="wide",
)

navegacion = st.navigation(
    [
        st.Page(pagina_inicio, title="Inicio", icon=":material/home:", default=True),
        st.Page(
            "pages/1_Exploracion.py",
            title="Exploración",
            icon=":material/query_stats:",
        ),
        st.Page(
            "pages/2_Clasificacion.py",
            title="Clasificación",
            icon=":material/rule:",
        ),
        st.Page(
            "pages/3_Clustering.py",
            title="Clustering",
            icon=":material/bubble_chart:",
        ),
        st.Page(
            "pages/4_Reglas.py",
            title="Reglas de asociación",
            icon=":material/account_tree:",
        ),
        st.Page(
            "pages/5_Conclusiones.py",
            title="Conclusiones",
            icon=":material/flag:",
        ),
        st.Page(
            "pages/6_Peligro_por_tipo_zona_horario.py",
            title="Tipo, zona y horario",
            icon=":material/schedule:",
        ),
        st.Page(
            "pages/7_Arica_y_el_pais.py",
            title="Arica y el país",
            icon=":material/compare_arrows:",
        ),
    ]
)
navegacion.run()
