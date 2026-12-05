"""Pruebas de la aplicación Streamlit y de los datos que publica.

Cada página debe correr sin excepciones, los filtros vacíos deben avisar
con ``st.warning`` y ``app/datos_app/`` no puede llevar coordenadas por
siniestro ni hexágonos con menos de 2 siniestros.
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CARPETA_APP = RAIZ_PROYECTO / "app"
DATOS_APP = CARPETA_APP / "datos_app"

PAGINAS = [
    CARPETA_APP / "Inicio.py",
    CARPETA_APP / "pages" / "1_Exploracion.py",
    CARPETA_APP / "pages" / "2_Clasificacion.py",
    CARPETA_APP / "pages" / "3_Clustering.py",
    CARPETA_APP / "pages" / "4_Reglas.py",
    CARPETA_APP / "pages" / "5_Conclusiones.py",
    CARPETA_APP / "pages" / "6_Peligro_por_tipo_zona_horario.py",
    CARPETA_APP / "pages" / "7_Arica_y_el_pais.py",
]
PAGINAS_NUEVAS = PAGINAS[6:]

COLUMNAS_PROHIBIDAS = {"lat", "lon", "x_utm_m", "y_utm_m", "id_siniestro"}
TIEMPO_MAXIMO_S = 120
LIMITE_BYTES = 50 * 1024 * 1024


def _csv_publicados() -> list[Path]:
    return sorted(DATOS_APP.rglob("*.csv"))


def _correr(pagina: Path) -> AppTest:
    prueba = AppTest.from_file(str(pagina), default_timeout=TIEMPO_MAXIMO_S)
    prueba.run()
    return prueba


@pytest.mark.parametrize("pagina", PAGINAS, ids=[p.stem for p in PAGINAS])
def test_cada_pagina_corre_sin_excepciones(pagina):
    assert pagina.exists(), f"falta {pagina}"
    prueba = _correr(pagina)
    assert not prueba.exception, [e.value for e in prueba.exception]


def _textos(prueba: AppTest) -> str:
    """Todo el texto visible de una página (sin los gráficos)."""
    elementos = (
        list(prueba.title)
        + list(prueba.header)
        + list(prueba.subheader)
        + list(prueba.markdown)
        + list(prueba.caption)
        + list(prueba.info)
        + list(prueba.warning)
    )
    return " ".join(e.value for e in elementos)


@pytest.mark.parametrize(
    "pagina", PAGINAS_NUEVAS, ids=[p.stem for p in PAGINAS_NUEVAS]
)
def test_paginas_nuevas_hablan_de_siniestros_registrados_y_no_de_riesgo(pagina):
    texto = _textos(_correr(pagina)).lower()
    assert "siniestros registrados" in texto
    assert "riesgo" not in texto
    assert "probabilidad" not in texto
    assert "sesgo de registro" in texto


def test_pagina_tipo_zona_horario_avisa_que_la_senal_del_mapa_es_debil():
    prueba = _correr(PAGINAS[6])
    assert not prueba.exception
    assert any("señal es débil" in w.value for w in prueba.warning)


def test_mapa_de_la_pagina_6_dice_que_cuenta_solo_el_entrenamiento():
    texto = _textos(_correr(PAGINAS[6]))
    assert "solo los siniestros del entrenamiento (4.903 de los 6.129)" in texto
    assert "sobre todo azar" not in texto
    assert "ninguno de los dos" in texto  # hoy hay 2 calientes; sale del dato


@pytest.mark.parametrize("pagina", [PAGINAS[1], PAGINAS[3]], ids=["1", "3"])
def test_mapas_de_exploracion_y_clustering_avisan_que_el_pct_es_descriptivo(pagina):
    if str(CARPETA_APP) not in sys.path:
        sys.path.insert(0, str(CARPETA_APP))
    import comun

    assert comun.NOTA_PCT_HEXAGONO in _textos(_correr(pagina))


def test_navegacion_incluye_las_paginas_nuevas():
    texto = (CARPETA_APP / "Inicio.py").read_text(encoding="utf-8")
    for pagina in PAGINAS_NUEVAS:
        assert f"pages/{pagina.name}" in texto


def test_exploracion_sin_comunas_avisa_y_no_falla():
    prueba = _correr(PAGINAS[1])
    prueba.multiselect(key="filtro_comuna").set_value([]).run()
    assert not prueba.exception
    assert len(prueba.warning) > 0


def test_exploracion_combinacion_sin_casos_avisa_y_no_falla():
    """General Lagos no tiene atropellos en 2020-2024: quedan 0 filas."""
    siniestros = pd.read_csv(
        DATOS_APP / "exploracion" / "siniestros.csv", encoding="utf-8-sig"
    )
    combinacion = siniestros[
        (siniestros["comuna"] == "General Lagos")
        & (siniestros["tipo"] == "ATROPELLO")
    ]
    assert combinacion.empty

    prueba = _correr(PAGINAS[1])
    prueba.multiselect(key="filtro_comuna").set_value(["General Lagos"])
    prueba.multiselect(key="filtro_tipo").set_value(["ATROPELLO"])
    prueba.run()
    assert not prueba.exception
    assert len(prueba.warning) > 0


def test_reglas_filtro_sin_reglas_avisa_y_no_falla():
    """El máximo del deslizador de lift supera el lift de todas las reglas."""
    prueba = _correr(PAGINAS[4])
    deslizador = prueba.slider(key="filtro_lift")
    deslizador.set_value(deslizador.max).run()
    assert not prueba.exception
    assert len(prueba.warning) > 0


def test_datos_app_existe_y_tiene_csv():
    assert DATOS_APP.is_dir()
    assert len(_csv_publicados()) >= 10


def test_ningun_csv_publicado_tiene_coordenadas_ni_identificadores():
    for archivo in _csv_publicados():
        columnas = set(
            pd.read_csv(archivo, encoding="utf-8-sig", nrows=0).columns
        )
        prohibidas = columnas & COLUMNAS_PROHIBIDAS
        assert not prohibidas, f"{archivo.name}: {sorted(prohibidas)}"


def test_hexagonos_publicados_tienen_al_menos_dos_siniestros():
    archivos_hex = 0
    for archivo in _csv_publicados():
        tabla = pd.read_csv(archivo, encoding="utf-8-sig")
        if "hex_id" not in tabla.columns:
            continue
        archivos_hex += 1
        assert (tabla["n"] >= 2).all(), archivo.name
        if "pct_grave" in tabla.columns:
            pocos = tabla["n"] < 10
            assert tabla.loc[pocos, "pct_grave"].isna().all(), archivo.name
    assert archivos_hex >= 2


def test_hexagonos_de_exploracion_tienen_un_solo_periodo():
    """Con períodos que se solapan se podrían reconstruir celdas con n = 1."""
    hexagonos = pd.read_csv(
        DATOS_APP / "exploracion" / "hexagonos.csv", encoding="utf-8-sig"
    )
    periodos = hexagonos[["anio_desde", "anio_hasta"]].drop_duplicates()
    assert len(periodos) == 1
    assert periodos.iloc[0].tolist() == [2020, 2024]
    assert hexagonos["hex_id"].is_unique


def test_wilson_de_la_app_coincide_con_la_del_paquete():
    """La app repite ``wilson`` para no instalar scikit-learn en la nube."""
    import sys

    if str(CARPETA_APP) not in sys.path:
        sys.path.insert(0, str(CARPETA_APP))
    import comun

    from siniestros.evaluacion import wilson

    for exitos, n in [(0, 10), (1, 2), (721, 6129), (54, 123), (10, 10)]:
        assert comun.wilson(exitos, n) == pytest.approx(wilson(exitos, n))


def test_datos_app_pesa_menos_de_50_mb_y_no_trae_el_modelo():
    archivos = [a for a in DATOS_APP.rglob("*") if a.is_file()]
    assert sum(a.stat().st_size for a in archivos) <= LIMITE_BYTES
    assert not [a for a in archivos if a.suffix == ".joblib"]


def test_umbral_publicado_es_json_valido():
    umbral = json.loads(
        (DATOS_APP / "clasificacion" / "umbral.json").read_text(
            encoding="utf-8"
        )
    )
    assert 0 < umbral["umbral"] < 1


def test_requirements_de_la_app_son_minimos_y_con_las_versiones_de_la_raiz():
    def leer(ruta: Path) -> dict[str, str]:
        versiones = {}
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            linea = linea.split("#")[0].strip()
            coincidencia = re.fullmatch(r"([A-Za-z0-9_.\-]+)==(\S+)", linea)
            if coincidencia:
                versiones[coincidencia.group(1).lower()] = coincidencia.group(2)
        return versiones

    app = leer(CARPETA_APP / "requirements.txt")
    raiz = leer(RAIZ_PROYECTO / "requirements.txt")
    permitidas = {"streamlit", "pandas", "numpy", "plotly", "pydeck"}
    assert {"streamlit", "pandas", "numpy", "plotly"} <= set(app)
    assert set(app) <= permitidas
    for paquete, version in app.items():
        assert raiz[paquete] == version, paquete
