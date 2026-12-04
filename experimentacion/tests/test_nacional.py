"""Pruebas de ``exp.nacional`` con datos sintéticos (sin la base nacional)."""

import numpy as np
import pandas as pd
import pytest

from exp import nacional as nac
from siniestros.evaluacion import wilson


def _base_sintetica(semilla: int = 0) -> pd.DataFrame:
    generador = np.random.default_rng(semilla)
    filas = 6000
    region = np.where(generador.random(filas) < 0.3, nac.REGION_ARICA, "Otra")
    zona = generador.choice(["URBANA", "RURAL"], filas, p=[0.8, 0.2])
    tipo = generador.choice(["CHOQUE", "ATROPELLO"], filas, p=[0.7, 0.3])
    prob = 0.05 + 0.15 * (tipo == "ATROPELLO") + 0.05 * (zona == "RURAL")
    return pd.DataFrame(
        {
            "region": region,
            "zona": zona,
            "tipo_grupo": tipo,
            "anio": generador.integers(2020, 2025, filas),
            "hora": generador.integers(0, 24, filas),
            "dia_semana": generador.choice(nac.DIAS_SEMANA, filas),
            "grave": (generador.random(filas) < prob).astype(int),
        }
    )


def test_con_wilson_usa_wilson_y_anula_celdas_chicas():
    tabla = pd.DataFrame({"g": ["a", "b"], "n": [50, 9], "graves": [10, 3]})
    salida = nac.con_wilson(tabla)
    lo, hi = wilson(10, 50)
    assert salida.loc[0, "pct_grave_lo"] == pytest.approx(lo * 100)
    assert salida.loc[0, "pct_grave_hi"] == pytest.approx(hi * 100)
    fila_chica = salida.loc[1, ["graves", "pct_grave", "pct_grave_lo", "pct_grave_hi"]]
    assert fila_chica.isna().all()


def test_exigir_celdas_publicables_rechaza_n_chico():
    with pytest.raises(ValueError):
        nac.exigir_celdas_publicables(pd.DataFrame({"n": [30, 9]}))


def test_newcombe_incluye_la_diferencia_y_es_simetrico():
    dif, lo, hi = nac.diferencia_newcombe(30, 100, 10, 100)
    assert lo[0] < dif[0] < hi[0]
    dif_inv, lo_inv, hi_inv = nac.diferencia_newcombe(10, 100, 30, 100)
    assert dif_inv[0] == pytest.approx(-dif[0])
    assert lo_inv[0] == pytest.approx(-hi[0])
    assert hi_inv[0] == pytest.approx(-lo[0])


def test_p_igual_a_uno_sin_diferencia():
    assert nac.p_dos_proporciones(10, 100, 10, 100)[0] == pytest.approx(1.0)


def test_benjamini_hochberg_valores_conocidos():
    q = nac.benjamini_hochberg([0.01, 0.04, 0.03, 0.005])
    assert q == pytest.approx([0.02, 0.04, 0.04, 0.02])
    assert (q >= np.array([0.01, 0.04, 0.03, 0.005])).all()


def test_etiqueta_solo_si_el_ic_se_separa_y_hay_datos():
    etiquetas = nac.etiquetar_diferencia(
        dif_lo=[1.0, -1.0, -5.0, 1.0],
        dif_hi=[4.0, 3.0, -1.0, 4.0],
        q_valor=[0.01, 0.01, 0.01, 0.20],
        n_1=[100, 100, 100, 100],
        n_2=[100, 100, 100, 100],
        texto_mas="más",
        texto_menos="menos",
    )
    assert list(etiquetas) == [
        "más",
        "sin diferencia clara",
        "menos",
        "sin diferencia clara",
    ]
    pocos = nac.etiquetar_diferencia([1.0], [4.0], [0.01], [20], [100], "más", "menos")
    assert pocos[0] == "pocos datos"


def test_kitagawa_suma_la_diferencia_total():
    base = _base_sintetica()
    es_arica = base["region"] == nac.REGION_ARICA
    estratos = ["tipo_grupo", "zona"]
    a = nac.contar(base[es_arica], estratos)
    b = nac.contar(base[~es_arica], estratos)
    resultado = nac.descomponer(a, b, estratos)
    diferencia = resultado["pct_a"] - resultado["pct_b"]
    suma = resultado["efecto_mezcla_pp"] + resultado["efecto_gravedad_pp"]
    assert suma == pytest.approx(diferencia)
    assert resultado["pct_a"] == pytest.approx(base[es_arica]["grave"].mean() * 100)


def test_kitagawa_sin_diferencia_de_mezcla_es_solo_gravedad():
    a = pd.DataFrame({"t": ["x", "y"], "n": [50, 50], "graves": [10, 30]})
    b = pd.DataFrame({"t": ["x", "y"], "n": [500, 500], "graves": [50, 150]})
    resultado = nac.descomponer(a, b, "t")
    assert resultado["efecto_mezcla_pp"] == pytest.approx(0.0)
    assert resultado["efecto_gravedad_pp"] == pytest.approx(20.0)


def test_descomponer_con_ic_cubre_el_valor_puntual():
    base = _base_sintetica(1)
    es_arica = base["region"] == nac.REGION_ARICA
    a = nac.contar(base[es_arica], "tipo_grupo")
    b = nac.contar(base[~es_arica], "tipo_grupo")
    resultado = nac.descomponer_con_ic(a, b, "tipo_grupo", replicas=500)
    for efecto in ("efecto_mezcla_pp", "efecto_gravedad_pp"):
        assert (
            resultado[f"{efecto}_lo"] <= resultado[efecto] <= resultado[f"{efecto}_hi"]
        )


def test_tabla_dimension_particion_completa_y_privada():
    base = _base_sintetica(2)
    tabla = nac.tabla_dimension(base, "tipo_grupo")
    for ambito, datos in {
        nac.AMBITO_ARICA: base[base["region"] == nac.REGION_ARICA],
        nac.AMBITO_PAIS: base,
    }.items():
        assert tabla.loc[tabla["ambito"] == ambito, "n"].sum() == len(datos)
    assert (tabla["n"] >= nac.MINIMO_PUBLICAR).all()
    pais = tabla[tabla["ambito"] == nac.AMBITO_PAIS]
    assert pais["etiqueta_arica"].isna().all()
    assert (
        tabla.loc[tabla["ambito"] == nac.AMBITO_ARICA, "etiqueta_arica"].notna().all()
    )


def test_tabla_hora_dia_tiene_56_celdas_por_ambito():
    base = _base_sintetica(3)
    tabla = nac.tabla_hora_dia(base)
    assert tabla.groupby("ambito").size().to_dict() == {"Arica": 56, "País": 56}
    assert tabla.loc[tabla["ambito"] == "País", "n"].sum() == len(base)


def test_serie_anual_exige_celdas_de_tipo_con_diez():
    base = _base_sintetica(4)
    base.loc[base["region"] == nac.REGION_ARICA, "tipo_grupo"] = "CHOQUE"
    with pytest.raises(ValueError):
        nac.tabla_serie_anual(base, ["CHOQUE", "ATROPELLO"])


def test_tendencia_detecta_una_pendiente_clara():
    n = np.array([1000] * 5)
    graves = np.array([100, 120, 140, 160, 180])
    pendiente, p = nac.tendencia_cochran_armitage(graves, n, np.arange(5))
    assert pendiente == pytest.approx(2.0)
    assert p < 0.001
    _, p_plano = nac.tendencia_cochran_armitage([100] * 5, n, np.arange(5))
    assert p_plano == pytest.approx(1.0)


def test_hexagonos_arica_no_agrega_hexagonos_ni_pierde_los_calientes():
    hexes = pd.DataFrame(
        {
            "hex_id": ["1_1", "1_2", "1_3", "1_4"],
            "lado_m": 250,
            "lat_centro": -18.4,
            "lon_centro": -70.3,
            "n": [2, 40, 60, 80],
            "graves": [np.nan, 20.0, 6.0, 8.0],
            "clase": [np.nan, "caliente", "ns", "ns"],
            "clase_conteo": [np.nan, "ns", "caliente", "ns"],
        }
    )
    salida = nac.tabla_hexagonos_arica(hexes)
    assert set(salida["hex_id"]) == {"1_2", "1_3", "1_4"}
    assert salida["es_caliente_tasa"].sum() == 1
    assert salida["es_caliente_conteo"].sum() == 1
    assert (salida["n"] >= nac.MINIMO_PUBLICAR).all()


def test_franja_gruesa_cubre_las_24_horas_sin_huecos():
    base = pd.DataFrame({"hora": np.arange(24, dtype="float32")})
    bloques = nac.con_franja_gruesa(base)["franja_gruesa"].astype(str)
    assert bloques.isin(nac.FRANJAS_GRUESAS).all()
    assert bloques.iloc[[0, 5, 21, 23]].eq(nac.FRANJAS_GRUESAS[2]).all()
    assert bloques.iloc[[6, 11]].eq(nac.FRANJAS_GRUESAS[0]).all()
    assert bloques.iloc[[12, 20]].eq(nac.FRANJAS_GRUESAS[1]).all()


def _base_periodos(tasa_arica_1, tasa_arica_2, n_arica=200) -> pd.DataFrame:
    """Arica y el resto, 2020-2022 y 2023-2024, con tasas de graves fijas."""
    generador = np.random.default_rng(7)
    filas = []
    for region, anios, tasa, n in [
        (nac.REGION_ARICA, (2021,), tasa_arica_1, n_arica),
        (nac.REGION_ARICA, (2024,), tasa_arica_2, n_arica),
        ("Otra", (2021,), 0.10, 2000),
        ("Otra", (2024,), 0.10, 2000),
    ]:
        graves = np.zeros(n, dtype=int)
        graves[: int(round(tasa * n))] = 1
        generador.shuffle(graves)
        filas.append(
            pd.DataFrame(
                {"region": region, "anio": anios[0], "tipo": "x", "grave": graves}
            )
        )
    return pd.concat(filas, ignore_index=True)


def test_etiqueta_periodos_si_mismo_sentido_en_ambos_periodos():
    base = _base_periodos(0.20, 0.18)
    es_arica = base["region"] == nac.REGION_ARICA
    salida = nac.etiqueta_periodos(base, "tipo", ["x"], es_arica)
    assert salida.iloc[0] == "sí"


def test_etiqueta_periodos_no_si_cambia_el_sentido():
    base = _base_periodos(0.20, 0.04)
    es_arica = base["region"] == nac.REGION_ARICA
    assert nac.etiqueta_periodos(base, "tipo", ["x"], es_arica).iloc[0] == "no"


def test_etiqueta_periodos_sin_dato_si_hay_pocos_siniestros():
    base = _base_periodos(0.20, 0.18, n_arica=20)
    es_arica = base["region"] == nac.REGION_ARICA
    assert nac.etiqueta_periodos(base, "tipo", ["x"], es_arica).iloc[0] == "sin dato"
    assert nac.etiqueta_periodos(base, "tipo", ["otro"], es_arica).iloc[0] == "sin dato"


def test_tabla_region_suma_el_pais_y_calcula_la_sensibilidad():
    base = _base_sintetica(5)
    base["region"] = np.where(
        base["grave"].eq(1) & (base.index % 2 == 0), "Alta", base["region"]
    )
    region = nac.tabla_region(base)
    regiones = region[region["region"] != "Todo el país"]
    total = region[region["region"] == "Todo el país"].iloc[0]
    assert regiones["n"].sum() == total["n"] == len(base)
    assert regiones["graves"].sum() == total["graves"] == base["grave"].sum()
    alta = regiones[regiones["region"] == "Alta"].iloc[0]
    baja = regiones[regiones["region"] != "Alta"].iloc[0]
    assert alta["etiqueta"] == "más grave que el resto del país"
    assert alta["sensibilidad_registro_pct"] > 0
    assert baja["sensibilidad_registro_pct"] == 0
    assert alta["pct_resto"] == pytest.approx(
        (base["grave"].sum() - alta["graves"]) / (len(base) - alta["n"]) * 100
    )
