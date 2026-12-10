"""Pruebas de la comparación nacional (``07_contexto_nacional.ipynb``).

Si el notebook aún no se ejecutó y falta el archivo de resultados, se saltan.
"""

import numpy as np
import pandas as pd
import pytest

from siniestros.config import RESULTADOS

ARCHIVO = RESULTADOS / "contexto" / "comparacion_nacional.csv"
PERIODO = "2020-2024"
AMBITOS = {"Arica y Parinacota", "Norte", "Centro-Sur", "País"}
COLUMNAS = {"ambito", "anio", "n", "graves", "pct", "ic_inf", "ic_sup"}

pytestmark = pytest.mark.skipif(
    not ARCHIVO.exists(), reason="falta comparacion_nacional.csv: ejecutar 07"
)


@pytest.fixture(scope="module")
def comparacion():
    datos = pd.read_csv(ARCHIVO, encoding="utf-8-sig", dtype={"anio": str})
    return datos


def _arica(datos, dimension):
    filtro = (datos["dimension"] == dimension) & (
        datos["ambito"] == "Arica y Parinacota"
    )
    return datos[filtro]


def test_columnas_y_ambitos(comparacion):
    """Tiene las columnas pedidas y exactamente los cuatro ámbitos."""
    assert COLUMNAS <= set(comparacion.columns)
    assert {"dimension", "categoria"} <= set(comparacion.columns)
    assert set(comparacion["ambito"]) == AMBITOS
    assert set(comparacion["dimension"]) == {"total", "tipo", "zona"}


def test_total_arica_sin_doble_conteo(comparacion):
    """Los cinco años de Arica suman 6.129 siniestros y 721 graves."""
    anuales = _arica(comparacion, "total")
    anuales = anuales[anuales["anio"] != PERIODO]
    assert sorted(anuales["anio"]) == ["2020", "2021", "2022", "2023", "2024"]
    assert anuales["n"].sum() == 6129
    assert anuales["graves"].sum() == 721


def test_fila_del_periodo_de_arica(comparacion):
    """Hay una sola fila de periodo por ámbito y coincide con la suma anual."""
    periodo = comparacion[
        (comparacion["dimension"] == "total") & (comparacion["anio"] == PERIODO)
    ]
    assert sorted(periodo["ambito"]) == sorted(AMBITOS)
    arica = periodo[periodo["ambito"] == "Arica y Parinacota"].iloc[0]
    assert arica["n"] == 6129
    assert arica["graves"] == 721


@pytest.mark.parametrize("dimension", ["tipo", "zona"])
def test_aperturas_suman_el_periodo(comparacion, dimension):
    """Por tipo y por zona, Arica también suma 6.129 siniestros."""
    assert _arica(comparacion, dimension)["n"].sum() == 6129


def test_norte_y_centro_sur_suman_el_pais(comparacion):
    """En cada año, Norte + Centro-Sur = País."""
    total = comparacion[comparacion["dimension"] == "total"]
    n = total.pivot(index="anio", columns="ambito", values="n")
    suma = n["Norte"] + n["Centro-Sur"]
    assert (suma == n["País"]).all()


def test_porcentaje_e_intervalo_coherentes(comparacion):
    """pct es graves/n en %, y el IC de Wilson lo contiene y queda en [0, 100]."""
    esperado = comparacion["graves"] / comparacion["n"] * 100
    assert np.allclose(comparacion["pct"], esperado)
    assert (comparacion["ic_inf"] <= comparacion["pct"]).all()
    assert (comparacion["pct"] <= comparacion["ic_sup"]).all()
    assert comparacion["ic_inf"].min() >= 0
    assert comparacion["ic_sup"].max() <= 100


def test_sin_coordenadas(comparacion):
    """Ningún resultado lleva coordenadas."""
    prohibidas = {"lat", "lon", "x_utm_m", "y_utm_m"}
    assert not prohibidas & set(comparacion.columns)
