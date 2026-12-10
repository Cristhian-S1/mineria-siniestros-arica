"""¿Es Arica distinta del resto de Chile? Brecha, su origen y la zona."""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

comun.barra_lateral()
region = comun.cargar_csv("nacional/e05_region.csv")
region = region[region["es_arica"]].iloc[0]
descomposicion = comun.cargar_csv("nacional/e05_descomposicion.csv").set_index("nivel")
zona = comun.cargar_csv("nacional/e05_zona.csv")

st.title("¿Es Arica distinta del resto de Chile?")

izquierda, derecha = st.columns(2)
izquierda.metric("Arica", comun.porcentaje(region["pct_grave"]))
derecha.metric("Resto de Chile", comun.porcentaje(region["pct_resto"]))
st.markdown(
    f"**En Arica, unos {comun.numero(region['dif_pp'])} siniestros más por cada "
    "100 terminan graves** que en el resto del país."
)

st.subheader("¿De dónde viene la diferencia?")
por_tipo = descomposicion.loc["tipo"]
mezcla = por_tipo["efecto_mezcla_pp"]
gravedad = por_tipo["efecto_gravedad_pp"]
comun.mostrar(
    comun.barras(
        ["En Arica hay más atropellos y volcaduras", "Mismo tipo, más graves"],
        [mezcla, gravedad],
        [f"{comun.numero(mezcla, 1)} más", f"{comun.numero(gravedad, 1)} más"],
        ["Graves más por cada 100 siniestros"] * 2,
        [comun.COLOR_NEUTRO, comun.COLOR_GRAVE],
    )
)
comun.como_leerlo(
    "cuántos graves más por cada 100 siniestros explica cada motivo; juntos "
    f"suman {comun.numero(por_tipo['diferencia_pp'], 1)}."
)
st.markdown(
    "Cerca de la mitad se debe a que en Arica hay más atropellos y volcaduras; "
    "la otra mitad, a que el mismo tipo de siniestro resulta más grave aquí. "
    "Al comparar además la misma zona, casi toda la diferencia es de gravedad, "
    "sobre todo en la ciudad."
)

st.subheader("¿En la ciudad o en el campo?")
arica = zona[zona["ambito"] == "Arica"].set_index("zona")
pais = zona[zona["ambito"] == "País"].set_index("zona")
filas = []
for nombre_zona, texto in (("Urbana", "ciudad"), ("Rural", "campo")):
    filas.append(
        dict(
            lugar=f"Arica, {texto}",
            pct_grave=arica.loc[nombre_zona, "pct_grave"],
            n=arica.loc[nombre_zona, "n"],
        )
    )
    filas.append(
        dict(
            lugar=f"Resto de Chile, {texto}",
            pct_grave=arica.loc[nombre_zona, "pct_resto_pais"],
            n=pais.loc[nombre_zona, "n"] - arica.loc[nombre_zona, "n"],
        )
    )
comun.mostrar(
    comun.barras_graves(
        pd.DataFrame(filas), "lugar", [comun.COLOR_GRAVE, comun.COLOR_NEUTRO] * 2
    )
)
comun.como_leerlo("lo mismo, separando ciudad y campo; rojo es Arica.")
st.markdown(
    "La diferencia está sobre todo en la ciudad; en el campo no hay diferencia "
    "clara."
)

comun.nota(
    "Son siniestros registrados, no tasas por población, y el registro puede "
    "variar entre regiones: esto no significa que las calles de Arica sean más "
    "peligrosas."
)
