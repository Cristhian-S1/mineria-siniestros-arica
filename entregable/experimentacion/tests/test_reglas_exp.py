"""Pruebas de las reglas de asociación de la experimentación (tarea 6).

Las tres primeras son las del plan: formato de las transacciones nacionales,
reglas como clasificador y ausencia de ítems prohibidos. Las siguientes
comprueban que la minería rápida de ``exp.reglas_exp`` reproduce las funciones
de ``siniestros.reglas`` y cubren los candados sobre los archivos generados:
orden de celdas de e04, secciones previas de ``finalistas.json`` intactas,
finalistas de reglas válidos y privacidad de los CSV publicados.
"""

import hashlib
import json

import numpy as np
import pandas as pd
import pytest

from exp import reglas_exp as rx
from exp.protocolo import CARPETA_EXPERIMENTACION
from exp.ronda2 import posiciones_finalistas_y_prueba
from siniestros import reglas
from siniestros.config import PROCESADOS, PROHIBIDAS

CARPETA_RESULTADOS = CARPETA_EXPERIMENTACION / "resultados"
RUTA_NOTEBOOK = CARPETA_EXPERIMENTACION / "notebooks" / "e04_reglas.ipynb"
RUTA_FINALISTAS = CARPETA_RESULTADOS / "finalistas.json"
RUTA_TRANSACCIONES = PROCESADOS / "transacciones_reglas.csv"
RUTA_BASE = CARPETA_EXPERIMENTACION / "datos" / "base_nacional.csv"

# Huellas (sha256 de json.dumps con sort_keys) de las secciones que dejaron las
# tareas 4 y 5. La tarea 6 solo agrega la sección «reglas».
HUELLAS_PREVIAS = {
    "clasificacion": (
        "f6760d2c97fc0dbfa32dd801f1e778ce4cfdafcaf8811347e8dc7a93e0d88e50"
    ),
    "clustering": "4a7d2252646af7a51b40e1cf2b1ed6b72eb2c00a20b43bf89afebaa68e3909e6",
}
# Columnas de víctimas de siniestros y de personas, y conteos de personas.
VICTIMAS = {
    "fallecidos",
    "graves",
    "menos_grav",
    "menos_graves",
    "leves",
    "total_lesi",
    "lesionados_total",
    "siniestro",
    "pres_falle",
    "pasajeros",
    "personas",
    "n_personas",
    "n_pasajeros",
}
COLUMNAS_COORDENADAS = {"lat", "lon", "x_utm_m", "y_utm_m", "latitud", "longitud"}


def _base_sintetica(n: int = 400, semilla: int = 0) -> pd.DataFrame:
    """Base con las columnas que usa ``transacciones_nacionales``."""
    generador = np.random.default_rng(semilla)

    def elegir(valores):
        return generador.choice(valores, n)

    return pd.DataFrame(
        {
            "hora": generador.integers(0, 24, n),
            "dia_semana": elegir(["Lunes", "Sábado", "Domingo"]),
            "zona": elegir(["URBANA", "RURAL"]),
            "tipo_grupo": elegir(["COLISION", "ATROPELLO", "OTRO TIPO"]),
            "causa_grupo": elegir(["IMPRUDENCIA DEL PEATON", "OTRAS CAUSAS"]),
            "ubicacion_grupo": elegir(["TRAMO DE VIA RECTA", "ROTONDA"]),
            "edad_conductor": generador.integers(15, 90, n).astype(float),
            "edad_desconocida": generador.integers(0, 2, n),
            "sexo_conductor": elegir(["MASCULINO", "FEMENINO", "desconocido"]),
            "vehiculo_grupo": elegir(["liviano", "pesado", "dos_ruedas"]),
            "simetria_vehicular": elegir(["un_conductor", "multiple_livianos"]),
            "motocicleta": generador.integers(0, 2, n),
            "bicicleta": generador.integers(0, 2, n),
            "tipo_detalle": elegir(["COLISION LATERAL", "CHOQUE FRONTAL"]),
            "n_vehiculos": generador.integers(0, 5, n),
            "servicio_grupo": elegir(["particular", "carga"]),
            "hay_pesado": generador.integers(0, 2, n),
            "hay_bus": generador.integers(0, 2, n),
            "hay_moto": generador.integers(0, 2, n),
            "hay_bici": generador.integers(0, 2, n),
            "grave": generador.integers(0, 2, n),
            "fallecidos": generador.integers(0, 2, n),
            "lat": generador.uniform(-19, -18, n),
        }
    )


# --- Pruebas del plan --------------------------------------------------------


def test_transacciones_nacionales_formato():
    """Para las filas de Arica, los ítems comunes coinciden en al menos el 99 %."""
    if not RUTA_BASE.exists() or not RUTA_TRANSACCIONES.exists():
        pytest.skip("faltan base_nacional.csv o transacciones_reglas.csv")
    columnas = ["anio", "id_siniestro", "region"] + rx.COLUMNAS_BASE_ITEMS
    base = pd.read_csv(RUTA_BASE, usecols=columnas, encoding="utf-8-sig")
    base = base[base["region"] == rx.REGION_ARICA].reset_index(drop=True)
    nacionales = rx.transacciones_nacionales(base, rx.ATRIBUTOS_NACIONALES)
    propias = pd.Series(nacionales.to_numpy(), index=base["id_siniestro"])

    arica = pd.read_csv(RUTA_TRANSACCIONES, encoding="utf-8-sig")
    arica = arica.set_index("id_siniestro")["items"]
    comunes = set(rx.ATRIBUTOS_NACIONALES)

    def solo_comunes(texto: str) -> frozenset:
        return frozenset(
            item for item in texto.split(";") if item.split("=")[0] in comunes
        )

    ids = arica.index.intersection(propias.index)
    assert len(ids) == len(arica)
    iguales = [solo_comunes(arica[i]) == solo_comunes(propias[i]) for i in ids]
    assert np.mean(iguales) >= 0.99


def test_reglas_como_clasificador():
    """Cumple una regla de confianza 0,6: recibe 0,6; ninguna: la tasa base."""
    reglas_tabla = pd.DataFrame(
        {
            "antecedente": ["tipo=ATROPELLO + zona=RURAL", "franja=noche"],
            "confianza": [0.6, 0.3],
        }
    )
    items = pd.Series(
        [
            "tipo=ATROPELLO;zona=RURAL;franja=tarde",
            "tipo=COLISION;zona=URBANA;franja=tarde",
            "tipo=ATROPELLO;zona=RURAL;franja=noche",
            "tipo=ATROPELLO;zona=URBANA;franja=noche",
        ]
    )
    puntaje = rx.reglas_como_clasificador(reglas_tabla, items, tasa_base=0.12)
    np.testing.assert_allclose(puntaje, [0.6, 0.12, 0.6, 0.3])


def test_reglas_como_clasificador_usa_el_maximo_aunque_baje_de_la_base():
    """Si la única regla que cumple tiene confianza bajo la base, usa esa."""
    reglas_tabla = pd.DataFrame({"antecedente": ["tipo=COLISION"], "confianza": [0.05]})
    puntaje = rx.reglas_como_clasificador(
        reglas_tabla, pd.Series(["tipo=COLISION", "tipo=CHOQUE"]), tasa_base=0.12
    )
    np.testing.assert_allclose(puntaje, [0.05, 0.12])


def test_sin_items_prohibidos():
    """Ningún ítem empieza por un nombre de PROHIBIDAS ni de víctimas."""
    prohibidos = {p.lower() for p in PROHIBIDAS} | VICTIMAS
    todos = sorted(set(rx.ATRIBUTOS_TODOS))
    items = rx.transacciones_nacionales(_base_sintetica(), todos)
    vistos = {item for texto in items for item in texto.split(";") if item}
    assert vistos, "no se generó ningún ítem"
    for item in vistos:
        assert not item.lower().startswith(tuple(prohibidos)), item
    for atributo in todos:
        assert not atributo.lower().startswith(tuple(prohibidos)), atributo


def test_transacciones_arica_sin_prohibidos():
    """Las transacciones de Arica que usa e04 no traen el objetivo como ítem."""
    if not RUTA_BASE.exists() or not RUTA_TRANSACCIONES.exists():
        pytest.skip("faltan base_nacional.csv o transacciones_reglas.csv")
    arica = rx.cargar_arica()
    prohibidos = {p.lower() for p in PROHIBIDAS} | VICTIMAS
    for columna in ["items_actuales", "items_composicion"]:
        vistos = {i for texto in arica[columna] for i in texto.split(";") if i}
        assert not any(i.lower().startswith(tuple(prohibidos)) for i in vistos)
    assert (arica["particion"] == "entrenamiento").all()


# --- La minería rápida reproduce siniestros.reglas -----------------------------


def _transacciones_sinteticas(n: int = 600, semilla: int = 1) -> pd.Series:
    base = _base_sintetica(n, semilla)
    items = rx.transacciones_nacionales(
        base, ["franja", "zona", "tipo", "sexo", "vehiculo", "motocicleta"]
    )
    # Gravedad asociada a atropello de noche para que haya reglas.
    riesgo = 0.08 + 0.35 * items.str.contains("tipo=ATROPELLO") + 0.2 * items.str.contains(
        "franja=noche"
    )
    grave = np.random.default_rng(semilla).uniform(size=n) < riesgo
    return items, pd.Series(grave)


def test_minar_hacia_grave_igual_a_mlxtend():
    """Mismas reglas antecedente -> grave=1 que FP-Growth + hacia_grave."""
    items, grave = _transacciones_sinteticas()
    con_objetivo = items + ";grave=" + grave.astype(int).astype(str)
    matriz_completa = reglas.a_matriz(con_objetivo)
    _, candidatas = reglas.minar_reglas(matriz_completa, 0.02, 4, 0.0)
    esperadas = reglas.hacia_grave(candidatas, min_conf=0.0, min_lift=0.0)
    esperadas = {
        reglas.texto_antecedente(a): c
        for a, c in zip(esperadas["antecedents"], esperadas["confidence"])
    }

    matriz = rx.MatrizItems.desde_items(items)
    propias = rx.minar_hacia_grave(matriz, grave.to_numpy(), 12, 3)
    propias = propias[~propias["items"].apply(rx.solo_desconocidos)]
    obtenidas = dict(zip(propias["antecedente"], propias["confianza"]))
    assert set(obtenidas) == set(esperadas)
    for antecedente, confianza in esperadas.items():
        assert obtenidas[antecedente] == pytest.approx(confianza)


def test_sin_redundancia_rapida_igual():
    items, grave = _transacciones_sinteticas()
    matriz = rx.MatrizItems.desde_items(items)
    minadas = rx.minar_hacia_grave(matriz, grave.to_numpy(), 5, 3)
    tabla = minadas.assign(antecedents=minadas["items"].apply(frozenset))
    esperadas = set(reglas.sin_redundancia(tabla)["antecedente"])
    assert set(rx.sin_redundancia_rapida(minadas)["antecedente"]) == esperadas


def test_fisher_por_conteos_igual():
    items, grave = _transacciones_sinteticas()
    matriz = rx.MatrizItems.desde_items(items)
    minadas = rx.minar_hacia_grave(matriz, grave.to_numpy(), 5, 2).head(40)
    densa = pd.DataFrame(matriz.densa, columns=matriz.nombres)
    esperado = reglas.fisher_bh(densa, grave, list(minadas["items"]))
    obtenido = rx.fisher_bh_conteos(
        minadas["n_antecedente"], minadas["n_graves"], len(grave), int(grave.sum())
    )
    np.testing.assert_allclose(obtenido["p_fisher"], esperado["p_fisher"], rtol=1e-6)
    np.testing.assert_allclose(obtenido["q_bh"], esperado["q_bh"], rtol=1e-6)


def test_diversificar_igual():
    items, grave = _transacciones_sinteticas()
    matriz = rx.MatrizItems.desde_items(items)
    minadas = rx.minar_hacia_grave(matriz, grave.to_numpy(), 5, 2)
    antecedentes = list(minadas.sort_values("lift", ascending=False)["items"])
    densa = pd.DataFrame(matriz.densa, columns=matriz.nombres)
    esperado = reglas.diversificar(densa, antecedentes, 0.5, 10)
    assert rx.diversificar_bits(matriz, antecedentes, 0.5, 10) == esperado


def test_seleccion_completa_conserva_pasos():
    """La selección deja reglas con n >= mínimo, lift >= mínimo y q < máximo."""
    items, grave = _transacciones_sinteticas(1500, 4)
    anios = pd.Series(np.random.default_rng(4).integers(2020, 2025, 1500))
    matriz = rx.MatrizItems.desde_items(items)
    config = {**rx.CONFIG_REFERENCIA, "min_n_antecedente": 30, "min_anios": 0}
    resultado = rx.seleccionar_reglas(matriz, grave.to_numpy(), anios.to_numpy(), config)
    finales = resultado["finales"]
    assert len(finales) <= config["max_reglas"]
    assert (finales["n_antecedente"] >= 30).all()
    assert (finales["lift"] >= config["min_lift"]).all()
    assert (finales["q_bh"] < config["q_max"]).all()
    assert list(resultado["pasos"].values()) == sorted(
        resultado["pasos"].values(), reverse=True
    )


# --- Privacidad y contraste ---------------------------------------------------


def test_publicables_bloquea_diferencias_chicas():
    """Una regla anidada en otra con diferencia de 1 a 9 casos no se publica."""
    base = np.zeros(100, bool)
    padre = base.copy()
    padre[:40] = True
    hija_chica = base.copy()
    hija_chica[:35] = True  # diferencia 5: delata los graves de 5 siniestros
    hija_ok = base.copy()
    hija_ok[:20] = True  # diferencia 20
    diminuta = base.copy()
    diminuta[:5] = True  # n < 10
    publicar = rx.filtrar_publicables([padre, hija_chica, hija_ok, diminuta])
    assert list(publicar) == [True, False, True, False]
    # Una regla ya publicada antes también cuenta.
    publicar = rx.filtrar_publicables([hija_chica], previas=[padre])
    assert list(publicar) == [False]


def test_contraste_arica_pais():
    arica = pd.DataFrame(
        {"antecedente": ["a=1"], "n_antecedente": [100], "n_graves": [40]}
    )
    arica.attrs.update(n_total=1000, tasa_base=0.1)
    pais = pd.DataFrame(
        {"antecedente": ["a=1"], "n_antecedente": [10_000], "n_graves": [2_000]}
    )
    pais.attrs.update(n_total=100_000, tasa_base=0.1)
    tabla = rx.contraste_arica_pais(arica, pais)
    fila = tabla.iloc[0]
    assert fila["lift_arica"] == pytest.approx(4.0)
    assert fila["lift_pais"] == pytest.approx(2.0)
    assert fila["razon_lift"] == pytest.approx(2.0)
    assert fila["ic_razon_inf"] < 2.0 < fila["ic_razon_sup"]


def test_texto_ciudadano():
    texto = rx.texto_ciudadano(
        ("franja=noche", "motocicleta=1", "zona=RURAL"), 42, 100, 0.12, 4, 5
    )
    assert texto.startswith("De noche, con motocicleta, en zona rural →")
    assert "42 % graves" in texto
    assert "IC 95 %" in texto
    assert "3,5 veces la tasa base" in texto
    assert "4 de 5 años" in texto


# --- Candados sobre los archivos generados ----------------------------------


def test_e04_finalistas_antes_que_prueba():
    """La celda que escribe finalistas.json va antes de abrir la prueba."""
    if not RUTA_NOTEBOOK.exists():
        pytest.skip("falta e04: ejecuta las reglas")
    escribe, abre = posiciones_finalistas_y_prueba(RUTA_NOTEBOOK)
    assert escribe is not None, "ninguna celda escribe finalistas.json"
    assert abre is not None, "ninguna celda llama a abrir_prueba"
    assert escribe < abre


def _secciones():
    if not RUTA_FINALISTAS.exists():
        pytest.skip("falta finalistas.json")
    return json.loads(RUTA_FINALISTAS.read_text(encoding="utf-8"))


def test_secciones_previas_congeladas():
    """Clasificación y clustering siguen idénticas a las de las tareas 4 y 5."""
    secciones = _secciones()
    for nombre, huella_esperada in HUELLAS_PREVIAS.items():
        texto = json.dumps(secciones[nombre], sort_keys=True, ensure_ascii=False)
        huella = hashlib.sha256(texto.encode("utf-8")).hexdigest()
        assert huella == huella_esperada, nombre


def test_finalistas_reglas_validos():
    """Dos conjuntos de filtros o menos, con reglas y métricas de entrenamiento."""
    secciones = _secciones()
    if "reglas" not in secciones:
        pytest.skip("finalistas.json sin sección de reglas")
    finalistas = secciones["reglas"]
    assert 1 <= len(finalistas) <= 2
    for finalista in finalistas:
        assert {"id", "origen", "datos", "items", "filtros", "reglas"} <= set(finalista)
        assert {"n_reglas", "lift_mediano", "conf_mediana", "pr_auc_cv"} <= set(
            finalista["entrenamiento"]
        )
        assert 1 <= len(finalista["reglas"]) == finalista["entrenamiento"]["n_reglas"]
        for regla in finalista["reglas"]:
            assert regla["n_antecedente"] >= 10
            assert "grave" not in regla["antecedente"]
    ids = [f["id"] for f in finalistas]
    assert len(ids) == len(set(ids))


def _tablas_e04():
    rutas = sorted(CARPETA_RESULTADOS.glob("e04_*.csv"))
    if not rutas:
        pytest.skip("faltan las tablas e04")
    return {ruta.name: pd.read_csv(ruta, encoding="utf-8-sig") for ruta in rutas}


def test_e04_sin_coordenadas_ni_lugar_exacto():
    """Sin columnas de coordenadas ni ítems de comuna, región o lugar exacto."""
    lugares = ("comuna=", "region=", "lat", "lon", "hex", "calle", "direccion")
    for nombre, tabla in _tablas_e04().items():
        assert not {c.lower() for c in tabla.columns} & COLUMNAS_COORDENADAS, nombre
        assert "id_siniestro" not in tabla.columns, nombre
        if "antecedente" in tabla.columns:
            for antecedente in tabla["antecedente"].dropna():
                for item in str(antecedente).split(" + "):
                    assert not item.lower().startswith(lugares), (nombre, item)
                    assert not item.startswith("grave"), (nombre, item)


def test_e04_soporte_minimo_publicado():
    """Toda métrica de una regla o subgrupo publicada tiene n >= 10 en su ámbito."""
    for nombre, tabla in _tablas_e04().items():
        for columna_n, dependientes in rx.COLUMNAS_PRIVADAS.items():
            if columna_n not in tabla.columns:
                continue
            presentes = [c for c in dependientes if c in tabla.columns]
            con_valor = tabla[presentes].notna().any(axis=1) if presentes else None
            n = tabla[columna_n]
            assert (n.dropna() >= 10).all(), (nombre, columna_n)
            if con_valor is not None:
                assert n[con_valor].notna().all(), (nombre, columna_n)


def test_e04_sin_diferencias_chicas_en_arica():
    """Ningún par de reglas publicadas anidadas difiere en 1 a 9 siniestros."""
    if not RUTA_BASE.exists() or not RUTA_TRANSACCIONES.exists():
        pytest.skip("faltan base_nacional.csv o transacciones_reglas.csv")
    tablas = _tablas_e04()
    publicadas = rx.reglas_publicadas(tablas)
    if publicadas.empty:
        pytest.skip("no hay reglas publicadas de Arica")
    pares = rx.pares_con_diferencia_chica(publicadas)
    assert not pares, pares[:5]


# --- Aclaraciones de la corrección 1 de la tarea 6 -----------------------------


def test_finalistas_pr_auc_sin_privacidad_repite_pr_auc_cv():
    """Hecho congelado: la clave repite pr_auc_cv y no es un valor sin privacidad.

    ``finalistas.json`` no se edita después de abrir la prueba. Los valores
    correctos sin privacidad están en ``e04_ronda2.csv``. Esta prueba fija ambos
    hechos para que la clave no se lea como un dato.
    """
    secciones = _secciones()
    if "reglas" not in secciones:
        pytest.skip("finalistas.json sin sección de reglas")
    ruta = CARPETA_RESULTADOS / "e04_ronda2.csv"
    if not ruta.exists():
        pytest.skip("falta e04_ronda2.csv")
    ronda2 = pd.read_csv(ruta, encoding="utf-8-sig").set_index("variante")
    esperados = {"F1_R03": 0.2744, "F2_R07": 0.2720}
    for finalista in secciones["reglas"]:
        entrenamiento = finalista["entrenamiento"]
        assert entrenamiento["pr_auc_cv_sin_privacidad"] == entrenamiento["pr_auc_cv"]
        correcto = ronda2.loc[finalista["variante"], "pr_auc_cv_sin_privacidad"]
        assert correcto == pytest.approx(esperados[finalista["id"]], abs=5e-5)
        assert correcto != pytest.approx(entrenamiento["pr_auc_cv"], abs=5e-5)


def test_e04_ronda2_vs_ronda1_y_comprobaciones():
    """Cierre de la spec 5.2 y comprobaciones de entrenamiento (sin prueba)."""
    rutas = [
        CARPETA_RESULTADOS / "e04_ronda2_vs_ronda1.csv",
        CARPETA_RESULTADOS / "e04_comprobaciones.csv",
    ]
    if not all(ruta.exists() for ruta in rutas):
        pytest.skip("faltan las tablas del cierre de la ronda 2")
    cierre = pd.read_csv(rutas[0], encoding="utf-8-sig")
    assert set(cierre["origen"]) == {"R03", "R07"}
    assert (cierre["ic_inf"] <= cierre["diferencia"]).all()
    assert (cierre["diferencia"] <= cierre["ic_sup"]).all()
    finalistas = cierre[cierre["comparacion"].str.startswith("finalista")]
    por_origen = finalistas.set_index("origen")["mejora_clara"]
    assert not bool(por_origen["R03"])  # con privacidad R03 empeora
    assert bool(por_origen["R07"])
    hechos = pd.read_csv(rutas[1], encoding="utf-8-sig").set_index("comprobacion")["valor"]
    assert hechos["R08: con ítem de moto o dos ruedas"] == 8
    # Un solo caso de simetría con vulnerable: urbano y rural suman el total.
    total = hechos["Entrenamiento: simetria=multiple_con_vulnerable"]
    assert total == (
        hechos["Entrenamiento: ... y zona=URBANA"]
        + hechos["Entrenamiento: ... y zona=RURAL"]
    )


def test_e04_zona_prueba_explica_la_simetria():
    """Mirada descriptiva (solo zona) a la prueba, posterior a congelar."""
    ruta = CARPETA_RESULTADOS / "e04_zona_prueba.csv"
    if not ruta.exists():
        pytest.skip("falta e04_zona_prueba.csv")
    hechos = pd.read_csv(ruta, encoding="utf-8-sig").set_index("comprobacion")["valor"]
    total = hechos["Prueba (descriptivo): simetria=multiple_con_vulnerable"]
    assert total == hechos["Prueba (descriptivo): ... y zona=URBANA"] == 92
    assert hechos["Prueba (descriptivo): ... y zona=RURAL"] == 0
    assert hechos["Prueba (descriptivo): ... sin zona"] == 0
