"""Arica y Parinacota frente al resto del país, y de dónde viene la diferencia.

Lee ``e05_region``, ``e05_descomposicion`` y ``e05_zona`` de
``datos_app/nacional/``. Esta página no recalcula nada.
"""

import sys
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

REGION_ARICA = "Arica y Parinacota"
NOMBRES_CORTOS = {
    "Libertador General Bernardo O'Higgins": "O'Higgins",
    "Magallanes y de la Antártica Chilena": "Magallanes",
    "Aysén del General Carlos Ibáñez del Campo": "Aysén",
    "Metropolitana de Santiago": "Metropolitana",
}
CLASES_REGION = {
    "más grave que el resto del país": ("Más grave que el resto", comun.COLOR_GRAVE),
    "sin diferencia clara": ("Sin diferencia clara", comun.COLOR_SIN_DATO),
    "menos grave que el resto del país": ("Menos grave que el resto", comun.COLOR_NEUTRO),
}
NIVELES = {
    "tipo": "Tipo",
    "tipo detallado": "Tipo detallado",
    "tipo × zona": "Tipo por zona",
}

comun.barra_lateral()
region = comun.cargar_csv("nacional/e05_region.csv")
descomposicion = comun.cargar_csv("nacional/e05_descomposicion.csv")
zona = comun.cargar_csv("nacional/e05_zona.csv")

arica = region[region["region"] == REGION_ARICA].iloc[0]
pais = region[region["region"] == "Todo el país"].iloc[0]
regiones = region[region["region"] != "Todo el país"].copy()
regiones["corto"] = regiones["region"].replace(NOMBRES_CORTOS)

st.title("Arica y Parinacota frente al país")
st.markdown(
    "¿Es más grave un siniestro registrado en Arica que en el resto del país? "
    "¿Y por qué? Las cifras son de la base nacional de CONASET, 2020-2024."
)
comun.aviso_sesgo_registro()

# ---------------------------------------------------------------------------
# Brecha
# ---------------------------------------------------------------------------
st.header("1. La diferencia")
columnas = st.columns(3)
columnas[0].metric(
    "Arica y Parinacota",
    comun.porcentaje(arica["pct_grave"], 2),
    help=f"{comun.numero(arica['graves'])} graves de {comun.numero(arica['n'])} "
    "siniestros registrados.",
)
columnas[1].metric("Resto del país", comun.porcentaje(arica["pct_resto"], 2))
columnas[2].metric(
    "Diferencia",
    f"{comun.numero(arica['dif_pp'], 2)} pp",
    help="Intervalo de confianza al 95 %: "
    f"{comun.intervalo(arica['dif_lo'], arica['dif_hi'], 2)} pp.",
)
st.markdown(
    f"De {comun.numero(arica['n'])} siniestros registrados en Arica, fueron "
    f"graves {comun.numero(arica['graves'])} "
    f"({comun.porcentaje(arica['pct_grave'])}; IC 95 % "
    f"{comun.intervalo(arica['pct_grave_lo'], arica['pct_grave_hi'])}). En el "
    f"resto del país fue grave el {comun.porcentaje(arica['pct_resto'])}. La "
    f"diferencia es de {comun.diferencia_pp(arica['dif_pp'], arica['dif_lo'], arica['dif_hi'], 2)}: "
    "el intervalo no incluye el 0, así que no parece azar."
)

# ---------------------------------------------------------------------------
# Regiones
# ---------------------------------------------------------------------------
st.header("2. Las 16 regiones")
orden = regiones.sort_values("pct_grave", ascending=False)
figura = go.Figure()
for etiqueta, (nombre, color) in CLASES_REGION.items():
    parte = orden[orden["etiqueta"] == etiqueta]
    if parte.empty:
        continue
    figura.add_trace(
        go.Bar(
            x=parte["pct_grave"],
            y=parte["corto"],
            orientation="h",
            name=nombre,
            marker_color=color,
            marker_line_color=[
                "#111111" if r == REGION_ARICA else color for r in parte["region"]
            ],
            marker_line_width=[2.5 if r == REGION_ARICA else 0 for r in parte["region"]],
            error_x=dict(
                type="data",
                symmetric=False,
                array=parte["pct_grave_hi"] - parte["pct_grave"],
                arrayminus=parte["pct_grave"] - parte["pct_grave_lo"],
                color="#555555",
            ),
            customdata=np.stack(
                [
                    parte["region"],
                    parte["n"],
                    parte["graves"],
                    parte["pct_grave_lo"],
                    parte["pct_grave_hi"],
                ],
                axis=-1,
            ),
            hovertemplate=(
                "%{customdata[0]}<br>%{x:.1f} % graves"
                "<br>IC 95 %: %{customdata[3]:.1f} a %{customdata[4]:.1f}"
                "<br>%{customdata[2]} graves de %{customdata[1]}<extra></extra>"
            ),
        )
    )
figura.add_vline(
    x=pais["pct_grave"],
    line_dash="dash",
    line_color="#333333",
    annotation_text=f"País: {comun.numero(pais['pct_grave'], 1)} %",
    annotation_position="top",
)
figura.update_layout(
    yaxis=dict(categoryorder="array", categoryarray=list(orden["corto"]), autorange="reversed"),
    xaxis_title="% de los siniestros registrados que fueron graves",
)
st.plotly_chart(comun.estilo_figura(figura, alto=620), width="stretch")
mas_graves = orden[orden["etiqueta"] == "más grave que el resto del país"]
st.markdown(
    f"Arica (borde negro) es una de las {comun.numero(len(mas_graves))} regiones "
    "donde el % de graves es más alto que en el resto del país; en "
    f"{comun.numero(int((orden['etiqueta'] == 'menos grave que el resto del país').sum()))} "
    "es más bajo y en el resto no hay diferencia clara. Los intervalos de las "
    "regiones con pocos siniestros son más anchos."
)
st.info(
    "**Qué tanto pesa el registro.** Para que Arica igualara al resto del "
    f"país bastaría con que en su registro faltara un "
    f"{comun.porcentaje(arica['sensibilidad_registro_pct'])} más de siniestros no graves de "
    "los que hay. No sabemos si faltan; la cifra solo muestra cuánto se "
    "movería la comparación si el registro de Arica fuera más completo."
)
with st.expander("Ver las cifras de cada región"):
    st.markdown(
        "\n".join(
            f"- **{f.region}**: {comun.porcentaje(f.pct_grave)} "
            f"(IC 95 % {comun.intervalo(f.pct_grave_lo, f.pct_grave_hi)}; "
            f"n = {comun.numero(f.n)}). {CLASES_REGION[f.etiqueta][0]}."
            for f in orden.itertuples()
        )
    )

# ---------------------------------------------------------------------------
# Descomposición
# ---------------------------------------------------------------------------
st.header("3. ¿De dónde viene la diferencia?")
st.markdown(
    "La diferencia se puede separar en dos partes:\n\n"
    "- **Mezcla**: cuánto se debe a que Arica tiene más siniestros de los tipos "
    "que suelen ser más graves (atropellos, volcaduras).\n"
    "- **Dentro de cada grupo**: cuánto se debe a que, entre siniestros del "
    "mismo tipo, en Arica fueron graves más de ellos.\n\n"
    "El resultado depende de cuántos grupos se usen, por eso se muestran tres "
    "niveles de detalle."
)
descomposicion = descomposicion.assign(
    etiqueta=[
        f"{NIVELES.get(n, n)} ({int(k)} grupos)"
        for n, k in zip(descomposicion["nivel"], descomposicion["n_estratos"])
    ]
)
etiquetas_nivel = list(descomposicion["etiqueta"])
figura = go.Figure()
for columna, nombre, color in (
    ("efecto_mezcla_pp", "Mezcla de tipos", comun.PALETA[2]),
    ("efecto_gravedad_pp", "Dentro de cada grupo", comun.COLOR_GRAVE),
):
    figura.add_trace(
        go.Bar(
            x=descomposicion[columna],
            y=etiquetas_nivel,
            orientation="h",
            name=nombre,
            marker_color=color,
            error_x=dict(
                type="data",
                symmetric=False,
                array=descomposicion[f"{columna}_hi"] - descomposicion[columna],
                arrayminus=descomposicion[columna] - descomposicion[f"{columna}_lo"],
                color="#555555",
            ),
            hovertemplate=(
                "%{y}<br>" + nombre + ": %{x:.2f} pp<extra></extra>"
            ),
        )
    )
figura.add_vline(x=0, line_color="#333333")
figura.update_layout(
    barmode="group",
    yaxis=dict(autorange="reversed", automargin=True),
    xaxis_title="Puntos porcentuales de la diferencia (IC 95 %)",
)
st.plotly_chart(comun.estilo_figura(figura, alto=380), width="stretch")
st.markdown(
    "\n".join(
        f"- **{f.etiqueta}**: mezcla "
        f"{comun.diferencia_pp(f.efecto_mezcla_pp, f.efecto_mezcla_pp_lo, f.efecto_mezcla_pp_hi, 2)}; "
        "dentro de cada grupo "
        f"{comun.diferencia_pp(f.efecto_gravedad_pp, f.efecto_gravedad_pp_lo, f.efecto_gravedad_pp_hi, 2)}."
        for f in descomposicion.itertuples()
    )
)

por_nivel = descomposicion.set_index("nivel")
grueso = por_nivel.loc["tipo"]
fino = por_nivel.loc["tipo × zona"]
arica_zona = zona[zona["ambito"] == "Arica"].set_index("zona")
urbana = arica_zona.loc["Urbana"]
rural = arica_zona.loc["Rural"]
st.success(
    "**Lectura.** La brecha está sobre todo en la zona urbana y dentro de cada "
    f"tipo. Con solo 5 tipos, la mezcla explica {comun.numero(grueso['efecto_mezcla_pp'], 2)} pp; "
    f"al afinar por tipo y zona baja a {comun.numero(fino['efecto_mezcla_pp'], 2)} pp "
    f"(IC 95 % {comun.numero(fino['efecto_mezcla_pp_lo'], 2).replace('-', '−')} a {comun.numero(fino['efecto_mezcla_pp_hi'], 2)}, "
    "que incluye el 0) y casi toda la diferencia queda dentro de cada grupo "
    f"({comun.numero(fino['efecto_gravedad_pp'], 2)} pp). Por zona, la urbana de "
    f"Arica tiene {comun.porcentaje(urbana['pct_grave'])} de graves frente a "
    f"{comun.porcentaje(urbana['pct_resto_pais'])} en la urbana del resto del país "
    f"({comun.diferencia_pp(urbana['dif_arica_pp'], urbana['dif_arica_lo'], urbana['dif_arica_hi'], 2)}); "
    f"en la rural ({comun.porcentaje(rural['pct_grave'])} frente a "
    f"{comun.porcentaje(rural['pct_resto_pais'])}) la diferencia es "
    f"{comun.diferencia_pp(rural['dif_arica_pp'], rural['dif_arica_lo'], rural['dif_arica_hi'], 2)}"
    + (
        ", es decir, no se distingue de cero."
        if rural["etiqueta_arica"] == "sin diferencia clara"
        else "."
    )
)
st.caption(
    "Es una descomposición descriptiva: dice dónde está la diferencia, no por "
    "qué ocurre. Tampoco separa el efecto del registro de siniestros del efecto "
    "de la gravedad real."
)

comun.fuentes_pagina(
    "Resultados: experimentación (tablas e05, base nacional de siniestros "
    "2020-2024)."
)
