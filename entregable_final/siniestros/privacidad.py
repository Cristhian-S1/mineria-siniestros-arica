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
