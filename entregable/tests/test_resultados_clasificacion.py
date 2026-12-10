"""Pruebas de los resultados de ``notebooks/04_clasificacion.ipynb``.

Se saltan si todavía no existe ``resultados/clasificacion/``.
"""

import json

import joblib
import nbformat
import pandas as pd
import pytest
from sklearn.compose import ColumnTransformer

from siniestros import config

CARPETA = config.RESULTADOS / "clasificacion"
NOTEBOOK = config.RAIZ / "notebooks" / "04_clasificacion.ipynb"

pytestmark = pytest.mark.skipif(
    not CARPETA.exists(), reason="faltan los resultados de clasificación"
)


def _leer_csv(nombre):
    return pd.read_csv(CARPETA / nombre, encoding="utf-8-sig")


def _posicion_celda_que_escribe(celdas, nombre_archivo):
    """Índice de la primera celda de código que menciona ``nombre_archivo``."""
    for indice, celda in enumerate(celdas):
        if celda.cell_type == "code" and nombre_archivo in celda.source:
            return indice
    return None


def test_metricas_cv_tiene_las_dos_comparaciones():
    """La comparación (a) tiene 15 filas y la (b) 16, con PR-AUC válida."""
    metricas = _leer_csv("metricas_cv.csv")
    filas_por_comparacion = metricas["comparacion"].value_counts()
    assert filas_por_comparacion["a"] == 15
    assert filas_por_comparacion["b"] == 16
    assert metricas["pr_auc"].between(0, 1).all()

    comparacion_a = metricas[metricas["comparacion"] == "a"]
    assert comparacion_a["modelo"].nunique() == 5
    assert comparacion_a["tratamiento"].nunique() == 3
    assert (comparacion_a["conjunto"] == "base+conductor+osm+parte").all()

    comparacion_b = metricas[metricas["comparacion"] == "b"]
    assert comparacion_b["modelo"].nunique() == 2
    assert set(comparacion_b["conjunto"]) == set(config.CONJUNTOS)


def test_dummy_tiene_pr_auc_igual_a_la_prevalencia():
    """La PR-AUC del clasificador trivial es cercana a 0,118."""
    metricas = _leer_csv("metricas_cv.csv")
    dummy = metricas[metricas["modelo"] == "dummy"]
    assert len(dummy) > 0
    assert dummy["pr_auc"].sub(0.118).abs().max() <= 0.02


def test_umbral_valido_y_fijado_antes_de_la_prueba():
    """El umbral está entre 0 y 1 y se escribió antes de evaluar la prueba."""
    with open(CARPETA / "umbral.json", encoding="utf-8") as archivo:
        umbral = json.load(archivo)
    assert "umbral" in umbral
    assert 0 < umbral["umbral"] < 1

    fecha_umbral = (CARPETA / "umbral.json").stat().st_mtime
    fecha_prueba = (CARPETA / "metricas_prueba.csv").stat().st_mtime
    if fecha_umbral < fecha_prueba:
        return
    # Tras un git clone las fechas no son fiables: se revisa el orden de las
    # celdas del notebook.
    celdas = nbformat.read(NOTEBOOK, as_version=4).cells
    celda_umbral = _posicion_celda_que_escribe(celdas, "umbral.json")
    celda_prueba = _posicion_celda_que_escribe(celdas, "metricas_prueba.csv")
    assert celda_umbral is not None and celda_prueba is not None
    assert celda_umbral < celda_prueba


def test_metricas_prueba_una_fila_con_intervalos():
    """La prueba tiene una sola fila de modelo con límites inferior y superior."""
    metricas = _leer_csv("metricas_prueba.csv")
    assert len(metricas) == 1
    inferiores = [c for c in metricas.columns if c.endswith("_ic_inf")]
    superiores = [c for c in metricas.columns if c.endswith("_ic_sup")]
    assert len(inferiores) >= 1
    assert len(inferiores) == len(superiores)
    for inferior in inferiores:
        metrica = inferior.removesuffix("_ic_inf")
        assert metrica in metricas.columns
        assert (metricas[inferior] <= metricas[f"{metrica}_ic_sup"]).all()


def test_metricas_temporal_2024():
    """La comprobación temporal evalúa 2024 con métricas válidas e intervalos."""
    temporal = _leer_csv("metricas_temporal_2024.csv")
    assert len(temporal) == 1
    fila = temporal.iloc[0]
    assert fila["siniestros"] == 1412
    assert fila["siniestros_entrenamiento"] == 4717
    for metrica in ("pr_auc", "roc_auc", "f1", "recall", "precision", "brier"):
        assert 0 <= fila[metrica] <= 1
        assert fila[f"{metrica}_ic_inf"] <= fila[metrica] <= fila[f"{metrica}_ic_sup"]


def test_importancia_sin_variables_prohibidas():
    """Ninguna variable de la importancia por permutación está prohibida."""
    importancia = _leer_csv("importancia_permutacion.csv")
    assert len(importancia) > 0
    assert set(importancia["variable"]).isdisjoint(config.PROHIBIDAS)


def test_resultados_sin_coordenadas():
    """Ningún CSV de resultados lleva coordenadas exactas."""
    coordenadas = {"lat", "lon", "x_utm_m", "y_utm_m"}
    for ruta in CARPETA.glob("*.csv"):
        columnas = pd.read_csv(ruta, encoding="utf-8-sig", nrows=0).columns
        assert coordenadas.isdisjoint(columnas), ruta.name


def test_pipeline_ajusta_en_pliegue(ruta_procesada):
    """El modelo guardado es un pipeline que transforma los datos crudos.

    Si el pipeline usa SMOTENC, el remuestreador va antes del
    ``ColumnTransformer``; el primer paso que transforma es el
    ``ColumnTransformer``.
    """
    modelo = joblib.load(CARPETA / "modelo_final.joblib")
    assert hasattr(modelo, "steps")
    transformadores = [
        paso for _, paso in modelo.steps if not hasattr(paso, "fit_resample")
    ]
    preprocesador = transformadores[0]
    assert isinstance(preprocesador, ColumnTransformer)
    columnas_usadas = {
        columna
        for _, _, columnas in preprocesador.transformers_
        if isinstance(columnas, list)
        for columna in columnas
    }
    assert columnas_usadas
    assert columnas_usadas.isdisjoint(config.PROHIBIDAS)
    assert columnas_usadas <= set(config.CONJUNTOS["base+conductor+osm+parte"])

    vista = pd.read_csv(
        ruta_procesada("vista_clasificacion.csv"),
        encoding="utf-8-sig",
        nrows=20,
    )
    probabilidades = modelo.predict_proba(vista)[:, 1]
    assert probabilidades.shape == (20,)
    assert ((probabilidades >= 0) & (probabilidades <= 1)).all()
