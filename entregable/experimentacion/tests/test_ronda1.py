"""Pruebas de ``exp.ronda1``: datos sin prueba, regla de V* y tasas de C26."""

import numpy as np
import pandas as pd
import pytest

from exp import ronda1


def test_cargar_datos_sin_filas_de_prueba(vista_arica):
    """Ni Arica ni el país traen filas de prueba (de Arica ni nacionales)."""
    if not ronda1.RUTA_BASE_NACIONAL.exists():
        pytest.skip("falta base_nacional.csv: ejecuta e01_base_nacional.ipynb")
    arica, nacional = ronda1.cargar_datos()

    assert len(arica) == 4_903
    assert (arica["particion"] == "entrenamiento").all()
    assert (nacional["particion"] == "entrenamiento").all()
    assert not (nacional["region"] == ronda1.REGION_ARICA).any()

    es_prueba = vista_arica["particion"] == "prueba"
    ids_prueba = set(vista_arica.loc[es_prueba, "id_siniestro"])
    assert len(ids_prueba) == 1_226
    assert not ids_prueba & set(arica["id_siniestro"])
    assert not ids_prueba & set(nacional["id_siniestro"])
    # Mismo orden que la vista: los pliegues son los del notebook 04.
    ids_entrenamiento = vista_arica.loc[~es_prueba, "id_siniestro"].to_numpy()
    assert (arica["id_siniestro"].to_numpy() == ids_entrenamiento).all()
    # Las columnas de la base nacional llegan a todas las filas de Arica.
    assert arica["categoria_detalle"].notna().all()
    # Índices separados para que la concatenación no los mezcle.
    assert not set(arica.index) & set(nacional.index)


def _y_sintetico(n=600, semilla=0):
    generador = np.random.default_rng(semilla)
    y = (generador.random(n) < 0.15).astype(int)
    return y, generador


def test_elegir_v_estrella_regla():
    """Mayor PR-AUC, o la más simple entre las que el IC pareado no separa."""
    # C03 (15 columnas) < C04 (21) < C05 (24) < C06 (29).
    y, generador = _y_sintetico()
    ruido = {id_: generador.random(len(y)) for id_ in ("C03", "C04", "C05", "C06")}

    # 1. C06 separa claramente a las demás: gana C06 aunque sea la más grande.
    oofs = dict(ruido)
    oofs["C06"] = y * 0.6 + generador.random(len(y)) * 0.4
    eleccion = ronda1.elegir_v_estrella(y, oofs)
    assert eleccion["mejor_por_pr_auc"] == "C06"
    assert eleccion["experimento"] == "C06"
    assert eleccion["empatadas_con_la_mejor"] == ["C06"]

    # 2. C04 y C05 empatan (mismas probabilidades) y separan a C03 y C06:
    #    gana la más simple de las empatadas, C04.
    oofs = dict(ruido)
    senal = y * 0.6 + generador.random(len(y)) * 0.4
    oofs["C04"] = senal
    oofs["C05"] = senal.copy()
    eleccion = ronda1.elegir_v_estrella(y, oofs)
    assert set(eleccion["empatadas_con_la_mejor"]) == {"C04", "C05"}
    assert eleccion["experimento"] == "C04"
    assert eleccion["v_estrella"] == "arica_base+parte+composicion"

    # 3. Las cuatro iguales: ninguna se separa y gana la más simple, C03.
    oofs = {id_: senal.copy() for id_ in ("C03", "C04", "C05", "C06")}
    eleccion = ronda1.elegir_v_estrella(y, oofs)
    assert eleccion["experimento"] == "C03"


def test_submuestreo_y_tasas_c26():
    """Submuestreo 1:4 del país y tasas π y π_s con la aproximación de 4/5."""
    y_pais = pd.Series([1] * 100 + [0] * 900, index=range(5_000, 6_000))
    elegidas = ronda1.submuestrear_pais(y_pais, 4)
    assert len(elegidas) == 500
    assert set(y_pais[y_pais == 1].index) <= set(elegidas)
    assert (y_pais.loc[elegidas] == 0).sum() == 400
    # Con la misma semilla, el submuestreo es el mismo.
    assert elegidas.equals(ronda1.submuestrear_pais(y_pais, 4))

    y_arica = np.array([1] * 10 + [0] * 40)  # 4/5: 40 filas y 8 graves
    tasa_original, tasa_submuestreo = ronda1.tasas_submuestreo_pais(
        y_pais, len(elegidas), y_arica
    )
    assert tasa_original == pytest.approx(108 / 1_040)
    assert tasa_submuestreo == pytest.approx(108 / 540)
