"""Funciones y textos compartidos por las páginas de la aplicación.

La aplicación solo lee ``app/datos_app/``, que genera
``scripts/exportar_app.py``. No entrena ni carga modelos.
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent
DATOS = CARPETA_APP / "datos_app"
CODIFICACION = "utf-8-sig"

MINIMO_PCT_HEX = 10
LADO_HEX_M = 250
# Nota que acompaña a todo mapa de hexágonos (páginas 1, 3 y 6).
NOTA_PCT_HEXAGONO = (
    "El % de graves de un hexágono es descriptivo, no una predicción: con 10 a "
    "29 siniestros su intervalo de confianza es ancho, y las diferencias entre "
    "hexágonos vecinos pueden deberse a pocos casos."
)

COLOR_GRAVE = "#B83A2E"
COLOR_NEUTRO = "#4A6670"
COLOR_SIN_DATO = "#BDBDBD"
PALETA = ["#4A6670", "#B83A2E", "#D08C3C", "#5F8F5A", "#7A5C8E", "#8C8C8C"]

AUTORES = "Cristhian Sánchez, Joshua Jara y Fabian Quezada"

RQ = {
    "RQ1": (
        "¿Qué atributos del siniestro, del conductor y de la vía se asocian a "
        "que un siniestro sea grave, y cuánto mejora la clasificación al sumar "
        "la información del parte policial, del conductor y de OSM?"
    ),
    "RQ2": (
        "¿Qué tipologías de siniestros existen en Arica y Parinacota, dónde se "
        "concentran y cómo se distribuye la gravedad en cada una?"
    ),
    "RQ3": (
        "¿Qué combinaciones de condiciones (tipo, causa, horario, zona, vía y "
        "conductor) se asocian con que un siniestro sea grave, y cuáles de "
        "ellas se repiten en los distintos años del período 2020-2024?"
    ),
}

CITA_CONASET = (
    "CONASET, Base de Siniestros y Base de Personas y Vehículos, a partir de "
    "registros de Carabineros (OS2), ArcGIS Hub, descarga del 10-11-2026."
)
CITA_OSM = "© OpenStreetMap contributors (ODbL)."

# La limitación de OSM lleva {pct_velocidad}, que ``limitaciones()`` rellena
# con el % de siniestros sin velocidad máxima leído de los datos.
_LIMITACIONES = [
    "Son siniestros registrados por Carabineros. Los casos que no llegan al "
    "parte no están, y CONASET cuenta como fallecidos solo a quienes mueren "
    "dentro de las 48 horas.",
    "Tipo, causa y ubicación se anotan después del siniestro. Los modelos y "
    "las reglas describen asociaciones; no anticipan siniestros ni prueban "
    "causas.",
    "Los ilesos casi no se registran: los porcentajes por rol valen solo para "
    "las personas registradas y no son un riesgo de la población.",
    "OpenStreetMap es una captura de 2026, posterior a los siniestros, y sus "
    "etiquetas están incompletas (la velocidad máxima falta en el "
    "{pct_velocidad} de los siniestros). Los nulos se dejan como "
    "«desconocido».",
    "No hay datos de población, tránsito ni parque vehicular: no se calculan "
    "tasas por habitante ni por kilómetro.",
    "El registro de fugas y de vehículos de dos ruedas cambió desde 2023, y "
    "2020-2021 estuvieron afectados por restricciones de movilidad.",
    "Las diferencias con el resto del país pueden deberse en parte a qué tan "
    "completo es el registro en cada región.",
]

NOMBRES_MODELOS = {
    "dummy": "Línea base (Dummy)",
    "logistica": "Regresión logística",
    "arbol": "Árbol de decisión",
    "random_forest": "Random Forest",
    "hgb": "Gradient boosting (HGB)",
}
NOMBRES_TRATAMIENTOS = {
    "sin_corregir": "Sin corregir",
    "class_weight": "Peso por clase",
    "smotenc": "SMOTENC",
}
NOMBRES_METRICAS = {
    "pr_auc": "PR-AUC",
    "roc_auc": "ROC-AUC",
    "f1": "F1",
    "recall": "Recall de grave",
    "precision": "Precisión",
    "brier": "Brier",
}
NOMBRES_GRUPOS_VARIABLES = {
    "base": "Base (cuándo y dónde)",
    "parte": "Parte policial",
    "conductor": "Conductor",
    "osm": "Vía (OpenStreetMap)",
}


# ---------------------------------------------------------------------------
# Carga de datos
# ---------------------------------------------------------------------------


@st.cache_data(show_spinner=False)
def cargar_csv(relativo: str) -> pd.DataFrame:
    """Lee un CSV de ``datos_app/`` (ruta relativa con ``/``)."""
    return pd.read_csv(DATOS / relativo, encoding=CODIFICACION)


@st.cache_data(show_spinner=False)
def cargar_json(relativo: str) -> dict:
    return json.loads((DATOS / relativo).read_text(encoding="utf-8"))


def limitaciones() -> list[str]:
    """Limitaciones comunes, con las cifras leídas de ``datos_app/``."""
    siniestros = cargar_csv("exploracion/siniestros.csv")
    pct_velocidad = 100.0 * siniestros["maxspeed"].isna().mean()
    return [
        texto.replace("{pct_velocidad}", porcentaje(pct_velocidad))
        for texto in _LIMITACIONES
    ]


FRANJAS = [
    (0, 6, "Madrugada (0 a 6 h)"),
    (7, 12, "Mañana (7 a 12 h)"),
    (13, 19, "Tarde (13 a 19 h)"),
    (20, 23, "Noche (20 a 23 h)"),
]


def _franja(hora: float) -> str:
    for desde, hasta, nombre in FRANJAS:
        if desde <= hora <= hasta:
            return nombre
    return "Desconocida"


def _edad_tramo(edad: float) -> str:
    if pd.isna(edad):
        return "Desconocida"
    if edad < 25:
        return "Menos de 25"
    if edad < 45:
        return "25 a 44"
    if edad < 65:
        return "45 a 64"
    return "65 o más"


@st.cache_data(show_spinner=False)
def cargar_siniestros() -> pd.DataFrame:
    """Siniestros 2020-2024 con columnas derivadas para la exploración."""
    tabla = cargar_csv("exploracion/siniestros.csv").copy()
    tabla["franja"] = tabla["hora"].map(_franja)
    tabla["edad_tramo"] = tabla["edad_conductor"].map(_edad_tramo)
    tabla["velocidad"] = tabla["maxspeed"].map(
        lambda v: "Desconocida" if pd.isna(v) else f"{int(v)} km/h"
    )
    tabla["pistas"] = tabla["lanes"].map(
        lambda v: "Desconocido" if pd.isna(v) else f"{int(v)}"
    )
    tabla["en_ruta_txt"] = tabla["en_ruta"].map({1: "En ruta", 0: "Calle"})
    tabla["motocicleta_txt"] = tabla["motocicleta"].map({1: "Sí", 0: "No"})
    tabla["sexo_txt"] = tabla["sexo_conductor"].fillna("Sin conductor")
    tabla["vehiculo_txt"] = tabla["vehiculo_conductor"].fillna("Sin conductor")
    tabla["anio_txt"] = tabla["anio"].astype(str)
    return tabla


# ---------------------------------------------------------------------------
# Estadística
# ---------------------------------------------------------------------------


def wilson(exitos: float, n: float) -> tuple[float, float]:
    """Intervalo de Wilson al 95 % (0 a 1). Igual que ``siniestros.evaluacion``.

    Se repite aquí porque la aplicación no instala scikit-learn.
    """
    if n == 0:
        return (float("nan"), float("nan"))
    z = 1.959964
    proporcion = exitos / n
    denominador = 1.0 + z**2 / n
    centro = (proporcion + z**2 / (2.0 * n)) / denominador
    margen = (
        z
        * math.sqrt(proporcion * (1.0 - proporcion) / n + z**2 / (4.0 * n**2))
        / denominador
    )
    return (max(0.0, centro - margen), min(1.0, centro + margen))


def tasa_graves(tabla: pd.DataFrame, columna: str) -> pd.DataFrame:
    """Siniestros, graves y % de graves con IC de Wilson por categoría."""
    resumen = (
        tabla.groupby(columna, dropna=False)["grave"]
        .agg(n="size", graves="sum")
        .reset_index()
    )
    intervalos = [wilson(g, n) for g, n in zip(resumen["graves"], resumen["n"])]
    resumen["pct"] = 100.0 * resumen["graves"] / resumen["n"]
    resumen["ic_inf"] = [100.0 * i[0] for i in intervalos]
    resumen["ic_sup"] = [100.0 * i[1] for i in intervalos]
    return resumen


# ---------------------------------------------------------------------------
# Formato en español
# ---------------------------------------------------------------------------


def numero(valor: float, decimales: int = 0) -> str:
    """Número con punto de miles y coma decimal: 6.129 o 0,375."""
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return "s/d"
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "§").replace(".", ",").replace("§", ".")


def porcentaje(valor: float, decimales: int = 1) -> str:
    return f"{numero(valor, decimales)} %"


def intervalo(inferior: float, superior: float, decimales: int = 1) -> str:
    return f"{numero(inferior, decimales)} a {numero(superior, decimales)}"


def nombre_conjunto(conjunto: str) -> str:
    return conjunto.replace("+", " + ")


def formatear(tabla: pd.DataFrame, decimales: dict[str, int]) -> pd.DataFrame:
    """Copia de la tabla con las columnas numéricas como texto en español."""
    resultado = tabla.copy()
    for columna, cifras in decimales.items():
        resultado[columna] = resultado[columna].map(
            lambda v, c=cifras: numero(v, c)
        )
    return resultado


def diferencia_pp(
    valor: float, inferior: float, superior: float, decimales: int = 1
) -> str:
    """Diferencia en puntos porcentuales con signo e IC: +2,5 pp (IC 1,7 a 3,4)."""

    def con_signo(v: float) -> str:
        return numero(v, decimales).replace("-", "−")

    signo = "+" if valor > 0 else ""
    return (
        f"{signo}{con_signo(valor)} pp "
        f"(IC 95 % {con_signo(inferior)} a {con_signo(superior)})"
    )


def estilo_figura(figura: go.Figure, alto: int = 420) -> go.Figure:
    """Formato común: coma decimal, márgenes cortos y leyenda arriba."""
    figura.update_layout(
        separators=",.",
        height=alto,
        margin=dict(l=10, r=10, t=40, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        font=dict(size=13),
        plot_bgcolor="white",
    )
    figura.update_xaxes(gridcolor="#E6E6E6", zerolinecolor="#BDBDBD")
    figura.update_yaxes(gridcolor="#E6E6E6", zerolinecolor="#BDBDBD")
    return figura


def barras_tasa(
    resumen: pd.DataFrame, columna: str, referencia: float, titulo: str
) -> go.Figure:
    """Barras horizontales de % de graves con su IC 95 % y la tasa general."""
    orden = resumen.sort_values("pct", kind="stable")
    figura = go.Figure(
        go.Bar(
            x=orden["pct"],
            y=orden[columna].astype(str),
            orientation="h",
            marker_color=COLOR_GRAVE,
            error_x=dict(
                type="data",
                symmetric=False,
                array=orden["ic_sup"] - orden["pct"],
                arrayminus=orden["pct"] - orden["ic_inf"],
                color="#555555",
            ),
            customdata=np.stack(
                [orden["n"], orden["graves"], orden["ic_inf"], orden["ic_sup"]],
                axis=-1,
            ),
            hovertemplate=(
                "%{y}<br>%{x:.1f} % graves"
                "<br>IC 95 %: %{customdata[2]:.1f} a %{customdata[3]:.1f}"
                "<br>%{customdata[1]} graves de %{customdata[0]}<extra></extra>"
            ),
        )
    )
    figura.add_vline(
        x=referencia,
        line_dash="dash",
        line_color="#333333",
        annotation_text=f"Selección: {numero(referencia, 1)} %",
        annotation_position="bottom right",
    )
    figura.update_layout(title=titulo, xaxis_title="% de siniestros graves")
    alto = max(300, 60 + 34 * len(orden))
    return estilo_figura(figura, alto=min(alto, 900))


# ---------------------------------------------------------------------------
# Mapas de hexágonos
# ---------------------------------------------------------------------------

VISTAS_MAPA = {
    "Ciudad de Arica": dict(lat=-18.475, lon=-70.300, zoom=11.3),
    "Región completa": dict(lat=-18.45, lon=-69.75, zoom=7.4),
}


def _vertices_hexagono(lat: float, lon: float) -> list[list[float]]:
    """Vértices de un hexágono de punta arriba de 250 m de lado.

    Los hexágonos se calcularon en UTM 19S. A esta escala basta con pasar los
    metros a grados con la aproximación local (el error es menor a 1 m).
    """
    metros_por_grado_lat = 110_574.0
    metros_por_grado_lon = 111_320.0 * math.cos(math.radians(lat))
    vertices = []
    for angulo in (30, 90, 150, 210, 270, 330, 30):
        radianes = math.radians(angulo)
        dx = LADO_HEX_M * math.cos(radianes)
        dy = LADO_HEX_M * math.sin(radianes)
        vertices.append(
            [lon + dx / metros_por_grado_lon, lat + dy / metros_por_grado_lat]
        )
    return vertices


def geojson_hexagonos(tabla: pd.DataFrame) -> dict:
    caracteristicas = [
        {
            "type": "Feature",
            "id": fila.hex_id,
            "properties": {},
            "geometry": {
                "type": "Polygon",
                "coordinates": [_vertices_hexagono(fila.lat_centro, fila.lon_centro)],
            },
        }
        for fila in tabla.itertuples()
    ]
    return {"type": "FeatureCollection", "features": caracteristicas}


def mapa_hexagonos(
    tabla: pd.DataFrame,
    color: str,
    titulo_color: str,
    texto_hover: list[str],
    vista: str,
    categorico: dict[object, str] | None = None,
) -> go.Figure:
    """Mapa de hexágonos sobre fondo CARTO.

    ``color`` es la columna que pinta cada celda. Las celdas sin valor (por
    ejemplo, % de graves con menos de 10 siniestros) se dibujan en gris.
    ``texto_hover`` trae una línea por hexágono. Con ``categorico`` (valor →
    color) se dibuja una capa por categoría.
    """
    tabla = tabla.reset_index(drop=True).copy()
    tabla["_hover"] = texto_hover
    geojson = geojson_hexagonos(tabla)
    figura = go.Figure()

    def capa(parte, z, escala, mostrar_escala, nombre, opacidad=0.75):
        figura.add_trace(
            go.Choroplethmap(
                geojson=geojson,
                featureidkey="id",
                locations=parte["hex_id"],
                z=z,
                colorscale=escala,
                showscale=mostrar_escala,
                marker_opacity=opacidad,
                marker_line_width=0.4,
                marker_line_color="white",
                text=parte["_hover"],
                hovertemplate="%{text}<extra></extra>",
                name=nombre,
                showlegend=not mostrar_escala and nombre != "",
                colorbar=dict(title=dict(text=titulo_color), thickness=12),
            )
        )

    if categorico:
        for valor, tono in categorico.items():
            parte = tabla[tabla[color] == valor]
            if parte.empty:
                continue
            capa(
                parte,
                [1] * len(parte),
                [[0, tono], [1, tono]],
                False,
                f"{titulo_color} {valor}",
            )
    else:
        sin_valor = tabla[tabla[color].isna()]
        con_valor = tabla[tabla[color].notna()]
        if not sin_valor.empty:
            capa(
                sin_valor,
                [0] * len(sin_valor),
                [[0, COLOR_SIN_DATO], [1, COLOR_SIN_DATO]],
                False,
                "Sin dato (menos de 10 siniestros)",
                opacidad=0.5,
            )
        if not con_valor.empty:
            capa(con_valor, con_valor[color], "YlOrRd", True, "")

    centro = VISTAS_MAPA[vista]
    figura.update_layout(
        map_style="carto-positron",
        map_center=dict(lat=centro["lat"], lon=centro["lon"]),
        map_zoom=centro["zoom"],
        margin=dict(l=0, r=0, t=0, b=0),
        height=520,
        separators=",.",
        legend=dict(orientation="h", yanchor="bottom", y=0.01, x=0.01),
    )
    return figura


def pie_mapa() -> None:
    """Atribución obligatoria bajo cada mapa, en el cuerpo de la página."""
    st.caption(
        "Fuentes del mapa: CONASET, a partir de registros de Carabineros (OS2) · "
        "© OpenStreetMap contributors (ODbL) · fondo © CARTO. Cada hexágono "
        "mide 250 m de lado y solo se muestran los que tienen 2 o más "
        "siniestros; el % de graves se muestra solo con 10 o más. "
        + NOTA_PCT_HEXAGONO
    )


# ---------------------------------------------------------------------------
# Elementos comunes de página
# ---------------------------------------------------------------------------


def barra_lateral() -> None:
    with st.sidebar:
        st.markdown("**Siniestros de tránsito en Arica y Parinacota, 2020-2024**")
        st.caption(
            "Datos: CONASET, a partir de registros de Carabineros (OS2). "
            "Vía: © OpenStreetMap contributors (ODbL)."
        )
        st.caption(f"Equipo: {AUTORES}.")


def aviso_sesgo_registro() -> None:
    """Cómo leer los % de las páginas que comparan Arica con el país."""
    st.info(
        "**Cómo leer estas cifras.** Cada número es el **% de los siniestros "
        "registrados que fueron graves**, con su intervalo de confianza (IC) "
        "al 95 % y el número de siniestros (n). No mide cuántos siniestros "
        "ocurren ni cuánto le pasa a una persona: no hay datos de población "
        "ni de tránsito. «Más grave» o «menos grave» se escribe solo cuando el "
        "intervalo lo sostiene; si no, dice «sin diferencia clara». Hay un "
        "**sesgo de registro**: solo están los siniestros que llegaron al "
        "parte de Carabineros, y qué tan completo es ese registro puede "
        "variar entre regiones. Parte de las diferencias entre Arica y el "
        "país puede venir de ahí."
    )


def fuentes_pagina(texto_extra: str = "") -> None:
    """Pie de página con las fuentes de los datos de la página."""
    st.divider()
    st.caption(f"Fuentes: {CITA_CONASET} Datos de la vía: {CITA_OSM} {texto_extra}")
