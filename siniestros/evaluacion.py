"""Métricas de clasificación binaria y remuestreo bootstrap."""

import numpy as np
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)


# Métricas que se pueden pedir a ``intervalo_bootstrap``.
_METRICAS = ("pr_auc", "roc_auc", "f1", "recall", "precision", "brier")


def _calcular_metrica(
    y: np.ndarray, prob: np.ndarray, umbral: float, metrica: str
) -> float:
    """Calcula una sola métrica binaria, sin evaluar las demás."""
    prediccion = (prob >= umbral).astype(int)
    if metrica == "pr_auc":
        return float(average_precision_score(y, prob))
    if metrica == "roc_auc":
        return float(roc_auc_score(y, prob))
    if metrica == "f1":
        return float(f1_score(y, prediccion, zero_division=0))
    if metrica == "recall":
        return float(recall_score(y, prediccion, zero_division=0))
    if metrica == "precision":
        return float(precision_score(y, prediccion, zero_division=0))
    if metrica == "brier":
        return float(brier_score_loss(y, prob))
    raise ValueError(f"métrica desconocida: {metrica!r}")


def _metrica_definida(y: np.ndarray, metrica: str) -> bool:
    """Indica si ``metrica`` se puede calcular con la muestra ``y``."""
    if metrica in ("pr_auc", "roc_auc"):
        return np.unique(y).size >= 2
    if metrica == "recall":
        return bool(np.any(y == 1))
    return True


def metricas_binarias(
    y: np.ndarray, prob: np.ndarray, umbral: float
) -> dict[str, float]:
    """Calcula las métricas binarias para una probabilidad y un umbral.

    ``y`` contiene la clase real (0 o 1), ``prob`` la probabilidad estimada de
    la clase 1 y ``umbral`` el corte para convertirla en predicción. Devuelve
    ``pr_auc``, ``roc_auc``, ``f1``, ``recall``, ``precision`` y ``brier`` como
    flotantes de Python.
    """
    y = np.asarray(y).astype(int)
    prob = np.asarray(prob, dtype=float)
    return {
        metrica: _calcular_metrica(y, prob, umbral, metrica)
        for metrica in _METRICAS
    }


def umbral_max_f1(y: np.ndarray, prob: np.ndarray) -> float:
    """Devuelve el umbral que maximiza el F1 en la curva precisión-recall."""
    y = np.asarray(y).astype(int)
    prob = np.asarray(prob, dtype=float)
    precision, recall, umbrales = precision_recall_curve(y, prob)
    f1 = np.divide(
        2.0 * precision * recall,
        precision + recall,
        out=np.zeros_like(precision),
        where=(precision + recall) > 0,
    )
    # precision_recall_curve agrega un punto final sin umbral asociado.
    return float(umbrales[np.argmax(f1[:-1])])


def intervalo_bootstrap(
    y: np.ndarray,
    prob: np.ndarray,
    umbral: float,
    metrica: str,
    n: int = 1000,
    semilla: int = 42,
) -> tuple[float, float]:
    """Intervalo de confianza al 95 % por bootstrap de la métrica pedida.

    Remuestrea índices con reemplazo, calcula solo la métrica solicitada y
    omite únicamente las réplicas donde esa métrica es indefinida
    (``pr_auc`` y ``roc_auc`` con una sola clase; ``recall`` sin positivos).
    ``precision``, ``f1`` y ``brier`` siempre están definidas. Devuelve los
    percentiles 2,5 y 97,5. Si no quedan réplicas válidas, devuelve
    ``(nan, nan)``.
    """
    if metrica not in _METRICAS:
        raise ValueError(f"métrica desconocida: {metrica!r}")
    y = np.asarray(y).astype(int)
    prob = np.asarray(prob, dtype=float)
    generador = np.random.default_rng(semilla)
    valores = []
    for _ in range(n):
        indices = generador.integers(0, y.size, size=y.size)
        y_remuestreo = y[indices]
        if not _metrica_definida(y_remuestreo, metrica):
            continue
        valores.append(
            _calcular_metrica(y_remuestreo, prob[indices], umbral, metrica)
        )
    if len(valores) < 2:
        return (float("nan"), float("nan"))
    bajo, alto = np.percentile(valores, [2.5, 97.5])
    return (float(bajo), float(alto))


def wilson(exitos: int, n: int) -> tuple[float, float]:
    """Intervalo de Wilson al 95 % para una proporción binomial."""
    if n == 0:
        return (float("nan"), float("nan"))
    z = 1.959964
    proporcion = exitos / n
    denominador = 1.0 + z**2 / n
    centro = (proporcion + z**2 / (2.0 * n)) / denominador
    margen = (
        z
        * np.sqrt(
            proporcion * (1.0 - proporcion) / n + z**2 / (4.0 * n**2)
        )
        / denominador
    )
    return (
        float(max(0.0, centro - margen)),
        float(min(1.0, centro + margen)),
    )
