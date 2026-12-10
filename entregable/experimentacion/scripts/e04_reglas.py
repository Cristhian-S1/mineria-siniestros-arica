"""Cálculos de las reglas (tarea 6) con caché reanudable.

Corre las rondas 1 y 2 sobre el entrenamiento (Arica y país sin Arica) y deja
cada resultado en ``experimentacion/datos/e04_cache/<clave>.joblib`` (fuera de
git). Un resultado ya guardado no se recalcula. El notebook
``e04_reglas.ipynb`` lee estas cachés (y las calcula si faltan); nunca se lee
aquí una fila de prueba.

Uso, desde ``proyecto/``::

    uv run --no-project --python 3.12 --with-requirements \
        experimentacion/requirements.txt python experimentacion/scripts/e04_reglas.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
for carpeta in (RAIZ, RAIZ / "experimentacion"):
    if str(carpeta) not in sys.path:
        sys.path.insert(0, str(carpeta))

from exp import calculos_reglas as cr  # noqa: E402


def main() -> None:
    contexto = cr.Contexto()
    for id_ in cr.rx.EXPERIMENTOS:
        resultado = cr.ronda1(contexto, id_)
        print(f"{id_}: PR-AUC CV {resultado.get('pr_auc_cv', float('nan')):.3f}")
    segmento = cr.ronda1_r08(contexto)
    print(f"R08: {len(segmento['subgrupos'])} subgrupos")
    control = cr.c01_reajustado(contexto)
    print(f"C01 reajustado: diferencia máxima {control['diferencia_maxima']:.2e}")
    mejores = cr.mejores_ronda1(contexto)
    print("Ronda 2 sobre:", mejores)
    for id_ in mejores:
        tabla = cr.ronda2(contexto, id_)
        privada = cr.ronda2(contexto, id_, privada=True)
        print(
            id_, "variantes:", len(tabla),
            f"mejor {tabla['pr_auc_cv'].max():.3f}; con privacidad "
            f"{privada['pr_auc_cv'].max():.3f}",
        )


if __name__ == "__main__":
    main()
