"""Módulo 2. Análisis exploratorio con filtros, nulos, mapa y contexto nacional."""

import sys
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

# Atributos que se pueden describir: columna → nombre visible.
DIMENSIONES = {
    "anio_txt": "Año",
    "comuna": "Comuna",
    "zona": "Zona",
    "tipo": "Tipo de siniestro",
    "causa": "Causa registrada",
    "ubicacion": "Ubicación en la vía",
    "franja": "Franja horaria",
    "dia_semana": "Día de la semana",
    "en_ruta_txt": "Calle o ruta",
    "motocicleta_txt": "Participa una motocicleta",
    "sexo_txt": "Sexo del conductor",
    "edad_tramo": "Edad del conductor",
    "vehiculo_txt": "Vehículo del conductor",
    "clase_via": "Clase de vía (OSM)",
    "velocidad": "Velocidad máxima (OSM)",
    "pistas": "Pistas (OSM)",
}
# Columnas originales cuya completitud se revisa.
COLUMNAS_CALIDAD = {
    "sexo_conductor": "Sexo del conductor",
    "edad_conductor": "Edad del conductor",
    "vehiculo_conductor": "Vehículo del conductor",
    "clase_via": "Clase de vía (OSM)",
    "surface": "Superficie (OSM)",
    "maxspeed": "Velocidad máxima (OSM)",
    "lanes": "Pistas (OSM)",
    "lit": "Iluminación (OSM)",
    "oneway": "Sentido único (OSM)",
    "causa": "Causa registrada",
    "tipo": "Tipo de siniestro",
    "comuna": "Comuna",
}
ORDEN_DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MINIMO_CELDA = 10

comun.barra_lateral()
siniestros = comun.cargar_siniestros()

st.title("Exploración de los siniestros")
st.markdown(
    "Esta página describe los siniestros antes de aplicar las técnicas de "
    "minería de datos. Los filtros cambian todas las cifras y gráficos de la "
    "página, salvo el mapa y la comparación nacional, que siempre usan todo "
    "el período."
)

# ---------------------------------------------------------------------------
# Filtros
# ---------------------------------------------------------------------------
anio_min = int(siniestros["anio"].min())
anio_max = int(siniestros["anio"].max())
comunas = sorted(siniestros["comuna"].unique())
zonas = sorted(siniestros["zona"].unique())
tipos = sorted(siniestros["tipo"].unique())

with st.container(border=True):
    st.markdown("**Filtros**")
    fila_1 = st.columns([2, 3])
    periodo = fila_1[0].slider(
        "Años", anio_min, anio_max, (anio_min, anio_max), key="filtro_anios"
    )
    elegidas_comunas = fila_1[1].multiselect(
        "Comuna", comunas, default=comunas, key="filtro_comuna"
    )
    fila_2 = st.columns([2, 3])
    elegidas_zonas = fila_2[0].multiselect(
        "Zona", zonas, default=zonas, key="filtro_zona"
    )
    elegidos_tipos = fila_2[1].multiselect(
        "Tipo de siniestro", tipos, default=tipos, key="filtro_tipo"
    )

filtro = (
    siniestros["anio"].between(periodo[0], periodo[1])
    & siniestros["comuna"].isin(elegidas_comunas)
    & siniestros["zona"].isin(elegidas_zonas)
    & siniestros["tipo"].isin(elegidos_tipos)
)
seleccion = siniestros[filtro]

# ---------------------------------------------------------------------------
# Indicadores
# ---------------------------------------------------------------------------
st.header("Gravedad en la selección")
if seleccion.empty:
    st.warning(
        "Con estos filtros no queda ningún siniestro. Agrega comunas, zonas o "
        "tipos, o amplía el período."
    )
else:
    total = len(seleccion)
    graves = int(seleccion["grave"].sum())
    pct = 100.0 * graves / total
    ic_inf, ic_sup = comun.wilson(graves, total)
    columnas = st.columns(3)
    columnas[0].metric("Siniestros", comun.numero(total))
    columnas[1].metric("Graves", comun.numero(graves))
    columnas[2].metric("% de graves", comun.porcentaje(pct))
    st.caption(
        f"Intervalo de confianza del 95 % (Wilson): "
        f"{comun.intervalo(100 * ic_inf, 100 * ic_sup)} %. Es el rango en que "
        "probablemente está el porcentaje real; con pocos siniestros se "
        "vuelve ancho."
    )
    if total < 30:
        st.info(
            "La selección tiene menos de 30 siniestros: los porcentajes son "
            "muy inestables."
        )

    # -----------------------------------------------------------------------
    # Distribución y gravedad por atributo
    # -----------------------------------------------------------------------
    st.header("Distribución y gravedad por atributo")
    dimension = st.selectbox(
        "Atributo",
        list(DIMENSIONES),
        format_func=DIMENSIONES.get,
        index=3,
        key="dimension_exploracion",
    )
    resumen = comun.tasa_graves(seleccion, dimension)
    columnas = st.columns(2)
    with columnas[0]:
        orden_conteo = resumen.sort_values("n", kind="stable")
        if dimension == "dia_semana":
            orden_conteo = resumen.set_index(dimension).reindex(
                [d for d in reversed(ORDEN_DIAS) if d in set(resumen[dimension])]
            ).reset_index()
        figura = go.Figure(
            go.Bar(
                x=orden_conteo["n"],
                y=orden_conteo[dimension].astype(str),
                orientation="h",
                marker_color=comun.COLOR_NEUTRO,
                hovertemplate="%{y}: %{x} siniestros<extra></extra>",
            )
        )
        figura.update_layout(
            title="Número de siniestros", xaxis_title="Siniestros"
        )
        alto = min(900, max(300, 60 + 34 * len(orden_conteo)))
        st.plotly_chart(
            comun.estilo_figura(figura, alto=alto), width="stretch"
        )
    with columnas[1]:
        st.plotly_chart(
            comun.barras_tasa(
                resumen, dimension, pct, "% de graves e intervalo del 95 %"
            ),
            width="stretch",
        )
    pocos = resumen[resumen["n"] < 30]
    st.caption(
        "La línea punteada es el % de graves de toda la selección. Una "
        "categoría cuyo intervalo no toca esa línea se aparta de ella más de "
        "lo esperable por azar."
        + (
            f" {len(pocos)} categoría(s) tienen menos de 30 siniestros y su "
            "porcentaje es poco confiable."
            if not pocos.empty
            else ""
        )
    )

    # -----------------------------------------------------------------------
    # Relación entre dos atributos
    # -----------------------------------------------------------------------
    st.header("Relación entre dos atributos")
    st.markdown(
        "Cada celda muestra el % de graves de los siniestros que cumplen las "
        "dos condiciones. Sirve para ver si un factor se mantiene al cambiar "
        "el otro: por ejemplo, si el atropello es más grave tanto en la zona "
        "urbana como en la rural."
    )
    opciones_cruce = [
        d for d in DIMENSIONES if d not in ("causa", "ubicacion", "vehiculo_txt")
    ]
    columnas = st.columns(2)
    fila_cruce = columnas[0].selectbox(
        "Filas",
        opciones_cruce,
        format_func=DIMENSIONES.get,
        index=opciones_cruce.index("tipo"),
        key="cruce_filas",
    )
    columna_cruce = columnas[1].selectbox(
        "Columnas",
        opciones_cruce,
        format_func=DIMENSIONES.get,
        index=opciones_cruce.index("zona"),
        key="cruce_columnas",
    )
    if fila_cruce == columna_cruce:
        st.warning("Elige dos atributos distintos.")
    else:
        cruce = (
            seleccion.groupby([fila_cruce, columna_cruce])["grave"]
            .agg(n="size", graves="sum")
            .reset_index()
        )
        cruce["pct"] = (100.0 * cruce["graves"] / cruce["n"]).where(
            cruce["n"] >= MINIMO_CELDA
        )
        tabla_pct = cruce.pivot(index=fila_cruce, columns=columna_cruce, values="pct")
        tabla_n = cruce.pivot(index=fila_cruce, columns=columna_cruce, values="n")
        texto = tabla_pct.map(
            lambda v: "" if v != v else comun.numero(v, 1)
        )
        figura = px.imshow(
            tabla_pct,
            color_continuous_scale="Reds",
            aspect="auto",
            labels=dict(color="% graves"),
        )
        figura.update_traces(
            text=texto.values,
            texttemplate="%{text}",
            customdata=tabla_n.fillna(0).values,
            hovertemplate=(
                "%{y} · %{x}<br>%{z:.1f} % graves"
                "<br>%{customdata} siniestros<extra></extra>"
            ),
        )
        figura.update_layout(
            xaxis_title=DIMENSIONES[columna_cruce],
            yaxis_title=DIMENSIONES[fila_cruce],
        )
        alto = min(800, max(320, 80 + 40 * len(tabla_pct)))
        st.plotly_chart(comun.estilo_figura(figura, alto=alto), width="stretch")
        st.caption(
            f"Las celdas vacías tienen menos de {MINIMO_CELDA} siniestros y no "
            "se calcula su porcentaje."
        )

    # -----------------------------------------------------------------------
    # Calidad de los datos
    # -----------------------------------------------------------------------
    st.header("Valores faltantes y calidad")
    nulos = (
        seleccion[list(COLUMNAS_CALIDAD)].isna().mean().mul(100).rename("pct")
    )
    nulos = nulos.rename(index=COLUMNAS_CALIDAD).sort_values()
    figura = go.Figure(
        go.Bar(
            x=nulos.values,
            y=nulos.index,
            orientation="h",
            marker_color=comun.COLOR_NEUTRO,
            hovertemplate="%{y}: %{x:.1f} % faltante<extra></extra>",
        )
    )
    figura.update_layout(
        title="% de siniestros sin el dato", xaxis_title="% faltante"
    )
    st.plotly_chart(comun.estilo_figura(figura, alto=420), width="stretch")
    st.markdown(
        """
- Las etiquetas de OpenStreetMap son las más incompletas. Faltan más en la
  zona rural, así que los nulos **no son aleatorios**: en los modelos se dejan
  como la categoría «desconocido» y no se rellenan.
- La edad del conductor falta cuando el registro dice 999 o no hay conductor
  identificado (por ejemplo, si se dio a la fuga).
- Tipo, causa y comuna están siempre presentes, pero se anotan después del
  siniestro y pueden depender de su gravedad.
"""
    )

# ---------------------------------------------------------------------------
# Mapa (siempre el período completo; no responde a los filtros)
# ---------------------------------------------------------------------------
hexagonos = comun.cargar_csv("exploracion/hexagonos.csv")
periodo_mapa = (
    f"{int(hexagonos['anio_desde'].min())}-{int(hexagonos['anio_hasta'].max())}"
    if not hexagonos.empty
    else ""
)
st.header(f"Dónde ocurren: hexágonos de {periodo_mapa}")
del_periodo = hexagonos
columnas = st.columns(2)
color_mapa = columnas[0].radio(
    "Color", ["Siniestros", "% de graves"], horizontal=True, key="color_mapa_exp"
)
vista_mapa = columnas[1].radio(
    "Vista", list(comun.VISTAS_MAPA), horizontal=True, key="vista_mapa_exp"
)
if del_periodo.empty:
    st.warning("No hay hexágonos con 2 o más siniestros.")
else:
    pct_hex = del_periodo["pct_grave"].where(
        del_periodo["n"] >= comun.MINIMO_PCT_HEX
    )
    textos = [
        f"{comun.numero(n)} siniestros<br>"
        + (
            f"{comun.numero(p, 1)} % graves"
            if p == p
            else "% de graves no se muestra (menos de 10)"
        )
        for n, p in zip(del_periodo["n"], pct_hex)
    ]
    datos_mapa = del_periodo.assign(pct_grave=pct_hex)
    if color_mapa == "Siniestros":
        figura = comun.mapa_hexagonos(
            datos_mapa, "n", "Siniestros", textos, vista_mapa
        )
    else:
        figura = comun.mapa_hexagonos(
            datos_mapa, "pct_grave", "% graves", textos, vista_mapa
        )
    st.plotly_chart(figura, width="stretch")
    comun.pie_mapa()
    st.caption(
        f"{comun.numero(len(del_periodo))} hexágonos con "
        f"{comun.numero(int(del_periodo['n'].sum()))} siniestros. El mapa "
        f"muestra siempre todo {periodo_mapa} y no aplica los filtros de años, "
        "comuna, zona ni tipo: al dividir los datos quedarían celdas con muy "
        "pocos casos, y comparar mapas de distintos años permitiría deducir "
        "siniestros individuales."
    )

# ---------------------------------------------------------------------------
# Contexto nacional
# ---------------------------------------------------------------------------
st.header("Arica y Parinacota frente al país")
nacional = comun.cargar_csv("contexto/comparacion_nacional.csv")
pruebas = comun.cargar_csv("contexto/pruebas_arica.csv")
vista_nacional = st.radio(
    "Comparar por",
    ["Año", "Tipo de siniestro", "Zona"],
    horizontal=True,
    key="vista_nacional",
)
if vista_nacional == "Año":
    datos = nacional[
        (nacional["dimension"] == "total") & (nacional["anio"] != "2020-2024")
    ].copy()
    datos["eje"] = datos["anio"].astype(str)
else:
    clave = "tipo" if vista_nacional == "Tipo de siniestro" else "zona"
    datos = nacional[nacional["dimension"] == clave].copy()
    datos["eje"] = datos["categoria"]
figura = go.Figure()
for posicion, ambito in enumerate(datos["ambito"].unique()):
    parte = datos[datos["ambito"] == ambito]
    figura.add_trace(
        go.Bar(
            x=parte["eje"],
            y=parte["pct"],
            name=ambito,
            marker_color=comun.PALETA[posicion],
            error_y=dict(
                type="data",
                symmetric=False,
                array=parte["ic_sup"] - parte["pct"],
                arrayminus=parte["pct"] - parte["ic_inf"],
            ),
            customdata=parte["n"],
            hovertemplate=(
                f"{ambito}<br>%{{x}}: %{{y:.1f}} % graves"
                "<br>%{customdata} siniestros<extra></extra>"
            ),
        )
    )
figura.update_layout(barmode="group", yaxis_title="% de siniestros graves")
st.plotly_chart(comun.estilo_figura(figura, alto=420), width="stretch")

contra_el_resto = pruebas["contraste"].str.contains("resto del país")
significativas = pruebas[pruebas["significativa_5pct"] & contra_el_resto]
st.markdown(
    "Las barras muestran el % de graves con su intervalo del 95 %. Frente al "
    "resto del país, las diferencias que resisten la corrección por pruebas "
    "múltiples (Bonferroni) son:"
)
if significativas.empty:
    st.markdown("- Ninguna.")
for fila in significativas.itertuples():
    etiqueta = (
        f"{fila.categoria}, {fila.anio}"
        if fila.dimension != "total"
        else f"total, {fila.anio}"
    )
    st.markdown(
        f"- {etiqueta}: {comun.porcentaje(fila.pct_arica)} en Arica frente a "
        f"{comun.porcentaje(fila.pct_comparador)} en el resto del país "
        f"({comun.numero(fila.diferencia_pp, 1)} puntos)."
    )
st.caption(
    "Comparación descriptiva: parte de la diferencia puede deberse a qué tan "
    "completo es el registro en cada región. Norte: Arica y Parinacota, "
    "Tarapacá, Antofagasta, Atacama y Coquimbo."
)

comun.fuentes_pagina()
