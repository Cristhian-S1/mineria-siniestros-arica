"""Pruebas de las métricas y del remuestreo del paquete ``siniestros``."""

import numpy as np
import pytest

from siniestros import evaluacion


def _datos_sinteticos():
    """Datos de clasificación con semilla 42 y su umbral de máximo F1."""
    generador = np.random.default_rng(42)
    y = generador.integers(0, 2, size=300)
    prob = np.clip(
        0.15 + 0.6 * y + generador.normal(0, 0.2, size=300), 0.0, 1.0
    )
    return y, prob, evaluacion.umbral_max_f1(y, prob)


def test_metricas_modelo_perfecto():
    """Un modelo perfecto da AUC, F1 y recall iguales a uno."""
    y = np.array([0, 0, 1, 1])
    prob = np.array([0.1, 0.2, 0.8, 0.9])
    metricas = evaluacion.metricas_binarias(y, prob, 0.5)
    assert metricas["pr_auc"] == pytest.approx(1.0)
    assert metricas["roc_auc"] == pytest.approx(1.0)
    assert metricas["f1"] == pytest.approx(1.0)
    assert metricas["recall"] == pytest.approx(1.0)
    assert metricas["precision"] == pytest.approx(1.0)
    assert metricas["brier"] == pytest.approx(0.025)
    assert all(isinstance(valor, float) for valor in metricas.values())


def test_bootstrap_contiene_estimacion():
    """El intervalo bootstrap al 95 % encierra el recall puntual."""
    y, prob, umbral = _datos_sinteticos()
    puntual = evaluacion.metricas_binarias(y, prob, umbral)["recall"]
    bajo, alto = evaluacion.intervalo_bootstrap(y, prob, umbral, "recall")
    assert bajo < alto
    assert bajo <= puntual <= alto


def test_bootstrap_coincide_con_percentiles_de_referencia():
    """El intervalo iguala un bootstrap de recall calculado aparte en el test."""
    y, prob, umbral = _datos_sinteticos()

    remuestreo = np.random.default_rng(42)
    valores = []
    for _ in range(1000):
        indices = remuestreo.integers(0, y.size, size=y.size)
        y_remuestreo = y[indices]
        if not np.any(y_remuestreo == 1):
            continue
        positivos = y_remuestreo == 1
        pred = (prob[indices] >= umbral).astype(int)
        valores.append(float(pred[positivos].sum() / positivos.sum()))
    esperado = np.percentile(valores, [2.5, 97.5])

    obtenido = evaluacion.intervalo_bootstrap(y, prob, umbral, "recall")
    assert obtenido[0] == pytest.approx(esperado[0], abs=1e-9)
    assert obtenido[1] == pytest.approx(esperado[1], abs=1e-9)


def test_bootstrap_brier_conserva_incertidumbre():
    """El brier siempre está definido: con y=[0, 1] el intervalo es [0, 0,16]."""
    y = np.array([0, 1])
    prob = np.array([0.0, 0.6])
    bajo, alto = evaluacion.intervalo_bootstrap(
        y, prob, 0.5, "brier", n=200, semilla=42
    )
    assert bajo == pytest.approx(0.0, abs=1e-12)
    assert alto == pytest.approx(0.16, abs=1e-12)


def test_bootstrap_metrica_desconocida():
    """Una métrica fuera del catálogo se rechaza con ``ValueError``."""
    with pytest.raises(ValueError):
        evaluacion.intervalo_bootstrap(
            np.array([0, 1]), np.array([0.2, 0.8]), 0.5, "exactitud", n=10
        )


def test_wilson_conocido():
    """El intervalo de Wilson rodea 721/6129 con un margen menor a 0,01."""
    bajo, alto = evaluacion.wilson(721, 6129)
    proporcion = 721 / 6129
    assert bajo < proporcion < alto
    assert abs(bajo - proporcion) < 0.01
    assert abs(alto - proporcion) < 0.01


def test_wilson_limites_numericos():
    """Los límites igualan la fórmula de Wilson con tolerancia 1e-6."""
    exitos, n = 721, 6129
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
    bajo, alto = evaluacion.wilson(exitos, n)
    assert bajo == pytest.approx(centro - margen, abs=1e-6)
    assert alto == pytest.approx(centro + margen, abs=1e-6)
