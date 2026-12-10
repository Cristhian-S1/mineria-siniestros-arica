"""¿Se puede saber qué siniestros serán graves? La captura del 20 % más riesgoso."""

import sys
from pathlib import Path

import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

FRACCION = 0.2

comun.barra_lateral()
captura = comun.cargar_csv("clasificacion/captura_prueba.csv")
fila = captura[captura["fraccion_revisada"] == FRACCION].iloc[0]
capturados = round(fila["pct_graves_capturados"] / 100 * fila["graves_totales"])
porcentaje_revisado = round(FRACCION * 100)

st.title("¿Se puede saber qué siniestros serán graves?")
st.markdown(
    "**Con lo que Carabineros anota en el parte, los siniestros se ordenan "
    "bien. Pero no se pueden anticipar antes de que pasen**, porque el tipo y "
    "la causa se anotan después."
)

st.metric(
    f"Graves dentro del {porcentaje_revisado} % que el modelo marca como más riesgoso",
    f"{comun.numero(fila['pct_graves_capturados'])} de cada 100",
)
comun.mostrar(
    comun.barras(
        ["El modelo", "Al azar"],
        [fila["pct_graves_capturados"], fila["pct_al_azar"]],
        [
            f"{comun.numero(fila['pct_graves_capturados'])} de cada 100",
            f"{comun.numero(fila['pct_al_azar'])} de cada 100",
        ],
        [
            f"{comun.numero(capturados)} de {comun.numero(fila['graves_totales'])} graves",
            f"{comun.numero(fila['pct_al_azar'])} de cada 100 graves",
        ],
        [comun.COLOR_GRAVE, comun.COLOR_NEUTRO],
    )
)
comun.como_leerlo(
    "de todos los siniestros graves, cuántos caen en el montón que se aparta."
)
st.markdown(
    f"Es como separar fruta: apilas el {porcentaje_revisado} % que se ve más "
    f"oscuro y ahí caen {comun.numero(capturados)} de las "
    f"{comun.numero(fila['graves_totales'])} podridas (los siniestros graves). "
    f"Al azar, caerían unas {comun.numero(fila['pct_al_azar'])} de cada 100."
)
st.markdown(
    "La información que más ayuda es el tipo de siniestro (sobre todo el "
    "atropello) y si participó una moto."
)
st.caption(
    "Es el mejor de los modelos que probamos; con tan pocos casos graves, su "
    "ventaja sobre los otros no está asegurada."
)

comun.nota(
    "Se probó con siniestros que el modelo no había visto. Ordena, no adivina."
)
