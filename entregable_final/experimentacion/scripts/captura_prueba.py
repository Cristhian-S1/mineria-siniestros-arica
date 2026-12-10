"""Qué parte de los graves de la prueba de Arica cae en el X % de siniestros
que cada finalista marca como más riesgosos.

No elige nada: describe finalistas ya congelados con sus probabilidades de
prueba guardadas (``resultados/e02b_oof/prueba_<id>.npy``). Comprueba que el
orden de las filas reproduce la PR-AUC publicada en ``e02_prueba_arica.csv``.
IC 95 % por bootstrap de siniestros (2.000 réplicas, semilla 42).

Uso, desde proyecto/:
    uv run --no-project --python 3.12 --with-requirements \
        experimentacion/requirements.txt python experimentacion/scripts/captura_prueba.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

RAIZ = Path(__file__).resolve().parents[2]
RESULTADOS = RAIZ / "experimentacion" / "resultados"
FINALISTAS = ["R2_C24", "R2_C26", "R2_C03", "R2_C27"]
FRACCIONES = [0.1, 0.2, 0.3]
REPLICAS = 2000


def captura(prob, y, fraccion):
    """Graves dentro del ``fraccion`` más riesgoso, sobre el total de graves."""
    cuantos = int(round(fraccion * len(y)))
    mas_riesgosos = np.argsort(-prob, kind="stable")[:cuantos]
    return y[mas_riesgosos].sum() / y.sum()


def main():
    vista = pd.read_csv(
        RAIZ / "datos" / "procesados" / "vista_clasificacion.csv",
        encoding="utf-8-sig",
        usecols=["particion", "grave"],
    )
    y = vista.loc[vista["particion"] == "prueba", "grave"].to_numpy().astype(int)
    publicadas = pd.read_csv(
        RESULTADOS / "e02_prueba_arica.csv", encoding="utf-8-sig"
    ).set_index("id")
    generador = np.random.default_rng(42)
    remuestras = [generador.integers(0, len(y), len(y)) for _ in range(REPLICAS)]
    filas = []
    for finalista in FINALISTAS:
        # Las primeras filas son Arica; después vienen las del país.
        prob = np.load(RESULTADOS / "e02b_oof" / f"prueba_{finalista}.npy")[: len(y)]
        pr_auc = average_precision_score(y, prob)
        assert abs(pr_auc - publicadas.loc[finalista, "pr_auc"]) < 1e-9, finalista
        for fraccion in FRACCIONES:
            replicas = [captura(prob[i], y[i], fraccion) for i in remuestras]
            filas.append(
                {
                    "id": finalista,
                    "fraccion_revisada": fraccion,
                    "siniestros_revisados": int(round(fraccion * len(y))),
                    "graves_totales": int(y.sum()),
                    "pct_graves_capturados": 100 * captura(prob, y, fraccion),
                    "ic95_inferior": 100 * np.percentile(replicas, 2.5),
                    "ic95_superior": 100 * np.percentile(replicas, 97.5),
                    "pct_al_azar": 100 * fraccion,
                }
            )
    tabla = pd.DataFrame(filas).round(1)
    tabla.to_csv(RESULTADOS / "e02_captura_prueba.csv", index=False, encoding="utf-8-sig")
    print(tabla.to_string(index=False))


if __name__ == "__main__":
    main()
