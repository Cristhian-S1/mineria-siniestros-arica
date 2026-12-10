"""Reglas de asociación hacia siniestros graves (RQ3).

Funciones para armar la matriz de ítems, filtrar las reglas que terminan en
``grave=1``, quitar las redundantes y medir su significancia y su estabilidad.
"""

import numpy as np
import pandas as pd
from scipy.stats import false_discovery_control, fisher_exact

OBJETIVO = "grave=1"
ITEMS_DOS_RUEDAS = frozenset({"vehiculo=dos_ruedas", "motocicleta=1"})
SUFIJOS_DESCONOCIDO = ("=desconocido", "=desconocida")


def a_matriz(items: pd.Series) -> pd.DataFrame:
    """Convierte textos ``a=1;b=2`` en una matriz booleana de ítems."""
    separados = items.str.split(";")
    ordenados = sorted({item for fila in separados for item in fila})
    filas = [set(fila) for fila in separados]
    matriz = pd.DataFrame(
        {item: [item in fila for fila in filas] for item in ordenados},
        index=items.index,
    )
    return matriz.astype(bool)


def minar_reglas(
    matriz: pd.DataFrame,
    min_support: float,
    max_len: int,
    min_conf: float,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ejecuta FP-Growth y genera las reglas con confianza mínima."""
    from mlxtend.frequent_patterns import association_rules, fpgrowth

    frecuentes = fpgrowth(
        matriz, min_support=min_support, use_colnames=True, max_len=max_len
    )
    candidatas = association_rules(
        frecuentes,
        num_itemsets=len(matriz),
        metric="confidence",
        min_threshold=min_conf,
    )
    return frecuentes, candidatas


def _solo_desconocidos(antecedente) -> bool:
    return all(item.endswith(SUFIJOS_DESCONOCIDO) for item in antecedente)


def hacia_grave(
    frecuentes: pd.DataFrame, min_conf: float, min_lift: float
) -> pd.DataFrame:
    """Deja las reglas ``antecedente -> grave=1`` útiles para interpretar.

    Descarta las que tienen otro consecuente, las que llevan ``grave=`` en el
    antecedente, las de antecedente formado solo por valores desconocidos y las
    que no alcanzan la confianza o el lift mínimos.
    """
    consecuente_ok = frecuentes["consequents"].apply(
        lambda c: set(c) == {OBJETIVO}
    )
    sin_grave = frecuentes["antecedents"].apply(
        lambda a: not any(item.startswith("grave=") for item in a)
    )
    informativa = frecuentes["antecedents"].apply(
        lambda a: not _solo_desconocidos(a)
    )
    umbrales = (frecuentes["confidence"] >= min_conf) & (
        frecuentes["lift"] >= min_lift
    )
    mascara = consecuente_ok & sin_grave & informativa & umbrales
    return frecuentes[mascara].reset_index(drop=True)


def sin_redundancia(reglas: pd.DataFrame) -> pd.DataFrame:
    """Descarta una regla si otra con antecedente más corto tiene lift igual o mayor.

    La otra regla debe tener como antecedente un subconjunto propio del
    antecedente de la regla evaluada.
    """
    antecedentes = [frozenset(a) for a in reglas["antecedents"]]
    lifts = reglas["lift"].to_numpy()
    conservar = []
    for i, antecedente in enumerate(antecedentes):
        redundante = any(
            antecedentes[j] < antecedente and lifts[j] >= lifts[i]
            for j in range(len(antecedentes))
        )
        conservar.append(not redundante)
    return reglas[np.array(conservar)].reset_index(drop=True)


def texto_antecedente(antecedente) -> str:
    """Escribe el antecedente como ítems ordenados separados por `` + ``."""
    return " + ".join(sorted(antecedente))


def marca_registro_2023(antecedente) -> bool:
    """Indica si la regla usa ítems afectados por el cambio de registro de 2023.

    Son los ítems cuyo valor contiene «fuga» y los de vehículos de dos ruedas.
    """
    return any(
        "fuga" in item or item in ITEMS_DOS_RUEDAS for item in antecedente
    )


def metricas_de_regla(
    matriz: pd.DataFrame, grave: pd.Series, antecedente
) -> dict:
    """Calcula n, soporte, confianza y lift de ``antecedente -> grave=1``."""
    cubre = matriz[list(antecedente)].all(axis=1)
    n_total = len(matriz)
    n_antecedente = int(cubre.sum())
    n_ambos = int((cubre & grave).sum())
    tasa_base = grave.mean() if n_total else np.nan
    if n_antecedente == 0 or not tasa_base:
        confianza = np.nan
        lift = np.nan
    else:
        confianza = n_ambos / n_antecedente
        lift = confianza / tasa_base
    return {
        "n_antecedente": n_antecedente,
        "soporte": n_ambos / n_total if n_total else np.nan,
        "confianza": confianza,
        "lift": lift,
    }


def fisher_bh(
    matriz: pd.DataFrame, grave: pd.Series, antecedentes
) -> pd.DataFrame:
    """Prueba de Fisher unilateral por regla y corrección de Benjamini-Hochberg."""
    p_valores = []
    for antecedente in antecedentes:
        cubre = matriz[list(antecedente)].all(axis=1)
        tabla = [
            [int((cubre & grave).sum()), int((cubre & ~grave).sum())],
            [int((~cubre & grave).sum()), int((~cubre & ~grave).sum())],
        ]
        p_valores.append(fisher_exact(tabla, alternative="greater")[1])
    p_valores = np.array(p_valores, dtype=float)
    q_valores = false_discovery_control(p_valores, method="bh")
    return pd.DataFrame({"p_fisher": p_valores, "q_bh": q_valores})


def metricas_por_anio(
    matriz: pd.DataFrame,
    grave: pd.Series,
    anios: pd.Series,
    antecedentes,
) -> pd.DataFrame:
    """Calcula las métricas de cada regla en cada año, en formato largo."""
    filas = []
    for anio in sorted(anios.unique()):
        en_anio = (anios == anio).to_numpy()
        matriz_anio = matriz[en_anio]
        grave_anio = grave[en_anio]
        for antecedente in antecedentes:
            metricas = metricas_de_regla(matriz_anio, grave_anio, antecedente)
            filas.append(
                {
                    "antecedente": texto_antecedente(antecedente),
                    "anio": int(anio),
                    **metricas,
                }
            )
    return pd.DataFrame(filas)


def diversificar(
    matriz: pd.DataFrame, antecedentes, max_jaccard: float, max_reglas: int
) -> list[int]:
    """Elige posiciones de reglas que no cubren casi los mismos siniestros.

    Recorre los antecedentes en el orden dado y conserva uno si su similitud de
    Jaccard con cada regla ya elegida es menor que ``max_jaccard``.
    """
    elegidas: list[int] = []
    coberturas: list[np.ndarray] = []
    for posicion, antecedente in enumerate(antecedentes):
        if len(elegidas) == max_reglas:
            break
        cubre = matriz[list(antecedente)].all(axis=1).to_numpy()
        parecida = any(
            (cubre & otra).sum() / (cubre | otra).sum() >= max_jaccard
            for otra in coberturas
        )
        if not parecida:
            elegidas.append(posicion)
            coberturas.append(cubre)
    return elegidas
