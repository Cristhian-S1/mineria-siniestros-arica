"""Pruebas de la aplicación Streamlit y de los datos que publica.

Cada página debe correr sin excepciones y sin jerga técnica, y
``app/datos_app/`` no puede llevar coordenadas por siniestro ni hexágonos con
menos de 2 siniestros. Ninguna página muestra emojis de color. La única
advertencia (``st.warning``) es la de la página 4 sin reglas.
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest
from google.protobuf import text_format
from streamlit.testing.v1 import AppTest

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CARPETA_APP = RAIZ_PROYECTO / "app"
DATOS_APP = CARPETA_APP / "datos_app"

PAGINAS = [
    CARPETA_APP / "Inicio.py",
    CARPETA_APP / "pages" / "1_Tipos.py",
    CARPETA_APP / "pages" / "2_Cuando.py",
    CARPETA_APP / "pages" / "3_Donde.py",
    CARPETA_APP / "pages" / "4_Combinaciones.py",
    CARPETA_APP / "pages" / "5_Anticipar.py",
    CARPETA_APP / "pages" / "6_Arica_y_Chile.py",
]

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


def _comun():
    if str(CARPETA_APP) not in sys.path:
        sys.path.insert(0, str(CARPETA_APP))
    import comun

    return comun


def _hojas(nodo):
    for hijo in nodo.children.values():
        if hasattr(hijo, "children"):
            yield from _hojas(hijo)
        else:
            yield hijo


def _texto_renderizado(prueba: AppTest) -> str:
    """Todo lo que la página muestra: textos, cifras, enlaces y gráficos."""
    return "\n".join(
        text_format.MessageToString(hoja.proto, as_utf8=True)
        for hoja in [*_hojas(prueba.main), *_hojas(prueba.sidebar)]
    )


# Jerga que un vecino no debe ver en ninguna página.
TERMINOS_PROHIBIDOS = [
    r"pr-auc", r"\broc\b", r"\bf1\b", r"recall", r"precisi[oó]n", r"brier",
    r"\blift\b", r"soporte", r"confianza", r"silueta", r"gi\*", r"\bk\b",
    r"k-?means", r"dbscan", r"random forest", r"regresi[oó]n log[ií]stica",
    r"fp-?growth", r"gradient", r"\bhgb\b", r"[aá]rbol de decisi[oó]n",
    r"validaci[oó]n cruzada", r"entrenamiento", r"conjunto de prueba",
    r"datos de prueba", r"\brq[123]\b", r"miner[ií]a de datos",
]  # fmt: skip


@pytest.mark.parametrize("pagina", PAGINAS, ids=[p.stem for p in PAGINAS])
def test_ninguna_pagina_muestra_jerga_tecnica(pagina):
    texto = _texto_renderizado(_correr(pagina)).lower()
    assert len(texto) > 200, "no se pudo leer el texto de la página"
    encontrados = [t for t in TERMINOS_PROHIBIDOS if re.search(t, texto)]
    assert not encontrados, encontrados


# Pictográficos y símbolos que se dibujan como emoji de color, más el
# selector de variación que los fuerza. Los íconos Material son monocromos.
EMOJI_DE_COLOR = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")


@pytest.mark.parametrize("pagina", PAGINAS, ids=[p.stem for p in PAGINAS])
def test_ninguna_pagina_muestra_emojis_de_color(pagina):
    texto = _texto_renderizado(_correr(pagina))
    assert len(texto) > 200, "no se pudo leer el texto de la página"
    assert not EMOJI_DE_COLOR.findall(texto)


def test_el_codigo_de_la_app_no_trae_emojis_de_color():
    """Cubre lo que AppTest no dibuja: ícono de pestaña y de la navegación."""
    for archivo in CARPETA_APP.rglob("*.py"):
        encontrados = EMOJI_DE_COLOR.findall(archivo.read_text(encoding="utf-8"))
        assert not encontrados, f"{archivo.name}: {encontrados}"


def test_la_deteccion_de_emojis_de_color_funciona():
    assert EMOJI_DE_COLOR.search("⚠️ Graves")
    assert EMOJI_DE_COLOR.search("🚗")
    assert not EMOJI_DE_COLOR.search(":material/warning: Graves © · →")


def test_la_navegacion_enlaza_todas_las_paginas():
    texto = (CARPETA_APP / "Inicio.py").read_text(encoding="utf-8")
    for pagina in PAGINAS[1:]:
        assert f"pages/{pagina.name}" in texto
    assert len(list((CARPETA_APP / "pages").glob("*.py"))) == len(PAGINAS) - 1


def test_ninguna_pagina_carga_la_tabla_por_siniestro():
    for pagina in [*PAGINAS, CARPETA_APP / "comun.py"]:
        assert "siniestros.csv" not in pagina.read_text(encoding="utf-8")


def test_el_mapa_no_pinta_el_pct_de_graves_por_hexagono():
    import inspect

    assert "pct_grave" not in inspect.getsource(_comun().mapa_hexagonos)


def test_grupos_con_menos_de_10_siniestros_dicen_muy_pocos_casos():
    tabla = pd.DataFrame({"tipo": ["A", "B"], "n": [5, 500], "pct_grave": [60.0, 12.0]})
    figura = _comun().barras_graves(tabla, "tipo")
    assert figura.data[0].text == ("muy pocos casos", "12 de cada 100")
    assert figura.data[0].x[0] is None


def _hexagonos_del_mapa(prueba: AppTest) -> list[int]:
    """Cantidad de hexágonos que dibuja cada capa del mapa de la página."""
    figura = json.loads(prueba.get("plotly_chart")[0].proto.spec)
    return [len(capa["locations"]) for capa in figura["data"]]


def _filas(archivo: str) -> int:
    ruta = DATOS_APP / "exploracion" / archivo
    return len(pd.read_csv(ruta, encoding="utf-8-sig"))


def test_pagina_donde_cambia_de_vista_sin_fallar():
    prueba = _correr(PAGINAS[3])
    prueba.radio(key="vista_mapa").set_value("Toda la región").run()
    assert not prueba.exception


def test_selector_de_mapa_empieza_en_cuantos_siniestros_de_250_m():
    prueba = _correr(PAGINAS[3])
    selector = prueba.radio(key="tipo_mapa")
    assert selector.options == ["Cuántos siniestros", "Más detalle", "Zonas que destacan"]
    assert selector.value == "Cuántos siniestros"
    assert _hexagonos_del_mapa(prueba) == [_filas("hexagonos.csv")]


def test_selector_de_mapa_cambia_de_tipo_y_de_vista_sin_fallar():
    prueba = _correr(PAGINAS[3])
    for vista in ("Ciudad de Arica", "Toda la región"):
        for tipo in ("Más detalle", "Zonas que destacan", "Cuántos siniestros"):
            prueba.radio(key="vista_mapa").set_value(vista).run()
            prueba.radio(key="tipo_mapa").set_value(tipo).run()
            assert not prueba.exception, (vista, tipo)


def test_mapa_de_mas_detalle_usa_los_hexagonos_de_100_m():
    prueba = _correr(PAGINAS[3])
    prueba.radio(key="tipo_mapa").set_value("Más detalle").run()
    assert _hexagonos_del_mapa(prueba) == [_filas("hexagonos_100m.csv")]
    texto = _texto_renderizado(prueba)
    assert "100 m de lado" in texto
    assert "sigue sin mostrar ubicaciones exactas" in texto


def test_mapa_de_zonas_que_destacan_pinta_250_m_en_gris_y_3_zonas_en_rojo():
    prueba = _correr(PAGINAS[3])
    prueba.radio(key="tipo_mapa").set_value("Zonas que destacan").run()
    assert _hexagonos_del_mapa(prueba) == [_filas("hexagonos.csv"), 3]


def test_el_mapa_no_pinta_el_pct_de_graves_en_ninguna_resolucion():
    """La escala del mapa de cantidad lleva n, nunca el % de graves."""
    comun = _comun()
    for archivo, lado in (("hexagonos.csv", 250), ("hexagonos_100m.csv", 100)):
        tabla = pd.read_csv(
            DATOS_APP / "exploracion" / archivo, encoding="utf-8-sig"
        )
        figura = comun.mapa_hexagonos(tabla, "Ciudad de Arica", lado)
        assert list(figura.data[0].z) == list(tabla["n"]), archivo


def test_pagina_anticipar_usa_la_captura_publicada():
    captura = pd.read_csv(
        DATOS_APP / "clasificacion" / "captura_prueba.csv", encoding="utf-8-sig"
    )
    assert set(captura["id"]) == {"R2_C24"}
    fila = captura[captura["fraccion_revisada"] == 0.2].iloc[0]
    assert (fila["graves_totales"], fila["pct_graves_capturados"]) == (144, 62.5)
    texto = _texto_renderizado(_correr(PAGINAS[5]))
    assert "90 de las 144" in texto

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


HEXAGONOS_EXPLORACION = ["hexagonos.csv", "hexagonos_100m.csv"]


@pytest.mark.parametrize("archivo", HEXAGONOS_EXPLORACION)
def test_hexagonos_de_exploracion_cumplen_las_reglas_de_privacidad(archivo):
    """Un solo período (con períodos solapados se reconstruyen celdas con
    n = 1), hex_id único, n >= 2, % vacío con n < 10 (solo el de 250 m; el de
    100 m no publica % ni graves) y sin coordenadas."""
    hexagonos = pd.read_csv(
        DATOS_APP / "exploracion" / archivo, encoding="utf-8-sig"
    )
    periodos = hexagonos[["anio_desde", "anio_hasta"]].drop_duplicates()
    assert len(periodos) == 1
    assert periodos.iloc[0].tolist() == [2020, 2024]
    assert hexagonos["hex_id"].is_unique
    assert (hexagonos["n"] >= 2).all()
    if archivo == "hexagonos_100m.csv":
        assert not {"pct_grave", "graves"} & set(hexagonos.columns)
    else:
        assert hexagonos.loc[hexagonos["n"] < 10, "pct_grave"].isna().all()
    assert not set(hexagonos.columns) & COLUMNAS_PROHIBIDAS


def test_hexagonos_de_100_m_son_mas_chicos_que_los_de_250_m():
    fino, grueso = (
        pd.read_csv(DATOS_APP / "exploracion" / a, encoding="utf-8-sig")
        for a in ("hexagonos_100m.csv", "hexagonos.csv")
    )
    assert len(fino) > len(grueso)
    assert fino["n"].max() < grueso["n"].max()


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


def test_la_descomposicion_respalda_el_texto_de_arica_y_chile():
    """«Cerca de la mitad» (tipo) y «casi toda es de gravedad» (tipo × zona)."""
    tabla = pd.read_csv(
        DATOS_APP / "nacional" / "e05_descomposicion.csv", encoding="utf-8-sig"
    ).set_index("nivel")
    por_tipo, por_tipo_zona = tabla.loc["tipo"], tabla.loc["tipo × zona"]
    assert 0.4 < por_tipo["efecto_mezcla_pp"] / por_tipo["diferencia_pp"] < 0.6
    assert por_tipo_zona["efecto_gravedad_pp"] / por_tipo_zona["diferencia_pp"] > 0.8
