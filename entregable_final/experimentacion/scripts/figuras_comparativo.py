"""Figuras comparativas del REPORTE (tarea 8): diferencia contra el actual, con IC.

Solo lee tablas agregadas ya publicadas en ``resultados/`` (no abre la prueba ni
recalcula métricas):

- clasificación: diferencia de PR-AUC contra el actual en CV (notas del registro,
  bootstrap pareado sobre las OOF contra C01), en la comprobación temporal
  (``e02_temporal.csv``) y en la prueba de Arica (``e02_prueba_arica.csv``);
- clustering: diferencia de V de Cramér corregido contra REF en la prueba
  (``e03_prueba_arica.csv``);
- reglas: diferencia de PR-AUC contra C01 en CV (``e04_comparativo.csv``).

Uso, desde ``proyecto/``::

    uv run --no-project --python 3.12 --with-requirements \
        experimentacion/requirements.txt python \
        experimentacion/scripts/figuras_comparativo.py
"""

import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ / "experimentacion") not in sys.path:
    sys.path.insert(0, str(RAIZ / "experimentacion"))

from exp.graficos_nacional import COLOR_NEUTRO, estilo  # noqa: E402

RESULTADOS = RAIZ / "experimentacion" / "resultados"
FIGURAS = RAIZ / "experimentacion" / "figuras"

# Paleta categórica de la skill dataviz, en su orden fijo (validada: CVD ΔE ≥ 12).
SERIES = {
    "CV (entrenamiento de Arica)": ("#257de0", "o"),
    "Temporal (2024 del entrenamiento)": ("#f47230", "s"),
    "Prueba de Arica": ("#00b894", "D"),
}
FINALISTAS = ["R2_C26", "R2_C24", "R2_C09", "R2_C03", "R2_C14", "R2_C27"]
NOMBRES = {
    "R2_C26": "C26 nacional calibrado",
    "R2_C24": "C24 nacional",
    "R2_C09": "C09 Arica + asimetría",
    "R2_C03": "C03 Arica + detalle",
    "R2_C14": "C14 EBM interpretable",
    "R2_C27": "C27 antes del hecho",
}
PATRON_CV = re.compile(r"vs_C01=([+-][\d.]+) \[([+-][\d.]+);([+-][\d.]+)\]")


def leer(nombre: str) -> pd.DataFrame:
    return pd.read_csv(RESULTADOS / nombre, encoding="utf-8-sig")


def guardar(figura, nombre: str) -> Path:
    ruta = FIGURAS / nombre
    ruta.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(ruta, dpi=150, bbox_inches="tight")
    plt.close(figura)
    return ruta


def diferencias_clasificacion() -> pd.DataFrame:
    """Una fila por finalista y serie: diferencia con el actual e IC al 95 %."""
    registro = leer("registro_experimentos.csv").set_index("id")
    temporal = leer("e02_temporal.csv").set_index("id")
    prueba = leer("e02_prueba_arica.csv").set_index("id")
    filas = []
    for finalista in FINALISTAS:
        encontrado = PATRON_CV.search(registro.loc[finalista, "nota"])
        assert encontrado, f"sin vs_C01 en la nota de {finalista}"
        cv = [float(valor) for valor in encontrado.groups()]
        columnas_temporal = ["dif_vs_actual", "ic_inf", "ic_sup"]
        columnas_prueba = ["dif_pr_auc_vs_actual", "dif_ic_inf", "dif_ic_sup"]
        valores = [
            cv,
            temporal.loc[finalista, columnas_temporal].tolist(),
            prueba.loc[finalista, columnas_prueba].tolist(),
        ]
        for serie, (dif, inf, sup) in zip(SERIES, valores):
            filas.append(
                {"id": finalista, "serie": serie, "dif": dif, "inf": inf, "sup": sup}
            )
    return pd.DataFrame(filas)


def bosque(eje, tabla, etiquetas, series):
    """Forest plot horizontal: un renglón por id y un punto con IC por serie."""
    desplazamientos = {
        serie: 0.22 * (posicion - (len(series) - 1) / 2)
        for posicion, serie in enumerate(series)
    }
    for serie, (color, marcador) in series.items():
        parte = tabla[tabla["serie"] == serie]
        for _, fila in parte.iterrows():
            y = etiquetas.index(fila["id"]) + desplazamientos[serie]
            eje.plot([fila["inf"], fila["sup"]], [y, y], color=color, linewidth=2)
            eje.plot(
                fila["dif"],
                y,
                marker=marcador,
                markersize=6,
                color=color,
                markeredgecolor="white",
                markeredgewidth=1,
                linestyle="none",
            )
    eje.axvline(0, color=COLOR_NEUTRO, linewidth=1)
    eje.set_yticks(range(len(etiquetas)))
    eje.set_ylim(len(etiquetas) - 0.5, -0.5)
    eje.grid(axis="y", visible=False)


def figura_clasificacion():
    tabla = diferencias_clasificacion()
    figura, eje = plt.subplots(figsize=(7.2, 4.6))
    bosque(eje, tabla, FINALISTAS, SERIES)
    eje.set_yticklabels([NOMBRES[finalista] for finalista in FINALISTAS])
    eje.set_xlabel("Diferencia de PR-AUC contra el modelo actual (IC 95 % pareado)")
    manejadores = [
        plt.Line2D([], [], color=color, marker=marcador, linewidth=2, label=serie)
        for serie, (color, marcador) in SERIES.items()
    ]
    eje.legend(handles=manejadores, loc="upper left", frameon=False, fontsize=8)
    eje.set_title(
        "Clasificación: solo los nacionales mejoran en CV; ninguno en la prueba",
        loc="left",
        fontsize=10,
    )
    return guardar(figura, "comparativo_clasificacion.png")


def figura_clustering_reglas():
    prueba_k = leer("e03_prueba_arica.csv").set_index("id")
    reglas = leer("e04_comparativo.csv").set_index("id")
    color_prueba, marca_prueba = SERIES["Prueba de Arica"]
    color_cv, marca_cv = SERIES["CV (entrenamiento de Arica)"]
    clustering = pd.DataFrame(
        {
            "id": ["R2_K03", "R2_K05"],
            "serie": "Prueba de Arica",
            "dif": prueba_k.loc[["R2_K03", "R2_K05"], "dif_v_vs_ref"].to_numpy(),
            "inf": prueba_k.loc[["R2_K03", "R2_K05"], "ic_inferior"].to_numpy(),
            "sup": prueba_k.loc[["R2_K03", "R2_K05"], "ic_superior"].to_numpy(),
        }
    )
    ids_reglas = ["F2_R07", "F1_R03", "REF"]
    tabla_reglas = pd.DataFrame(
        {
            "id": ids_reglas,
            "serie": "CV (entrenamiento de Arica)",
            "dif": reglas.loc[ids_reglas, "dif_vs_c01"].to_numpy(),
            "inf": reglas.loc[ids_reglas, "ic_dif_inf"].to_numpy(),
            "sup": reglas.loc[ids_reglas, "ic_dif_sup"].to_numpy(),
        }
    )
    figura, (eje_k, eje_r) = plt.subplots(1, 2, figsize=(9.0, 2.8))
    bosque(
        eje_k,
        clustering,
        ["R2_K03", "R2_K05"],
        {"Prueba de Arica": (color_prueba, marca_prueba)},
    )
    eje_k.set_yticklabels(["K03 k-modes (tiempo y tipo)", "K05 k-prototypes"])
    eje_k.set_title(
        "Clustering, prueba de Arica (exploratoria)", loc="left", fontsize=10
    )
    # La línea base por tipo solo se midió con el entrenamiento: va como nota.
    comparativo = leer("e03_comparativo.csv").set_index("id")
    v_tipo = comparativo.loc["BASE_TIPO", "cramer_v_corregido"]
    v_k03 = comparativo.query("id == 'R2_K03' and k_o_eps == '7'")[
        "cramer_v_corregido"
    ].iloc[0]
    nota = (
        f"Más exigente (solo entrenamiento): por tipo V = {v_tipo:.3f}, "
        f"K03 V = {v_k03:.3f}"
    ).replace(".", ",")
    eje_k.set_xlabel(
        "Diferencia de V corregido contra REF (k-means k = 4)\n" + nota
    )
    bosque(
        eje_r,
        tabla_reglas,
        ids_reglas,
        {"CV (entrenamiento de Arica)": (color_cv, marca_cv)},
    )
    eje_r.set_yticklabels(["F2_R07 subgrupos", "F1_R03 apriori", "REF reglas actuales"])
    eje_r.set_xlabel("Diferencia de PR-AUC contra C01 (clasificador actual)")
    eje_r.set_title("Reglas como clasificador, CV", loc="left", fontsize=10)
    figura.tight_layout(w_pad=6)
    return guardar(figura, "comparativo_clustering_reglas.png")


def main():
    estilo()
    for ruta in (figura_clasificacion(), figura_clustering_reglas()):
        print(ruta.relative_to(RAIZ))


if __name__ == "__main__":
    main()
