"""Pruebas de la configuración del paquete ``siniestros``."""

from pathlib import Path

import pandas as pd

from siniestros import config


def test_grupos_suman_23_y_existen_en_la_vista(ruta_procesada):
    """Los cuatro grupos cubren 23 predictores presentes en la vista."""
    vista = pd.read_csv(
        ruta_procesada("vista_clasificacion.csv"),
        encoding="utf-8-sig",
        nrows=0,
    )
    columnas = [
        columna for grupo in config.GRUPOS.values() for columna in grupo
    ]
    assert len(columnas) == 23
    assert len(set(columnas)) == 23
    assert set(columnas) <= set(vista.columns)
    assert set(columnas).isdisjoint(config.PROHIBIDAS)


def test_conjuntos_son_8():
    """Hay ocho conjuntos de predictores y cuatro incluyen el grupo parte."""
    assert len(config.CONJUNTOS) == 8
    assert set(config.CONJUNTOS) == {
        "base",
        "base+conductor",
        "base+osm",
        "base+conductor+osm",
        "base+parte",
        "base+conductor+parte",
        "base+osm+parte",
        "base+conductor+osm+parte",
    }
    con_parte = [nombre for nombre in config.CONJUNTOS if "parte" in nombre]
    assert len(con_parte) == 4
    assert config.CONJUNTOS["base+conductor"] == (
        config.GRUPOS["base"] + config.GRUPOS["conductor"]
    )


def test_rutas_apuntan_al_proyecto():
    """Las rutas de salida cuelgan de la carpeta ``proyecto/``."""
    assert config.RAIZ == Path(__file__).resolve().parent.parent
    assert config.PROCESADOS == config.RAIZ / "datos" / "procesados"
    assert config.RESULTADOS == config.RAIZ / "resultados"
