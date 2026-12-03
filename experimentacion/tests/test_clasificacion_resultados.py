"""Pruebas de la ronda 2 de clasificación, los finalistas y la prueba única.

Las tres pruebas del plan (orden de celdas, finalistas válidos y tamaño de la
prueba de Arica) se saltan si sus archivos todavía no existen. Las demás
prueban las funciones de ``exp.ronda2`` con datos sintéticos.
"""

import json

import nbformat
import numpy as np
import pandas as pd
import pytest
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.metrics import brier_score_loss

from exp import ronda2
from exp.protocolo import CARPETA_EXPERIMENTACION

CARPETA_RESULTADOS = CARPETA_EXPERIMENTACION / "resultados"
RUTA_NOTEBOOK = (
    CARPETA_EXPERIMENTACION / "notebooks" / "e02b_clasificacion_ronda2.ipynb"
)
RUTA_FINALISTAS = CARPETA_RESULTADOS / "finalistas.json"
RUTA_PRUEBA_ARICA = CARPETA_RESULTADOS / "e02_prueba_arica.csv"
CATEGORIAS = {"despues_del_hecho", "antes_del_hecho", "nacional", "interpretable"}
CLAVES_FINALISTA = {
    "id",
    "vista",
    "datos",
    "algoritmo",
    "tratamiento",
    "params",
    "umbral",
    "categoria",
}


# --- Pruebas del plan sobre los archivos generados -------------------------


def test_finalistas_antes_que_prueba():
    """La celda que escribe finalistas.json va antes de abrir la prueba."""
    if not RUTA_NOTEBOOK.exists():
        pytest.skip("falta e02b: ejecuta la ronda 2")
    escribe, abre = ronda2.posiciones_finalistas_y_prueba(RUTA_NOTEBOOK)
    assert escribe is not None, "ninguna celda escribe finalistas.json"
    assert abre is not None, "ninguna celda llama a abrir_prueba"
    assert escribe < abre


def test_finalistas_validos():
    """Hay 6 finalistas o menos, cada uno con categoría y umbral."""
    if not RUTA_FINALISTAS.exists():
        pytest.skip("falta finalistas.json")
    secciones = json.loads(RUTA_FINALISTAS.read_text(encoding="utf-8"))
    if "clasificacion" not in secciones:
        pytest.skip("finalistas.json sin sección de clasificación")
    finalistas = secciones["clasificacion"]
    assert 1 <= len(finalistas) <= 6
    for finalista in finalistas:
        assert CLAVES_FINALISTA <= set(finalista), finalista.get("id")
        assert finalista["categoria"] in CATEGORIAS
        assert 0 < float(finalista["umbral"]) < 1
    assert {f["categoria"] for f in finalistas} == CATEGORIAS
    ids = [f["id"] for f in finalistas]
    assert len(ids) == len(set(ids))


def test_prueba_arica_tamano():
    """Cada fila de la tabla de prueba de Arica usa los 1.226 siniestros."""
    if not RUTA_PRUEBA_ARICA.exists():
        pytest.skip("falta e02_prueba_arica.csv")
    tabla = pd.read_csv(RUTA_PRUEBA_ARICA, encoding="utf-8-sig")
    assert len(tabla) >= 2  # el actual y al menos un finalista
    assert (tabla["siniestros"] == 1226).all()
    assert (tabla["graves"] == 144).all()
    assert (tabla[["vp", "fp", "fn", "vn"]].sum(axis=1) == 1226).all()
    assert (tabla["vp"] + tabla["fn"] == 144).all()


# --- Funciones de exp.ronda2 -----------------------------------------------


def _notebook(fuentes: list[str], ruta):
    celdas = []
    for fuente in fuentes:
        celdas.append(nbformat.v4.new_markdown_cell("Texto."))
        celdas.append(nbformat.v4.new_code_cell(fuente))
    nbformat.write(nbformat.v4.new_notebook(cells=celdas), ruta)
    return ruta


def test_posiciones_detecta_el_orden(tmp_path):
    escribir = 'RUTA_FINALISTAS.write_text(json.dumps(x))  # finalistas.json'
    abrir = 'seccion = abrir_prueba("clasificacion")'
    bien = _notebook(["x = 1", escribir, abrir], tmp_path / "bien.ipynb")
    mal = _notebook([abrir, escribir], tmp_path / "mal.ipynb")
    escribe, abre = ronda2.posiciones_finalistas_y_prueba(bien)
    assert escribe < abre
    escribe, abre = ronda2.posiciones_finalistas_y_prueba(mal)
    assert escribe > abre
    sin_prueba = _notebook([escribir], tmp_path / "sin.ipynb")
    assert ronda2.posiciones_finalistas_y_prueba(sin_prueba)[1] is None


class _Ruidoso(ClassifierMixin, BaseEstimator):
    """Predice ``y`` más ruido; ``ruido`` alto empeora la PR-AUC."""

    def __init__(self, ruido=1.0):
        self.ruido = ruido

    def fit(self, X, y):
        self.n_ajuste_ = len(X)
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X):
        senal = np.asarray(X)[:, 0]
        ruido = np.random.default_rng(0).normal(size=len(senal)) * self.ruido
        prob = 1 / (1 + np.exp(-(senal + ruido)))
        return np.column_stack([1 - prob, prob])


def _fabricar_ruidoso(params):
    return _Ruidoso(**params)


def _datos_sinteticos(n=600, semilla=0):
    generador = np.random.default_rng(semilla)
    y = (generador.random(n) < 0.2).astype(int)
    X = pd.DataFrame({"senal": y * 2.0 - 1.0})
    return X, y


def test_busqueda_r2_elige_el_mejor_y_reajusta():
    X, y = _datos_sinteticos()
    busqueda = ronda2.BusquedaR2(
        _fabricar_ruidoso, {"ruido": [0.1, 5.0, 10.0]}, n_iter=3, n_jobs=1
    )
    busqueda.fit(X, y)
    assert busqueda.mejores_params_ == {"ruido": 0.1}
    assert len(busqueda.puntajes_) == 3
    assert busqueda.modelo_.n_ajuste_ == len(X)
    assert busqueda.predict_proba(X).shape == (len(X), 2)


def test_busqueda_r2_mismos_candidatos_que_parameter_sampler():
    """Con la misma semilla, los primeros candidatos de 60 son los de 20."""
    espacio = {"ruido": list(np.linspace(0.1, 10, 50))}
    pocos = ronda2.candidatos(espacio, 20)
    muchos = ronda2.candidatos(espacio, 60)
    assert len(muchos) == 50  # una lista discreta no repite candidatos
    assert len(pocos) == 20
    # Con cada espacio completo de ESPACIOS (y el gamma de C30), las primeras
    # 20 de 60 combinaciones son las 20 de una búsqueda de 20.
    espacios = {
        algoritmo: ronda2.sin_prefijo(espacio)
        for algoritmo, espacio in ronda2.ESPACIOS.items()
    }
    espacios["lightgbm_focal"] = {**espacios["lightgbm"], "gamma": [0.5, 1.0, 2.0]}
    for algoritmo, espacio in espacios.items():
        primeras = ronda2.candidatos(espacio, 60)[:20]
        assert primeras == ronda2.candidatos(espacio, 20), algoritmo


def test_busqueda_r2_amplia_las_busquedas_nacionales_de_la_ronda1():
    """Las combinaciones guardadas en la ronda 1 son el inicio de las de la 2."""
    from exp.ronda1 import CARPETA_OOF

    pares = {"lightgbm_detalle": "lightgbm", "catboost_detalle": "catboost"}
    for clave, algoritmo in pares.items():
        ruta = CARPETA_OOF / f"ajuste_{clave}.json"
        if not ruta.exists():
            pytest.skip(f"falta {ruta.name}")
        ronda1 = json.loads(ruta.read_text(encoding="utf-8"))["candidatos"]
        espacio = ronda2.sin_prefijo(ronda2.ESPACIOS[algoritmo])
        assert ronda2.candidatos(espacio, 60)[: len(ronda1)] == ronda1


def test_umbral_max_f1():
    y = np.array([0, 0, 0, 1, 1, 0, 1, 0])
    prob = np.array([0.1, 0.2, 0.3, 0.8, 0.7, 0.4, 0.6, 0.05])
    # Con 0,6 se alertan exactamente los tres graves: F1 = 1.
    assert ronda2.umbral_max_f1(y, prob) == pytest.approx(0.6)


def test_platt_mejora_el_brier_y_conserva_el_orden():
    generador = np.random.default_rng(1)
    y = (generador.random(2000) < 0.12).astype(int)
    puntaje = y * 1.5 + generador.normal(size=2000)
    mal_calibrada = 1 / (1 + np.exp(-(puntaje + 2.0)))  # sobreestima mucho
    a, b = ronda2.ajustar_platt(y, mal_calibrada)
    calibrada = ronda2.aplicar_platt(mal_calibrada, a, b)
    assert np.all(np.diff(calibrada[np.argsort(mal_calibrada)]) >= 0)
    assert brier_score_loss(y, calibrada) < brier_score_loss(y, mal_calibrada)
    pliegues = [np.arange(i, 2000, 5) for i in range(5)]
    cruzada = ronda2.platt_cruzado(y, mal_calibrada, pliegues)
    assert not np.isnan(cruzada).any()
    assert brier_score_loss(y, cruzada) < brier_score_loss(y, mal_calibrada)


def _resumen_sintetico():
    return pd.DataFrame(
        [
            ("D1", "despues_del_hecho", 0.391, 16),
            ("D2", "despues_del_hecho", 0.390, 15),
            ("D3", "despues_del_hecho", 0.300, 10),
            ("A1", "antes_del_hecho", 0.19, 12),
            ("A2", "antes_del_hecho", 0.17, 8),
            ("N1", "nacional", 0.412, 31),
            ("N2", "nacional", 0.411, 31),
            ("N3", "nacional", 0.405, 31),
            ("I1", "interpretable", 0.390, 15),
            ("I2", "interpretable", 0.375, 15),
        ],
        columns=["id", "categoria", "valor_cv", "n_columnas"],
    )


def test_elegir_finalistas_regla():
    resumen = _resumen_sintetico()
    generador = np.random.default_rng(2)
    y = (generador.random(3000) < 0.12).astype(int)
    base = y + generador.normal(size=3000)
    oofs = {id_: base + generador.normal(scale=0.01, size=3000) for id_ in resumen.id}
    # D3 y A2 son claramente peores que la mejor de su categoría.
    oofs["D3"] = generador.normal(size=3000)
    oofs["A2"] = generador.normal(size=3000)
    eleccion = ronda2.elegir_finalistas(resumen, oofs, y)
    ids = [fila["id"] for fila in eleccion]
    assert len(ids) <= 6
    assert {fila["categoria"] for fila in eleccion} == CATEGORIAS
    # D1 y D2 empatan (IC pareado incluye 0): gana la más simple (D2).
    ganadoras = {f["categoria"]: f["id"] for f in eleccion if f["rol"] == "ganador"}
    assert ganadoras["despues_del_hecho"] == "D2"
    assert ganadoras["nacional"] == "N1"  # mismas columnas: mayor CV
    assert ganadoras["antes_del_hecho"] == "A1"
    assert ganadoras["interpretable"] == "I1"
    segundos = [f["id"] for f in eleccion if f["rol"] == "segundo"]
    assert segundos == ["D1", "N2"]
    assert "D3" not in ids


def test_metricas_prueba_con_ic():
    generador = np.random.default_rng(3)
    y = (generador.random(800) < 0.12).astype(int)
    prob = np.clip(y * 0.3 + generador.random(800) * 0.5, 0, 1)
    metricas = ronda2.metricas_prueba(y, prob, umbral=0.4, n=200)
    assert metricas["siniestros"] == 800
    assert metricas["graves"] == int(y.sum())
    total = metricas["vp"] + metricas["fp"] + metricas["fn"] + metricas["vn"]
    assert total == 800
    for nombre in ("pr_auc", "roc_auc", "f1", "recall", "precision", "brier"):
        assert metricas[f"{nombre}_ic_inf"] <= metricas[nombre]
        assert metricas[nombre] <= metricas[f"{nombre}_ic_sup"]
    assert "prec_a_recall_060" in metricas


def test_cargar_prueba_exige_finalistas(tmp_path):
    """Sin la sección congelada (o con otra distinta) no se lee la prueba."""
    seccion = [{"id": "X"}]
    with pytest.raises(RuntimeError):
        ronda2.cargar_prueba(seccion, ruta_finalistas=tmp_path / "no_existe.json")
    ruta = tmp_path / "finalistas.json"
    ruta.write_text(json.dumps({"clustering": [1]}), encoding="utf-8")
    with pytest.raises(RuntimeError):
        ronda2.cargar_prueba(seccion, ruta_finalistas=ruta)
    ruta.write_text(json.dumps({"clasificacion": [{"id": "Y"}]}), encoding="utf-8")
    with pytest.raises(RuntimeError):
        ronda2.cargar_prueba(seccion, ruta_finalistas=ruta)


def test_candidatos_por_categoria():
    """La ronda 2 cubre las cuatro categorías con 2 o 3 candidatos cada una."""
    por_categoria = pd.Series([c.categoria for c in ronda2.CANDIDATOS]).value_counts()
    assert set(por_categoria.index) == CATEGORIAS
    assert por_categoria.between(2, 3).all()
    for candidato in ronda2.CANDIDATOS:
        assert candidato.n_busqueda >= 40
        if candidato.datos == "arica":
            assert candidato.n_busqueda >= 60


def test_columnas_finalistas_union_sin_repetir():
    seccion = [{"vista": "arica_base+parte+detalle"}, {"vista": "antes_del_hecho"}]
    columnas = ronda2.columnas_finalistas(seccion)
    assert len(columnas) == len(set(columnas))
    for finalista in seccion:
        assert set(ronda2.VISTAS[finalista["vista"]]) <= set(columnas)
