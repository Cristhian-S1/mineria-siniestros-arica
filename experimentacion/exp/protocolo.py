"""Protocolo de evaluación de la experimentación (secciones 4, 5 y 5.1 del diseño).

- ``cv_arica``: validación cruzada de 5 pliegues sobre el entrenamiento de
  Arica. Los datos extra (por ejemplo, el entrenamiento nacional) se agregan
  solo al lado de ajuste de cada pliegue.
- ``validacion_temporal``: entrena con 2020-2023 y predice 2024, dentro del
  entrenamiento.
- ``bootstrap_pareado``: intervalo de la diferencia entre dos modelos sobre las
  mismas filas.
- ``precision_a_recall`` y ``metricas_subgrupo``: métricas secundarias.
- ``abrir_prueba``: candado que impide mirar la prueba sin finalistas fijados.
"""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold

from siniestros.config import N_PLIEGUES, SEMILLA

CARPETA_EXPERIMENTACION = Path(__file__).resolve().parent.parent
FINALISTAS = CARPETA_EXPERIMENTACION / "resultados" / "finalistas.json"
ANIO_VALIDACION = 2024

Estimator = Any  # cualquier objeto con fit(X, y) y predict_proba(X)


def _tomar(datos, indices: np.ndarray):
    """Filas por posición, sea un DataFrame, una Series o un arreglo."""
    if isinstance(datos, (pd.DataFrame, pd.Series)):
        return datos.iloc[indices]
    return np.asarray(datos)[indices]


def _filtrar(datos, mascara: np.ndarray):
    """Filas que cumplen una máscara booleana."""
    return _tomar(datos, np.flatnonzero(mascara))


def _unir(principal, extra):
    """Concatena las filas extra debajo de las principales."""
    if extra is None:
        return principal
    if isinstance(principal, (pd.DataFrame, pd.Series)):
        return pd.concat([principal, extra])
    return np.concatenate([np.asarray(principal), np.asarray(extra)])


def _probabilidad(modelo: Estimator, X) -> np.ndarray:
    return np.asarray(modelo.predict_proba(X))[:, 1]


def _revisar_extra(*extras) -> None:
    """Los datos extra van completos o no van."""
    dados = [extra is not None for extra in extras]
    if any(dados) and not all(dados):
        raise ValueError("X_extra, y_extra (y anio_extra) van juntos o no van")


def cv_arica(
    crear_modelo: Callable[[], Estimator],
    X_arica,
    y_arica,
    X_extra=None,
    y_extra=None,
) -> np.ndarray:
    """Probabilidad fuera de pliegue para cada fila de entrenamiento de Arica.

    ``X_arica`` e ``y_arica`` son solo las filas de entrenamiento de Arica.
    Los pliegues son ``StratifiedKFold(N_PLIEGUES, shuffle=True,
    random_state=SEMILLA)``. En cada pliegue se ajusta un modelo nuevo
    (``crear_modelo()``) con el resto de Arica más todas las filas extra, y se
    predice el pliegue de Arica. Las filas extra nunca se predicen.
    """
    _revisar_extra(X_extra, y_extra)
    y_arica_arreglo = np.asarray(y_arica).astype(int)
    pliegues = StratifiedKFold(N_PLIEGUES, shuffle=True, random_state=SEMILLA)
    probabilidad = np.full(len(y_arica_arreglo), np.nan)
    for indices_ajuste, indices_validacion in pliegues.split(
        np.zeros(len(y_arica_arreglo)), y_arica_arreglo
    ):
        X_ajuste = _unir(_tomar(X_arica, indices_ajuste), X_extra)
        y_ajuste = _unir(_tomar(y_arica, indices_ajuste), y_extra)
        modelo = crear_modelo()
        modelo.fit(X_ajuste, y_ajuste)
        X_validacion = _tomar(X_arica, indices_validacion)
        probabilidad[indices_validacion] = _probabilidad(modelo, X_validacion)
    return probabilidad


def validacion_temporal(
    crear_modelo: Callable[[], Estimator],
    X,
    y,
    anio,
    X_extra=None,
    y_extra=None,
    anio_extra=None,
) -> np.ndarray:
    """Entrena con 2020-2023 y devuelve la probabilidad de las filas de 2024.

    Todo ocurre dentro del entrenamiento: ``X``, ``y`` y ``anio`` son filas de
    entrenamiento (de Arica, por ejemplo). Las filas extra se agregan al ajuste
    solo si son de 2023 o antes. El orden del resultado es el de las filas de
    ``X`` con ``anio == 2024``.
    """
    _revisar_extra(X_extra, y_extra, anio_extra)
    anio = np.asarray(anio)
    es_ajuste = anio < ANIO_VALIDACION
    es_validacion = anio == ANIO_VALIDACION
    X_ajuste = _filtrar(X, es_ajuste)
    y_ajuste = _filtrar(y, es_ajuste)
    if X_extra is not None:
        extra_antes = np.asarray(anio_extra) < ANIO_VALIDACION
        X_ajuste = _unir(X_ajuste, _filtrar(X_extra, extra_antes))
        y_ajuste = _unir(y_ajuste, _filtrar(y_extra, extra_antes))
    modelo = crear_modelo()
    modelo.fit(X_ajuste, y_ajuste)
    return _probabilidad(modelo, _filtrar(X, es_validacion))


def _metrica_sin_umbral(y: np.ndarray, prob: np.ndarray, metrica: str) -> float:
    if metrica == "pr_auc":
        return float(average_precision_score(y, prob))
    if metrica == "roc_auc":
        return float(roc_auc_score(y, prob))
    if metrica == "brier":
        return float(brier_score_loss(y, prob))
    raise ValueError(f"métrica desconocida: {metrica!r}")


def bootstrap_pareado(
    y,
    prob_a,
    prob_b,
    metrica: str = "pr_auc",
    n: int = 2000,
) -> dict:
    """Diferencia ``metrica(a) - metrica(b)`` con IC al 95 % por bootstrap.

    Remuestrea las mismas filas para los dos modelos (pareado). ``metrica`` es
    ``pr_auc``, ``roc_auc`` o ``brier`` (en Brier, menos es mejor). Las
    réplicas con una sola clase se omiten. ``clara`` es ``True`` si el IC
    excluye el 0.
    """
    y = np.asarray(y).astype(int)
    prob_a = np.asarray(prob_a, dtype=float)
    prob_b = np.asarray(prob_b, dtype=float)
    diferencia = _metrica_sin_umbral(y, prob_a, metrica) - _metrica_sin_umbral(
        y, prob_b, metrica
    )
    generador = np.random.default_rng(SEMILLA)
    diferencias = []
    for _ in range(n):
        indices = generador.integers(0, y.size, size=y.size)
        y_remuestreo = y[indices]
        if np.unique(y_remuestreo).size < 2:
            continue
        diferencias.append(
            _metrica_sin_umbral(y_remuestreo, prob_a[indices], metrica)
            - _metrica_sin_umbral(y_remuestreo, prob_b[indices], metrica)
        )
    ic_inf, ic_sup = np.percentile(diferencias, [2.5, 97.5])
    return {
        "metrica": metrica,
        "diferencia": float(diferencia),
        "ic_inf": float(ic_inf),
        "ic_sup": float(ic_sup),
        "clara": bool(ic_inf > 0 or ic_sup < 0),
        "n_replicas": len(diferencias),
    }


def precision_a_recall(y, prob, recall: float = 0.60) -> float:
    """Mayor precisión alcanzable con un recall de al menos ``recall``."""
    precision, recall_curva, _ = precision_recall_curve(
        np.asarray(y).astype(int), np.asarray(prob, dtype=float)
    )
    alcanza = recall_curva >= recall
    return float(precision[alcanza].max())


def metricas_subgrupo(
    y,
    prob,
    grupo: pd.Series,
    valores: tuple[str, ...],
    umbral: float | None = None,
) -> dict:
    """Métricas solo sobre las filas cuyo ``grupo`` está en ``valores``.

    Por ejemplo, ``grupo = tipo_grupo`` y ``valores = ("COLISION", "CHOQUE")``.
    Devuelve ``n``, ``graves``, ``pr_auc`` y ``roc_auc`` (``nan`` si el
    subgrupo tiene una sola clase) y, si se da ``umbral``, ``recall`` y
    ``precision`` con ese corte.
    """
    mascara = pd.Series(grupo).isin(valores).to_numpy()
    y_sub = np.asarray(y).astype(int)[mascara]
    prob_sub = np.asarray(prob, dtype=float)[mascara]
    dos_clases = np.unique(y_sub).size == 2
    resultado = {
        "n": int(mascara.sum()),
        "graves": int(y_sub.sum()),
        "pr_auc": (
            float(average_precision_score(y_sub, prob_sub))
            if dos_clases
            else float("nan")
        ),
        "roc_auc": (
            float(roc_auc_score(y_sub, prob_sub)) if dos_clases else float("nan")
        ),
    }
    if umbral is not None:
        prediccion = (prob_sub >= umbral).astype(int)
        resultado["recall"] = float(recall_score(y_sub, prediccion, zero_division=0))
        resultado["precision"] = float(
            precision_score(y_sub, prediccion, zero_division=0)
        )
    return resultado


def abrir_prueba(etapa: str, ruta_finalistas: Path = FINALISTAS):
    """Devuelve la sección ``etapa`` de ``finalistas.json`` o lanza un error.

    Es el candado de la prueba: sin finalistas fijados por escrito para la
    etapa no se calcula ninguna métrica de prueba.
    """
    ruta_finalistas = Path(ruta_finalistas)
    if not ruta_finalistas.exists():
        raise RuntimeError(
            f"no existe {ruta_finalistas.name}: fija los finalistas antes de "
            "abrir la prueba"
        )
    finalistas = json.loads(ruta_finalistas.read_text(encoding="utf-8"))
    if not finalistas.get(etapa):
        raise RuntimeError(
            f"{ruta_finalistas.name} no tiene finalistas de la etapa {etapa!r}"
        )
    return finalistas[etapa]
