"""Punto de entrada de la aplicación: navegación e inicio.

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

ICO = comun.ICONOS
# (archivo, pregunta, icono, nombre corto para el menú lateral)
PREGUNTAS = [
    ("pages/1_Tipos.py", "¿Qué tipos de siniestro terminan peor?", ICO["tipos"], "Tipos"),
    ("pages/2_Cuando.py", "¿Cuándo pasan los más graves?", ICO["cuando"], "Cuándo"),
    ("pages/3_Donde.py", "¿Dónde se concentran?", ICO["donde"], "Dónde"),
    (
        "pages/4_Combinaciones.py",
        "¿Qué combinaciones suelen terminar mal?",
        ICO["combinaciones"],
        "Combinaciones",
    ),
    (
        "pages/5_Anticipar.py",
        "¿Se puede saber qué siniestros serán graves?",
        ICO["anticipar"],
        "Anticipar",
    ),
    (
        "pages/6_Arica_y_Chile.py",
        "¿Es Arica distinta del resto de Chile?",
        ICO["chile"],
        "Arica y Chile",
    ),
]
LIMITES = [
    "🚫 No calcula tu riesgo personal: cuenta siniestros que ya ocurrieron.",
    "🔗 Los patrones no son causas.",
    "🔎 No anticipa: usa datos que se anotan después del siniestro.",
    "📝 Solo están los siniestros que llegaron al parte de Carabineros.",
    "🧮 No hay datos de población ni de tránsito: no compara «por habitante».",
]


def pagina_inicio() -> None:
    comun.barra_lateral()
    region = comun.cargar_csv("nacional/e05_region.csv")
    region = region[region["es_arica"]].iloc[0]

    st.title("Siniestros de tránsito en Arica y Parinacota")
    st.markdown(
        "Bienvenido. Aquí puedes ver, con números simples, cómo han sido los "
        "siniestros de tránsito de la región entre 2020 y 2024."
    )

    columnas = st.columns(3)
    columnas[0].metric("Siniestros registrados", comun.numero(region["n"]))
    columnas[1].metric(
        f"{comun.ICONO_GRAVE} Graves en Arica", comun.porcentaje(region["pct_grave"])
    )
    columnas[2].metric("Graves en el resto de Chile", comun.porcentaje(region["pct_resto"]))
    st.caption(
        "**Grave** quiere decir que hubo al menos un fallecido o un lesionado grave."
    )

    st.header("¿Qué quieres saber?")
    columnas = st.columns(2)
    for i, (ruta, pregunta, icono, _) in enumerate(PREGUNTAS):
        with columnas[i % 2].container(border=True):
            st.page_link(ruta, label=pregunta, icon=icono)

    st.header("¿Qué no me dice esta app?")
    st.markdown("\n".join(f"- {limite}" for limite in LIMITES))

    st.caption(f"Fuente: {comun.FUENTE}. {comun.NOTA_GENERAL}")


st.set_page_config(
    page_title="Siniestros de tránsito en Arica y Parinacota",
    page_icon="🚗",
    layout="centered",
)

navegacion = st.navigation(
    [st.Page(pagina_inicio, title="Inicio", icon="🏠", default=True)]
    + [
        st.Page(ruta, title=corto, icon=icono)
        for ruta, _, icono, corto in PREGUNTAS
    ]
)
navegacion.run()
