"""Módulo 4. Clustering: tipologías y zonas de concentración (RQ2)."""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

METRICAS_K = {
    "silueta": ("Silueta", "Mayor es mejor"),
    "davies_bouldin": ("Davies-Bouldin", "Menor es mejor"),
    "calinski_harabasz": ("Calinski-Harabasz", "Mayor es mejor"),
    "ari_bootstrap_medio": ("ARI bootstrap medio (estabilidad)", "Mayor es mejor"),
    "ari_bootstrap_minimo": ("ARI bootstrap mínimo", "Mayor es mejor"),
    "caida_inercia_pct": ("Caída de la inercia (%)", "Buscar un codo"),
}
COMPARACIONES_ESTABILIDAD = {
    "bootstrap_vs_ajuste_completo": (
        "50 ajustes con remuestreo frente al ajuste completo"
    ),
    "bootstrap_entre_pares": "Pares de ajustes con remuestreo",
    "prueba_centroides_vs_ajuste_solo_prueba": (
        "Prueba: centroides del entrenamiento frente a un ajuste solo con la "
        "prueba"
    ),
    "peso_igualado_entrenamiento": (
        "Variables 0/1 con el peso igualado al bloque numérico (entrenamiento)"
    ),
    "peso_igualado_prueba": "Lo mismo, en la prueba",
}
FRANJAS = {
    "madrugada": "madrugada",
    "manana": "mañana",
    "tarde": "tarde",
    "noche": "noche",
}
COLORES_GRUPOS = {0: "#4A6670", 1: "#D08C3C", 2: "#5F8F5A", 3: "#B83A2E"}

comun.barra_lateral()
seleccion_k = comun.cargar_csv("clustering/seleccion_k.csv")
perfiles = comun.cargar_csv("clustering/perfiles_kmeans.csv")
estabilidad = comun.cargar_csv("clustering/estabilidad.csv")
zonas = comun.cargar_csv("clustering/zonas_densas_hex.csv")

k_elegido = len(perfiles)
total_siniestros = int(perfiles["n"].sum())
pct_global = 100.0 * perfiles["graves"].sum() / total_siniestros


def descripcion(fila: pd.Series) -> str:
    return (
        f"{fila['zona_dominante'].capitalize()}, "
        f"{fila['tipo_dominante'].lower()}, vía {fila['clase_via_dominante']}, "
        f"velocidad {fila['velocidad_dominante']}, de "
        f"{FRANJAS.get(fila['franja_dominante'], fila['franja_dominante'])}"
    )


perfiles = perfiles.copy()
perfiles["descripcion"] = perfiles.apply(descripcion, axis=1)
perfiles["etiqueta"] = "Grupo " + perfiles["grupo_kmeans"].astype(str)

st.title("Clustering: tipologías y zonas de concentración")
st.markdown(f"**RQ2.** {comun.RQ['RQ2']}")
st.markdown(
    "El clustering agrupa siniestros parecidos **sin decirle al algoritmo "
    "cuáles son graves**; la gravedad se usa después, para describir los "
    "grupos. Se usaron dos enfoques:\n\n"
    "- **k-means**, que agrupa por semejanza de características (hora, tipo, "
    "zona, vía y distancias) y da tipologías.\n"
    "- **DBSCAN y HDBSCAN**, que agrupan por cercanía en el mapa y dan zonas "
    "de concentración."
)

# ---------------------------------------------------------------------------
# Elección de k
# ---------------------------------------------------------------------------
st.header("1. Cuántos grupos")
metrica_k = st.selectbox(
    "Medida",
    list(METRICAS_K),
    format_func=lambda m: METRICAS_K[m][0],
    key="metrica_k",
)
figura = go.Figure(
    go.Scatter(
        x=seleccion_k["k"],
        y=seleccion_k[metrica_k],
        mode="lines+markers",
        name="Valor para cada k",
        line=dict(color=comun.COLOR_NEUTRO),
        hovertemplate="k = %{x}: %{y:.3f}<extra></extra>",
    )
)
elegido = seleccion_k[seleccion_k["k"] == k_elegido]
figura.add_trace(
    go.Scatter(
        x=elegido["k"],
        y=elegido[metrica_k],
        mode="markers",
        marker=dict(size=14, color=comun.COLOR_GRAVE),
        name=f"k elegido = {k_elegido}",
        hoverinfo="skip",
    )
)
figura.update_layout(
    xaxis_title="Número de grupos (k)",
    yaxis_title=METRICAS_K[metrica_k][0],
    showlegend=True,
)
st.plotly_chart(comun.estilo_figura(figura, alto=360), width="stretch")
fila_k = elegido.iloc[0] if not elegido.empty else None
fila_2 = seleccion_k[seleccion_k["k"] == 2]
if fila_k is not None and not fila_2.empty:
    st.caption(
        f"{METRICAS_K[metrica_k][1]}. Con k = 2 la silueta es la mejor "
        f"({comun.numero(fila_2['silueta'].iloc[0], 3)}), pero solo separa lo "
        f"rural de lo urbano. Se eligió k = {k_elegido}, el mayor k con una "
        f"partición estable (ARI medio "
        f"{comun.numero(fila_k['ari_bootstrap_medio'], 3)}, mínimo "
        f"{comun.numero(fila_k['ari_bootstrap_minimo'], 3)}). Su silueta de "
        f"{comun.numero(fila_k['silueta'], 3)} indica una estructura débil: "
        "son descripciones útiles, no grupos bien separados."
    )

# ---------------------------------------------------------------------------
# Perfiles
# ---------------------------------------------------------------------------
st.header(f"2. Los {k_elegido} grupos y su gravedad")
figura = go.Figure(
    go.Bar(
        x=perfiles["pct_grave"],
        y=perfiles["etiqueta"],
        orientation="h",
        marker_color=[
            COLORES_GRUPOS.get(g, comun.COLOR_NEUTRO) for g in perfiles["grupo_kmeans"]
        ],
        error_x=dict(
            type="data",
            symmetric=False,
            array=perfiles["ic95_superior"] - perfiles["pct_grave"],
            arrayminus=perfiles["pct_grave"] - perfiles["ic95_inferior"],
            color="#555555",
        ),
        customdata=perfiles[["descripcion", "n"]].values,
        hovertemplate=(
            "%{y}: %{x:.1f} % graves<br>%{customdata[0]}"
            "<br>%{customdata[1]} siniestros<extra></extra>"
        ),
    )
)
figura.add_vline(
    x=pct_global,
    line_dash="dash",
    line_color="#333333",
    annotation_text=f"Total: {comun.numero(pct_global, 1)} %",
    annotation_position="top",
)
figura.update_layout(
    xaxis_title="% de graves (IC 95 % de Wilson)",
    yaxis=dict(autorange="reversed"),
)
st.plotly_chart(comun.estilo_figura(figura, alto=320), width="stretch")

tabla = pd.DataFrame(
    {
        "Grupo": perfiles["grupo_kmeans"],
        "Descripción (rasgos más frecuentes)": perfiles["descripcion"],
        "Siniestros": perfiles["n"].map(comun.numero),
        "% graves": perfiles["pct_grave"].map(lambda v: comun.numero(v, 1)),
        "IC 95 %": [
            comun.intervalo(i, s)
            for i, s in zip(perfiles["ic95_inferior"], perfiles["ic95_superior"])
        ],
        "Lift": perfiles["lift_grave"].map(lambda v: comun.numero(v, 2)),
        "% graves entren. / prueba": [
            f"{comun.numero(e, 1)} / {comun.numero(p, 1)}"
            for e, p in zip(
                perfiles["pct_grave_entrenamiento"], perfiles["pct_grave_prueba"]
            )
        ],
    }
)
st.dataframe(tabla, hide_index=True, width="stretch")

grupo_detalle = st.selectbox(
    "Ver el detalle de un grupo",
    list(perfiles["grupo_kmeans"]),
    format_func=lambda g: f"Grupo {g}",
    key="grupo_detalle",
)
fila = perfiles[perfiles["grupo_kmeans"] == grupo_detalle].iloc[0]
columnas = st.columns(3)
columnas[0].metric("Siniestros", comun.numero(fila["n"]))
columnas[1].metric("% de graves", comun.porcentaje(fila["pct_grave"]))
columnas[2].metric("Lift de gravedad", comun.numero(fila["lift_grave"], 2))
st.markdown(
    f"""
- Tipo más frecuente: **{fila['tipo_dominante']}**
  ({comun.porcentaje(fila['pct_tipo_dominante'])} del grupo).
- Zona: **{fila['zona_dominante']}** ({comun.porcentaje(fila['pct_zona_dominante'])}).
- Clase de vía: **{fila['clase_via_dominante']}**
  ({comun.porcentaje(fila['pct_clase_via_dominante'])}).
- Velocidad máxima de OSM: **{fila['velocidad_dominante']}**
  ({comun.porcentaje(fila['pct_velocidad_dominante'])}).
- Franja horaria: **{FRANJAS.get(fila['franja_dominante'], fila['franja_dominante'])}**
  ({comun.porcentaje(fila['pct_franja_dominante'])}); fin de semana:
  {comun.porcentaje(fila['pct_fin_semana'])}.
"""
)
mas_grave = perfiles.sort_values("pct_grave", ascending=False).iloc[0]
resto = perfiles[perfiles["grupo_kmeans"] != mas_grave["grupo_kmeans"]]
st.info(
    f"El grupo {mas_grave['grupo_kmeans']} ({descripcion(mas_grave).lower()}) "
    f"tiene {comun.porcentaje(mas_grave['pct_grave'])} de graves, frente a "
    f"{comun.numero(resto['pct_grave'].min(), 1)} a "
    f"{comun.porcentaje(resto['pct_grave'].max())} en los demás. Entre los "
    "otros grupos los intervalos se solapan: casi toda la diferencia de "
    "gravedad está en ese grupo."
)

# ---------------------------------------------------------------------------
# Estabilidad
# ---------------------------------------------------------------------------
st.header("3. ¿Son estables los grupos?")
st.markdown(
    "El índice ARI vale 1 cuando dos particiones son iguales y cerca de 0 "
    "cuando coinciden solo por azar."
)
tabla_estabilidad = pd.DataFrame(
    {
        "Comparación": estabilidad["comparacion"].map(
            lambda c: COMPARACIONES_ESTABILIDAD.get(c, c)
        ),
        "Comparaciones": estabilidad["n_comparaciones"].map(comun.numero),
        "ARI medio": estabilidad["ari_medio"].map(lambda v: comun.numero(v, 3)),
        "ARI mínimo": estabilidad["ari_minimo"].map(lambda v: comun.numero(v, 3)),
    }
)
st.dataframe(tabla_estabilidad, hide_index=True, width="stretch")
peso = estabilidad[estabilidad["comparacion"].str.startswith("peso_igualado")]
st.caption(
    "Los grupos casi no cambian al remuestrear ni en la prueba, pero sí al "
    "cambiar el peso de las variables 0/1 (ARI "
    + " y ".join(comun.numero(v, 3) for v in peso["ari_medio"])
    + "). Lo que se mantiene es el grupo rural y el de vías locales; la "
    "separación por hora entre los grupos urbanos de vía secundaria depende "
    "de esa decisión de escala."
)

# ---------------------------------------------------------------------------
# Mapa de zonas densas
# ---------------------------------------------------------------------------
st.header("4. Dónde se concentran")
st.markdown(
    "DBSCAN y HDBSCAN buscan zonas donde los siniestros están cerca unos de "
    "otros. Para no mostrar ubicaciones exactas, el mapa resume cada zona en "
    "hexágonos de 250 m con 2 o más siniestros."
)
columnas = st.columns(3)
color = columnas[0].selectbox(
    "Color",
    ["Siniestros", "% de graves", "Grupo de k-means dominante"],
    key="color_mapa_clu",
)
vista = columnas[1].radio(
    "Vista", list(comun.VISTAS_MAPA), horizontal=True, key="vista_mapa_clu"
)
minimo_n = columnas[2].slider(
    "Mínimo de siniestros por hexágono",
    2,
    int(zonas["n"].max()),
    2,
    key="minimo_hex_clu",
)
visibles = zonas[zonas["n"] >= minimo_n].copy()
visibles["pct_grave"] = visibles["pct_grave"].where(
    visibles["n"] >= comun.MINIMO_PCT_HEX
)
if visibles.empty:
    st.warning("Ningún hexágono tiene tantos siniestros. Baja el mínimo.")
else:
    textos = [
        f"{comun.numero(f.n)} siniestros<br>"
        + (
            f"{comun.numero(f.pct_grave, 1)} % graves"
            if f.pct_grave == f.pct_grave
            else "% de graves no se muestra (menos de 10)"
        )
        + f"<br>Grupo k-means dominante: {f.grupo_kmeans_dominante}"
        + (
            f" ({comun.numero(f.pct_grupo_dominante, 0)} % del hexágono)"
            if f.pct_grupo_dominante == f.pct_grupo_dominante
            else " (% no se muestra: menos de 10)"
        )
        + (
            f"<br>Zona HDBSCAN: {f.zona_hdbscan_dominante}"
            if f.zona_hdbscan_dominante >= 0
            else "<br>Fuera de zonas HDBSCAN (ruido)"
        )
        for f in visibles.itertuples()
    ]
    if color == "Siniestros":
        figura = comun.mapa_hexagonos(visibles, "n", "Siniestros", textos, vista)
    elif color == "% de graves":
        figura = comun.mapa_hexagonos(
            visibles, "pct_grave", "% graves", textos, vista
        )
    else:
        figura = comun.mapa_hexagonos(
            visibles,
            "grupo_kmeans_dominante",
            "Grupo",
            textos,
            vista,
            categorico=COLORES_GRUPOS,
        )
    st.plotly_chart(figura, width="stretch")
    comun.pie_mapa()
    con_pct = zonas[zonas["pct_grave"].notna()]
    st.caption(
        f"Se muestran {comun.numero(len(visibles))} de "
        f"{comun.numero(len(zonas))} hexágonos. De los "
        f"{comun.numero(len(con_pct))} con 10 o más siniestros, los más densos "
        "de la ciudad tienden a tener porcentajes de graves bajos. Es una "
        "lectura exploratoria, no una clasificación de calles."
    )

st.markdown(
    f"**Límites.** k = {k_elegido} es una elección de criterio (las medidas "
    "internas prefieren k = 2); las zonas de densidad dependen de los parámetros de "
    "DBSCAN y HDBSCAN, y la velocidad máxima de OSM falta en buena parte de "
    "los siniestros."
)
comun.fuentes_pagina("Resultados: notebook 05_clustering (semilla 42).")
