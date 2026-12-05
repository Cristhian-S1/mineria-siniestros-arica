"""Agregación espacial en hexágonos para no publicar ubicaciones exactas."""

import numpy as np
import pandas as pd


def _redondear_axial(q: np.ndarray, r: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Redondea coordenadas axiales fraccionarias a la celda hexagonal más cercana.

    Usa la coordenada cúbica ``s = -q - r`` y corrige el componente con mayor
    error de redondeo.
    """
    s = -q - r
    q_redondeado = np.round(q)
    r_redondeado = np.round(r)
    s_redondeado = np.round(s)

    diferencia_q = np.abs(q_redondeado - q)
    diferencia_r = np.abs(r_redondeado - r)
    diferencia_s = np.abs(s_redondeado - s)

    ajustar_q = (diferencia_q > diferencia_r) & (
        diferencia_q > diferencia_s
    )
    ajustar_r = (~ajustar_q) & (diferencia_r > diferencia_s)

    q_redondeado = np.where(
        ajustar_q, -r_redondeado - s_redondeado, q_redondeado
    )
    r_redondeado = np.where(
        ajustar_r, -q_redondeado - s_redondeado, r_redondeado
    )
    return q_redondeado, r_redondeado


def hexagonos(
    x_m: np.ndarray,
    y_m: np.ndarray,
    lado_m: float = 250,
    minimo: int = 2,
) -> pd.DataFrame:
    """Cuenta puntos por hexágono de punta arriba y descarta los de bajo conteo.

    ``x_m`` e ``y_m`` son coordenadas proyectadas en metros. Los hexágonos
    tienen lado ``lado_m`` y se indexan con coordenadas axiales ``(q, r)``.
    Las coordenadas no finitas (``NaN`` o infinito) se excluyen antes de
    agrupar. Devuelve ``hex_id`` (texto ``"q_r"``), ``x_centro``,
    ``y_centro`` y ``n``, solo con los hexágonos que tienen al menos
    ``minimo`` puntos, ordenados por ``n`` de mayor a menor.
    """
    x = np.asarray(x_m, dtype=float)
    y = np.asarray(y_m, dtype=float)
    if x.shape != y.shape:
        raise ValueError("x_m e y_m deben tener la misma forma")

    finitos = np.isfinite(x) & np.isfinite(y)
    x = x[finitos]
    y = y[finitos]
    if x.size == 0:
        return pd.DataFrame(
            {
                "hex_id": pd.Series(dtype=object),
                "x_centro": pd.Series(dtype=float),
                "y_centro": pd.Series(dtype=float),
                "n": pd.Series(dtype=int),
            }
        )

    raiz_tres = np.sqrt(3.0)
    q = (raiz_tres / 3.0 * x - y / 3.0) / lado_m
    r = (2.0 / 3.0 * y) / lado_m
    q_redondeado, r_redondeado = _redondear_axial(q, r)

    q_entero = q_redondeado.astype(int)
    r_entero = r_redondeado.astype(int)
    hex_id = np.array(
        [f"{qi}_{ri}" for qi, ri in zip(q_entero, r_entero)],
        dtype=object,
    )
    x_centro = lado_m * raiz_tres * (q_entero + r_entero / 2.0)
    y_centro = lado_m * 1.5 * r_entero

    tabla = pd.DataFrame(
        {"hex_id": hex_id, "x_centro": x_centro, "y_centro": y_centro}
    )
    conteo = tabla.groupby("hex_id", as_index=False).agg(
        x_centro=("x_centro", "first"),
        y_centro=("y_centro", "first"),
        n=("hex_id", "size"),
    )
    conteo = conteo[conteo["n"] >= minimo]
    conteo = conteo.sort_values("n", ascending=False, kind="stable")
    return conteo.reset_index(drop=True)[
        ["hex_id", "x_centro", "y_centro", "n"]
    ]


# ---------------------------------------------------------------------------
# n mínimo para publicar graves, porcentajes e intervalos
# ---------------------------------------------------------------------------

MINIMO_PORCENTAJE = 10

# Columna de tamaño -> columnas que, con ese tamaño bajo el mínimo, dejarían
# despejar el conteo de graves (con n y el % basta una división).
DEPENDIENTES_DEL_TAMANO = {
    "n": {
        "graves",
        "pct_grave",
        "pct_grave_suavizado",
        "pct_grave_lo",
        "pct_grave_hi",
        "pct_lo",
        "pct_hi",
        "pct",
        "ic_inf",
        "ic_sup",
        "ic95_inferior",
        "ic95_superior",
        "lift_grave",
        "pct_grupo_dominante",
    },
    "n_antecedente": {
        "soporte",
        "confianza",
        "lift",
        "p_fisher",
        "q_bh",
        "ic_inf",
        "ic_sup",
    },
    "n_antecedente_prueba": {"confianza_prueba", "lift_prueba"},
}


def _chicos(tabla: pd.DataFrame, columna_n: str, minimo: int) -> pd.Series:
    """Filas cuyo tamaño es menor que ``minimo`` o falta."""
    tamano = pd.to_numeric(tabla[columna_n], errors="coerce")
    return tamano.isna() | (tamano < minimo)


def anular_si_n_chico(
    tabla: pd.DataFrame, minimo: int = MINIMO_PORCENTAJE, por: str | None = None
) -> pd.DataFrame:
    """Copia de ``tabla`` con nulos los graves y porcentajes de grupos chicos.

    Mira cada columna de tamaño de ``DEPENDIENTES_DEL_TAMANO`` que exista y
    deja nulas sus columnas dependientes donde el tamaño es menor que
    ``minimo`` (o nulo). El tamaño en sí se conserva.

    Con ``por`` (columna que agrupa las filas, por ejemplo la regla en una
    serie por año) se agrega la supresión complementaria: si un grupo queda
    con **una sola** fila oculta, sus graves se despejarían restando las
    demás del total publicado, así que se oculta también la fila de menor
    tamaño de las que quedaban visibles.
    """
    resultado = tabla.copy()
    for columna_n, dependientes in DEPENDIENTES_DEL_TAMANO.items():
        if columna_n not in resultado.columns:
            continue
        chicos = _chicos(resultado, columna_n, minimo)
        if por is not None:
            chicos = chicos | _complementarias(resultado, columna_n, chicos, por)
        for columna in sorted(dependientes & set(resultado.columns)):
            resultado[columna] = resultado[columna].astype(float).mask(chicos)
    return resultado


def _complementarias(
    tabla: pd.DataFrame, columna_n: str, chicos: pd.Series, por: str
) -> pd.Series:
    """Fila visible de menor tamaño en cada grupo con una sola fila oculta."""
    extra = pd.Series(False, index=tabla.index)
    tamano = pd.to_numeric(tabla[columna_n], errors="coerce")
    for _, filas in tabla.groupby(por).groups.items():
        filas = pd.Index(filas)
        ocultas = chicos.loc[filas]
        if ocultas.sum() != 1:
            continue
        visibles = filas[~ocultas.to_numpy()]
        if len(visibles):
            extra.loc[tamano.loc[visibles].idxmin()] = True
    return extra


def violaciones(tabla: pd.DataFrame, minimo: int = MINIMO_PORCENTAJE) -> list[str]:
    """Columnas que publican graves o porcentajes de grupos con n < ``minimo``."""
    incumplidas = []
    for columna_n, dependientes in DEPENDIENTES_DEL_TAMANO.items():
        if columna_n not in tabla.columns:
            continue
        chicos = _chicos(tabla, columna_n, minimo)
        for columna in sorted(dependientes & set(tabla.columns)):
            if tabla.loc[chicos, columna].notna().any():
                incumplidas.append(f"{columna} con {columna_n} < {minimo}")
    return incumplidas
