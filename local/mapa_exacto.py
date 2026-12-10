"""Visor local de siniestros con ubicaciones exactas.

USO LOCAL Y PRIVADO. Este visor NO forma parte de la app pública y no debe
desplegarse. Muestra coordenadas exactas de siniestros individuales; no
publiques los CSV que usa ni los subas al repositorio.

Los datos no vienen incluidos: hay que apuntar `SINIESTROS_DATOS` a una
carpeta local que contenga `base_integrada.csv`.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

RUTA_DATOS = Path(
    os.environ.get("SINIESTROS_DATOS", Path.cwd() / "datos" / "procesados")
)

st.set_page_config(
    page_title="Visor local de siniestros (privado)",
    page_icon="⚠️",
    layout="wide",
)


@st.cache_data(show_spinner=False)
def cargar_datos(ruta: str) -> pd.DataFrame:
    archivo = Path(ruta) / "base_integrada.csv"
    if not archivo.exists():
        raise FileNotFoundError(
            f"No existe {archivo}. Define SINIESTROS_DATOS o escribe la ruta "
            "en la barra lateral."
        )

    columnas = [
        "id_siniestro",
        "anio",
        "fecha",
        "hora",
        "comuna",
        "zona",
        "tipo_siniestro",
        "causa",
        "ubicacion",
        "grave",
        "lat",
        "lon",
    ]
    df = pd.read_csv(archivo, usecols=columnas)

    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
    df["anio"] = pd.to_numeric(df["anio"], errors="coerce").astype("Int64")
    df["hora"] = pd.to_numeric(df["hora"], errors="coerce").astype("Int64")
    df["grave"] = pd.to_numeric(df["grave"], errors="coerce").astype("Int64")
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")

    df = df.dropna(subset=["fecha", "anio", "lat", "lon"]).copy()
    df["anio"] = df["anio"].astype(int)
    df["hora_txt"] = df["hora"].map(
        lambda h: f"{int(h):02d}:00" if pd.notna(h) else "sin hora"
    )
    df["grave_etiqueta"] = df["grave"].map({0: "No grave", 1: "Grave"})
    return df


st.title("Visor local de siniestros con ubicaciones exactas")
st.error(
    "⚠️ **USO LOCAL Y PRIVADO.** Este visor muestra la ubicación exacta de "
    "siniestros individuales. No lo publiques, no lo compartas y no subas "
    "los CSV con coordenadas al repositorio. La app pública del proyecto usa "
    "hexágonos de 250 m para proteger a las personas involucradas."
)

with st.sidebar:
    st.header("Datos")
    ruta = st.text_input(
        "Carpeta de datos procesados",
        value=str(RUTA_DATOS),
        help="Debe contener base_integrada.csv. También puedes definir SINIESTROS_DATOS.",
    )
    st.caption("Este visor no modifica ni reemplaza la app pública.")

try:
    df = cargar_datos(ruta)
except Exception as exc:  # noqa: BLE001 - mostrar el error al usuario
    st.error(f"No se pudieron cargar los datos: {exc}")
    st.stop()

with st.sidebar:
    st.header("Filtros")
    anios = sorted(df["anio"].dropna().unique().tolist())
    sel_anios = st.multiselect("Año", anios, default=anios)

    comunas = sorted(df["comuna"].dropna().unique().tolist())
    sel_comunas = st.multiselect("Comuna", comunas, default=comunas)

    zonas = sorted(df["zona"].dropna().unique().tolist())
    sel_zonas = st.multiselect("Zona", zonas, default=zonas)

    tipos = sorted(df["tipo_siniestro"].dropna().unique().tolist())
    sel_tipos = st.multiselect("Tipo de siniestro", tipos, default=tipos)

    gravedad = st.radio(
        "Gravedad",
        ["Todas", "Solo graves", "Solo no graves"],
        index=0,
        horizontal=False,
    )

    st.divider()
    st.caption(
        "Fuente: CONASET, registros OS2 de Carabineros. "
        "Datos procesados localmente."
    )

mascara = (
    df["anio"].isin(sel_anios)
    & df["comuna"].isin(sel_comunas)
    & df["zona"].isin(sel_zonas)
    & df["tipo_siniestro"].isin(sel_tipos)
)
if gravedad == "Solo graves":
    mascara &= df["grave"] == 1
elif gravedad == "Solo no graves":
    mascara &= df["grave"] == 0

filtrado = df.loc[mascara].copy()

if filtrado.empty:
    st.warning("No hay siniestros con los filtros seleccionados.")
    st.stop()

total = len(filtrado)
graves = int(filtrado["grave"].sum())
pct = 100 * graves / total if total else 0.0

c1, c2, c3 = st.columns(3)
c1.metric("Siniestros visibles", f"{total:,}".replace(",", "."))
c2.metric("Graves", f"{graves:,}".replace(",", "."))
c3.metric("% graves", f"{pct:.2f} %")

st.subheader("Ubicaciones exactas")
fig = px.scatter_map(
    filtrado,
    lat="lat",
    lon="lon",
    color="grave_etiqueta",
    color_discrete_map={"No grave": "#4C78A8", "Grave": "#B83A2E"},
    category_orders={"grave_etiqueta": ["No grave", "Grave"]},
    hover_data={
        "fecha": True,
        "hora_txt": True,
        "comuna": True,
        "zona": True,
        "tipo_siniestro": True,
        "causa": True,
        "lat": ":.6f",
        "lon": ":.6f",
    },
    labels={
        "grave_etiqueta": "Gravedad",
        "hora_txt": "Hora",
        "tipo_siniestro": "Tipo",
        "fecha": "Fecha",
    },
    zoom=10.5,
    center={"lat": -18.47, "lon": -70.30},
    map_style="carto-positron",
    height=620,
    opacity=0.7,
)
fig.update_traces(marker=dict(size=8))
fig.update_layout(
    margin=dict(l=0, r=0, t=0, b=0),
    legend=dict(orientation="h", yanchor="bottom", y=0.01, x=0.01),
)
st.plotly_chart(fig, width="stretch")
st.caption(
    "Cada punto es un siniestro. El fondo es © OpenStreetMap contributors "
    "(ODbL) / © CARTO. No compartir esta vista."
)

st.subheader("Tabla local")
columnas_tabla = [
    "fecha",
    "hora_txt",
    "comuna",
    "zona",
    "tipo_siniestro",
    "causa",
    "grave_etiqueta",
    "lat",
    "lon",
]
st.dataframe(
    filtrado[columnas_tabla]
    .sort_values(["fecha", "hora_txt"])
    .rename(
        columns={
            "hora_txt": "hora",
            "tipo_siniestro": "tipo",
            "grave_etiqueta": "gravedad",
        }
    ),
    width="stretch",
    hide_index=True,
    height=320,
    column_config={
        "lat": st.column_config.NumberColumn("lat", format="%.6f"),
        "lon": st.column_config.NumberColumn("lon", format="%.6f"),
    },
)

st.info(
    "Esta vista es solo para análisis local. Si necesitas publicar algo, usa "
    "la app del proyecto, que muestra hexágonos agregados y no ubicaciones "
    "exactas."
)
