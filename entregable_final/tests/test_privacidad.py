"""Pruebas de la agregación espacial del paquete ``siniestros``."""

import numpy as np

from siniestros import privacidad


def test_hexagonos_omite_unitarios():
    """Tres puntos vecinos forman un hexágono; el punto aislado desaparece."""
    x_m = np.array([0.0, 10.0, 20.0, 5000.0])
    y_m = np.array([0.0, 5.0, 0.0, 5000.0])
    resultado = privacidad.hexagonos(x_m, y_m, lado_m=250, minimo=2)
    assert list(resultado.columns) == ["hex_id", "x_centro", "y_centro", "n"]
    assert len(resultado) == 1
    fila = resultado.iloc[0]
    assert fila["hex_id"] == "0_0"
    assert fila["n"] == 3
    assert fila["x_centro"] == 0.0
    assert fila["y_centro"] == 0.0


def test_hexagonos_ignora_coordenadas_no_finitas():
    """Dos pares NaN no forman una celda ficticia ni un centro inválido."""
    x_m = np.array([0.0, 10.0, 20.0, np.nan, np.nan])
    y_m = np.array([0.0, 5.0, 0.0, np.nan, np.nan])
    resultado = privacidad.hexagonos(x_m, y_m, lado_m=250, minimo=2)
    assert len(resultado) == 1
    assert resultado.iloc[0]["hex_id"] == "0_0"
    assert resultado.iloc[0]["n"] == 3
    centros = resultado[["x_centro", "y_centro"]].to_numpy()
    assert np.isfinite(centros).all()


def test_hexagonos_solo_no_finitas_devuelve_vacio():
    """Sin coordenadas finitas no hay hexágonos, pero sí las columnas."""
    x_m = np.array([np.nan, np.inf, 0.0])
    y_m = np.array([0.0, np.nan, np.inf])
    resultado = privacidad.hexagonos(x_m, y_m, lado_m=250, minimo=2)
    assert list(resultado.columns) == ["hex_id", "x_centro", "y_centro", "n"]
    assert len(resultado) == 0
