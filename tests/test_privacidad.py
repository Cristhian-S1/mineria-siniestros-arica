"""Pruebas de privacidad: hexágonos y n mínimo de lo que publica la app."""

import numpy as np
import pandas as pd
import pytest

from siniestros import config, privacidad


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


# ---------------------------------------------------------------------------
# Ningún % ni conteo de graves con n < 10 en lo que se publica
# ---------------------------------------------------------------------------

DATOS_APP =config.RAIZ / "app" / "datos_app"
NACIONAL = DATOS_APP / "nacional"
ARCHIVOS_NACIONAL = [
    "e05_descomposicion.csv",
    "e05_franja.csv",
    "e05_hexagonos_arica.csv",
    "e05_hora_dia.csv",
    "e05_region.csv",
    "e05_tipo_detalle.csv",
    "e05_tipo_grupo.csv",
    "e05_zona.csv",
]
# Copias de resultados/ que llegan a la app y se revisan en el origen.
RESULTADOS_PUBLICADOS = [
    "clustering/zonas_densas_hex.csv",
    "reglas/reglas_finales.csv",
    "reglas/reglas_candidatas.csv",
    "reglas/reglas_por_anio.csv",
]


def _leer(ruta):
    return pd.read_csv(ruta, encoding="utf-8-sig", low_memory=False)


def test_anular_si_n_chico_deja_nulo_lo_que_delata_graves():
    tabla = pd.DataFrame(
        {
            "n": [9, 10, None],
            "graves": [3, 4, 5],
            "pct_grave": [33.3, 40.0, 50.0],
            "pct_grupo_dominante": [60.0, 70.0, 80.0],
        }
    )
    resultado = privacidad.anular_si_n_chico(tabla)
    assert resultado["n"].tolist()[:2] == [9, 10]
    assert resultado["graves"].isna().tolist() == [True, False, True]
    assert resultado["pct_grave"].isna().tolist() == [True, False, True]
    assert resultado["pct_grupo_dominante"].isna().tolist() == [True, False, True]
    assert tabla["graves"].notna().all(), "no modifica la tabla original"


def test_anular_si_n_chico_cubre_reglas_y_prueba():
    tabla = pd.DataFrame(
        {
            "n_antecedente": [9, 50],
            "soporte": [0.001, 0.01],
            "confianza": [0.5, 0.4],
            "lift": [4.0, 3.0],
            "n_antecedente_prueba": [30, 9],
            "confianza_prueba": [0.4, 0.5],
            "lift_prueba": [3.0, 4.0],
        }
    )
    resultado = privacidad.anular_si_n_chico(tabla)
    assert resultado[["soporte", "confianza", "lift"]].isna().iloc[0].all()
    assert resultado[["soporte", "confianza", "lift"]].notna().iloc[1].all()
    assert resultado[["confianza_prueba", "lift_prueba"]].isna().iloc[1].all()
    assert resultado[["confianza_prueba", "lift_prueba"]].notna().iloc[0].all()


@pytest.mark.parametrize(
    "tabla",
    [
        pd.DataFrame({"n": [9], "graves": [3]}),
        pd.DataFrame({"n": [9], "pct_grave": [33.3]}),
        pd.DataFrame({"n": [None], "pct": [10.0]}),
        pd.DataFrame({"n": [9], "pct_grupo_dominante": [55.0]}),
        pd.DataFrame({"n_antecedente": [9], "confianza": [0.5]}),
        pd.DataFrame({"n_antecedente_prueba": [9], "lift_prueba": [2.0]}),
    ],
)
def test_violaciones_falla_con_n_menor_a_10(tabla):
    assert privacidad.violaciones(tabla)


def test_violaciones_pasa_con_n_chico_y_celdas_nulas():
    tabla = pd.DataFrame(
        {"n": [9, 12], "graves": [None, 3], "pct_grave": [None, 25.0]}
    )
    assert privacidad.violaciones(tabla) == []


def test_app_publica_la_carpeta_nacional():
    assert sorted(p.name for p in NACIONAL.glob("*.csv")) == ARCHIVOS_NACIONAL


@pytest.mark.parametrize("archivo", ARCHIVOS_NACIONAL)
def test_nacional_no_publica_graves_con_n_menor_a_10(archivo):
    assert privacidad.violaciones(_leer(NACIONAL / archivo)) == []


def test_mapa_gi_no_publica_el_porcentaje_ni_la_columna_con_nombre_enganoso():
    tabla = _leer(NACIONAL / "e05_hexagonos_arica.csv")
    assert "es_caliente_tasa" not in tabla.columns
    assert "vecindario_caliente_gi" in tabla.columns
    assert not {"graves", "pct_grave"} & set(tabla.columns)
    assert (tabla["n"] >= 10).all()


def test_ningun_csv_de_la_app_publica_graves_con_n_menor_a_10():
    archivos = sorted(DATOS_APP.rglob("*.csv"))
    assert len(archivos) >= 20
    for archivo in archivos:
        assert privacidad.violaciones(_leer(archivo)) == [], archivo.name


@pytest.mark.parametrize("relativo", RESULTADOS_PUBLICADOS)
def test_el_origen_en_resultados_tampoco_publica_graves_con_n_menor_a_10(relativo):
    assert privacidad.violaciones(_leer(config.RESULTADOS / relativo)) == []
