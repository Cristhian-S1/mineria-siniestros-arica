"""Registra la ronda 2 de las reglas (tarea 6) en ``registro_experimentos.csv``.

Lee ``e04_ronda2.csv`` y ``finalistas.json`` (ya escritos por el notebook
``e04_reglas.ipynb``) y registra, por cada origen, la mejor variante sin
privacidad, la mejor con privacidad y el finalista. No lee la prueba y no se
duplica nada al repetir: ``registrar_una_vez`` omite los ``id`` ya registrados.

Uso, desde ``proyecto/``::

    uv run --no-project --python 3.12 --with-requirements \
        experimentacion/requirements.txt python \
        experimentacion/scripts/registrar_e04_ronda2.py
"""

import json
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
for carpeta in (RAIZ, RAIZ / "experimentacion"):
    if str(carpeta) not in sys.path:
        sys.path.insert(0, str(carpeta))

from exp.agrupamiento import nota, registrar_una_vez  # noqa: E402

RESULTADOS = RAIZ / "experimentacion" / "resultados"
ALGORITMOS = {"seleccion": "apriori_conteo", "subgrupos": "pysubgroup_wracc"}
VISTAS = {"R03": "items_simples", "R07": "items_composicion"}


def fila_registro(origen, id_, variante, valor, sd, segundos_nota, etiqueta):
    return {
        "id": id_,
        "etapa": "reglas",
        "ronda": 2,
        "vista": VISTAS.get(origen, "items_composicion"),
        "fuentes": "siniestros+personas" + ("" if origen == "R03" else "+osm"),
        "datos": "Arica",
        "algoritmo": ALGORITMOS["subgrupos" if origen == "R07" else "seleccion"],
        "tratamiento": f"{etiqueta}: {variante}",
        "metrica": "pr_auc",
        "valor_cv": round(float(valor), 4),
        "sd_cv": round(float(sd), 4),
        "segundos": 0.0,
        "nota": segundos_nota,
    }


def main() -> None:
    ronda2 = pd.read_csv(RESULTADOS / "e04_ronda2.csv", encoding="utf-8-sig")
    finalistas = json.loads((RESULTADOS / "finalistas.json").read_text("utf-8"))
    nuevas = 0
    for origen, tabla in ronda2.groupby("origen"):
        libre = tabla.sort_values("pr_auc_cv_sin_privacidad", ascending=False).iloc[0]
        privada = tabla.sort_values("pr_auc_cv", ascending=False).iloc[0]
        filas = [
            (f"{origen}_mejor_sin_privacidad", libre["variante"],
             libre["pr_auc_cv_sin_privacidad"], float("nan"), "mejor variante sin privacidad",
             nota(n_reglas=int(libre["n_reglas_sin_privacidad"]))),
            (f"{origen}_mejor_con_privacidad", privada["variante"],
             privada["pr_auc_cv"], privada["sd_cv"], "mejor variante con privacidad",
             nota(n_reglas=int(privada["n_reglas"]))),
        ]
        for finalista in finalistas["reglas"]:
            if finalista["origen"] == origen:
                entrenamiento = finalista["entrenamiento"]
                filas.append(
                    (finalista["id"], finalista["variante"],
                     entrenamiento["pr_auc_cv"], entrenamiento["sd_cv"],
                     "finalista (<= 25 reglas, privacidad en el pliegue)",
                     nota(
                         n_reglas=entrenamiento["n_reglas"],
                         lift_mediano=entrenamiento["lift_mediano"],
                         conf_mediana=entrenamiento["conf_mediana"],
                         vs_BASE_TIPO=entrenamiento["dif_pr_auc_vs_base_tipo"],
                         supera_base_tipo=entrenamiento["supera_base_tipo"],
                     ))
                )
        for id_, variante, valor, sd, etiqueta, texto in filas:
            nuevas += registrar_una_vez(
                fila_registro(origen, id_, variante, valor, sd, texto, etiqueta)
            )
    print("Filas nuevas en el registro:", nuevas)


if __name__ == "__main__":
    main()
