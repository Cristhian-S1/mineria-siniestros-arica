"""Pruebas de ``siniestros.reglas`` con datos sintéticos."""

import numpy as np
import pandas as pd
import pytest

from siniestros import reglas
from siniestros.config import RESULTADOS


def _regla(antecedente, consecuente, confianza=0.4, lift=2.0):
    return {
        "antecedents": frozenset(antecedente),
        "consequents": frozenset(consecuente),
        "confidence": confianza,
        "lift": lift,
    }


def test_a_matriz_da_una_columna_booleana_por_item():
    matriz = reglas.a_matriz(pd.Series(["a=1;b=2"]))
    assert matriz.shape == (1, 2)
    assert set(matriz.columns) == {"a=1", "b=2"}
    assert (matriz.dtypes == bool).all()
    assert matriz.all(axis=None)


def test_a_matriz_marca_solo_los_items_presentes():
    matriz = reglas.a_matriz(pd.Series(["a=1;b=2", "a=1;c=3"]))
    assert matriz["b=2"].tolist() == [True, False]
    assert matriz["c=3"].tolist() == [False, True]
    assert matriz["a=1"].tolist() == [True, True]


def test_hacia_grave_descarta_reglas_que_no_corresponden():
    candidatas = pd.DataFrame(
        [
            _regla({"grave=0"}, {"grave=1"}),
            _regla({"maxspeed=desconocido"}, {"grave=1"}),
            _regla({"sexo=desconocida"}, {"grave=1"}),
            _regla({"tipo=ATROPELLO"}, {"grave=1"}),
            _regla({"tipo=ATROPELLO"}, {"zona=URBANA"}),
            _regla({"tipo=ATROPELLO", "grave=0"}, {"grave=1"}),
        ]
    )
    resultado = reglas.hacia_grave(candidatas, min_conf=0.25, min_lift=1.5)
    antecedentes = [set(a) for a in resultado["antecedents"]]
    assert antecedentes == [{"tipo=ATROPELLO"}]


def test_hacia_grave_conserva_antecedente_mixto_con_desconocido():
    candidatas = pd.DataFrame(
        [_regla({"maxspeed=desconocido", "tipo=ATROPELLO"}, {"grave=1"})]
    )
    resultado = reglas.hacia_grave(candidatas, min_conf=0.25, min_lift=1.5)
    assert len(resultado) == 1


def test_hacia_grave_aplica_los_umbrales():
    candidatas = pd.DataFrame(
        [
            _regla({"a=1"}, {"grave=1"}, confianza=0.20, lift=3.0),
            _regla({"b=1"}, {"grave=1"}, confianza=0.40, lift=1.2),
            _regla({"c=1"}, {"grave=1"}, confianza=0.40, lift=1.8),
        ]
    )
    resultado = reglas.hacia_grave(candidatas, min_conf=0.25, min_lift=1.5)
    assert [set(a) for a in resultado["antecedents"]] == [{"c=1"}]


def test_sin_redundancia_descarta_la_regla_mas_larga_con_lift_menor():
    candidatas = pd.DataFrame(
        [
            _regla({"tipo=ATROPELLO"}, {"grave=1"}, lift=3.0),
            _regla({"tipo=ATROPELLO", "zona=URBANA"}, {"grave=1"}, lift=2.5),
            _regla({"tipo=ATROPELLO", "zona=URBANA"}, {"grave=1"}, lift=3.0),
        ]
    )
    resultado = reglas.sin_redundancia(candidatas)
    assert [set(a) for a in resultado["antecedents"]] == [{"tipo=ATROPELLO"}]


def test_sin_redundancia_conserva_la_regla_larga_si_mejora_el_lift():
    candidatas = pd.DataFrame(
        [
            _regla({"tipo=ATROPELLO"}, {"grave=1"}, lift=2.0),
            _regla({"tipo=ATROPELLO", "zona=URBANA"}, {"grave=1"}, lift=2.5),
        ]
    )
    resultado = reglas.sin_redundancia(candidatas)
    assert len(resultado) == 2


def test_texto_antecedente_ordena_los_items():
    assert reglas.texto_antecedente({"b=2", "a=1"}) == "a=1 + b=2"


def test_marca_registro_2023_detecta_fuga_y_dos_ruedas():
    assert reglas.marca_registro_2023({"vehiculo=fuga_u_otro", "zona=URBANA"})
    assert reglas.marca_registro_2023({"vehiculo=dos_ruedas"})
    assert reglas.marca_registro_2023({"motocicleta=1", "zona=URBANA"})
    assert not reglas.marca_registro_2023({"tipo=ATROPELLO", "zona=URBANA"})


def _matriz_y_grave():
    # 8 transacciones: el antecedente "a=1" aparece en 4, con 3 graves.
    items = pd.Series(
        [
            "a=1;grave=1",
            "a=1;grave=1",
            "a=1;grave=1",
            "a=1;grave=0",
            "b=1;grave=0",
            "b=1;grave=0",
            "b=1;grave=0",
            "b=1;grave=1",
        ]
    )
    matriz = reglas.a_matriz(items)
    grave = matriz["grave=1"]
    return matriz.drop(columns=["grave=0", "grave=1"]), grave


def test_metricas_de_regla_calcula_soporte_confianza_y_lift():
    matriz, grave = _matriz_y_grave()
    m = reglas.metricas_de_regla(matriz, grave, {"a=1"})
    assert m["n_antecedente"] == 4
    assert m["soporte"] == pytest.approx(3 / 8)
    assert m["confianza"] == pytest.approx(0.75)
    assert m["lift"] == pytest.approx(0.75 / 0.5)


def test_metricas_de_regla_sin_casos_da_nan():
    matriz, grave = _matriz_y_grave()
    m = reglas.metricas_de_regla(matriz, grave, {"a=1", "b=1"})
    assert m["n_antecedente"] == 0
    assert np.isnan(m["confianza"]) and np.isnan(m["lift"])


def test_fisher_bh_da_p_pequeno_a_la_asociacion_fuerte():
    matriz, grave = _matriz_y_grave()
    antecedentes = [frozenset({"a=1"}), frozenset({"b=1"})]
    resultado = reglas.fisher_bh(matriz, grave, antecedentes)
    assert list(resultado.columns) == ["p_fisher", "q_bh"]
    assert resultado.loc[0, "p_fisher"] < resultado.loc[1, "p_fisher"]
    assert (resultado["q_bh"] >= resultado["p_fisher"]).all()
    assert (resultado["q_bh"] <= 1).all()


def test_reglas_finales_tienen_q_bajo_y_sin_grave_en_el_antecedente():
    ruta = RESULTADOS / "reglas" / "reglas_finales.csv"
    if not ruta.exists():
        pytest.skip("Aún no se ejecutó el notebook 06_reglas.")
    finales = pd.read_csv(ruta, encoding="utf-8-sig")
    assert len(finales) > 0
    assert (finales["q_bh"] < 0.05).all()
    assert not finales["antecedente"].str.contains("grave").any()


def test_diversificar_omite_reglas_que_cubren_los_mismos_casos():
    matriz = pd.DataFrame(
        {
            "a=1": [True, True, True, True, False, False],
            "b=1": [True, True, True, False, False, False],
            "c=1": [False, False, False, False, True, True],
        }
    )
    antecedentes = [{"a=1"}, {"b=1"}, {"c=1"}]
    elegidas = reglas.diversificar(matriz, antecedentes, 0.6, 10)
    assert elegidas == [0, 2]


def test_diversificar_respeta_el_maximo_de_reglas():
    matriz = pd.DataFrame(
        {"a=1": [True, False, False], "b=1": [False, True, False]}
    )
    elegidas = reglas.diversificar(matriz, [{"a=1"}, {"b=1"}], 0.6, 1)
    assert elegidas == [0]


def test_metricas_por_anio_da_una_fila_por_regla_y_anio():
    matriz, grave = _matriz_y_grave()
    anios = pd.Series([2020, 2020, 2020, 2020, 2021, 2021, 2021, 2021])
    antecedentes = [frozenset({"a=1"}), frozenset({"b=1"})]
    largo = reglas.metricas_por_anio(matriz, grave, anios, antecedentes)
    assert len(largo) == 4
    assert list(largo.columns) == [
        "antecedente",
        "anio",
        "n_antecedente",
        "soporte",
        "confianza",
        "lift",
    ]
    fila = largo[(largo["antecedente"] == "a=1") & (largo["anio"] == 2021)]
    assert fila["n_antecedente"].iloc[0] == 0
    assert np.isnan(fila["lift"].iloc[0])
    fila = largo[(largo["antecedente"] == "a=1") & (largo["anio"] == 2020)]
    assert fila["confianza"].iloc[0] == pytest.approx(0.75)
