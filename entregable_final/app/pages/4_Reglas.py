"""Módulo 5. Reglas de asociación hacia siniestros graves (RQ3)."""

import math
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

SEPARADOR = " + "

comun.barra_lateral()
finales = comun.cargar_csv("reglas/reglas_finales.csv")
candidatas = comun.cargar_csv("reglas/reglas_candidatas.csv")
por_anio = comun.cargar_csv("reglas/reglas_por_anio.csv")
conteo = comun.cargar_csv("reglas/conteo_filtros.csv")

tasa_base = float((finales["confianza"] / finales["lift"]).median())

st.title("Reglas de asociación hacia siniestros graves")
st.markdown(f"**RQ3.** {comun.RQ['RQ3']}")
st.markdown(
    f"""
Una regla dice «si se cumplen A y B, el siniestro tiende a ser grave». Se
mide con tres números:

- **Soporte**: qué parte de todos los siniestros cumple la regla completa.
- **Confianza**: de los siniestros que cumplen A y B, qué parte fue grave.
- **Lift**: cuántas veces más frecuente es lo grave cuando se cumplen A y B
  que en el total ({comun.porcentaje(100 * tasa_base)} en el entrenamiento).
  Un lift de 1 significa que no hay asociación.

Las reglas se buscaron con FP-Growth solo en el entrenamiento; la prueba se
usó una vez para volver a medirlas.
"""
)
st.warning(
    "**Las reglas son asociaciones, no causas.** Que una combinación aparezca "
    "a menudo en siniestros graves no significa que la provoque. Además, tipo "
    "y causa se anotan después del hecho."
)

# ---------------------------------------------------------------------------
# Cómo se llegó a las reglas
# ---------------------------------------------------------------------------
with st.expander("Cómo se llegó a las reglas finales"):
    filtros = conteo[conteo["tipo"] == "filtro"]
    figura = go.Figure(
        go.Bar(
            x=filtros["reglas"],
            y=filtros["paso"],
            orientation="h",
            marker_color=comun.COLOR_NEUTRO,
            text=filtros["reglas"].map(comun.numero),
            textposition="outside",
            hovertemplate="%{y}: %{x}<extra></extra>",
        )
    )
    figura.update_layout(
        xaxis_type="log",
        xaxis_title="Reglas o conjuntos que quedan (escala logarítmica)",
        yaxis=dict(autorange="reversed"),
    )
    st.plotly_chart(comun.estilo_figura(figura, alto=440), width="stretch")
    informativos = conteo[conteo["tipo"] == "informativo"]
    for fila in informativos.itertuples():
        st.markdown(f"- {fila.paso}: {comun.numero(fila.reglas)} reglas.")
    st.caption(
        "La significancia usa la prueba exacta de Fisher con la corrección de "
        "Benjamini-Hochberg (q < 0,05). Las finales son hasta 15 reglas de "
        "mayor lift que cubren siniestros distintos."
    )

# ---------------------------------------------------------------------------
# Tabla filtrable
# ---------------------------------------------------------------------------
st.header("Reglas")
conjunto = st.radio(
    "Conjunto de reglas",
    [
        f"Finales ({len(finales)})",
        f"Todas las candidatas significativas ({len(candidatas)})",
    ],
    horizontal=True,
    key="conjunto_reglas",
)
reglas = finales if conjunto.startswith("Finales") else candidatas
reglas = reglas.copy()
reglas["items"] = reglas["antecedente"].str.split(SEPARADOR, regex=False)

todos_items = sorted(
    {
        item
        for antecedente in pd.concat(
            [finales["antecedente"], candidatas["antecedente"]]
        )
        for item in antecedente.split(SEPARADOR)
    }
)
# El rango no depende del conjunto elegido, para que el deslizador no cambie
# de límites al pasar de un conjunto a otro.
todos_lift = pd.concat([finales["lift"], candidatas["lift"]])
lift_minimo = math.floor(10 * todos_lift.min()) / 10
lift_maximo = float(math.floor(todos_lift.max()) + 1)
columnas = st.columns([2, 3])
umbral_lift = columnas[0].slider(
    "Lift mínimo",
    min_value=lift_minimo,
    max_value=lift_maximo,
    value=lift_minimo,
    step=0.1,
    format="%.1f",
    key="filtro_lift",
)
items_elegidos = columnas[1].multiselect(
    "Debe incluir las condiciones",
    todos_items,
    key="filtro_item",
    placeholder="Cualquiera",
)
solo_estables = st.checkbox(
    "Ocultar reglas con datos cuyo registro cambió en 2023 (fuga, motos y "
    "dos ruedas)",
    key="filtro_registro",
)

filtradas = reglas[reglas["lift"] >= umbral_lift]
if items_elegidos:
    filtradas = filtradas[
        filtradas["items"].map(lambda lista: set(items_elegidos) <= set(lista))
    ]
if solo_estables:
    filtradas = filtradas[~filtradas["marca_registro_2023"]]
filtradas = filtradas.sort_values("lift", ascending=False)

if filtradas.empty:
    st.warning(
        "Ninguna regla cumple estos filtros. Baja el lift mínimo o quita "
        "condiciones."
    )
else:
    columnas_tabla = {
        "antecedente": "Si se cumple…",
        "n_antecedente": "Siniestros (entren.)",
        "confianza": "% graves",
        "lift": "Lift",
        "q_bh": "q (BH)",
    }
    if "lift_prueba" in filtradas.columns:
        columnas_tabla["lift_prueba"] = "Lift en prueba"
        columnas_tabla["anios_lift_mayor_1"] = "Años con lift > 1"
    vista = filtradas[list(columnas_tabla)].rename(columns=columnas_tabla)
    vista["Si se cumple…"] = vista["Si se cumple…"].str.replace(
        SEPARADOR, " y ", regex=False
    )
    vista["% graves"] = (100 * vista["% graves"]).map(lambda v: comun.numero(v, 1))
    vista["Lift"] = vista["Lift"].map(lambda v: comun.numero(v, 2))
    vista["q (BH)"] = vista["q (BH)"].map(lambda v: f"{v:.1e}".replace(".", ","))
    if "Lift en prueba" in vista.columns:
        vista["Lift en prueba"] = vista["Lift en prueba"].map(
            lambda v: comun.numero(v, 2)
        )
    vista["Registro cambió en 2023"] = filtradas["marca_registro_2023"].map(
        {True: "Sí", False: ""}
    )
    st.dataframe(vista, hide_index=True, width="stretch")
    mejor = filtradas.iloc[0]
    st.caption(
        f"{comun.numero(len(filtradas))} regla(s). La de mayor lift "
        f"({comun.numero(mejor['lift'], 2)}) es «"
        f"{mejor['antecedente'].replace(SEPARADOR, ' y ')}»: de "
        f"{comun.numero(mejor['n_antecedente'])} siniestros del entrenamiento "
        f"que la cumplen, fue grave el "
        f"{comun.porcentaje(100 * mejor['confianza'])}. La marca de 2023 "
        "avisa que el registro de esos datos cambió ese año."
        + (
            " «s/d» en la prueba: menos de 10 siniestros que cumplen la regla, "
            "sin lift para no mostrar cuántos fueron graves."
            if "lift_prueba" in filtradas.columns
            and filtradas["lift_prueba"].isna().any()
            else ""
        )
    )

# ---------------------------------------------------------------------------
# Lift por año
# ---------------------------------------------------------------------------
st.header("¿Se repiten cada año?")
st.markdown(
    "El lift de cada regla final se recalculó en cada año del entrenamiento. "
    "Una regla «se repite» si su lift es mayor que 1 en al menos 4 de los 5 "
    "años."
)
orden_finales = list(finales.sort_values("lift", ascending=False)["antecedente"])
finales_visibles = [a for a in orden_finales if a in set(filtradas["antecedente"])]
if not finales_visibles:
    st.info(
        "Los filtros de la tabla no dejan ninguna regla final; el gráfico "
        "parte con las cuatro de mayor lift."
    )
# Las opciones son siempre las reglas finales; los filtros solo cambian
# cuáles aparecen marcadas al inicio.
elegidas = st.multiselect(
    "Reglas a graficar (solo reglas finales)",
    orden_finales,
    default=(finales_visibles or orden_finales)[:4],
    format_func=lambda a: a.replace(SEPARADOR, " y "),
    key="reglas_anio",
)
if not elegidas:
    st.warning("Elige al menos una regla.")
else:
    figura = go.Figure()
    for posicion, antecedente in enumerate(elegidas):
        serie = por_anio[por_anio["antecedente"] == antecedente].sort_values(
            "anio"
        )
        figura.add_trace(
            go.Scatter(
                x=serie["anio"],
                y=serie["lift"],
                mode="lines+markers",
                name=antecedente.replace(SEPARADOR, " y "),
                line=dict(color=comun.PALETA[posicion % len(comun.PALETA)]),
                customdata=serie["n_antecedente"],
                hovertemplate=(
                    "%{x}: lift %{y:.2f}<br>%{customdata} siniestros"
                    "<extra></extra>"
                ),
            )
        )
    figura.add_hline(
        y=1,
        line_dash="dash",
        line_color="#333333",
        annotation_text="Sin asociación",
        annotation_position="bottom right",
    )
    figura.update_layout(
        xaxis=dict(title="Año", dtick=1),
        yaxis_title="Lift",
    )
    figura = comun.estilo_figura(figura, alto=480)
    figura.update_layout(legend=dict(orientation="h", y=-0.2, yanchor="top"))
    st.plotly_chart(figura, width="stretch")
    st.caption(
        "Cada punto usa solo los siniestros de ese año que cumplen la regla, "
        "a veces pocos: las subidas y bajadas grandes son esperables. No se "
        "dibuja el año en que la regla la cumplen menos de 10 siniestros, "
        "porque con tan pocos casos el lift mostraría cuántos fueron graves."
    )

repetidas = int(finales["se_repite"].sum()) if "se_repite" in finales else 0
cinco_anios = int((finales.get("anios_lift_mayor_1", pd.Series()) == 5).sum())
st.markdown(
    f"De las {len(finales)} reglas finales, {repetidas} se repiten y "
    f"{cinco_anios} tienen lift mayor que 1 en los cinco años."
)

comun.fuentes_pagina("Resultados: notebook 06_reglas (FP-Growth, mlxtend).")
