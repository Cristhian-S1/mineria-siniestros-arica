"""Pruebas de los resultados de clustering (``notebooks/05_clustering.ipynb``).

Se saltan si el notebook aún no generó los CSV de ``resultados/clustering/``.
"""

import pandas as pd
import pytest

from siniestros import config

CARPETA = config.RESULTADOS / "clustering"
ARCHIVOS = [
    "seleccion_k.csv",
    "perfiles_kmeans.csv",
    "estabilidad.csv",
    "asignacion.csv",
    "zonas_densas_hex.csv",
]
COLUMNAS_DE_COORDENADAS = {"lat", "lon", "x_utm_m", "y_utm_m"}
N_SINIESTROS = 6129
MINIMO_PORCENTAJE = 10  # celdas con menos siniestros no publican % de graves


def leer(nombre: str) -> pd.DataFrame:
    """Lee un resultado o salta la prueba si todavía no existe."""
    ruta = CARPETA / nombre
    if not ruta.exists():
        pytest.skip(f"falta {ruta}; ejecuta notebooks/05_clustering.ipynb")
    return pd.read_csv(ruta, encoding="utf-8-sig")


def test_seleccion_k_cubre_de_2_a_10():
    tabla = leer("seleccion_k.csv")
    assert list(tabla["k"]) == list(range(2, 11))
    for columna in ["silueta", "davies_bouldin", "calinski_harabasz"]:
        assert columna in tabla.columns
        assert tabla[columna].notna().all()


def test_asignacion_tiene_todos_los_siniestros_y_sin_coordenadas():
    tabla = leer("asignacion.csv")
    assert len(tabla) == N_SINIESTROS
    assert list(tabla.columns) == ["id_siniestro", "grupo_kmeans", "grupo_hdbscan"]
    assert tabla["id_siniestro"].is_unique
    assert not COLUMNAS_DE_COORDENADAS & set(tabla.columns)


def test_zonas_densas_son_hexagonos_con_dos_o_mas_siniestros():
    tabla = leer("zonas_densas_hex.csv")
    assert len(tabla) > 0
    assert tabla["n"].min() >= 2
    assert tabla["hex_id"].is_unique
    assert {"lat_centro", "lon_centro"} <= set(tabla.columns)


def test_porcentaje_de_graves_no_se_publica_en_celdas_pequenas():
    tabla = leer("zonas_densas_hex.csv")
    pequenas = tabla[tabla["n"] < MINIMO_PORCENTAJE]
    assert pequenas["pct_grave"].isna().all()
    grandes = tabla[tabla["n"] >= MINIMO_PORCENTAJE]
    assert grandes["pct_grave"].between(0, 100).all()


def test_perfiles_suman_todos_los_siniestros():
    tabla = leer("perfiles_kmeans.csv")
    assert tabla["n"].sum() == N_SINIESTROS
    assert (tabla["ic95_inferior"] <= tabla["pct_grave"]).all()
    assert (tabla["pct_grave"] <= tabla["ic95_superior"]).all()


def test_ningun_resultado_lleva_coordenadas_por_fila():
    for nombre in ARCHIVOS:
        tabla = leer(nombre)
        assert not COLUMNAS_DE_COORDENADAS & set(tabla.columns), nombre
