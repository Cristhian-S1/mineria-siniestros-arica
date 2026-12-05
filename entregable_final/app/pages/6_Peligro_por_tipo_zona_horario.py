"""Gravedad por tipo de siniestro, zona y horario, con Arica y el país lado a lado.

Lee las tablas ``e05_*`` de ``datos_app/nacional/``: ya traen el IC, el n y la
etiqueta («más grave», «menos grave» o «sin diferencia clara»). Esta página no
recalcula nada.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

SIN_DIFERENCIA = "sin diferencia clara"
AMBITOS = (("Arica", comun.COLOR_GRAVE), ("País", comun.COLOR_NEUTRO))
DIAS = {
    "Lunes": "Lun",
    "Martes": "Mar",
    "Miércoles": "Mié",
    "Jueves": "Jue",
    "Viernes": "Vie",
    "Sábado": "Sáb",
    "Domingo": "Dom",
}
CLASES_GI = {
    "caliente": ("Vecindario caliente (Gi*)", comun.COLOR_GRAVE),
    "separa": ("Más grave que el resto de los hexágonos", "#7A5C8E"),
    "frio": ("Vecindario frío (Gi*)", comun.COLOR_NEUTRO),
    "sin_senal": ("Sin señal clara", "#BDBDBD"),
    "pocos": ("Pocos datos", "#E6E6E6"),
}

comun.barra_lateral()
tipo_grupo = comun.cargar_csv("nacional/e05_tipo_grupo.csv")
tipo_detalle = comun.cargar_csv("nacional/e05_tipo_detalle.csv")
zona = comun.cargar_csv("nacional/e05_zona.csv")
franja = comun.cargar_csv("nacional/e05_franja.csv")
hora_dia = comun.cargar_csv("nacional/e05_hora_dia.csv")
hexagonos = comun.cargar_csv("nacional/e05_hexagonos_arica.csv")
region = comun.cargar_csv("nacional/e05_region.csv")
metricas_prueba = comun.cargar_csv("clasificacion/metricas_prueba.csv")


def solo_arica(tabla: pd.DataFrame) -> pd.DataFrame:
    return tabla[tabla["ambito"] == "Arica"]


def barras_arica_pais(
    tabla: pd.DataFrame, columna: str, orden: list[str]
) -> go.Figure:
    """Barras horizontales de % de graves con IC 95 %, Arica y país."""
    figura = go.Figure()
    for ambito, color in AMBITOS:
        parte = tabla[tabla["ambito"] == ambito].set_index(columna).loc[orden]
        figura.add_trace(
            go.Bar(
                x=parte["pct_grave"],
                y=orden,
                orientation="h",
                name=ambito,
                marker_color=color,
                error_x=dict(
                    type="data",
                    symmetric=False,
                    array=parte["pct_grave_hi"] - parte["pct_grave"],
                    arrayminus=parte["pct_grave"] - parte["pct_grave_lo"],
                    color="#555555",
                ),
                customdata=np.stack(
                    [
                        parte["n"],
                        parte["graves"],
                        parte["pct_grave_lo"],
                        parte["pct_grave_hi"],
                    ],
                    axis=-1,
                ),
                hovertemplate=(
                    "%{y} (" + ambito + ")<br>%{x:.1f} % graves"
                    "<br>IC 95 %: %{customdata[2]:.1f} a %{customdata[3]:.1f}"
                    "<br>%{customdata[1]} graves de %{customdata[0]}"
                    "<extra></extra>"
                ),
            )
        )
    figura.update_layout(
        barmode="group",
        yaxis=dict(autorange="reversed", automargin=True),
        xaxis_title="% de los siniestros registrados que fueron graves",
    )
    return comun.estilo_figura(figura, alto=140 + 44 * len(orden))


def lectura(fila: pd.Series, pais: pd.Series, columna: str) -> str:
    """Una línea con las cifras de Arica y del país para una categoría."""
    texto = (
        f"- **{fila[columna]}**: Arica {comun.porcentaje(fila['pct_grave'])} "
        f"(IC 95 % {comun.intervalo(fila['pct_grave_lo'], fila['pct_grave_hi'])}; "
        f"n = {comun.numero(fila['n'])}); país "
        f"{comun.porcentaje(pais['pct_grave'])} "
        f"(n = {comun.numero(pais['n'])}). "
    )
    if fila["etiqueta_arica"] == SIN_DIFERENCIA:
        return texto + "Sin diferencia clara con el resto del país."
    diferencia = comun.diferencia_pp(
        fila["dif_arica_pp"], fila["dif_arica_lo"], fila["dif_arica_hi"]
    )
    return f"{texto}{fila['etiqueta_arica'].capitalize()}: {diferencia}."


def cifras(tabla: pd.DataFrame, columna: str, orden: list[str]) -> None:
    """Desplegable con una línea por categoría (sin tablas anchas)."""
    arica = solo_arica(tabla).set_index(columna, drop=False)
    pais = tabla[tabla["ambito"] == "País"].set_index(columna, drop=False)
    with st.expander("Ver las cifras, los intervalos y el n"):
        st.markdown("\n".join(lectura(arica.loc[c], pais.loc[c], columna) for c in orden))
        st.caption(
            "La comparación «con el resto del país» deja fuera a Arica; por eso "
            "puede no coincidir exactamente con la resta de las dos barras."
        )


def separadas(tabla: pd.DataFrame, columna: str) -> list[str]:
    """Categorías de Arica cuyo IC la separa del resto del país."""
    arica = solo_arica(tabla)
    return list(arica.loc[arica["etiqueta_arica"] != SIN_DIFERENCIA, columna])


def frase_separadas(tabla: pd.DataFrame, columna: str, ninguna: str) -> str:
    """Qué categorías de Arica se separan del resto del país, con su diferencia."""
    arica = solo_arica(tabla).set_index(columna)
    nombres = separadas(tabla, columna)
    if not nombres:
        return f"{ninguna} de Arica se separa con claridad del resto del país."
    partes = [
        f"{n} ({arica.loc[n, 'etiqueta_arica']}: "
        + comun.diferencia_pp(
            arica.loc[n, "dif_arica_pp"],
            arica.loc[n, "dif_arica_lo"],
            arica.loc[n, "dif_arica_hi"],
        )
        + ")"
        for n in nombres
    ]
    return f"Frente al resto del país solo se separa: {'; '.join(partes)}."


st.title("Gravedad por tipo, zona y horario")
st.markdown(
    "Esta página responde tres preguntas: **qué tipos de siniestro, qué zonas y "
    "qué horarios** tienen más siniestros graves en Arica y Parinacota, y si eso "
    "se parece a lo que pasa en el país (2020-2024)."
)
comun.aviso_sesgo_registro()

# ---------------------------------------------------------------------------
# Tipo
# ---------------------------------------------------------------------------
st.header("1. Tipo de siniestro")
detalle = st.radio(
    "Nivel de detalle",
    ["5 grupos de tipos", "Tipos detallados"],
    horizontal=True,
    key="detalle_tipo",
)
if detalle == "5 grupos de tipos":
    tabla_tipo, columna_tipo = tipo_grupo, "tipo_grupo"
else:
    tabla_tipo, columna_tipo = tipo_detalle, "tipo_detalle"
arica_tipo = solo_arica(tabla_tipo).sort_values("pct_grave", ascending=False)
orden_tipo = list(arica_tipo[columna_tipo])
st.plotly_chart(
    barras_arica_pais(tabla_tipo, columna_tipo, orden_tipo), width="stretch"
)
primero, segundo = arica_tipo.iloc[0], arica_tipo.iloc[1]
st.markdown(
    f"En Arica, los tipos con mayor % de graves son **{primero[columna_tipo].lower()}** "
    f"({comun.porcentaje(primero['pct_grave'])}, n = {comun.numero(primero['n'])}) y "
    f"**{segundo[columna_tipo].lower()}** "
    f"({comun.porcentaje(segundo['pct_grave'])}, n = {comun.numero(segundo['n'])}). "
    + frase_separadas(tabla_tipo, columna_tipo, "Ningún tipo")
)
cifras(tabla_tipo, columna_tipo, orden_tipo)

# ---------------------------------------------------------------------------
# Zona
# ---------------------------------------------------------------------------
st.header("2. Zona urbana y rural")
orden_zona = list(solo_arica(zona).sort_values("pct_grave", ascending=False)["zona"])
st.plotly_chart(barras_arica_pais(zona, "zona", orden_zona), width="stretch")
arica_zona = solo_arica(zona).set_index("zona")
if "Rural" in arica_zona.index and "Urbana" in arica_zona.index:
    rural, urbana = arica_zona.loc["Rural"], arica_zona.loc["Urbana"]
    st.markdown(
        f"En Arica fue grave el {comun.porcentaje(rural['pct_grave'])} de los "
        f"siniestros registrados de la zona rural y el "
        f"{comun.porcentaje(urbana['pct_grave'])} de los de la zona urbana. "
        + frase_separadas(zona, "zona", "Ninguna zona")
    )
cifras(zona, "zona", orden_zona)

# ---------------------------------------------------------------------------
# Franja horaria
# ---------------------------------------------------------------------------
st.header("3. Hora del día")
orden_franja = sorted(solo_arica(franja)["franja"])
st.plotly_chart(barras_arica_pais(franja, "franja", orden_franja), width="stretch")
arica_franja = solo_arica(franja).sort_values("pct_grave", ascending=False)
mayores = arica_franja.head(2)
etiquetas_internas = set(mayores["etiqueta_interna"])
nota_interna = (
    "pero el intervalo de ninguna las separa del resto de las franjas de Arica"
    if etiquetas_internas == {SIN_DIFERENCIA}
    else "y el intervalo de al menos una la separa del resto de las franjas de Arica"
)
st.markdown(
    "En Arica, las franjas con mayor % de graves son "
    + " y ".join(
        f"**{f.franja}** ({comun.porcentaje(f.pct_grave)}, n = {comun.numero(f.n)})"
        for f in mayores.itertuples()
    )
    + f", {nota_interna}. "
    + frase_separadas(franja, "franja", "Ninguna franja")
)
cifras(franja, "franja", orden_franja)

# ---------------------------------------------------------------------------
# Hora × día
# ---------------------------------------------------------------------------
st.header("4. Día de la semana y hora")
ambito_calor = st.radio(
    "Ámbito", ["Arica", "País"], horizontal=True, key="ambito_calor"
)
tope = float(hora_dia["pct_grave"].max())
parte = hora_dia[hora_dia["ambito"] == ambito_calor]
franjas = sorted(parte["franja"].unique())


def matriz(columna: str) -> pd.DataFrame:
    return parte.pivot(index="franja", columns="dia_semana", values=columna).loc[
        franjas, list(DIAS)
    ]


valores = matriz("pct_grave")
textos = np.array(
    [
        [
            f"{comun.numero(v, 1)} % graves<br>IC 95 %: "
            f"{comun.intervalo(lo, hi)}<br>{comun.numero(g)} graves de {comun.numero(n)}"
            for v, lo, hi, g, n in zip(f_v, f_lo, f_hi, f_g, f_n)
        ]
        for f_v, f_lo, f_hi, f_g, f_n in zip(
            valores.to_numpy(),
            matriz("pct_grave_lo").to_numpy(),
            matriz("pct_grave_hi").to_numpy(),
            matriz("graves").to_numpy(),
            matriz("n").to_numpy(),
        )
    ]
)
figura = go.Figure(
    go.Heatmap(
        z=valores.to_numpy(),
        x=list(DIAS.values()),
        y=franjas,
        zmin=0,
        zmax=tope,
        colorscale="YlOrRd",
        text=textos,
        hovertemplate="%{y}, %{x}<br>%{text}<extra></extra>",
        texttemplate="%{z:.0f}",
        colorbar=dict(title=dict(text="% graves"), thickness=12),
    )
)
figura.update_layout(yaxis=dict(autorange="reversed"))
st.plotly_chart(comun.estilo_figura(figura, alto=440), width="stretch")
arica_celdas = solo_arica(hora_dia)
distintas = arica_celdas[arica_celdas["etiqueta_interna"] != SIN_DIFERENCIA]
mas_oscura = arica_celdas.sort_values("pct_grave", ascending=False).iloc[0]
if distintas.empty:
    conclusion_celdas = (
        f"Ninguna de las {comun.numero(len(arica_celdas))} celdas de Arica se "
        "separa con claridad del resto de Arica."
    )
else:
    conclusion_celdas = (
        f"{comun.numero(len(distintas))} de las {comun.numero(len(arica_celdas))} "
        "celdas de Arica se separan con claridad del resto de Arica."
    )
st.markdown(
    f"{conclusion_celdas} La más oscura ({mas_oscura['dia_semana'].lower()}, "
    f"{mas_oscura['franja']}: {comun.porcentaje(mas_oscura['pct_grave'])}, "
    f"n = {comun.numero(mas_oscura['n'])}) tiene pocos siniestros, y con pocos "
    "casos las diferencias de color aparecen por azar. Cada número del cuadro "
    "es el % de graves; toca una celda para ver su intervalo y su n."
)

# ---------------------------------------------------------------------------
# Mapa Gi*
# ---------------------------------------------------------------------------
st.header("5. ¿Hay zonas puntuales?")
n_arica = int(region.loc[region["es_arica"], "n"].iloc[0])
n_entrenamiento = n_arica - int(metricas_prueba["siniestros"].iloc[0])
st.markdown(
    "El mapa cuenta **solo los siniestros del entrenamiento "
    f"({comun.numero(n_entrenamiento)} de los {comun.numero(n_arica)})**, no los "
    "de la prueba, así que un hexágono puede tener aquí menos siniestros que en "
    "las páginas de Exploración y Clustering. Los agrupa en hexágonos de 250 m y "
    f"muestra solo los que tienen 10 o más ({comun.numero(len(hexagonos))} "
    "hexágonos). **No pinta el % de graves de cada hexágono.** "
    f"{comun.NOTA_PCT_HEXAGONO} Marca solo dos cosas: los hexágonos cuyo "
    "**vecindario** (el hexágono y sus 6 vecinos más cercanos) concentra más "
    "graves de lo esperable según el estadístico Gi* de Getis-Ord, con control "
    "de falsos descubrimientos del 5 %, y los hexágonos que por sí solos se "
    "separan del resto con su intervalo."
)

caliente = hexagonos["vecindario_caliente_gi"]
frio = hexagonos["vecindario_frio_gi"]
separa = hexagonos["etiqueta"].str.startswith("más grave")
pocos = hexagonos["etiqueta"] == "pocos datos"
hexagonos = hexagonos.assign(
    clase=np.select(
        [caliente, frio, separa, pocos],
        ["caliente", "frio", "separa", "pocos"],
        default="sin_senal",
    )
)
n_calientes = int(caliente.sum())
calientes_sin_separar = hexagonos.loc[caliente, "etiqueta"].eq(SIN_DIFERENCIA).all()
st.warning(
    f"**La señal es débil.** Solo {comun.numero(n_calientes)} de "
    f"{comun.numero(len(hexagonos))} hexágonos están en un vecindario caliente"
    + (
        (
            " y ese no se separa del resto por sí solo"
            if n_calientes == 1
            else " y ninguno de los "
            f"{'dos' if n_calientes == 2 else comun.numero(n_calientes)} se separa "
            "del resto por sí solo"
        )
        if n_calientes and calientes_sin_separar
        else ""
    )
    + (
        f"; {comun.numero(int(separa.sum()))} hexágono más se separa del resto "
        "por sí solo"
        if int(separa.sum()) == 1
        else f"; {comun.numero(int(separa.sum()))} hexágonos más se separan del "
        "resto por sí solos"
    )
    + ". Un mapa invita a ver patrones aunque la señal sea débil: sirve "
    "para ubicar la ciudad, no para juzgar una calle o una cuadra."
)

controles = st.columns(2)
vista = controles[0].radio(
    "Vista", list(comun.VISTAS_MAPA), horizontal=True, key="vista_mapa_gi"
)
rango_pocos = hexagonos.loc[pocos, "n"]
nombres_clase = {
    clave: nombre
    + (
        f" ({int(rango_pocos.min())} a {int(rango_pocos.max())} siniestros)"
        if clave == "pocos" and not rango_pocos.empty
        else ""
    )
    for clave, (nombre, _) in CLASES_GI.items()
}
hexagonos["clase_txt"] = hexagonos["clase"].map(nombres_clase)
hover = [
    f"{comun.numero(f.n)} siniestros<br>{f.clase_txt}"
    + (
        "<br>También caliente por número de graves (Gi*)"
        if f.vecindario_caliente_conteo_gi
        else ""
    )
    for f in hexagonos.itertuples()
]
colores = {
    nombres_clase[clave]: color
    for clave, (_, color) in CLASES_GI.items()
    if (hexagonos["clase"] == clave).any()
}
mapa = comun.mapa_hexagonos(
    hexagonos, "clase_txt", "", hover, vista, categorico=colores
)
if vista == "Ciudad de Arica":
    # Los hexágonos de 10 o más siniestros están en el centro: más cerca.
    mapa.update_layout(
        map_center=dict(
            lat=float(hexagonos["lat_centro"].median()),
            lon=float(hexagonos["lon_centro"].median()),
        ),
        map_zoom=12.6,
    )
st.plotly_chart(mapa, width="stretch")
st.caption(
    "Fuentes del mapa: CONASET, a partir de registros de Carabineros (OS2) · "
    "© OpenStreetMap contributors (ODbL) · fondo © CARTO. Cada hexágono mide "
    "250 m de lado y solo aparecen los de 10 o más siniestros registrados; no "
    "se muestra ni el % ni el número de graves de cada uno."
)

comun.fuentes_pagina(
    "Resultados: experimentación (tablas e05, base nacional de siniestros "
    "2020-2024)."
)
