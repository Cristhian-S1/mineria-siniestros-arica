"""¿Qué combinaciones suelen terminar mal? Cuatro «si pasa esto…» de las reglas."""

import sys
from pathlib import Path

import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

# Reglas escritas en palabras de vecino. Se omiten las que dependen del registro
# de motos y vehículos de dos ruedas (cambió en 2023) y las de datos faltantes.
FRASES = {
    "franja=madrugada + sexo=MASCULINO + tipo=ATROPELLO": (
        "Un atropello de madrugada, con conductor hombre"
    ),
    "causa=IMPRUDENCIA_DEL_PEATON + dist_colegio=>300m + tipo=ATROPELLO": (
        "Un atropello atribuido a imprudencia del peatón, a más de 300 m de un colegio"
    ),
    "dia=Domingo + tipo=ATROPELLO": "Un atropello en domingo",
    "clase_via=troncal + sexo=MASCULINO + tipo=ATROPELLO": (
        "Un atropello en una vía principal, con conductor hombre"
    ),
}

comun.barra_lateral()
reglas = comun.cargar_csv("reglas/reglas_finales.csv")
region = comun.cargar_csv("nacional/e05_region.csv")
promedio = float(region.loc[region["es_arica"], "pct_grave"].iloc[0])
reglas = reglas[reglas["antecedente"].isin(FRASES)]
reglas = reglas.sort_values("lift", ascending=False).reset_index(drop=True)

st.title("¿Qué combinaciones suelen terminar mal?")

if reglas.empty:
    st.warning("No hay combinaciones para mostrar.")
    st.stop()

st.markdown(
    "Estas combinaciones terminan graves entre "
    f"{comun.numero(reglas['lift'].min(), 1)} y "
    f"{comun.numero(reglas['lift'].max(), 1)} veces más seguido que el promedio."
)
for i, regla in reglas.iterrows():
    if i % 2 == 0:  # una fila nueva cada dos tarjetas, del mismo alto
        columnas = st.columns(2)
    with columnas[i % 2].container(border=True, height="stretch"):
        st.markdown(f"##### {FRASES[regla['antecedente']]}")
        if comun.muy_pocos(regla["n_antecedente"]):
            st.metric("Terminaron graves", "muy pocos casos")
        else:
            st.metric(
                "De cada 100 así, graves", comun.numero(regla["confianza"] * 100)
            )
        repite = (
            " Se repite todos los años."
            if regla["se_repite"] and regla["anios_lift_mayor_1"] == 5
            else ""
        )
        st.caption(f"{comun.numero(regla['n_antecedente'])} siniestros así.{repite}")
comun.como_leerlo(
    "cada tarjeta es una situación; el número dice cuántos siniestros así, de "
    f"cada 100, fueron graves (en general, {comun.numero(promedio, 1)})."
)

comun.nota("Es un patrón que se repite, no una causa.")
