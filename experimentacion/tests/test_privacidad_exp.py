"""Privacidad de los resultados versionados de la experimentación.

Recorre **todos** los CSV de ``experimentacion/resultados/`` (tareas 1 a 7).
Las reglas vienen de la especificación (sección 3, anti-objetivo «publicar
datos individuales»):

1. ninguna columna con coordenadas por fila: ``lat``, ``lon``, ``x_utm_m``,
   ``y_utm_m`` (el centro de un hexágono publicado, ``lat_centro`` y
   ``lon_centro``, es un agregado y no entra en la regla);
2. si hay columna ``n``, toda fila publicada tiene ``n >= 2``;
3. si hay ``pct_grave``, es nulo donde ``n < 10``;
4. los graves y los intervalos de confianza también van nulos donde
   ``n < 10`` (con ``n`` y el porcentaje se despejaría el conteo de graves);
5. ningún archivo con ``hex_id`` lleva ``id_siniestro``, ni ``fecha`` u
   ``hora`` por fila.

``EXCEPCIONES`` lista, con su motivo, los archivos de tareas anteriores que
no cumplen una regla. Cada excepción es una decisión del controlador, no del
test: aquí solo se deja explícita.
"""

from pathlib import Path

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

# {nombre del archivo: {regla: motivo}}. Vacío si ningún CSV previo falla.
EXCEPCIONES: dict[str, dict[str, str]] = {}


def _archivos_csv() -> list[Path]:
    return sorted(RESULTADOS.rglob("*.csv"))


def _leer(ruta: Path) -> pd.DataFrame:
    return pd.read_csv(ruta, encoding="utf-8-sig", low_memory=False)


def _exceptuada(ruta: Path, regla: str) -> bool:
    return regla in EXCEPCIONES.get(ruta.name, {})


ARCHIVOS = _archivos_csv()


def test_hay_csv_de_resultados():
    assert ARCHIVOS, "no hay CSV en experimentacion/resultados/"


def test_e05_publica_sus_tablas():
    """La tarea 7 deja sus tablas ``e05_*.csv`` en la carpeta."""
    e05 = [ruta for ruta in ARCHIVOS if ruta.name.startswith("e05_")]
    assert len(e05) >= 8, f"faltan tablas e05: hay {len(e05)}"


@pytest.mark.parametrize("ruta", ARCHIVOS, ids=lambda r: r.name)
def test_resultados_privados(ruta: Path):
    tabla = _leer(ruta)
    columnas = set(tabla.columns)

    prohibidas = columnas & COLUMNAS_COORDENADAS
    if not _exceptuada(ruta, "coordenadas"):
        assert not prohibidas, f"{ruta.name}: coordenadas por fila {prohibidas}"

    if "hex_id" in columnas and not _exceptuada(ruta, "hex_por_fila"):
        por_fila = columnas & COLUMNAS_POR_FILA_CON_HEX
        assert not por_fila, f"{ruta.name}: hex_id con {por_fila}"

    if "n" not in columnas:
        return
    n = tabla["n"]
    if not _exceptuada(ruta, "n_minimo"):
        chicas = n.dropna() < MINIMO_FILA
        assert not chicas.any(), f"{ruta.name}: {int(chicas.sum())} filas con n < 2"

    if not _exceptuada(ruta, "nulos_si_n_chico"):
        chico = n < MINIMO_PORCENTAJE
        for columna in sorted(COLUMNAS_DE_GRAVES & columnas):
            con_valor = tabla.loc[chico, columna].notna()
            assert not con_valor.any(), (
                f"{ruta.name}: {columna} con valor en {int(con_valor.sum())} "
                f"filas con n < {MINIMO_PORCENTAJE}"
            )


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
    unido = e05.set_index("hex_id").join(e03[["n", "graves"]].add_suffix("_e03"))
    assert (unido["n"] == unido["n_e03"]).all()
    assert (unido["graves"] == unido["graves_e03"]).all()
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
