"""¿Cuándo pasan los siniestros más graves? Franja horaria y día, solo Arica."""

import sys
from pathlib import Path

import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

comun.barra_lateral()
franjas = comun.cargar_csv("nacional/e05_franja.csv")
franjas = franjas[franjas["ambito"] == "Arica"].sort_values("franja")
hora_dia = comun.cargar_csv("nacional/e05_hora_dia.csv")
hora_dia = hora_dia[hora_dia["ambito"] == "Arica"]

st.title("¿Cuándo pasan los siniestros más graves?")

# La única franja que se separa del resto del país se pinta de rojo.
destacadas = franjas["etiqueta_arica"].str.startswith("más grave")
if destacadas.any():
    fila = franjas[destacadas].iloc[0]
    st.metric(
        f"Franja {fila['franja']}",
        comun.de_cada_100(fila["pct_grave"]),
        f"+{comun.numero(fila['dif_arica_pp'])} frente al resto de Chile",
        delta_color="inverse",
    )
colores = [comun.COLOR_GRAVE if d else comun.COLOR_NEUTRO for d in destacadas]
comun.mostrar(comun.barras_graves(franjas, "franja", colores))
comun.como_leerlo(
    "cada barra dice cuántos siniestros de esa franja, de cada 100, fueron graves. "
    "En rojo, la que se destaca."
)
st.markdown(
    "Es una **señal débil**: solo esta franja se separa del resto del país y la "
    "diferencia es pequeña."
)

st.subheader("¿Y según el día?")
por_dia = hora_dia.groupby("dia_semana")[["n", "graves"]].sum().loc[DIAS]
por_dia["pct_grave"] = 100.0 * por_dia["graves"] / por_dia["n"]
por_dia = por_dia.reset_index()
comun.mostrar(comun.barras_graves(por_dia, "dia_semana", comun.COLOR_NEUTRO))
comun.como_leerlo(
    "lo mismo, día por día. Los días van de "
    f"{comun.numero(por_dia['pct_grave'].min())} a "
    f"{comun.numero(por_dia['pct_grave'].max())} de cada 100."
)

comun.nota("Un horario con más graves no significa que ese horario cause el siniestro.")
