"""Figuras del notebook e05 (nacional y ciudadanía).

Reglas de diseño: una sola paleta (Arica en naranja, país en azul, tomados de
la paleta categórica de la skill ``dataviz``), un solo eje por gráfico, marcas
delgadas y todo porcentaje con su intervalo de Wilson. Los mapas dibujan solo
hexágonos ya publicados en la tarea 5 (``e03_hot_spots_hex*.csv``), nunca
puntos por siniestro.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.collections import PatchCollection  # noqa: E402
from matplotlib.patches import RegularPolygon  # noqa: E402

COLOR_ARICA = "#f47230"
COLOR_PAIS = "#257de0"
COLOR_NEUTRO = "#9c9c9c"
COLOR_TEXTO = "#191919"
COLOR_TEXTO_SUAVE = "#666666"
COLOR_REJILLA = "#e6e6e6"

NOMBRES_CORTOS = {
    "Metropolitana de Santiago": "Metropolitana",
    "Libertador General Bernardo O'Higgins": "O'Higgins",
    "Aysén del General Carlos Ibáñez del Campo": "Aysén",
    "Magallanes y de la Antártica Chilena": "Magallanes",
    "Arica y Parinacota": "Arica y Parinacota",
}


def _formato_miles(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


def _coma(valor: float, decimales: int = 1) -> str:
    return f"{valor:.{decimales}f}".replace(".", ",")


def estilo():
    """Estilo sobrio: texto oscuro, rejilla tenue, sin marco superior ni derecho."""
    plt.rcParams.update(
        {
            "font.size": 9,
            "axes.edgecolor": COLOR_NEUTRO,
            "axes.labelcolor": COLOR_TEXTO_SUAVE,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "text.color": COLOR_TEXTO,
            "xtick.color": COLOR_TEXTO_SUAVE,
            "ytick.color": COLOR_TEXTO_SUAVE,
            "axes.grid": True,
            "grid.color": COLOR_REJILLA,
            "grid.linewidth": 0.6,
            "axes.axisbelow": True,
            "figure.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )


def _guardar(figura, ruta: Path):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(ruta, dpi=150, bbox_inches="tight")
    plt.close(figura)
    return ruta


def _barras_ic(eje, posiciones, tabla, color, desplazamiento=0.0, etiqueta=None):
    xerr = np.array(
        [
            (tabla["pct_grave"] - tabla["pct_grave_lo"]).to_numpy(),
            (tabla["pct_grave_hi"] - tabla["pct_grave"]).to_numpy(),
        ]
    )
    eje.errorbar(
        tabla["pct_grave"],
        np.asarray(posiciones) + desplazamiento,
        xerr=xerr,
        fmt="o",
        color=color,
        ecolor=color,
        elinewidth=1.4,
        markersize=5,
        capsize=0,
        label=etiqueta,
        markeredgecolor="white",
        markeredgewidth=0.8,
    )


def figura_region(region: pd.DataFrame, ruta: Path):
    """% de graves por región con IC, la línea del país y n de cada región."""
    estilo()
    datos = region[region["region"] != "Todo el país"].sort_values("pct_grave")
    pais = region.loc[region["region"] == "Todo el país", "pct_grave"].iloc[0]
    figura, eje = plt.subplots(figsize=(7.5, 5.6))
    posiciones = np.arange(len(datos))
    colores = [COLOR_ARICA if a else COLOR_PAIS for a in datos["es_arica"]]
    for posicion, (_, fila), color in zip(posiciones, datos.iterrows(), colores):
        eje.errorbar(
            fila["pct_grave"],
            posicion,
            xerr=[
                [fila["pct_grave"] - fila["pct_grave_lo"]],
                [fila["pct_grave_hi"] - fila["pct_grave"]],
            ],
            fmt="o",
            color=color,
            elinewidth=1.4,
            markersize=5,
            markeredgecolor="white",
        )
    eje.axvline(pais, color=COLOR_NEUTRO, linestyle="--", linewidth=1)
    eje.text(
        pais,
        -0.75,
        f" todo el país: {_coma(pais)} %",
        color=COLOR_TEXTO_SUAVE,
        va="center",
        fontsize=8,
    )
    eje.set_ylim(-1.2, len(datos) - 0.5)
    eje.set_yticks(posiciones)
    eje.set_yticklabels([NOMBRES_CORTOS.get(r, r) for r in datos["region"]])
    maximo = datos["pct_grave_hi"].max()
    for posicion, (_, fila) in zip(posiciones, datos.iterrows()):
        eje.text(
            maximo + 0.6,
            posicion,
            f"n = {_formato_miles(int(fila['n']))}  ·  {_coma(fila['pct_grave'])} %",
            va="center",
            fontsize=8,
            color=COLOR_TEXTO_SUAVE,
        )
    eje.set_xlim(left=max(0, datos["pct_grave_lo"].min() - 1), right=maximo + 5.5)
    eje.set_xlabel(
        "Siniestros graves entre los registrados, % (barra: IC 95 % de Wilson)"
    )
    eje.set_title("Gravedad por región, 2020-2024", loc="left", fontsize=11)
    eje.grid(axis="y", visible=False)
    return _guardar(figura, ruta)


def figura_dimension_arica_pais(
    paneles: list[tuple[str, pd.DataFrame, str]], ruta: Path, alto: float, titulo: str
):
    """Puntos con IC de Arica y del país, por categoría, en uno o más paneles.

    ``paneles`` es una lista de ``(título, tabla de tabla_dimension, columna)``.
    Se marca con un círculo relleno lo que, dentro de Arica, se separa del resto
    de Arica con IC y q < 0,05 (``etiqueta_interna`` distinta de «sin
    diferencia clara» y de «pocos datos»).
    """
    estilo()
    figura, ejes = plt.subplots(
        1,
        len(paneles),
        figsize=(4.8 * len(paneles), alto),
        gridspec_kw={"width_ratios": [max(len(t), 2) for _, t, _ in paneles]},
        squeeze=False,
    )
    for eje, (subtitulo, tabla, columna) in zip(ejes[0], paneles):
        arica = tabla[tabla["ambito"] == "Arica"].reset_index(drop=True)
        pais = (
            tabla[tabla["ambito"] == "País"]
            .set_index(columna)
            .loc[arica[columna]]
            .reset_index()
        )
        posiciones = np.arange(len(arica))[::-1]
        _barras_ic(eje, posiciones, pais, COLOR_PAIS, -0.17, "País")
        _barras_ic(eje, posiciones, arica, COLOR_ARICA, 0.17, "Arica")
        eje.set_yticks(posiciones)
        eje.set_yticklabels(arica[columna], fontsize=8)
        eje.set_title(subtitulo, loc="left", fontsize=10)
        eje.set_xlabel("% de graves (IC 95 %)")
        eje.grid(axis="y", visible=False)
        for posicion, (_, fila) in zip(posiciones, arica.iterrows()):
            if fila["etiqueta_arica"] in (
                "más grave que el resto del país",
                "menos grave que el resto del país",
            ):
                eje.text(
                    1.0,
                    posicion + 0.17,
                    "*",
                    transform=eje.get_yaxis_transform(),
                    color=COLOR_ARICA,
                    fontsize=12,
                    va="center",
                    ha="right",
                )
    manejadores, nombres = ejes[0][0].get_legend_handles_labels()
    figura.legend(
        manejadores, nombres, loc="upper right", frameon=False, fontsize=8, ncol=2
    )
    figura.suptitle(titulo, x=0.01, ha="left", fontsize=11)
    figura.text(
        0.01,
        -0.02,
        "* Arica se separa del resto del país (IC de la diferencia sin el 0 y q < 0,05). "
        "Los porcentajes son sobre siniestros registrados.",
        fontsize=7.5,
        color=COLOR_TEXTO_SUAVE,
    )
    figura.tight_layout()
    return _guardar(figura, ruta)


def figura_hora_dia(
    tabla: pd.DataFrame, dias: list[str], franjas: list[str], ruta: Path
):
    """Mapa de calor día × franja de 3 h (Arica arriba, país abajo), misma escala.

    Cada celda muestra el % y n. Un borde grueso marca solo las celdas que se
    separan del resto del mismo ámbito (IC de la diferencia sin el 0 y q < 0,05).
    """
    estilo()
    figura, ejes = plt.subplots(2, 1, figsize=(9.2, 8.2))
    vmin = tabla["pct_grave"].min()
    vmax = tabla["pct_grave"].max()
    mapa = plt.get_cmap("Blues")
    for eje, ambito in zip(ejes, ["Arica", "País"]):
        datos = tabla[tabla["ambito"] == ambito]
        matriz = datos.pivot(
            index="dia_semana", columns="franja", values="pct_grave"
        ).loc[dias, franjas]
        cuentas = datos.pivot(index="dia_semana", columns="franja", values="n").loc[
            dias, franjas
        ]
        marcas = datos.pivot(
            index="dia_semana", columns="franja", values="etiqueta_interna"
        ).loc[dias, franjas]
        eje.imshow(matriz.to_numpy(), cmap=mapa, vmin=vmin, vmax=vmax, aspect="auto")
        for i, dia in enumerate(dias):
            for j, franja in enumerate(franjas):
                valor = matriz.loc[dia, franja]
                oscuro = (valor - vmin) / (vmax - vmin) > 0.6
                eje.text(
                    j,
                    i,
                    f"{_coma(valor)} %\nn={_formato_miles(int(cuentas.loc[dia, franja]))}",
                    ha="center",
                    va="center",
                    fontsize=6.8,
                    color="white" if oscuro else COLOR_TEXTO,
                )
                etiqueta = marcas.loc[dia, franja]
                if etiqueta == "más grave que el resto":
                    eje.add_patch(
                        plt.Rectangle(
                            (j - 0.5, i - 0.5),
                            1,
                            1,
                            fill=False,
                            edgecolor=COLOR_ARICA,
                            linewidth=2.4,
                        )
                    )
                elif etiqueta == "menos grave que el resto":
                    eje.add_patch(
                        plt.Rectangle(
                            (j - 0.5, i - 0.5),
                            1,
                            1,
                            fill=False,
                            edgecolor=COLOR_TEXTO,
                            linewidth=1.6,
                            linestyle=":",
                        )
                    )
        eje.set_xticks(range(len(franjas)))
        eje.set_xticklabels(franjas)
        eje.set_yticks(range(len(dias)))
        eje.set_yticklabels(dias)
        eje.grid(False)
        eje.set_title(
            f"{ambito}: % de graves por día y franja horaria", loc="left", fontsize=10
        )
        for lado in eje.spines.values():
            lado.set_visible(False)
    figura.text(
        0.01,
        0.0,
        "Borde naranja: más grave que el resto del mismo ámbito; borde punteado: menos grave "
        "(IC de la diferencia sin el 0 y q < 0,05).\nSin borde no significa «igual»: significa sin "
        "diferencia clara. Misma escala de color en los dos paneles.",
        fontsize=7.5,
        color=COLOR_TEXTO_SUAVE,
        va="top",
    )
    figura.tight_layout()
    return _guardar(figura, ruta)


def figura_descomposicion(filas: pd.DataFrame, ruta: Path):
    """Diferencia Arica - resto del país y sus dos partes, con IC por remuestreo."""
    estilo()
    figura, eje = plt.subplots(figsize=(7.8, 3.8))
    etiquetas = []
    posicion = 0
    posiciones = []
    for _, fila in filas.iterrows():
        for efecto, nombre, color in [
            ("diferencia_pp", "diferencia total", COLOR_NEUTRO),
            ("efecto_mezcla_pp", "por la mezcla de siniestros", COLOR_PAIS),
            ("efecto_gravedad_pp", "por la gravedad dentro de cada grupo", COLOR_ARICA),
        ]:
            valor = fila[efecto]
            lo = fila[f"{efecto}_lo"]
            hi = fila[f"{efecto}_hi"]
            eje.errorbar(
                valor,
                posicion,
                xerr=[[valor - lo], [hi - valor]],
                fmt="o",
                color=color,
                elinewidth=1.4,
                markersize=6,
                markeredgecolor="white",
            )
            etiquetas.append(f"{fila['nivel']}: {nombre}")
            posiciones.append(posicion)
            eje.text(
                hi + 0.08,
                posicion,
                f"{_coma(valor, 2)} pp",
                va="center",
                fontsize=8,
                color=COLOR_TEXTO_SUAVE,
            )
            posicion -= 1
        posicion -= 0.6
    eje.axvline(0, color=COLOR_NEUTRO, linewidth=1)
    eje.set_yticks(posiciones)
    eje.set_yticklabels(etiquetas, fontsize=8)
    eje.set_xlabel(
        "Puntos porcentuales de graves, Arica menos resto del país (IC 95 %)"
    )
    eje.set_title("¿Por qué Arica se aparta del país?", loc="left", fontsize=11)
    eje.grid(axis="y", visible=False)
    return _guardar(figura, ruta)


def figura_serie_anual(serie: pd.DataFrame, ruta: Path):
    """% de graves por año en Arica y el país, con IC, y n por año."""
    estilo()
    figura, (eje, eje_n) = plt.subplots(
        2, 1, figsize=(7.2, 5.6), gridspec_kw={"height_ratios": [3, 1.2]}, sharex=True
    )
    for ambito, color, desplazamiento in [
        ("País", COLOR_PAIS, -0.06),
        ("Arica", COLOR_ARICA, 0.06),
    ]:
        datos = serie[serie["ambito"] == ambito]
        eje.errorbar(
            datos["anio"] + desplazamiento,
            datos["pct_grave"],
            yerr=[
                datos["pct_grave"] - datos["pct_grave_lo"],
                datos["pct_grave_hi"] - datos["pct_grave"],
            ],
            fmt="-o",
            color=color,
            linewidth=1.6,
            markersize=6,
            elinewidth=1.2,
            markeredgecolor="white",
            label=ambito,
        )
        eje_n.plot(
            datos["anio"],
            datos["n"],
            "-o",
            color=color,
            linewidth=1.6,
            markersize=5,
            markeredgecolor="white",
        )
        eje_n.set_yscale("log")
    eje.set_ylabel("% de graves (IC 95 %)")
    eje.legend(frameon=False, loc="upper right")
    eje.set_title("Evolución 2020-2024", loc="left", fontsize=11)
    eje_n.set_ylabel("Siniestros (escala log)")
    eje_n.set_xticks(sorted(serie["anio"].unique()))
    eje_n.set_xlabel("Año (2020 y 2021: restricciones por la pandemia)")
    figura.tight_layout()
    return _guardar(figura, ruta)


def _proyectar(lat, lon, lat0: float):
    x = (np.asarray(lon) - 0) * np.cos(np.radians(lat0)) * 111.32
    y = np.asarray(lat) * 110.57
    return x, y


def _hexagonos(eje, tabla: pd.DataFrame, lado_m: float, lat0: float, **opciones):
    x, y = _proyectar(tabla["lat_centro"], tabla["lon_centro"], lat0)
    radio = lado_m / 1000.0
    parches = [
        RegularPolygon((px, py), numVertices=6, radius=radio) for px, py in zip(x, y)
    ]
    coleccion = PatchCollection(parches, **opciones)
    eje.add_collection(coleccion)
    return coleccion


def mapa_hexagonos_arica(hex_todos: pd.DataFrame, publicados: pd.DataFrame, ruta: Path):
    """Hexágonos de 250 m de Arica: gris (sin % publicado) y % de graves (n >= 10).

    Borde naranja grueso: caliente por % de graves (Gi*); borde negro punteado:
    caliente por conteo de graves. Solo hexágonos ya publicados en la tarea 5.
    El mapa se recorta a la zona donde está el 96 % de los hexágonos con
    n >= 10 (la ciudad de Arica); el resto son tramos de ruta alejados.
    """
    estilo()
    figura, eje = plt.subplots(figsize=(7.0, 6.6))
    lat0 = float(publicados["lat_centro"].mean())
    lat_min, lat_max = publicados["lat_centro"].quantile([0.02, 0.98])
    lon_min, lon_max = publicados["lon_centro"].quantile([0.02, 0.98])
    margen = 0.006
    dentro = hex_todos["lat_centro"].between(
        lat_min - margen, lat_max + margen
    ) & hex_todos["lon_centro"].between(lon_min - margen, lon_max + margen)
    ventana = hex_todos[dentro]
    chicos = ventana[ventana["n"] < 10]
    _hexagonos(
        eje, chicos, 250, lat0, facecolor="#e4e4e4", edgecolor="white", linewidth=0.4
    )
    visibles = publicados[
        publicados["lat_centro"].between(lat_min - margen, lat_max + margen)
        & publicados["lon_centro"].between(lon_min - margen, lon_max + margen)
    ]
    fuera_de_ventana = len(publicados) - len(visibles)
    coleccion = _hexagonos(
        eje, visibles, 250, lat0, edgecolor="white", linewidth=0.4, cmap="Blues"
    )
    coleccion.set_array(visibles["pct_grave"].to_numpy())
    coleccion.set_clim(0, 35)
    for _, fila in visibles.iterrows():
        x, y = _proyectar([fila["lat_centro"]], [fila["lon_centro"]], lat0)
        if fila["es_caliente_tasa"]:
            eje.add_patch(
                RegularPolygon(
                    (x[0], y[0]),
                    6,
                    radius=0.27,
                    fill=False,
                    edgecolor=COLOR_ARICA,
                    linewidth=2.6,
                )
            )
        if fila["es_caliente_conteo"]:
            eje.add_patch(
                RegularPolygon(
                    (x[0], y[0]),
                    6,
                    radius=0.3,
                    fill=False,
                    edgecolor=COLOR_TEXTO,
                    linewidth=1.5,
                    linestyle=":",
                )
            )
    x_v, y_v = _proyectar(ventana["lat_centro"], ventana["lon_centro"], lat0)
    eje.set_xlim(x_v.min() - 0.4, x_v.max() + 0.4)
    eje.set_ylim(y_v.min() - 0.4, y_v.max() + 0.4)
    eje.set_aspect("equal")
    eje.grid(False)
    eje.set_xticks([])
    eje.set_yticks([])
    for lado in eje.spines.values():
        lado.set_visible(False)
    barra = figura.colorbar(coleccion, ax=eje, shrink=0.55, pad=0.02, extend="max")
    barra.set_label("% de graves (hexágonos con n ≥ 10)")
    eje.set_title(
        "Hexágonos de Arica (250 m), recortado a la ciudad", loc="left", fontsize=11
    )
    figura.text(
        0.01,
        0.04,
        "Gris: menos de 10 siniestros, sin % publicado. Borde naranja: concentración de gravedad (Gi*, % suavizado).\n"
        "Borde punteado: concentración de graves en número. No son lo mismo: más siniestros graves\n"
        f"no siempre significa siniestros más graves. {fuera_de_ventana} hexágonos publicados de rutas lejanas quedan\n"
        "fuera del recorte. Sin calles ni direcciones: solo hexágonos agregados.",
        fontsize=7.5,
        color=COLOR_TEXTO_SUAVE,
        va="top",
    )
    return _guardar(figura, ruta)


def mapa_hexagonos_pais(hex_pais: pd.DataFrame, resumen: pd.DataFrame, ruta: Path):
    """Hexágonos de 1 km del país sin Arica y número de calientes por región."""
    estilo()
    figura, (eje_mapa, eje_barras) = plt.subplots(
        1, 2, figsize=(10.0, 9.0), gridspec_kw={"width_ratios": [0.8, 1.5]}
    )
    publicados = hex_pais[hex_pais["n"] >= 10]
    lat0 = float(publicados["lat_centro"].mean())
    x, y = _proyectar(publicados["lat_centro"], publicados["lon_centro"], lat0)
    eje_mapa.scatter(
        x, y, s=2, color="#d9d9d9", linewidths=0, label="hexágonos con n ≥ 10"
    )
    conteo = publicados[publicados["clase_conteo"] == "caliente"]
    tasa = publicados[publicados["clase"] == "caliente"]
    xc, yc = _proyectar(conteo["lat_centro"], conteo["lon_centro"], lat0)
    xt, yt = _proyectar(tasa["lat_centro"], tasa["lon_centro"], lat0)
    eje_mapa.scatter(
        xc, yc, s=10, color=COLOR_PAIS, linewidths=0, label="calientes por conteo"
    )
    eje_mapa.scatter(
        xt,
        yt,
        s=26,
        facecolor=COLOR_ARICA,
        edgecolor="white",
        linewidths=0.5,
        label="calientes por % de graves",
    )
    centro_x = float(np.median(x))
    eje_mapa.set_xlim(centro_x - 330, centro_x + 330)
    eje_mapa.set_aspect("equal")
    eje_mapa.axis("off")
    eje_mapa.legend(loc="lower left", frameon=False, fontsize=7, markerscale=1.5)
    eje_mapa.set_title(
        "Hexágonos de 1 km (sin Arica ni islas)", loc="left", fontsize=10
    )
    datos = resumen.sort_values("hex_calientes_conteo")
    posiciones = np.arange(len(datos))
    eje_barras.barh(
        posiciones + 0.18,
        datos["hex_calientes_conteo"],
        height=0.34,
        color=COLOR_PAIS,
        label="por conteo",
    )
    eje_barras.barh(
        posiciones - 0.18,
        datos["hex_calientes_tasa"],
        height=0.34,
        color=COLOR_ARICA,
        label="por % de graves",
    )
    eje_barras.set_yticks(posiciones)
    eje_barras.set_yticklabels(
        [NOMBRES_CORTOS.get(r, r) for r in datos["region"]], fontsize=8
    )
    eje_barras.set_xlabel("Hexágonos calientes (Gi*)")
    eje_barras.legend(frameon=False, fontsize=8, loc="lower right")
    eje_barras.grid(axis="y", visible=False)
    eje_barras.set_title("Por región", loc="left", fontsize=10)
    figura.tight_layout()
    return _guardar(figura, ruta)
