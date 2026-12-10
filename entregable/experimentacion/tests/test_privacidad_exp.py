"""Privacidad de los resultados versionados de la experimentación.

Recorre **todos** los CSV de ``experimentacion/resultados/`` (tareas 1 a 7).
Las reglas vienen de la especificación (sección 3, anti-objetivo «publicar
datos individuales»). ``violaciones`` devuelve el nombre de cada regla que
una tabla incumple; el test principal exige que no haya ninguna y los tests
con tablas inventadas comprueban que cada regla falla cuando debe fallar.

1. ``coordenadas``: ninguna columna ``lat``, ``lon``, ``x_utm_m`` ni
   ``y_utm_m`` (``lat_centro`` y ``lon_centro`` de un hexágono publicado son
   un agregado y no entran en la regla);
2. ``n_minimo``: toda columna de tamaño de grupo (``n``, ``siniestros``,
   ``n_antecedente``, ``n_prueba``, ``n_arica``, ``n_pais``, ``n_anio``,
   ``n_pais_prueba``, ``n_col_choque``) vale 2 o más donde tiene valor;
3. ``nulos_si_n_chico``: con ``n`` menor que 10 **o nulo**, los graves, el
   ``pct_grave*`` y los intervalos de confianza son nulos (con ``n`` y el
   porcentaje se despejaría el conteo de graves);
4. ``dependientes_n_chico``: lo mismo para las columnas de otros tamaños
   (``n_prueba`` y ``confianza_prueba``, ``n_arica`` y ``conf_arica``, etc.);
5. ``hex_por_fila``: ningún archivo con ``hex_id`` lleva ``id_siniestro``,
   ``fecha`` ni ``hora``.

``EXCEPCIONES`` lista, con su motivo, los archivos de tareas anteriores que
no cumplen una regla. Cada excepción es una decisión del controlador, no del
test: aquí solo se deja explícita.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"
MINIMO_FILA = 2
MINIMO_PORCENTAJE = 10

COLUMNAS_COORDENADAS = {"lat", "lon", "x_utm_m", "y_utm_m"}
# Columnas que dependen del conteo de graves: con n < 10 deben ir nulas.
COLUMNAS_DE_GRAVES = {
    "graves",
    "pct_grave",
    "pct_grave_suavizado",
    "pct_grave_lo",
    "pct_grave_hi",
    "pct_lo",
    "pct_hi",
    "ic95_inferior",
    "ic95_superior",
    "ic_inf",
    "ic_sup",
}
COLUMNAS_POR_FILA_CON_HEX = {"id_siniestro", "fecha", "hora"}
# Columnas que son el tamaño de un grupo de siniestros (no n_reglas, n_grupos,
# n_replicas ni otros contadores que no cuentan siniestros).
TAMANOS_DE_GRUPO = {
    "n",
    "siniestros",
    "n_antecedente",
    "n_prueba",
    "n_arica",
    "n_pais",
    "n_anio",
    "n_pais_prueba",
    "n_col_choque",
}
# Tamaño de grupo -> columnas que dependen de él y van nulas si es chico.
DEPENDIENTES_DE_TAMANO = {
    "n_prueba": {"confianza_prueba", "ic_inf_prueba", "ic_sup_prueba", "lift_prueba"},
    "n_antecedente": {"confianza", "ic_inf", "ic_sup", "lift"},
    "n_arica": {"conf_arica", "lift_arica"},
    "n_pais": {"conf_pais", "lift_pais"},
}

# {nombre del archivo: {regla: motivo}}. Vacío si ningún CSV previo falla.
EXCEPCIONES: dict[str, dict[str, str]] = {}


def violaciones(tabla: pd.DataFrame) -> set[str]:
    """Reglas de privacidad que incumple una tabla (conjunto vacío si cumple)."""
    columnas = set(tabla.columns)
    incumplidas: set[str] = set()
    if columnas & COLUMNAS_COORDENADAS:
        incumplidas.add("coordenadas")
    if "hex_id" in columnas and columnas & COLUMNAS_POR_FILA_CON_HEX:
        incumplidas.add("hex_por_fila")
    for columna in sorted(TAMANOS_DE_GRUPO & columnas):
        valores = pd.to_numeric(tabla[columna], errors="coerce")
        if (valores.dropna() < MINIMO_FILA).any():
            incumplidas.add("n_minimo")
    if "n" in columnas:
        n = pd.to_numeric(tabla["n"], errors="coerce")
        chico = n.isna() | (n < MINIMO_PORCENTAJE)
        for columna in COLUMNAS_DE_GRAVES & columnas:
            if tabla.loc[chico, columna].notna().any():
                incumplidas.add("nulos_si_n_chico")
    for tamano, dependientes in DEPENDIENTES_DE_TAMANO.items():
        if tamano not in columnas:
            continue
        valores = pd.to_numeric(tabla[tamano], errors="coerce")
        chico = valores.isna() | (valores < MINIMO_PORCENTAJE)
        for columna in dependientes & columnas:
            if tabla.loc[chico, columna].notna().any():
                incumplidas.add("dependientes_n_chico")
    return incumplidas


def _archivos_csv() -> list[Path]:
    return sorted(RESULTADOS.rglob("*.csv"))


def _leer(ruta: Path) -> pd.DataFrame:
    return pd.read_csv(ruta, encoding="utf-8-sig", low_memory=False)


ARCHIVOS = _archivos_csv()


def test_hay_csv_de_resultados():
    assert ARCHIVOS, "no hay CSV en experimentacion/resultados/"


def test_e05_publica_sus_tablas():
    """La tarea 7 deja sus tablas ``e05_*.csv`` en la carpeta."""
    e05 = [ruta for ruta in ARCHIVOS if ruta.name.startswith("e05_")]
    assert len(e05) >= 8, f"faltan tablas e05: hay {len(e05)}"


@pytest.mark.parametrize("ruta", ARCHIVOS, ids=lambda r: r.name)
def test_resultados_privados(ruta: Path):
    """Ningún CSV de ``resultados/`` incumple una regla (salvo excepciones)."""
    permitidas = set(EXCEPCIONES.get(ruta.name, {}))
    pendientes = violaciones(_leer(ruta)) - permitidas
    assert not pendientes, f"{ruta.name} incumple {sorted(pendientes)}"


# --- Casos negativos: cada regla debe fallar cuando corresponde ---------------


def _tabla_buena() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "grupo": ["a", "b"],
            "n": [50, 12],
            "graves": [10, 2],
            "pct_grave": [20.0, 16.7],
            "pct_grave_lo": [11.2, 4.7],
            "pct_grave_hi": [33.0, 44.8],
        }
    )


def test_tabla_buena_no_incumple_nada():
    assert violaciones(_tabla_buena()) == set()


@pytest.mark.parametrize("columna", sorted(COLUMNAS_COORDENADAS))
def test_falla_con_coordenadas_por_fila(columna: str):
    tabla = _tabla_buena().assign(**{columna: [1.0, 2.0]})
    assert violaciones(tabla) == {"coordenadas"}


@pytest.mark.parametrize("columna", ["id_siniestro", "fecha", "hora"])
def test_falla_con_hex_y_datos_por_fila(columna: str):
    tabla = _tabla_buena().assign(hex_id=["1_1", "1_2"], **{columna: [1, 2]})
    assert violaciones(tabla) == {"hex_por_fila"}


def test_fecha_sin_hex_no_incumple():
    assert violaciones(_tabla_buena().assign(fecha=["2020-01-01"] * 2)) == set()


def test_falla_con_n_menor_que_2():
    tabla = _tabla_buena()
    tabla["n"] = [50, 1]
    tabla.loc[1, ["graves", "pct_grave", "pct_grave_lo", "pct_grave_hi"]] = np.nan
    assert violaciones(tabla) == {"n_minimo"}


@pytest.mark.parametrize("tamano", ["n_prueba", "n_arica", "siniestros", "n_antecedente"])
def test_falla_con_otro_tamano_de_grupo_menor_que_2(tamano: str):
    assert violaciones(pd.DataFrame({tamano: [30, 1]})) == {"n_minimo"}


@pytest.mark.parametrize("columna", ["graves", "pct_grave", "pct_grave_lo", "pct_grave_hi"])
def test_falla_si_hay_graves_o_ic_con_n_menor_que_10(columna: str):
    tabla = _tabla_buena()
    tabla.loc[1, "n"] = 9
    tabla.loc[1, ["graves", "pct_grave", "pct_grave_lo", "pct_grave_hi"]] = np.nan
    tabla.loc[1, columna] = 5.0
    assert violaciones(tabla) == {"nulos_si_n_chico"}


def test_falla_si_n_es_nulo_y_hay_porcentaje():
    tabla = _tabla_buena()
    tabla["n"] = [50.0, np.nan]
    assert violaciones(tabla) == {"nulos_si_n_chico"}


def test_n_nulo_sin_porcentaje_no_incumple():
    tabla = pd.DataFrame({"n": [50.0, np.nan], "pct_grave": [20.0, np.nan]})
    assert violaciones(tabla) == set()


@pytest.mark.parametrize(
    "tamano, dependiente",
    [("n_prueba", "confianza_prueba"), ("n_arica", "conf_arica"), ("n_pais", "lift_pais")],
)
def test_falla_si_hay_valor_dependiente_con_tamano_chico(tamano: str, dependiente: str):
    tabla = pd.DataFrame({tamano: [40, 9], dependiente: [0.3, 0.5]})
    assert violaciones(tabla) == {"dependientes_n_chico"}
    tabla.loc[1, dependiente] = np.nan
    assert violaciones(tabla) == set()


# --- Tablas de la tarea 7 (e05_*.csv): cobertura completa y consistencia ------

E05 = {ruta.name: ruta for ruta in ARCHIVOS if ruta.name.startswith("e05_")}
E05_CON_AMBITO = [
    nombre
    for nombre, ruta in E05.items()
    if {"ambito", "n"} <= set(pd.read_csv(ruta, nrows=0, encoding="utf-8-sig").columns)
]


def _totales_e05() -> dict[str, int]:
    region = _leer(E05["e05_region.csv"])
    return {
        "Arica": int(region.loc[region["region"] == "Arica y Parinacota", "n"].iloc[0]),
        "País": int(region.loc[region["region"] == "Todo el país", "n"].iloc[0]),
    }


@pytest.mark.parametrize("nombre", sorted(E05), ids=str)
def test_e05_todas_las_filas_tienen_n_publicable(nombre: str):
    """Cada fila e05 con ``n`` tiene 10 o más siniestros y trae graves e IC.

    Así no hay filas ocultas: ningún grupo de menos de 10 se puede despejar
    restando filas o tablas.
    """
    tabla = _leer(E05[nombre])
    if "n" not in tabla.columns:
        return
    assert (tabla["n"] >= MINIMO_PORCENTAJE).all(), nombre
    for columna in ("graves", "pct_grave", "pct_grave_lo", "pct_grave_hi"):
        if columna in tabla.columns:
            assert tabla[columna].notna().all(), (nombre, columna)


@pytest.mark.parametrize("nombre", E05_CON_AMBITO, ids=str)
def test_e05_cubre_todos_los_siniestros_del_ambito(nombre: str):
    """La suma de ``n`` por ámbito es el total de Arica y del país."""
    totales = _totales_e05()
    suma = _leer(E05[nombre]).groupby("ambito")["n"].sum()
    assert suma.to_dict() == totales, nombre


@pytest.mark.parametrize("nombre", E05_CON_AMBITO, ids=str)
def test_e05_porcentaje_graves_e_ic_son_coherentes(nombre: str):
    tabla = _leer(E05[nombre])
    assert (tabla["graves"] <= tabla["n"]).all()
    esperado = tabla["graves"] / tabla["n"] * 100
    assert (esperado - tabla["pct_grave"]).abs().max() < 1e-3
    assert (tabla["pct_grave_lo"] <= tabla["pct_grave"] + 1e-6).all()
    assert (tabla["pct_grave"] <= tabla["pct_grave_hi"] + 1e-6).all()


def test_e05_regiones_suman_el_pais():
    region = _leer(E05["e05_region.csv"])
    regiones = region[region["region"] != "Todo el país"]
    total = region[region["region"] == "Todo el país"]
    assert len(regiones) == 16
    assert regiones["n"].sum() == total["n"].iloc[0]
    assert regiones["graves"].sum() == total["graves"].iloc[0]


def test_e05_hexagonos_arica_son_los_ya_publicados_en_e03():
    """No hay hexágonos ni conteos nuevos: todo sale de ``e03_hot_spots_hex.csv``."""
    e05 = _leer(E05["e05_hexagonos_arica.csv"])
    e03 = _leer(RESULTADOS / "e03_hot_spots_hex.csv")
    e03 = e03[e03["n"] >= MINIMO_PORCENTAJE].set_index("hex_id")
    assert set(e05["hex_id"]) == set(e03.index)
    unido = e05.set_index("hex_id").join(e03[["n", "clase", "clase_conteo"]].add_suffix("_e03"))
    assert (unido["n"] == unido["n_e03"]).all()
    assert ((unido["clase_e03"] == "caliente") == unido["es_caliente_tasa"]).all()
    assert (
        (unido["clase_conteo_e03"] == "caliente") == unido["es_caliente_conteo"]
    ).all()
    assert ((unido["clase_e03"] == "frio") == unido["es_frio_tasa"]).all()
    assert (unido["lado_m"] == 250).all()


def test_e05_hexagonos_region_vienen_de_la_capa_del_pais():
    resumen = _leer(E05["e05_hexagonos_region.csv"])
    capa = _leer(RESULTADOS / "e03_hot_spots_hex_pais.csv")
    capa = capa[capa["n"] >= MINIMO_PORCENTAJE]
    assert resumen["hexagonos_publicados"].sum() == len(capa)
    assert resumen["hex_calientes_tasa"].sum() == (capa["clase"] == "caliente").sum()
    assert (
        resumen["hex_calientes_conteo"].sum()
        == (capa["clase_conteo"] == "caliente").sum()
    )


def test_tipologia_de_comunas_no_despeja_la_comuna_omitida_de_una_region():
    """Total de la región menos graves publicados no deja 1 a 9 siniestros.

    La tipología solo trae comunas con n >= 50 (en Arica y Parinacota queda
    fuera General Lagos, con 9 siniestros). Si se publicaran los graves de
    todas las demás, ``e01_resumen_particion.csv`` los dejaría despejables.
    """
    tipologia = _leer(RESULTADOS / "e03_tipologia_comunas.csv")
    resumen = _leer(RESULTADOS / "e01_resumen_particion.csv")
    totales = resumen[resumen["particion"] == "entrenamiento"].set_index("region")
    for region, grupo in tipologia.groupby("region"):
        con_graves = grupo[grupo["graves"].notna()]
        sin_graves = totales.loc[region, "n"] - con_graves["n"].sum()
        assert sin_graves == 0 or sin_graves >= MINIMO_PORCENTAJE, region
        assert (con_graves["graves"].sum() <= totales.loc[region, "graves"]), region


def test_suprimir_complemento_oculta_la_comuna_publicada_de_menor_n():
    from exp import agrupamiento

    tabla = pd.DataFrame(
        {
            "region": ["R", "R", "S"],
            "comuna": ["a", "b", "c"],
            "n": [100, 60, 80],
            "graves": [10.0, 9.0, 8.0],
            "pct_grave": [10.0, 15.0, 10.0],
            "ic95_inferior": [5.0, 7.0, 5.0],
        }
    )
    n_region = pd.Series({"R": 169, "S": 80})  # a R le faltan 9; a S, 0
    salida = agrupamiento.suprimir_complemento(tabla, n_region)
    assert salida.loc[1, ["graves", "pct_grave", "ic95_inferior"]].isna().all()
    assert salida.loc[[0, 2], ["graves", "pct_grave"]].notna().all().all()
    assert tabla["graves"].notna().all(), "no modifica la tabla original"
