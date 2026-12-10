"""¿Qué tipos de siniestro terminan peor? Tipo y zona, solo Arica."""

import sys
from pathlib import Path

import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

comun.barra_lateral()
tipos = comun.cargar_csv("nacional/e05_tipo_grupo.csv")
zonas = comun.cargar_csv("nacional/e05_zona.csv")
tipos = tipos[tipos["ambito"] == "Arica"].sort_values("pct_grave", ascending=False)
zonas = zonas[zonas["ambito"] == "Arica"].sort_values("pct_grave", ascending=False)

st.title("¿Qué tipos de siniestro terminan peor?")

peor = tipos.iloc[0]
if comun.muy_pocos(peor["n"]):
    st.metric(f"{peor['tipo_grupo']}s", "muy pocos casos")
else:
    st.metric(
        f"{peor['tipo_grupo']}s que terminan graves",
        comun.de_cada_100(peor["pct_grave"]),
    )

comun.mostrar(comun.barras_graves(tipos, "tipo_grupo"))
comun.como_leerlo(
    "cada barra dice cuántos siniestros de ese tipo, de cada 100, fueron graves. "
    "Colisión: entre vehículos en movimiento. Choque: contra un objeto fijo o "
    "un vehículo detenido."
)

st.subheader("¿Y en la ciudad o en el campo?")
zonas = zonas.assign(zona=zonas["zona"].replace({"Urbana": "Ciudad", "Rural": "Campo"}))
comun.mostrar(comun.barras_graves(zonas, "zona"))
comun.como_leerlo("lo mismo, separando los siniestros de ciudad y de campo.")

comun.nota("Con pocos casos el número puede variar de un año a otro.")
