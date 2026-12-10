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
LADO_HEX_M_FINO = 100

# Rojo solo para lo grave; grises de asfalto para lo demás (igual que config.toml).
COLOR_GRAVE = "#C62B1E"
COLOR_NEUTRO = "#8A9296"
COLOR_OSCURO = "#2E3438"
COLOR_CLARO = "#E1E3E4"

# Íconos Material (monocromos), los mismos en todas las páginas.
ICONO_GRAVE = ":material/warning:"
ICONOS = {
    "inicio": ":material/home:",
    "tipos": ":material/traffic:",
    "cuando": ":material/schedule:",
    "donde": ":material/location_on:",
    "combinaciones": ":material/rule:",
    "anticipar": ":material/visibility:",
    "chile": ":material/compare_arrows:",
}

# Divisor como línea de eje de calzada. La tipografía y los colores van en
# .streamlit/config.toml.
ESTILO = """
<style>
hr { border: 0 !important; border-top: 3px dashed #B9BEC0 !important; }
h1 { letter-spacing: -0.01em; }
</style>
"""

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
    # La fuente la pone el tema de Streamlit; aquí solo tamaño y color de texto.
    figura.update_layout(
        separators=",.",
        height=alto,
        margin=dict(l=10, r=10, t=10, b=10),
        font=dict(size=14, color=COLOR_OSCURO),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )
    figura.update_xaxes(showgrid=False, zeroline=False)
    figura.update_yaxes(
        showgrid=False, zeroline=False, tickfont=dict(size=14, color=COLOR_OSCURO)
    )
    return figura


def barras(
    etiquetas: list[str],
    valores: list[float | None],
    textos: list[str],
    hovers: list[str],
    colores: list[str] | str = COLOR_NEUTRO,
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
    colores: list[str] | str | None = None,
) -> go.Figure:
    """«De cada 100, cuántos son graves» por categoría.

    La tabla trae ``pct_grave`` y ``n``. Con menos de 10 siniestros no se
    muestra el valor: dice «muy pocos casos». Sin ``colores``, todas las
    barras van en gris y la más alta en rojo.
    """
    pocos = [muy_pocos(n) for n in tabla["n"]]
    valores = [None if p else v for p, v in zip(pocos, tabla["pct_grave"])]
    if colores is None:
        conocidos = [v for v in valores if v is not None]
        mayor = max(conocidos, default=None)
        colores = [COLOR_GRAVE if v == mayor else COLOR_NEUTRO for v in valores]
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


def _vertices_hexagono(
    lat: float, lon: float, lado_m: float = LADO_HEX_M
) -> list[list[float]]:
    """Vértices de un hexágono de punta arriba de ``lado_m`` metros de lado.

    Los hexágonos se calcularon en UTM 19S. A esta escala basta con pasar los
    metros a grados con la aproximación local (el error es menor a 1 m).
    """
    metros_por_grado_lat = 110_574.0
    metros_por_grado_lon = 111_320.0 * math.cos(math.radians(lat))
    vertices = []
    for angulo in (30, 90, 150, 210, 270, 330, 30):
        radianes = math.radians(angulo)
        dx = lado_m * math.cos(radianes)
        dy = lado_m * math.sin(radianes)
        vertices.append(
            [lon + dx / metros_por_grado_lon, lat + dy / metros_por_grado_lat]
        )
    return vertices


def geojson_hexagonos(tabla: pd.DataFrame, lado_m: float = LADO_HEX_M) -> dict:
    caracteristicas = [
        {
            "type": "Feature",
            "id": fila.hex_id,
            "properties": {},
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    _vertices_hexagono(fila.lat_centro, fila.lon_centro, lado_m)
                ],
            },
        }
        for fila in tabla.itertuples()
    ]
    return {"type": "FeatureCollection", "features": caracteristicas}


def mapa_hexagonos(
    tabla: pd.DataFrame,
    vista: str,
    lado_m: float = LADO_HEX_M,
    destacados: pd.Series | None = None,
) -> go.Figure:
    """Hexágonos de ``lado_m`` metros de lado.

    ``tabla`` trae ``hex_id``, ``lat_centro``, ``lon_centro`` y ``n``. Sin
    ``destacados`` los hexágonos van en grises según cuántos siniestros hubo.
    Con ``destacados`` (booleana, mismo índice) todos van en un solo gris y los
    marcados por el análisis espacial, en rojo. El mapa no pinta ni muestra el
    % de graves de ningún hexágono.
    """
    tabla = tabla.reset_index(drop=True)
    por_cantidad = destacados is None
    geojson = geojson_hexagonos(tabla, lado_m)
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
                showlegend=bool(nombre),
                colorbar=dict(title=dict(text="Siniestros"), thickness=12),
            )
        )

    hover = [f"{numero(n)} siniestros" for n in tabla["n"]]
    if por_cantidad:
        capa(
            tabla,
            tabla["n"],
            [[0, COLOR_CLARO], [1, COLOR_OSCURO]],
            hover,
            "",
            0.8,
            True,
        )
    else:
        capa(
            tabla,
            [0] * len(tabla),
            [[0, "#B9BEC0"], [1, "#B9BEC0"]],
            hover,
            "",
            0.7,
            False,
        )
        rojos = tabla[destacados.reset_index(drop=True)]
        if not rojos.empty:
            capa(
                rojos,
                [1] * len(rojos),
                [[0, COLOR_GRAVE], [1, COLOR_GRAVE]],
                [
                    f"{numero(n)} siniestros<br>más graves de lo esperado"
                    for n in rojos["n"]
                ],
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
        font=dict(color=COLOR_OSCURO),
        paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=0.01, x=0.01),
    )
    return figura


def pie_mapa(lado_m: int = LADO_HEX_M) -> None:
    """Atribución obligatoria bajo el mapa, en el cuerpo de la página."""
    st.caption(
        f"Mapa: {FUENTE}. © OpenStreetMap contributors (ODbL), fondo © CARTO. "
        f"Cada hexágono tiene {lado_m} m de lado y solo se muestran los que "
        "reúnen 2 o más siniestros."
    )


# ---------------------------------------------------------------------------
# Elementos comunes de página
# ---------------------------------------------------------------------------


def barra_lateral() -> None:
    st.html(ESTILO)
    with st.sidebar:
        st.caption(
            "Siniestros de tránsito en Arica y Parinacota, 2020-2024. "
            f"Datos: {FUENTE}."
        )


def como_leerlo(texto: str) -> None:
    """Una línea bajo cada gráfico."""
    st.caption(f"Cómo leerlo: {texto}")


def nota(texto: str) -> None:
    """Cierre de página: la única advertencia que importa en esa página."""
    st.divider()
    st.caption(f"{texto} {NOTA_GENERAL}")
