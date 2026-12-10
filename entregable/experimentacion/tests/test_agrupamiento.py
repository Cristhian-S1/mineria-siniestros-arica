"""Pruebas del clustering de la experimentación (tarea 5).

Las tres primeras son las del plan: separación de la gravedad, estabilidad por
bootstrap y hot spots Gi*. Las demás cubren las piezas propias de
``exp.agrupamiento`` (Gower, PAM, asignación de la prueba) y los candados sobre
los archivos generados: orden de celdas de e03, finalistas de clustering,
sección de clasificación intacta y privacidad de las tablas publicadas.
"""

import hashlib
import json

import numpy as np
import pandas as pd
import pytest
from sklearn.cluster import KMeans

from exp import agrupamiento
from exp.protocolo import CARPETA_EXPERIMENTACION
from exp.ronda2 import posiciones_finalistas_y_prueba
from siniestros.config import PROHIBIDAS

CARPETA_RESULTADOS = CARPETA_EXPERIMENTACION / "resultados"
RUTA_NOTEBOOK = CARPETA_EXPERIMENTACION / "notebooks" / "e03_clustering.ipynb"
RUTA_FINALISTAS = CARPETA_RESULTADOS / "finalistas.json"
# Huella de la sección «clasificacion» de finalistas.json tal como quedó en la
# tarea 4 (commit f3ef6f0). La tarea 5 solo agrega la sección «clustering».
HUELLA_CLASIFICACION = (
    "f6760d2c97fc0dbfa32dd801f1e778ce4cfdafcaf8811347e8dc7a93e0d88e50"
)
COLUMNAS_COORDENADAS = {"lat", "lon", "x_utm_m", "y_utm_m", "latitud", "longitud"}


# --- Pruebas del plan --------------------------------------------------------


def test_separacion_gravedad():
    """Dos grupos con 10 % y 30 % de graves dan un rango de 20 puntos."""
    etiquetas = np.repeat([0, 1], 500)
    grave = np.concatenate(
        [np.r_[np.ones(50), np.zeros(450)], np.r_[np.ones(150), np.zeros(350)]]
    ).astype(int)
    resultado = agrupamiento.separacion_gravedad(etiquetas, grave)
    assert resultado["rango_pct"] == pytest.approx(20.0)
    assert resultado["chi2_p"] < 1e-6
    assert resultado["cramer_v"] > 0.2

    generador = np.random.default_rng(0)
    grave_azar = (generador.random(5000) < 0.12).astype(int)
    etiquetas_azar = generador.integers(0, 4, size=5000)
    al_azar = agrupamiento.separacion_gravedad(etiquetas_azar, grave_azar)
    assert al_azar["cramer_v"] < 0.05


def test_separacion_gravedad_ignora_grupos_chicos_en_el_rango():
    """El rango solo usa grupos con n >= 30 y no cuenta el ruido (-1)."""
    etiquetas = np.r_[np.zeros(100), np.ones(100), np.full(5, 2), np.full(50, -1)]
    grave = np.r_[np.zeros(90), np.ones(10), np.zeros(80), np.ones(20)]
    grave = np.r_[grave, np.ones(5), np.ones(50)].astype(int)
    resultado = agrupamiento.separacion_gravedad(etiquetas.astype(int), grave)
    assert resultado["rango_pct"] == pytest.approx(10.0)
    assert resultado["n_grupos"] == 2


def _manchas(n_por_mancha=150, semilla=0):
    generador = np.random.default_rng(semilla)
    centros = np.array([[0.0, 0.0], [10.0, 0.0], [0.0, 10.0]])
    puntos = [c + generador.normal(size=(n_por_mancha, 2)) for c in centros]
    return np.vstack(puntos)


def test_estabilidad_bootstrap():
    """Tres manchas bien separadas: k-means k = 3 es casi siempre el mismo."""
    X = _manchas()

    def ajustar(datos):
        return KMeans(3, n_init=5, random_state=0).fit_predict(datos)

    resultado = agrupamiento.estabilidad_bootstrap(ajustar, X, n=20)
    assert resultado["ari_medio"] > 0.9
    assert resultado["ari_minimo"] <= resultado["ari_medio"]


def _grilla_con_bloque(lado=12, valor_alto=50.0):
    """Grilla cuadrada de celdas con un bloque 3 x 3 de valores altos."""
    generador = np.random.default_rng(1)
    filas = []
    for i in range(lado):
        for j in range(lado):
            en_bloque = 4 <= i <= 6 and 4 <= j <= 6
            valor = valor_alto if en_bloque else 10.0 + generador.normal()
            filas.append(
                {
                    "hex_id": f"{i}_{j}",
                    "x_centro": i * 100.0,
                    "y_centro": j * 100.0,
                    "n": 20,
                    "pct_grave": valor,
                }
            )
    return pd.DataFrame(filas)


def test_hot_spots_gi():
    """El bloque de valores altos sale «caliente»; casi nada más."""
    tabla = _grilla_con_bloque()
    resultado = agrupamiento.hot_spots_gi(tabla, columna="pct_grave")
    assert {"gi_z", "gi_p", "clase"} <= set(resultado.columns)
    assert set(resultado["clase"]) <= {"caliente", "frio", "ns"}
    centro = resultado.set_index("hex_id").loc["5_5"]
    assert centro["clase"] == "caliente"
    assert centro["gi_z"] > 0
    lejos = resultado.set_index("hex_id").loc["0_11"]
    assert lejos["clase"] != "caliente"


# --- Piezas propias ----------------------------------------------------------


def test_matriz_gower_basica():
    datos = pd.DataFrame({"num": [0.0, 5.0, 10.0], "cat": ["a", "a", "b"]})
    distancias = agrupamiento.matriz_gower(datos, ["num"], ["cat"])
    assert distancias.shape == (3, 3)
    assert np.allclose(np.diag(distancias), 0)
    assert np.allclose(distancias, distancias.T)
    # fila 0 vs 2: num 1.0 (rango completo) y cat distinta 1.0 -> media 1.0
    assert distancias[0, 2] == pytest.approx(1.0)
    # fila 0 vs 1: num 0.5 y cat igual 0 -> 0.25
    assert distancias[0, 1] == pytest.approx(0.25)


def test_pam_recupera_grupos_y_asigna():
    X = _manchas(60)
    distancias = np.sqrt(((X[:, None, :] - X[None, :, :]) ** 2).sum(axis=2))
    medoides, etiquetas = agrupamiento.pam(distancias, 3, semilla=0)
    assert len(set(medoides)) == 3
    reales = np.repeat([0, 1, 2], 60)
    from sklearn.metrics import adjusted_rand_score

    assert adjusted_rand_score(reales, etiquetas) > 0.95


def test_asignar_por_vecino_respeta_eps():
    entrenamiento = np.array([[0.0, 0.0], [1.0, 0.0], [100.0, 0.0]])
    etiquetas = np.array([0, 0, -1])
    nuevos = np.array([[0.5, 0.0], [50.0, 0.0], [100.0, 0.0]])
    asignadas = agrupamiento.asignar_por_vecino(
        entrenamiento, etiquetas, nuevos, distancia_maxima=5.0
    )
    assert list(asignadas) == [0, -1, -1]


def test_vistas_clustering_sin_prohibidas():
    """Ninguna vista del clustering usa gravedad, víctimas ni coordenadas."""
    prohibidas = set(PROHIBIDAS) | agrupamiento.PROHIBIDAS_CLUSTERING
    for nombre, columnas in agrupamiento.VISTAS_CLUSTERING.items():
        if nombre in agrupamiento.VISTAS_ESPACIALES:
            continue
        usadas = {c.lower() for c in columnas}
        assert not usadas & {p.lower() for p in prohibidas}, nombre


def test_columna_hexagono_coincide_con_privacidad():
    """El hexágono por fila reproduce los conteos de siniestros.privacidad."""
    from siniestros.privacidad import hexagonos

    generador = np.random.default_rng(3)
    x = generador.uniform(0, 3000, 800)
    y = generador.uniform(0, 3000, 800)
    por_fila = agrupamiento.hexagono_por_fila(x, y, lado_m=250)
    oficial = hexagonos(x, y, lado_m=250, minimo=1).set_index("hex_id")["n"]
    propio = pd.Series(por_fila).value_counts()
    assert (propio.loc[oficial.index] == oficial).all()
    assert propio.sum() == oficial.sum()


# --- Candados sobre los archivos generados ----------------------------------


def test_e03_finalistas_antes_que_prueba():
    """La celda que escribe finalistas.json va antes de abrir la prueba."""
    if not RUTA_NOTEBOOK.exists():
        pytest.skip("falta e03: ejecuta el clustering")
    escribe, abre = posiciones_finalistas_y_prueba(RUTA_NOTEBOOK)
    assert escribe is not None, "ninguna celda escribe finalistas.json"
    assert abre is not None, "ninguna celda llama a abrir_prueba"
    assert escribe < abre


def _secciones():
    if not RUTA_FINALISTAS.exists():
        pytest.skip("falta finalistas.json")
    return json.loads(RUTA_FINALISTAS.read_text(encoding="utf-8"))


def test_finalistas_clustering_validos():
    """Tres configuraciones o menos, cada una con vista, algoritmo y k o eps."""
    secciones = _secciones()
    if "clustering" not in secciones:
        pytest.skip("finalistas.json sin sección de clustering")
    finalistas = secciones["clustering"]
    assert 1 <= len(finalistas) <= 3
    for finalista in finalistas:
        assert {"id", "vista", "algoritmo", "k_o_eps"} <= set(finalista)
        assert {"ari_medio", "rango_pct", "cramer_v"} <= set(finalista["entrenamiento"])
    ids = [f["id"] for f in finalistas]
    assert len(ids) == len(set(ids))


def test_clasificacion_congelada():
    """La sección de clasificación sigue idéntica a la de la tarea 4."""
    secciones = _secciones()
    texto = json.dumps(secciones["clasificacion"], sort_keys=True, ensure_ascii=False)
    huella = hashlib.sha256(texto.encode("utf-8")).hexdigest()
    assert huella == HUELLA_CLASIFICACION


def _tablas_e03():
    rutas = sorted(CARPETA_RESULTADOS.glob("e03_*.csv"))
    if not rutas:
        pytest.skip("faltan las tablas e03")
    return {ruta.name: pd.read_csv(ruta, encoding="utf-8-sig") for ruta in rutas}


# Columnas que dependen de los graves de la celda o del grupo: con n < 10 van
# en blanco (gi_* y clase* incluidas, porque permiten reconstruir los graves).
PREFIJOS_SENSIBLES = ("pct_grave", "graves", "ic95", "gi_", "clase")


def test_e03_sin_coordenadas_ni_celdas_chicas():
    """Tablas e03: sin coordenadas, n >= 2 y nada derivado de graves con n < 10."""
    for nombre, tabla in _tablas_e03().items():
        columnas = {c.lower() for c in tabla.columns}
        assert not columnas & COLUMNAS_COORDENADAS, nombre
        if "n" in tabla.columns:
            assert (tabla["n"] >= 2).all(), nombre
            chicas = tabla["n"] < 10
            for columna in tabla.columns:
                if columna.startswith(PREFIJOS_SENSIBLES):
                    assert tabla.loc[chicas, columna].isna().all(), (nombre, columna)


def test_e03_prueba_hot_spots_sin_clases_chicas():
    """El total de graves de la prueba es público: ninguna clase con n < 10."""
    tablas = _tablas_e03()
    tabla = tablas["e03_prueba_hot_spots.csv"]
    assert (tabla["n"] >= 10).all()
    assert tabla["graves"].notna().all()


def _tablas_hexagonos():
    return {n: t for n, t in _tablas_e03().items() if "hex_id" in t.columns}


def test_e03_gi_solo_en_celdas_publicables():
    """Toda celda publicada con gi_* o clase tiene n >= 10."""
    for nombre, tabla in _tablas_hexagonos().items():
        columnas = [c for c in tabla.columns if c.startswith(("gi_", "clase"))]
        assert columnas, nombre
        con_valor = tabla[columnas].notna().any(axis=1)
        assert (tabla.loc[con_valor, "n"] >= 10).all(), nombre


def test_e03_un_solo_lado_por_tabla_de_celdas():
    tablas = _tablas_hexagonos()
    assert set(tablas) == {"e03_hot_spots_hex.csv", "e03_hot_spots_hex_pais.csv"}
    for nombre, tabla in tablas.items():
        assert tabla["lado_m"].nunique() == 1, nombre


def test_e03_sin_cruce_de_grillas():
    """Arica solo se publica con 250 m: ningún hexágono de 1 km la cubre."""
    tablas = _tablas_hexagonos()
    arica = tablas["e03_hot_spots_hex.csv"]
    pais = tablas["e03_hot_spots_hex_pais.csv"]
    assert agrupamiento.REGION_ARICA not in set(pais["region"])
    x, y = agrupamiento.centro_hexagono(arica["hex_id"], int(arica["lado_m"].iloc[0]))
    contenedores = agrupamiento.hexagono_por_fila(x, y, int(pais["lado_m"].iloc[0]))
    assert not set(contenedores) & set(pais["hex_id"])


def _grilla_publicable(semilla=3):
    generador = np.random.default_rng(semilla)
    x, y = np.meshgrid(np.arange(12) * 600.0, np.arange(12) * 600.0)
    hexagonos = agrupamiento.hexagono_por_fila(x.ravel(), y.ravel(), 250)
    n = generador.integers(2, 40, size=len(hexagonos))
    graves = generador.binomial(n, 0.15)
    return pd.DataFrame({"hex_id": hexagonos, "n": n, "graves": graves})


def test_publicar_hexagonos_oculta_todo_lo_derivado_de_graves():
    tabla = _grilla_publicable()
    salida = agrupamiento.publicar_hexagonos(tabla, 250)
    assert len(salida) == len(tabla)
    identidad = {"hex_id", "lado_m", "lat_centro", "lon_centro", "n"}
    assert identidad <= set(salida.columns)
    assert not {"x_centro", "y_centro"} & set(salida.columns)
    chicas = salida["n"] < 10
    assert chicas.any() and (~chicas).any()
    for columna in set(salida.columns) - identidad:
        assert salida.loc[chicas, columna].isna().all(), columna
        assert salida.loc[~chicas, columna].notna().all(), columna
    with pytest.raises(ValueError):
        agrupamiento.publicar_hexagonos(tabla.assign(n=1), 250)


def test_sin_graves_hexagonos_solo_deja_identidad_n_y_clases():
    completa = agrupamiento.publicar_hexagonos(_grilla_publicable(), 250)
    salida = agrupamiento.sin_graves_hexagonos(completa)
    assert list(salida.columns) == [
        "hex_id",
        "lado_m",
        "lat_centro",
        "lon_centro",
        "n",
        "clase",
        "clase_conteo",
    ]
    assert len(salida) == len(completa)


def test_publicar_hexagonos_no_depende_de_celdas_chicas():
    """Cambiar los graves de celdas con n < 10 no mueve nada publicado.

    Es la propiedad que cierra el ataque por vecindario: la z de Gi* de una
    celda publicada solo suma celdas publicadas.
    """
    tabla = _grilla_publicable()
    base = agrupamiento.publicar_hexagonos(tabla, 250)
    chicas = tabla["n"] < 10
    for semilla in range(5):
        otra = tabla.copy()
        generador = np.random.default_rng(semilla)
        otra.loc[chicas, "graves"] = generador.integers(0, otra.loc[chicas, "n"] + 1)
        pd.testing.assert_frame_equal(agrupamiento.publicar_hexagonos(otra, 250), base)
    # Control: cambiar una celda publicable sí mueve las z de su vecindario.
    otra = tabla.copy()
    fila = otra.index[~chicas][0]
    otra.loc[fila, "graves"] = otra.loc[fila, "n"]
    cambiada = agrupamiento.publicar_hexagonos(otra, 250)
    assert not np.allclose(
        cambiada["gi_z_conteo"].fillna(0), base["gi_z_conteo"].fillna(0)
    )


def test_fusionar_chicas():
    etiquetas = np.array(["caliente"] * 8 + ["ns"] * 100 + ["frio"] * 30)
    fusionadas = agrupamiento.fusionar_chicas(etiquetas, destino="ns")
    valores, conteos = np.unique(fusionadas, return_counts=True)
    assert dict(zip(valores, conteos)) == {"ns+caliente": 108, "frio": 30}
    sin_cambio = agrupamiento.fusionar_chicas(np.array(["a"] * 10 + ["b"] * 12), "a")
    assert set(sin_cambio) == {"a", "b"}
    with pytest.raises(ValueError):
        agrupamiento.fusionar_chicas(np.array(["a"] * 3 + ["b"] * 4), "a")


def test_tipologia_comunas_n_minimo():
    tablas = _tablas_e03()
    if "e03_tipologia_comunas.csv" not in tablas:
        pytest.skip("falta e03_tipologia_comunas.csv")
    assert (tablas["e03_tipologia_comunas.csv"]["n"] >= 10).all()


# --- Selección y comparación -----------------------------------------------


def _tabla_k(ari, silueta, cramer, grupo_min=None):
    k = np.arange(2, 2 + len(ari))
    return pd.DataFrame(
        {
            "k_o_eps": k,
            "ari_minimo": ari,
            "silueta": silueta,
            "cramer_v_corregido": cramer,
            "grupo_min": grupo_min if grupo_min is not None else [100] * len(ari),
        }
    )


def test_elegir_k_respeta_la_estabilidad():
    # k = 3 tiene la mejor silueta y V, pero es inestable: gana k = 4.
    tabla = _tabla_k(
        [0.9, 0.5, 0.85, 0.82], [0.3, 0.4, 0.2, 0.1], [0.1, 0.2, 0.15, 0.1]
    )
    assert agrupamiento.elegir_k(tabla) == 4
    # Sin gravedad decide solo la silueta: k = 2.
    assert agrupamiento.elegir_k(tabla, con_gravedad=False) == 2
    # Ninguno estable: el de mayor ARI mínimo.
    inestable = _tabla_k([0.5, 0.7, 0.6], [0.3, 0.2, 0.1], [0.1, 0.1, 0.1])
    assert agrupamiento.elegir_k(inestable) == 3


def test_cramer_corregido_no_premia_grupos_al_azar():
    """Con 8 grupos al azar, el V corregido promedia casi 0 y el bruto no."""
    corregidos, brutos = [], []
    for semilla in range(30):
        generador = np.random.default_rng(semilla)
        grave = (generador.random(5000) < 0.12).astype(int)
        etiquetas = generador.integers(0, 8, size=5000)
        corregidos.append(agrupamiento.cramer_v_corregido(etiquetas, grave))
        brutos.append(agrupamiento.separacion_gravedad(etiquetas, grave)["cramer_v"])
    assert np.mean(corregidos) < 0.02
    assert np.mean(brutos) > np.mean(corregidos) + 0.015


def test_diferencia_cramer_bootstrap_detecta_mejor_particion():
    generador = np.random.default_rng(6)
    buena = np.repeat([0, 1], 1500)
    grave = np.r_[generador.random(1500) < 0.05, generador.random(1500) < 0.25]
    azar = generador.integers(0, 2, size=3000)
    resultado = agrupamiento.diferencia_cramer_bootstrap(buena, azar, grave, n=300)
    assert resultado["ic_inferior"] > 0


def test_dbscan_asigna_prueba_solo_cerca_de_nucleos():
    generador = np.random.default_rng(7)
    nube = generador.normal(scale=20, size=(200, 2))
    datos = pd.DataFrame(nube, columns=["x_utm_m", "y_utm_m"])
    modelo = agrupamiento.DBSCANCoordenadas(eps=30, min_samples=5)
    etiquetas = modelo.ajustar(datos)
    assert (etiquetas >= 0).mean() > 0.8
    nuevos = pd.DataFrame(
        [[0.0, 0.0], [5000.0, 5000.0]], columns=["x_utm_m", "y_utm_m"]
    )
    asignadas = modelo.asignar(nuevos)
    assert asignadas[0] >= 0 and asignadas[1] == -1
