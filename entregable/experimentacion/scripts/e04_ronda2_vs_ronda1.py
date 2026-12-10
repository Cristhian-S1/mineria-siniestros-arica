"""Cierre de la spec 5.2 para las reglas: ronda 2 frente a ronda 1 (tarea 6).

Compara, con las predicciones fuera de pliegue (OOF) del entrenamiento de
Arica y bootstrap pareado, cada variante elegida de la ronda 2 con el OOF de la
ronda 1 de su mismo origen (R03 y R07). Usa solo la caché de entrenamiento
(``experimentacion/datos/e04_cache``); no lee la prueba. Guarda:

- ``e04_ronda2_vs_ronda1.csv``: la comparación pareada.
- ``e04_comprobaciones.csv``: dos comprobaciones de entrenamiento citadas en el
  notebook (subgrupos de R08 con moto y reglas de simetría con vulnerable).

Uso, desde ``proyecto/``::

    uv run --no-project --python 3.12 --with-requirements \
        experimentacion/requirements.txt python \
        experimentacion/scripts/e04_ronda2_vs_ronda1.py
"""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
for carpeta in (RAIZ, RAIZ / "experimentacion"):
    if str(carpeta) not in sys.path:
        sys.path.insert(0, str(carpeta))

from exp import reglas_exp as rx  # noqa: E402
from exp.protocolo import bootstrap_pareado  # noqa: E402

CACHE = rx.CARPETA_CACHE
RESULTADOS = RAIZ / "experimentacion" / "resultados"
LEGIBLE = 25  # tope de reglas de un finalista, el mismo del notebook


def cargar(clave: str) -> dict:
    ruta = CACHE / f"{clave}.joblib"
    if not ruta.exists():
        raise FileNotFoundError(f"falta la caché {ruta.name}: corre e04_reglas.py")
    return joblib.load(ruta)


def comparar(grave, origen, nombre, variante, n_reglas, pr_auc, oof, oof_r1, pr_r1):
    resultado = bootstrap_pareado(grave, oof, oof_r1)
    return {
        "origen": origen,
        "comparacion": nombre,
        "variante": variante,
        "n_reglas": int(n_reglas),
        "pr_auc_ronda1": round(float(pr_r1), 4),
        "pr_auc_ronda2": round(float(pr_auc), 4),
        "diferencia": round(float(resultado["diferencia"]), 4),
        "ic_inf": round(float(resultado["ic_inf"]), 4),
        "ic_sup": round(float(resultado["ic_sup"]), 4),
        "mejora_clara": bool(resultado["clara"] and resultado["diferencia"] > 0),
    }


def ronda2_vs_ronda1(grave: np.ndarray, finalistas: list[dict]) -> pd.DataFrame:
    filas = []
    for origen in ("R03", "R07"):
        r1 = cargar(f"r1_{origen}")
        oof_r1, pr_r1 = r1["oof"], r1["pr_auc_cv"]
        libre = cargar(f"r2_{origen}")  # sin privacidad
        privada = cargar(f"r2p_{origen}")  # privacidad dentro del pliegue
        tabla_libre, tabla_privada = libre["tabla"], privada["tabla"]
        elegidas = {
            "mejor sin privacidad (sin tope de reglas)": (
                libre, tabla_libre.sort_values(["pr_auc_cv", "n_reglas"],
                                               ascending=[False, True]).iloc[0]),
            f"mejor sin privacidad (<= {LEGIBLE} reglas)": (
                libre, tabla_libre[tabla_libre["n_reglas"] <= LEGIBLE].sort_values(
                    ["pr_auc_cv", "n_reglas"], ascending=[False, True]).iloc[0]),
            "mejor con privacidad (sin tope de reglas)": (
                privada, tabla_privada.sort_values(["pr_auc_cv", "n_reglas"],
                                                   ascending=[False, True]).iloc[0]),
        }
        for nombre, (fuente, fila) in elegidas.items():
            filas.append(
                comparar(grave, origen, nombre, fila["variante"], fila["n_reglas"],
                         fila["pr_auc_cv"], fuente["oofs"][fila["variante"]],
                         oof_r1, pr_r1)
            )
        for finalista in finalistas:
            if finalista["origen"] != origen:
                continue
            variante = finalista["variante"]
            oof = cargar(f"cv_publicable_{finalista['id']}_{variante}")["oof"]
            entrenamiento = finalista["entrenamiento"]
            filas.append(
                comparar(grave, origen, "finalista (con privacidad, <= 25 reglas)",
                         variante, entrenamiento["n_reglas"],
                         entrenamiento["pr_auc_cv"], oof, oof_r1, pr_r1)
            )
    return pd.DataFrame(filas)


def comprobaciones(arica: pd.DataFrame) -> pd.DataFrame:
    """Hechos de entrenamiento que el notebook cita."""
    filas = []
    # 1. Subgrupos de R08: cuántos nombran moto o dos ruedas y cuántos solo
    # "vulnerable" (moto o bicicleta). Usa el CSV publicado.
    subgrupos = pd.read_csv(RESULTADOS / "e04_subgrupos.csv", encoding="utf-8-sig")
    r08 = subgrupos[subgrupos["experimento"] == "R08"]
    nombres = r08["antecedente"]
    moto = nombres.str.contains("moto|dos_ruedas")
    vulnerable = nombres.str.contains("vulnerable")
    filas += [
        ("R08: subgrupos publicados", len(r08)),
        ("R08: con ítem de moto o dos ruedas", int(moto.sum())),
        ("R08: con moto, dos ruedas o simetría con vulnerable (la cuenta de la celda 10)",
         int((moto | vulnerable).sum())),
    ]
    # 2. Simetría con vulnerable y zona, en el entrenamiento de Arica.
    items = arica["items_composicion"].str.split(";").map(set)
    simetria = items.map(lambda s: "simetria=multiple_con_vulnerable" in s)
    urbana = items.map(lambda s: "zona=URBANA" in s)
    rural = items.map(lambda s: "zona=RURAL" in s)
    filas += [
        ("Entrenamiento: simetria=multiple_con_vulnerable", int(simetria.sum())),
        ("Entrenamiento: ... y zona=URBANA", int((simetria & urbana).sum())),
        ("Entrenamiento: ... y zona=RURAL", int((simetria & rural).sum())),
        ("Entrenamiento: ... sin zona", int((simetria & ~urbana & ~rural).sum())),
    ]
    # n publicados en la prueba (ya están en el CSV de reglas finales de F2).
    finales = pd.read_csv(
        RESULTADOS / "e04_reglas_finales_F2_R07.csv", encoding="utf-8-sig"
    ).set_index("antecedente")
    for antecedente in (
        "simetria=multiple_con_vulnerable",
        "simetria=multiple_con_vulnerable + zona=URBANA",
    ):
        n = finales.loc[antecedente, "n_prueba"]
        filas.append((f"Prueba (publicado): {antecedente}", int(n)))
    return pd.DataFrame(filas, columns=["comprobacion", "valor"])


def main() -> None:
    arica = rx.cargar_arica("entrenamiento")
    assert (arica["particion"] == "entrenamiento").all()
    grave = arica["grave"].to_numpy().astype(bool)
    finalistas = json.loads(
        (RESULTADOS / "finalistas.json").read_text(encoding="utf-8")
    )["reglas"]
    tabla = ronda2_vs_ronda1(grave, finalistas)
    tabla.to_csv(RESULTADOS / "e04_ronda2_vs_ronda1.csv", index=False,
                 encoding="utf-8-sig")
    print(tabla.to_string(index=False))
    hechos = comprobaciones(arica)
    hechos.to_csv(RESULTADOS / "e04_comprobaciones.csv", index=False,
                  encoding="utf-8-sig")
    print(hechos.to_string(index=False))


if __name__ == "__main__":
    main()
