"""Funciones y textos compartidos por las páginas de la aplicación.

La aplicación solo lee ``app/datos_app/``, que genera
``scripts/exportar_app.py``. No entrena ni carga modelos.
"""

import math
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent
DATOS = CARPETA_APP / "datos_app"
CODIFICACION = "utf-8-sig"

# Con menos siniestros no se muestra ninguna cifra de graves.
MINIMO_N = 10
LADO_HEX_M = 250

COLOR_GRAVE = "#B83A2E"
COLOR_NEUTRO = "#9AA5A9"
COLOR_OSCURO = "#4A6670"

# Los mismos iconos en todas las páginas.
ICONO_GRAVE = "⚠️"
ICONOS = {
    "tipos": "🚦",
    "cuando": "🕒",
    "donde": "📍",
    "combinaciones": "🔗",
    "anticipar": "🔎",
    "chile": "🗺️",
}

FUENTE = "CONASET, a partir de registros de Carabineros (OS2)"
NOTA_GENERAL = (
    "Esta app describe siniestros registrados; no calcula tu riesgo personal."
)


# ---------------------------------------------------------------------------
# Datos y formato
# ---------------------------------------------------------------------------


@st.cache_data(show_spinner=False)
def cargar_csv(relativo: str) -> pd.DataFrame:
    """Lee un CSV de ``datos_app/`` (ruta relativa con ``/``)."""
    return pd.read_csv(DATOS / relativo, encoding=CODIFICACION)


def numero(valor: float, decimales: int = 0) -> str:
    """Número con punto de miles y coma decimal: 6.129 o 11,8."""
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return "s/d"
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "§").replace(".", ",").replace("§", ".")


def porcentaje(valor: float, decimales: int = 1) -> str:
    return f"{numero(valor, decimales)} %"


def de_cada_100(valor: float) -> str:
    return f"{numero(valor)} de cada 100"


def muy_pocos(n: float) -> bool:
    return n < MINIMO_N


# ---------------------------------------------------------------------------
# Gráficos simples
# ---------------------------------------------------------------------------


def estilo_figura(figura: go.Figure, alto: int) -> go.Figure:
    figura.update_layout(
        separators=",.",
        height=alto,
        margin=dict(l=10, r=10, t=10, b=10),
        font=dict(size=14),
        plot_bgcolor="white",
        showlegend=False,
    )
    return figura


def barras(
    etiquetas: list[str],
    valores: list[float | None],
    textos: list[str],
    hovers: list[str],
    colores: list[str] | str = COLOR_GRAVE,
) -> go.Figure:
    """Barras horizontales sin ejes, con el texto al final de cada barra."""
    conocidos = [v for v in valores if v is not None and not math.isnan(v)]
    figura = go.Figure(
        go.Bar(
            x=valores,
            y=etiquetas,
            orientation="h",
            marker_color=colores,
            text=textos,
            textposition="outside",
            cliponaxis=False,
            hovertext=hovers,
            hoverinfo="text",
        )
    )
    figura.update_layout(
        yaxis=dict(autorange="reversed", automargin=True),
        xaxis=dict(visible=False, range=[0, max(conocidos, default=1) * 1.6]),
    )
    return estilo_figura(figura, 60 + 46 * len(etiquetas))


def barras_graves(
    tabla: pd.DataFrame,
    columna: str,
    colores: list[str] | str = COLOR_GRAVE,
) -> go.Figure:
    """«De cada 100, cuántos son graves» por categoría.

    La tabla trae ``pct_grave`` y ``n``. Con menos de 10 siniestros no se
    muestra el valor: dice «muy pocos casos».
    """
    pocos = [muy_pocos(n) for n in tabla["n"]]
    valores = [None if p else v for p, v in zip(pocos, tabla["pct_grave"])]
    textos = [
        "muy pocos casos" if p else de_cada_100(v) for p, v in zip(pocos, valores)
    ]
    hovers = [f"{numero(n)} siniestros registrados" for n in tabla["n"]]
    return barras(list(tabla[columna]), valores, textos, hovers, colores)


def mostrar(figura: go.Figure) -> None:
    st.plotly_chart(figura, width="stretch", config=dict(displayModeBar=False))


# ---------------------------------------------------------------------------
# Mapa de hexágonos
# ---------------------------------------------------------------------------

VISTAS_MAPA = {
    "Ciudad de Arica": dict(lat=-18.475, lon=-70.300, zoom=11.3),
    "Toda la región": dict(lat=-18.45, lon=-69.75, zoom=7.4),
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
    tabla: pd.DataFrame, destacados: pd.Series, vista: str
) -> go.Figure:
    """Hexágonos en gris según cuántos siniestros hubo; los destacados en rojo.

    ``tabla`` trae ``hex_id``, ``lat_centro``, ``lon_centro`` y ``n``.
    ``destacados`` (booleana, mismo índice) marca los hexágonos que el análisis
    espacial señaló con más graves de lo esperado. El mapa no pinta ni muestra
    el % de graves de ningún hexágono.
    """
    tabla = tabla.reset_index(drop=True)
    destacados = destacados.reset_index(drop=True)
    geojson = geojson_hexagonos(tabla)
    figura = go.Figure()

    def capa(parte, z, escala, hover, nombre, opacidad, con_escala):
        figura.add_trace(
            go.Choroplethmap(
                geojson=geojson,
                featureidkey="id",
                locations=parte["hex_id"],
                z=z,
                zmin=0 if con_escala else None,
                zmax=float(tabla["n"].quantile(0.95)) if con_escala else None,
                colorscale=escala,
                showscale=con_escala,
                marker_opacity=opacidad,
                marker_line_width=0.4,
                marker_line_color="white",
                text=hover,
                hovertemplate="%{text}<extra></extra>",
                name=nombre,
                showlegend=not con_escala,
                colorbar=dict(title=dict(text="Siniestros"), thickness=12),
            )
        )

    capa(
        tabla,
        tabla["n"],
        [[0, "#E8ECED"], [1, COLOR_OSCURO]],
        [f"{numero(n)} siniestros" for n in tabla["n"]],
        "",
        0.75,
        True,
    )
    rojos = tabla[destacados]
    if not rojos.empty:
        capa(
            rojos,
            [1] * len(rojos),
            [[0, COLOR_GRAVE], [1, COLOR_GRAVE]],
            [f"{numero(n)} siniestros<br>más graves de lo esperado" for n in rojos["n"]],
            "Más graves de lo esperado",
            0.9,
            False,
        )

    centro = VISTAS_MAPA[vista]
    figura.update_layout(
        map_style="carto-positron",
        map_center=dict(lat=centro["lat"], lon=centro["lon"]),
        map_zoom=centro["zoom"],
        margin=dict(l=0, r=0, t=0, b=0),
        height=460,
        separators=",.",
        legend=dict(orientation="h", yanchor="bottom", y=0.01, x=0.01),
    )
    return figura


def pie_mapa() -> None:
    """Atribución obligatoria bajo el mapa, en el cuerpo de la página."""
    st.caption(
        f"Mapa: {FUENTE} · © OpenStreetMap contributors (ODbL) · fondo © CARTO. "
        "Cada hexágono mide 250 m y solo se muestran los que tienen 2 o más "
        "siniestros."
    )


# ---------------------------------------------------------------------------
# Elementos comunes de página
# ---------------------------------------------------------------------------


def barra_lateral() -> None:
    with st.sidebar:
        st.markdown("**Siniestros de tránsito en Arica y Parinacota, 2020-2024**")
        st.caption(f"Datos: {FUENTE}.")


def como_leerlo(texto: str) -> None:
    """Una línea bajo cada gráfico."""
    st.caption(f"Cómo leerlo: {texto}")


def nota(texto: str) -> None:
    """Cierre de página: la única advertencia que importa en esa página."""
    st.divider()
    st.caption(f"{texto} {NOTA_GENERAL}")
