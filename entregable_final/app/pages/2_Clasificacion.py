"""Módulo 3. Clasificación de la gravedad (RQ1)."""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

PREFIJOS_TERMINOS = [
    ("tipo_grupo_", "Tipo"),
    ("causa_grupo_", "Causa"),
    ("ubicacion_grupo_", "Ubicación"),
    ("comuna_grupo_", "Comuna"),
    ("clase_via_", "Vía"),
    ("simetria_vehicular_", "Vehículos"),
    ("vehiculo_grupo_", "Vehículo"),
    ("dia_semana_", "Día"),
    ("maxspeed_cat_", "Velocidad"),
    ("lanes_cat_", "Pistas"),
    ("sexo_conductor_", "Sexo"),
    ("zona_", "Zona"),
    ("mes_", "Mes"),
]


def etiqueta_termino(termino: str, largo: int = 48) -> str:
    """Nombre legible de un término de la logística, p. ej. «Tipo: atropello»."""
    texto = termino
    for prefijo, nombre in PREFIJOS_TERMINOS:
        if termino.startswith(prefijo):
            valor = termino[len(prefijo):].replace("_", " ").lower()
            texto = f"{nombre}: {valor}"
            break
    else:
        texto = termino.replace("_", " ")
    return texto if len(texto) <= largo else texto[: largo - 1] + "…"


comun.barra_lateral()
metricas_cv =comun.cargar_csv("clasificacion/metricas_cv.csv")
curvas = comun.cargar_csv("clasificacion/curvas_pr.csv")
prueba = comun.cargar_csv("clasificacion/metricas_prueba.csv").iloc[0]
temporal = comun.cargar_csv("clasificacion/metricas_temporal_2024.csv").iloc[0]
importancia = comun.cargar_csv("clasificacion/importancia_permutacion.csv")
coeficientes = comun.cargar_csv("clasificacion/coeficientes_logistica.csv")
errores = comun.cargar_csv("clasificacion/errores_prueba.csv")
umbral = comun.cargar_json("clasificacion/umbral.json")

comparacion_a = metricas_cv[metricas_cv["comparacion"] == "a"]
comparacion_b = metricas_cv[metricas_cv["comparacion"] == "b"]
linea_base = comparacion_a[comparacion_a["modelo"] == "dummy"]["pr_auc"].iloc[0]
# Número de variables del conjunto completo, usado en la comparación (a).
n_completo = int(comparacion_a["n_variables"].max())

st.title("Clasificación de la gravedad")
st.markdown(f"**RQ1.** {comun.RQ['RQ1']}")
st.markdown(
    "Clasificar es enseñarle a un modelo a separar los siniestros graves de "
    "los que no lo son a partir de sus características. Se compararon cinco "
    "modelos y tres formas de tratar el desbalance (solo "
    f"{comun.porcentaje(100 * linea_base)} de los siniestros es grave) con "
    "validación cruzada de 5 pliegues dentro del entrenamiento. La prueba "
    f"({comun.numero(prueba['siniestros'])} siniestros, "
    f"{comun.numero(prueba['graves'])} graves) se usó una sola vez, al final."
)
st.warning(
    "**El modelo describe y no predice.** Usa el tipo y la causa del "
    "siniestro, que Carabineros anota después del hecho. Sirve para entender "
    "qué rasgos acompañan a los siniestros graves, no para anticipar dónde o "
    "cuándo ocurrirá uno."
)
with st.expander("Cómo leer las métricas"):
    st.markdown(
        f"""
- **PR-AUC** (métrica principal): área bajo la curva de precisión y recall.
  Un modelo al azar obtiene la proporción de graves
  ({comun.numero(linea_base, 3)}) y uno perfecto, 1.
- **Recall de grave**: qué parte de los siniestros graves encuentra el modelo.
- **Precisión**: qué parte de las alertas del modelo son graves de verdad.
- **F1**: equilibrio entre precisión y recall.
- **ROC-AUC**: probabilidad de que un grave reciba más puntaje que un no
  grave (0,5 es azar).
- **Brier**: error de las probabilidades; menor es mejor.
"""
    )

# ---------------------------------------------------------------------------
# Comparación de modelos
# ---------------------------------------------------------------------------
st.header("1. Comparación de modelos")
metricas_cv_disponibles = [
    m for m in comun.NOMBRES_METRICAS if f"{m}_sd" in comparacion_a.columns
]
metrica = st.selectbox(
    "Métrica",
    metricas_cv_disponibles,
    format_func=comun.NOMBRES_METRICAS.get,
    key="metrica_modelos",
)
if comparacion_a.empty:
    st.warning("No hay resultados de la comparación de modelos.")
else:
    figura = go.Figure()
    for posicion, (tratamiento, nombre) in enumerate(
        comun.NOMBRES_TRATAMIENTOS.items()
    ):
        parte = comparacion_a[comparacion_a["tratamiento"] == tratamiento]
        figura.add_trace(
            go.Bar(
                x=parte["modelo"].map(comun.NOMBRES_MODELOS),
                y=parte[metrica],
                error_y=dict(type="data", array=parte[f"{metrica}_sd"]),
                name=nombre,
                marker_color=comun.PALETA[posicion],
                hovertemplate=(
                    f"{nombre}<br>%{{x}}: %{{y:.3f}}<extra></extra>"
                ),
            )
        )
    figura.update_layout(
        barmode="group",
        yaxis_title=f"{comun.NOMBRES_METRICAS[metrica]} (media de 5 pliegues)",
    )
    st.plotly_chart(comun.estilo_figura(figura), width="stretch")
    mejor = comparacion_a.sort_values("pr_auc", ascending=False).iloc[0]
    st.caption(
        "Barras: media de los 5 pliegues; línea vertical: desviación estándar. "
        f"La mayor PR-AUC con las {n_completo} variables es de "
        f"{comun.NOMBRES_MODELOS[mejor['modelo']]} "
        f"({comun.NOMBRES_TRATAMIENTOS[mejor['tratamiento']].lower()}), "
        f"{comun.numero(mejor['pr_auc'], 3)} ± "
        f"{comun.numero(mejor['pr_auc_sd'], 3)}. Corregir el desbalance no "
        "mejora la PR-AUC: dar más peso a los graves sube todas las "
        "probabilidades sin cambiar mucho su orden."
    )

# ---------------------------------------------------------------------------
# Curvas PR
# ---------------------------------------------------------------------------
st.header("2. Curvas de precisión y recall")
curvas = curvas.copy()
curvas["nombre"] = curvas.apply(
    lambda f: (
        f"{comun.NOMBRES_MODELOS[f['modelo']]}, {n_completo} variables"
        if f["origen"] == "fuera_de_pliegue"
        else f"Modelo elegido ({comun.nombre_conjunto(f['conjunto'])}), "
        + ("validación cruzada" if f["origen"] != "prueba" else "prueba")
    ),
    axis=1,
)
nombres_curvas = list(dict.fromkeys(curvas["nombre"]))
elegidas = st.multiselect(
    "Curvas",
    nombres_curvas,
    default=[n for n in nombres_curvas if "Dummy" not in n and "Árbol" not in n],
    key="curvas_pr",
)
if not elegidas:
    st.warning("Elige al menos una curva.")
else:
    figura = go.Figure()
    for posicion, nombre in enumerate(nombres_curvas):
        if nombre not in elegidas:
            continue
        parte = curvas[curvas["nombre"] == nombre].sort_values("recall")
        figura.add_trace(
            go.Scatter(
                x=parte["recall"],
                y=parte["precision"],
                mode="lines",
                name=nombre,
                line=dict(
                    color=comun.PALETA[posicion % len(comun.PALETA)],
                    dash="dot" if "prueba" in nombre else "solid",
                ),
                hovertemplate="recall %{x:.2f}<br>precisión %{y:.2f}<extra></extra>",
            )
        )
    figura.add_hline(
        y=linea_base,
        line_dash="dash",
        line_color="#333333",
        annotation_text="Azar",
        annotation_position="bottom right",
    )
    figura.update_layout(
        xaxis_title="Recall de grave", yaxis_title="Precisión", yaxis_range=[0, 1]
    )
    st.plotly_chart(comun.estilo_figura(figura, alto=460), width="stretch")
    st.caption(
        "Cada punto es un umbral distinto. Más a la derecha el modelo encuentra "
        "más graves, pero con más falsas alarmas. Las curvas de validación "
        "usan predicciones fuera de pliegue: cada siniestro lo predice un "
        "modelo que no lo vio."
    )

# ---------------------------------------------------------------------------
# Aporte de cada fuente
# ---------------------------------------------------------------------------
st.header("3. Cuánto aporta cada fuente de información")
st.markdown(
    "Todos los conjuntos parten de las variables **base** (hora, mes, día, "
    "zona, comuna, ruta y pandemia) y suman el **parte** policial (tipo, "
    "causa, ubicación y si hubo moto o bicicleta), el **conductor** (sexo, "
    "edad y vehículos) y la **vía** de OSM (clase, velocidad, pistas y "
    "distancia a colegios y centros de salud)."
)
tabla_b = comparacion_b.pivot(index="conjunto", columns="modelo", values="pr_auc")
desviaciones = comparacion_b.pivot(
    index="conjunto", columns="modelo", values="pr_auc_sd"
)
orden_conjuntos = list(dict.fromkeys(comparacion_b["conjunto"]))
tabla_b = tabla_b.reindex(orden_conjuntos)
desviaciones = desviaciones.reindex(orden_conjuntos)
modelos_b = [m for m in ("hgb", "logistica") if m in tabla_b.columns]
tabla_mostrar = pd.DataFrame(
    {
        "Conjunto": [comun.nombre_conjunto(c) for c in tabla_b.index],
        "Variables": comparacion_b.drop_duplicates("conjunto")
        .set_index("conjunto")
        .reindex(orden_conjuntos)["n_variables"]
        .values,
    }
)
for modelo in modelos_b:
    corto = "HGB" if modelo == "hgb" else "logística"
    tabla_mostrar[f"PR-AUC {corto}"] = [
        f"{comun.numero(v, 3)} ± {comun.numero(s, 3)}"
        for v, s in zip(tabla_b[modelo], desviaciones[modelo])
    ]
    tabla_mostrar[f"Cambio {corto}"] = [
        comun.numero(v - tabla_b[modelo].iloc[0], 3) for v in tabla_b[modelo]
    ]
st.dataframe(tabla_mostrar, hide_index=True, width="stretch")
st.caption(
    "PR-AUC media de los 5 pliegues ± desviación estándar. «Cambio» es la "
    "diferencia con el conjunto base del mismo modelo."
)

figura = go.Figure()
for posicion, modelo in enumerate(modelos_b):
    figura.add_trace(
        go.Bar(
            y=[comun.nombre_conjunto(c) for c in tabla_b.index],
            x=tabla_b[modelo],
            error_x=dict(type="data", array=desviaciones[modelo]),
            orientation="h",
            name=comun.NOMBRES_MODELOS[modelo],
            marker_color=comun.PALETA[posicion],
            hovertemplate="%{y}: %{x:.3f}<extra></extra>",
        )
    )
figura.add_vline(x=linea_base, line_dash="dash", line_color="#333333")
figura.update_layout(
    barmode="group",
    xaxis_title="PR-AUC (validación cruzada)",
    yaxis=dict(autorange="reversed"),
)
st.plotly_chart(comun.estilo_figura(figura, alto=480), width="stretch")

hgb = tabla_b["hgb"] if "hgb" in tabla_b.columns else tabla_b.iloc[:, 0]


def valor(conjunto: str) -> float:
    return float(hgb.get(conjunto, float("nan")))


mejor_conjunto = hgb.idxmax()
st.markdown(
    f"""
Con gradient boosting, la PR-AUC pasa de {comun.numero(valor("base"), 3)} con
las variables base a {comun.numero(valor("base+parte"), 3)} al sumar el parte
policial: **el parte es lo que más aporta**. El conductor ayuda cuando falta
el parte ({comun.numero(valor("base+conductor"), 3)}), pero junto a él no suma
({comun.numero(valor("base+conductor+parte"), 3)}). La vía de OSM aporta poco:
{comun.numero(valor("base+osm+parte") - valor("base+parte"), 3)} junto al parte,
menos que la variación entre pliegues. El mejor conjunto es
**{comun.nombre_conjunto(mejor_conjunto)}** ({comun.numero(hgb.max(), 3)}).
"""
)

# ---------------------------------------------------------------------------
# Modelo elegido y prueba
# ---------------------------------------------------------------------------
st.header("4. Modelo elegido y resultado en la prueba")
st.markdown(
    f"Se eligió **{comun.NOMBRES_MODELOS[umbral['modelo']]}** "
    f"({comun.NOMBRES_TRATAMIENTOS[umbral['tratamiento']].lower()}) con "
    f"**{comun.nombre_conjunto(umbral['conjunto'])}**. El umbral de decisión es "
    f"{comun.numero(umbral['umbral'], 3)}: desde esa probabilidad el modelo "
    f"llama «grave» a un siniestro. Se fijó con el criterio de "
    f"{umbral['criterio']}, antes de mirar la prueba."
)
filas = []
for clave, nombre in comun.NOMBRES_METRICAS.items():
    filas.append(
        {
            "Métrica": nombre,
            "Prueba": comun.numero(prueba[clave], 3),
            "IC 95 % prueba": comun.intervalo(
                prueba[f"{clave}_ic_inf"], prueba[f"{clave}_ic_sup"], 3
            ),
            "Año 2024 (entrenado con 2020-2023)": comun.numero(temporal[clave], 3),
            "IC 95 % 2024": comun.intervalo(
                temporal[f"{clave}_ic_inf"], temporal[f"{clave}_ic_sup"], 3
            ),
        }
    )
st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
columnas = st.columns(4)
columnas[0].metric("Graves detectados", comun.numero(prueba["vp"]))
columnas[1].metric("Graves no detectados", comun.numero(prueba["fn"]))
columnas[2].metric("Falsas alarmas", comun.numero(prueba["fp"]))
columnas[3].metric("No graves bien clasificados", comun.numero(prueba["vn"]))
st.caption(
    f"En la prueba el modelo encuentra {comun.numero(prueba['vp'])} de los "
    f"{comun.numero(prueba['graves'])} graves. Los intervalos (1.000 "
    "remuestreos) son anchos porque hay pocos graves. La columna de 2024 "
    "muestra qué pasa al aplicar el modelo a un año que no vio."
)

st.subheader("¿En qué tipo de siniestro se equivoca?")
errores = errores.copy()
errores["recall_pct"] = 100 * errores["recall"]
figura = go.Figure()
figura.add_trace(
    go.Bar(
        x=errores["tipo_grupo"],
        y=errores["verdaderos_positivos"],
        name="Graves detectados",
        marker_color=comun.COLOR_GRAVE,
    )
)
figura.add_trace(
    go.Bar(
        x=errores["tipo_grupo"],
        y=errores["falsos_negativos"],
        name="Graves no detectados",
        marker_color=comun.COLOR_SIN_DATO,
    )
)
figura.update_layout(barmode="stack", yaxis_title="Siniestros graves de la prueba")
st.plotly_chart(comun.estilo_figura(figura, alto=380), width="stretch")
detalle = ", ".join(
    f"{fila.tipo_grupo.lower()} {comun.porcentaje(fila.recall_pct, 0)}"
    for fila in errores.sort_values("recall", ascending=False).itertuples()
)
st.caption(
    f"Recall por tipo: {detalle}. Los choques y colisiones graves son raros "
    "entre muchos leves y las variables no permiten distinguirlos."
)

# ---------------------------------------------------------------------------
# Importancia
# ---------------------------------------------------------------------------
st.header("5. Qué variables pesan más")
columnas = st.columns(2)
with columnas[0]:
    st.markdown("**Importancia por permutación (modelo elegido)**")
    orden = importancia.sort_values("importancia_media")
    figura = go.Figure()
    for posicion, (grupo, nombre) in enumerate(
        comun.NOMBRES_GRUPOS_VARIABLES.items()
    ):
        parte = orden[orden["grupo"] == grupo]
        if parte.empty:
            continue
        figura.add_trace(
            go.Bar(
                x=parte["importancia_media"],
                y=parte["variable"],
                orientation="h",
                error_x=dict(type="data", array=parte["importancia_sd"]),
                name=nombre,
                marker_color=comun.PALETA[posicion],
                hovertemplate="%{y}<br>caída %{x:.3f}<extra></extra>",
            )
        )
    figura.update_layout(
        barmode="overlay",
        xaxis_title="Caída de la PR-AUC al desordenarla",
        yaxis=dict(categoryorder="array", categoryarray=list(orden["variable"])),
    )
    st.plotly_chart(comun.estilo_figura(figura, alto=560), width="stretch")
    st.caption(
        "Se desordena una variable a la vez y se mide cuánto empeora el "
        "modelo; la línea es la desviación entre pliegues. El color indica el "
        "grupo de la variable."
    )
with columnas[1]:
    st.markdown(
        f"**Razones de odds de la regresión logística ({n_completo} variables)**"
    )
    cantidad = st.slider(
        "Términos a mostrar", 5, 30, 15, key="terminos_odds"
    )
    sentido = st.radio(
        "Mostrar",
        ["Ambos", "Aumentan la chance de grave", "La disminuyen"],
        horizontal=True,
        key="sentido_odds",
    )
    datos = coeficientes.copy()
    if sentido == "Aumentan la chance de grave":
        datos = datos[datos["razon_odds"] > 1]
    elif sentido == "La disminuyen":
        datos = datos[datos["razon_odds"] < 1]
    datos = datos.reindex(
        datos["coeficiente"].abs().sort_values(ascending=False).index
    ).head(cantidad)
    if datos.empty:
        st.warning("No hay términos con ese sentido.")
    else:
        datos = datos.sort_values("razon_odds")
        figura = go.Figure(
            go.Bar(
                x=datos["razon_odds"] - 1,
                y=datos["termino"].map(etiqueta_termino),
                orientation="h",
                base=1,
                marker_color=[
                    comun.COLOR_GRAVE if v > 1 else comun.COLOR_NEUTRO
                    for v in datos["razon_odds"]
                ],
                customdata=datos[["razon_odds", "termino"]].values,
                hovertemplate=(
                    "%{customdata[1]}<br>razón de odds %{customdata[0]:.2f}"
                    "<extra></extra>"
                ),
            )
        )
        figura.update_layout(xaxis_title="Razón de odds (1 = sin efecto)")
        st.plotly_chart(comun.estilo_figura(figura, alto=520), width="stretch")
    st.caption(
        "Una razón de odds mayor que 1 indica más chance de grave, manteniendo "
        "fijas las demás variables; en las numéricas, por cada desviación "
        "estándar. Son asociaciones, no efectos causales."
    )

comun.fuentes_pagina(
    "Resultados: notebook 04_clasificacion (validación cruzada de 5 pliegues, "
    "semilla 42)."
)
