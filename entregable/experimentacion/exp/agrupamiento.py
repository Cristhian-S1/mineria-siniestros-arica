"""Clustering de la experimentación (tarea 5): métricas, algoritmos y privacidad.

- ``separacion_gravedad``: cuánto difiere el % de graves entre grupos. La
  gravedad nunca entra al clustering; solo se usa como criterio externo.
- ``estabilidad_bootstrap``: ARI entre el ajuste completo y ajustes sobre
  muestras bootstrap.
- ``matriz_gower`` y ``pam``: distancia de Gower para datos mixtos y PAM
  (BUILD + SWAP) propio, porque ``scikit-learn-extra`` no es compatible con
  scikit-learn 1.9.
- ``hexagono_por_fila``, ``tasa_suavizada`` y ``hot_spots_gi``: hexágonos,
  proporción empírica bayesiana y Getis-Ord Gi* con FDR de Benjamini-Hochberg.
- ``ejecutar_con_cache`` y ``registrar_una_vez``: runner resumible.

Las coordenadas por fila solo viven en memoria o en ``experimentacion/datos/``
(ignorado por git). Lo que se publica son hexágonos y grupos agregados.
"""

import json
import time
from collections.abc import Callable
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import chi2_contingency, norm
from sklearn.metrics import adjusted_rand_score, silhouette_score

from exp.registro import COLUMNAS_REGISTRO, REGISTRO, registrar
from siniestros.config import SEMILLA
from siniestros.evaluacion import wilson
from siniestros.privacidad import _redondear_axial

CARPETA_EXPERIMENTACION = Path(__file__).resolve().parent.parent
CARPETA_CACHE = CARPETA_EXPERIMENTACION / "datos" / "e03_cache"

MINIMO_GRUPO_RANGO = 30  # grupos que cuentan para rango_pct
MINIMO_PUBLICAR = 10  # grupos, celdas o comunas con % publicado
MINIMO_HEXAGONO = 2  # celdas publicadas

# Salidas o identificadores que nunca entran como variable del clustering
# (se suman a siniestros.config.PROHIBIDAS).
PROHIBIDAS_CLUSTERING = {
    "fallecidos",
    "graves",
    "menos_grav",
    "leves",
    "total_lesi",
    "siniestro",
    "lesionados_total",
    "menos_graves",
    "pres_falle",
    "grave",
    "id_siniestro",
    "anio",
    "fecha",
    "particion",
    "lat",
    "lon",
    "x_utm_m",
    "y_utm_m",
}

INDICADORAS_ACTUALES = [
    "tipo_grupo=ATROPELLO",
    "tipo_grupo=CHOQUE",
    "tipo_grupo=COLISION",
    "tipo_grupo=OTRO TIPO",
    "tipo_grupo=VOLCADURA",
    "zona=RURAL",
    "zona=URBANA",
    "clase_via=camino_rural",
    "clase_via=desconocido",
    "clase_via=local",
    "clase_via=secundaria",
    "clase_via=servicio",
    "clase_via=troncal",
    "maxspeed_cat=30_o_menos",
    "maxspeed_cat=40-50",
    "maxspeed_cat=60-70",
    "maxspeed_cat=80_o_mas",
    "maxspeed_cat=desconocido",
]
NUMERICAS_ACTUALES = ["hora_sin", "hora_cos", "dist_colegio_z", "dist_salud_z"]
COLUMNAS_01_ACTUALES = ["fin_semana"] + INDICADORAS_ACTUALES

# Vista -> variables. Las numéricas de k-prototypes van primero en
# NUMERICAS_VISTA; el resto se trata como categórico.
VISTAS_CLUSTERING: dict[str, list[str]] = {
    # Vista de 05_clustering.ipynb (23 columnas, ya escaladas en 03).
    "actual": NUMERICAS_ACTUALES + COLUMNAS_01_ACTUALES,
    "tiempo_tipo": ["franja", "fin_semana", "tipo_grupo"],
    "entorno_vial": ["zona", "en_ruta", "clase_via", "maxspeed_cat"],
    "tipo_causa_vehiculos": [
        "tipo_detalle",
        "causa_grupo",
        "ubicacion_grupo",
        "hay_pesado",
        "hay_moto",
        "hay_bici",
        "n_vehiculos",
    ],
    "tiempo_tipo_vehiculos": [
        "franja",
        "fin_semana",
        "tipo_grupo",
        "hay_pesado",
        "hay_bus",
        "hay_moto",
        "hay_bici",
        "servicio_grupo",
    ],
    "detalle_composicion": [
        "tipo_detalle",
        "causa_detalle",
        "ubicacion_detalle",
        "servicio_grupo",
        "n_vehiculos",
        "hay_pesado",
        "hay_bus",
        "hay_moto",
        "hay_bici",
        "n_conductores_hombres",
    ],
    "perfil_comuna": [
        "pct_atropello",
        "pct_choque",
        "pct_colision",
        "pct_volcadura",
        "pct_otro_tipo",
        "pct_rural",
        "pct_en_ruta",
        "pct_noche",
        "pct_fin_semana",
        "pct_moto",
        "pct_pesado",
    ],
    "coordenadas": ["x_utm_m", "y_utm_m"],
    "hexagonos": ["x_utm_m", "y_utm_m"],
}
NUMERICAS_VISTA: dict[str, list[str]] = {
    "tipo_causa_vehiculos": ["n_vehiculos", "hay_pesado", "hay_moto", "hay_bici"],
    "detalle_composicion": [
        "n_vehiculos",
        "hay_pesado",
        "hay_bus",
        "hay_moto",
        "hay_bici",
        "n_conductores_hombres",
    ],
}
VISTAS_ESPACIALES = {"coordenadas", "hexagonos"}


# --- Separación de la gravedad y estabilidad ---------------------------------


def separacion_gravedad(
    etiquetas: np.ndarray, grave: np.ndarray, minimo: int = MINIMO_GRUPO_RANGO
) -> dict:
    """Diferencias de % de graves entre grupos.

    - ``rango_pct``: máximo menos mínimo del % de graves entre los grupos con
      ``n >= minimo``; el ruido (etiqueta ``-1``) no cuenta como grupo.
    - ``chi2_p`` y ``cramer_v``: prueba chi cuadrado de grupo x grave, con
      todas las etiquetas (el ruido es una etiqueta más).
    - ``dispersion``: ``S = Σ n_c (p_c − p̄)² / Σ n_c`` en puntos² sobre los
      grupos válidos.
    - ``n_grupos``, ``pct_min`` y ``pct_max``.
    """
    etiquetas = np.asarray(etiquetas)
    grave = np.asarray(grave).astype(int)
    tabla = pd.crosstab(etiquetas, grave)
    for valor in (0, 1):
        if valor not in tabla.columns:
            tabla[valor] = 0
    tabla = tabla[[0, 1]]
    if len(tabla) < 2 or (tabla.sum(axis=0) == 0).any():
        chi2, p_valor, cramer_v = 0.0, 1.0, 0.0
    else:
        chi2, p_valor, _, _ = chi2_contingency(tabla.to_numpy(), correction=False)
        cramer_v = float(np.sqrt(chi2 / tabla.to_numpy().sum()))

    n_por_grupo = tabla.sum(axis=1)
    pct_por_grupo = tabla[1] / n_por_grupo * 100
    validos = (n_por_grupo >= minimo) & (tabla.index.to_numpy() != -1)
    pct_validos = pct_por_grupo[validos]
    n_validos = n_por_grupo[validos]
    if len(pct_validos):
        media = float((pct_validos * n_validos).sum() / n_validos.sum())
        dispersion = float(
            (n_validos * (pct_validos - media) ** 2).sum() / n_validos.sum()
        )
        pct_min, pct_max = float(pct_validos.min()), float(pct_validos.max())
    else:
        dispersion, pct_min, pct_max = float("nan"), float("nan"), float("nan")
    return {
        "rango_pct": pct_max - pct_min,
        "chi2_p": float(p_valor),
        "cramer_v": cramer_v,
        "dispersion": dispersion,
        "n_grupos": int(validos.sum()),
        "pct_min": pct_min,
        "pct_max": pct_max,
    }


def _tomar(datos, indices: np.ndarray):
    if isinstance(datos, (pd.DataFrame, pd.Series)):
        return datos.iloc[indices]
    return np.asarray(datos)[indices]


def estabilidad_bootstrap(
    ajustar: Callable[[np.ndarray], np.ndarray],
    X,
    n: int = 50,
    semilla: int = SEMILLA,
) -> dict:
    """ARI entre el ajuste sobre todo ``X`` y ``n`` ajustes bootstrap.

    ``ajustar(datos)`` devuelve una etiqueta por fila de ``datos``. Cada
    repetición ajusta sobre una muestra con reposición y compara, en las filas
    únicas de la muestra, sus etiquetas con las del ajuste completo. ``X``
    puede ser un arreglo o un DataFrame.
    """
    referencia = np.asarray(ajustar(X))
    generador = np.random.default_rng(semilla)
    total = len(referencia)
    valores = []
    for _ in range(n):
        filas = generador.integers(0, total, size=total)
        etiquetas = np.asarray(ajustar(_tomar(X, filas)))
        _, primera = np.unique(filas, return_index=True)
        valores.append(
            adjusted_rand_score(referencia[filas[primera]], etiquetas[primera])
        )
    valores = np.asarray(valores)
    return {
        "ari_medio": float(valores.mean()),
        "ari_minimo": float(valores.min()),
        "ari_sd": float(valores.std(ddof=1)) if n > 1 else 0.0,
        "n_bootstrap": int(n),
    }


def silueta(
    X, etiquetas: np.ndarray, metrica: str = "euclidean", muestra: int = 3000
) -> float:
    """Silueta sin el ruido; con ``metrica='precomputed'``, ``X`` es la matriz.

    Si hay más de ``muestra`` filas (y no es precomputada) usa una muestra fija
    (semilla del proyecto). Devuelve ``nan`` con menos de dos grupos.
    """
    etiquetas = np.asarray(etiquetas)
    dentro = etiquetas != -1
    if len(np.unique(etiquetas[dentro])) < 2:
        return float("nan")
    indices = np.flatnonzero(dentro)
    if metrica == "precomputed":
        matriz = np.asarray(X)[np.ix_(indices, indices)]
        return float(silhouette_score(matriz, etiquetas[indices], metric="precomputed"))
    if len(indices) > muestra:
        indices = np.random.RandomState(SEMILLA).choice(indices, muestra, replace=False)
    datos = np.asarray(X)[indices]
    return float(silhouette_score(datos, etiquetas[indices], metric=metrica))


# --- Gower, PAM y asignación -------------------------------------------------


def matriz_gower(
    datos: pd.DataFrame,
    numericas: list[str],
    categoricas: list[str],
    otros: pd.DataFrame | None = None,
) -> np.ndarray:
    """Distancia de Gower entre las filas de ``datos`` (o de ``otros`` a ``datos``).

    Numéricas: ``|a − b| / rango`` con el rango de ``datos``. Categóricas: 0 si
    coinciden y 1 si no. Promedio simple sobre las variables. Devuelve una
    matriz ``len(otros or datos) x len(datos)``.
    """
    filas = datos if otros is None else otros
    total = np.zeros((len(filas), len(datos)), dtype=np.float64)
    for columna in numericas:
        referencia = datos[columna].to_numpy(dtype=float)
        valores = filas[columna].to_numpy(dtype=float)
        rango = np.nanmax(referencia) - np.nanmin(referencia)
        if rango > 0:
            total += np.abs(valores[:, None] - referencia[None, :]) / rango
    for columna in categoricas:
        referencia = datos[columna].astype(str).to_numpy()
        valores = filas[columna].astype(str).to_numpy()
        total += valores[:, None] != referencia[None, :]
    return total / (len(numericas) + len(categoricas))


def pam(
    distancias: np.ndarray, k: int, semilla: int = SEMILLA, max_iter: int = 100
) -> tuple[np.ndarray, np.ndarray]:
    """k-medoides PAM: inicio BUILD y mejora SWAP sobre una matriz completa.

    Devuelve los índices de los medoides y la etiqueta de cada fila (posición
    del medoide más cercano). ``semilla`` desempata con un ruido mínimo.
    """
    distancias = np.asarray(distancias, dtype=float)
    total = len(distancias)
    desempate = np.random.default_rng(semilla).random(total) * 1e-12
    medoides = [int(np.argmin(distancias.sum(axis=0) + desempate))]
    cercana = distancias[:, medoides[0]].copy()
    while len(medoides) < k:
        ganancia = np.maximum(cercana[:, None] - distancias, 0).sum(axis=0)
        ganancia[medoides] = -1
        nuevo = int(np.argmax(ganancia + desempate))
        medoides.append(nuevo)
        cercana = np.minimum(cercana, distancias[:, nuevo])
    medoides = np.array(medoides)

    for _ in range(max_iter):
        a_medoides = distancias[:, medoides]
        orden = np.argsort(a_medoides, axis=1)
        primera = a_medoides[np.arange(total), orden[:, 0]]
        segunda = (
            a_medoides[np.arange(total), orden[:, 1]]
            if k > 1
            else np.full(total, np.inf)
        )
        costo_actual = primera.sum()
        mejor = (0.0, None, None)
        for posicion in range(k):
            sin_este = np.where(orden[:, 0] == posicion, segunda, primera)
            costo = np.minimum(distancias, sin_este[:, None]).sum(axis=0)
            costo[medoides] = np.inf
            candidato = int(np.argmin(costo))
            cambio = costo[candidato] - costo_actual
            if cambio < mejor[0] - 1e-12:
                mejor = (cambio, posicion, candidato)
        if mejor[1] is None:
            break
        medoides[mejor[1]] = mejor[2]
    etiquetas = np.argmin(distancias[:, medoides], axis=1)
    return medoides, etiquetas


def asignar_por_vecino(
    referencia: np.ndarray,
    etiquetas: np.ndarray,
    nuevos: np.ndarray,
    distancia_maxima: float = np.inf,
) -> np.ndarray:
    """Etiqueta del vecino más cercano de ``referencia`` (euclídea).

    Si el vecino está a más de ``distancia_maxima`` la fila queda como ruido
    (``-1``). Sirve para llevar DBSCAN y HDBSCAN del entrenamiento a la prueba.
    """
    arbol = cKDTree(np.asarray(referencia, dtype=float))
    distancia, posicion = arbol.query(np.asarray(nuevos, dtype=float))
    asignadas = np.asarray(etiquetas)[posicion].copy()
    asignadas[distancia > distancia_maxima] = -1
    return asignadas


def muestra_estratificada(
    estratos: pd.Series, tamano: int, semilla: int = SEMILLA
) -> np.ndarray:
    """Posiciones de una muestra proporcional a cada estrato, ordenadas."""
    estratos = pd.Series(np.asarray(estratos))
    fraccion = min(1.0, tamano / len(estratos))
    elegidas = estratos.groupby(estratos, group_keys=False).sample(
        frac=fraccion, random_state=semilla
    )
    return np.sort(elegidas.index.to_numpy())


def renumerar_por_tamano(etiquetas: np.ndarray) -> np.ndarray:
    """Numera los grupos de mayor a menor tamaño; el ruido sigue siendo -1."""
    etiquetas = np.asarray(etiquetas)
    grupos, conteos = np.unique(etiquetas[etiquetas >= 0], return_counts=True)
    nuevo = {
        grupo: i for i, grupo in enumerate(grupos[np.argsort(-conteos, kind="stable")])
    }
    return np.array([nuevo.get(e, -1) for e in etiquetas])


# --- Hexágonos y Gi* ----------------------------------------------------------


def hexagono_por_fila(x_m: np.ndarray, y_m: np.ndarray, lado_m: float) -> np.ndarray:
    """``hex_id`` (``"q_r"``) de cada punto, con la grilla de ``privacidad``."""
    x = np.asarray(x_m, dtype=float)
    y = np.asarray(y_m, dtype=float)
    raiz_tres = np.sqrt(3.0)
    q = (raiz_tres / 3.0 * x - y / 3.0) / lado_m
    r = (2.0 / 3.0 * y) / lado_m
    q_redondeado, r_redondeado = _redondear_axial(q, r)
    return np.array(
        [f"{int(qi)}_{int(ri)}" for qi, ri in zip(q_redondeado, r_redondeado)],
        dtype=object,
    )


def centro_hexagono(hex_id, lado_m: float) -> tuple[np.ndarray, np.ndarray]:
    """Centro (x, y en metros) de cada ``hex_id``; sirve para dibujar el mapa."""
    partes = pd.Series(hex_id).str.split("_", expand=True).astype(int)
    q = partes[0].to_numpy()
    r = partes[1].to_numpy()
    x = lado_m * np.sqrt(3.0) * (q + r / 2.0)
    y = lado_m * 1.5 * r
    return x, y


def tasa_suavizada(graves: np.ndarray, n: np.ndarray) -> np.ndarray:
    """% de graves empírico bayesiano (beta-binomial por momentos).

    Acerca las celdas con pocos casos a la tasa global; las de muchos casos
    casi no cambian.
    """
    graves = np.asarray(graves, dtype=float)
    n = np.asarray(n, dtype=float)
    tasa = graves / n
    media = graves.sum() / n.sum()
    varianza = np.average((tasa - media) ** 2, weights=n)
    varianza_muestral = media * (1 - media) / n.mean()
    varianza_real = max(varianza - varianza_muestral, 1e-8)
    concentracion = max(media * (1 - media) / varianza_real - 1, 1e-6)
    alfa = media * concentracion
    beta = (1 - media) * concentracion
    return (graves + alfa) / (n + alfa + beta) * 100


def benjamini_hochberg(p_valores: np.ndarray) -> np.ndarray:
    """p ajustado por FDR de Benjamini-Hochberg."""
    p = np.asarray(p_valores, dtype=float)
    total = len(p)
    orden = np.argsort(p)
    ajustado = p[orden] * total / np.arange(1, total + 1)
    ajustado = np.minimum.accumulate(ajustado[::-1])[::-1]
    resultado = np.empty(total)
    resultado[orden] = np.minimum(ajustado, 1.0)
    return resultado


def hot_spots_gi(
    hex_tabla: pd.DataFrame,
    columna: str = "pct_grave",
    k_vecinos: int = 6,
    alfa: float = 0.05,
    fdr: bool = True,
) -> pd.DataFrame:
    """Getis-Ord Gi* local sobre una tabla de hexágonos (esda).

    ``hex_tabla`` trae ``x_centro`` e ``y_centro``. La vecindad son los
    ``k_vecinos`` centros más cercanos (en una grilla hexagonal completa, los
    6 que comparten lado), con pesos binarios e incluyendo la propia celda
    (Gi*). El p es bilateral bajo normalidad y, con ``fdr``, se ajusta por
    Benjamini-Hochberg. Agrega ``gi_z``, ``gi_p`` y ``clase`` (``caliente``,
    ``frio`` o ``ns``).
    """
    from esda.getisord import G_Local
    from libpysal.weights import KNN

    tabla = hex_tabla.reset_index(drop=True).copy()
    centros = tabla[["x_centro", "y_centro"]].to_numpy(dtype=float)
    pesos = KNN(centros, k=min(k_vecinos, len(tabla) - 1), silence_warnings=True)
    pesos.transform = "B"
    valores = tabla[columna].to_numpy(dtype=float)
    estadistico = G_Local(
        valores, pesos, transform="B", permutations=0, star=True, n_jobs=1
    )
    z = np.asarray(estadistico.Zs, dtype=float)
    p_bruto = 2 * norm.sf(np.abs(z))
    p = benjamini_hochberg(p_bruto) if fdr else p_bruto
    tabla["gi_z"] = z
    tabla["gi_p"] = p
    tabla["clase"] = np.where(p < alfa, np.where(z > 0, "caliente", "frio"), "ns")
    return tabla


# --- Perfiles para publicar ----------------------------------------------------


def perfil_grupos(
    datos: pd.DataFrame,
    etiquetas: np.ndarray,
    grave: np.ndarray,
    descriptivas: list[str],
    minimo: int = MINIMO_PUBLICAR,
) -> pd.DataFrame:
    """Tamaño, % de graves con IC de Wilson y categoría dominante por grupo.

    Los grupos con ``n < minimo`` no se publican (se omiten) y el ruido
    (``-1``) aparece como grupo ``-1`` si alcanza el mínimo.
    """
    etiquetas = np.asarray(etiquetas)
    grave = np.asarray(grave).astype(int)
    tasa_global = grave.mean()
    filas = []
    for grupo in np.unique(etiquetas):
        mascara = etiquetas == grupo
        n = int(mascara.sum())
        if n < minimo:
            continue
        graves = int(grave[mascara].sum())
        inferior, superior = wilson(graves, n)
        fila = {
            "grupo": int(grupo),
            "n": n,
            "graves": graves,
            "pct_grave": graves / n * 100,
            "ic95_inferior": inferior * 100,
            "ic95_superior": superior * 100,
            "lift_grave": graves / n / tasa_global if tasa_global else np.nan,
        }
        subconjunto = datos.loc[mascara]
        for columna in descriptivas:
            frecuencias = subconjunto[columna].astype(str).value_counts(normalize=True)
            fila[f"{columna}_dominante"] = frecuencias.index[0]
            fila[f"pct_{columna}_dominante"] = frecuencias.iloc[0] * 100
        filas.append(fila)
    return pd.DataFrame(filas)


# --- Runner resumible ----------------------------------------------------------


def ejecutar_con_cache(
    clave: str, funcion: Callable[[], dict], carpeta: Path = CARPETA_CACHE
):
    """Devuelve el resultado guardado de ``clave`` o lo calcula y lo guarda.

    La caché vive en ``experimentacion/datos/`` (fuera de git). Agrega la
    clave ``segundos`` con el tiempo de cálculo la primera vez.
    """
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{clave}.joblib"
    if ruta.exists():
        return joblib.load(ruta)
    inicio = time.perf_counter()
    resultado = funcion()
    if isinstance(resultado, dict) and "segundos" not in resultado:
        resultado["segundos"] = time.perf_counter() - inicio
    joblib.dump(resultado, ruta)
    return resultado


def registrar_una_vez(fila: dict, ruta: Path = REGISTRO) -> bool:
    """Registra la fila salvo que ya exista una con el mismo ``id`` y etapa."""
    ruta = Path(ruta)
    if ruta.exists():
        existentes = pd.read_csv(ruta, encoding="utf-8-sig", usecols=["id", "etapa"])
        repetida = (existentes["id"] == fila["id"]) & (
            existentes["etapa"] == fila["etapa"]
        )
        if repetida.any():
            return False
    registrar({columna: fila[columna] for columna in COLUMNAS_REGISTRO}, ruta)
    return True


def nota(**valores) -> str:
    """Texto ``clave=valor; ...`` para la columna ``nota`` del registro."""
    partes = []
    for clave, valor in valores.items():
        if isinstance(valor, float):
            valor = f"{valor:.4g}"
        partes.append(f"{clave}={valor}")
    return "; ".join(partes)


def a_json(valor):
    """Convierte tipos de numpy a tipos de JSON."""
    return json.loads(pd.Series([valor]).to_json(orient="records"))[0]


# --- Datos -----------------------------------------------------------------------

RUTA_BASE_NACIONAL = CARPETA_EXPERIMENTACION / "datos" / "base_nacional.csv"
REGION_ARICA = "Arica y Parinacota"
COLUMNAS_CLASIFICACION = [
    "id_siniestro",
    "anio",
    "particion",
    "grave",
    "hora",
    "dia_semana",
    "zona",
    "en_ruta",
    "tipo_grupo",
    "causa_grupo",
    "ubicacion_grupo",
    "clase_via",
    "maxspeed_cat",
    "comuna_grupo",
]
COLUMNAS_NACIONALES = [
    "tipo_detalle",
    "causa_detalle",
    "ubicacion_detalle",
    "servicio_grupo",
    "n_vehiculos",
    "hay_pesado",
    "hay_bus",
    "hay_moto",
    "hay_bici",
    "n_conductores_hombres",
]
SEGMENTO = ("COLISION", "CHOQUE")
LIMITES_FRANJA = [-1, 6, 12, 19, 23]  # igual que 05_clustering.ipynb
NOMBRES_FRANJA = ["madrugada", "manana", "tarde", "noche"]


def franja_horaria(hora) -> pd.Series:
    """Madrugada (0-6), mañana (7-12), tarde (13-19) y noche (20-23)."""
    return pd.cut(pd.Series(hora), bins=LIMITES_FRANJA, labels=NOMBRES_FRANJA).astype(
        str
    )


def _leer_arica() -> pd.DataFrame:
    """Arica 2020-2024: vistas de clasificación y clustering más la base nacional."""
    from siniestros.config import PROCESADOS

    clasificacion = pd.read_csv(
        PROCESADOS / "vista_clasificacion.csv",
        encoding="utf-8-sig",
        usecols=COLUMNAS_CLASIFICACION,
    )
    clustering = pd.read_csv(PROCESADOS / "vista_clustering.csv", encoding="utf-8-sig")
    clustering = clustering.drop(columns=["grave", "lat", "lon"])
    datos = clasificacion.merge(
        clustering,
        on="id_siniestro",
        how="left",
        validate="one_to_one",
        suffixes=("", "_clustering"),
    )
    if (datos["particion"] != datos["particion_clustering"]).any():
        raise ValueError("las particiones de las dos vistas no coinciden")
    datos = datos.drop(columns="particion_clustering")
    base = pd.read_csv(
        RUTA_BASE_NACIONAL,
        encoding="utf-8-sig",
        usecols=["anio", "id_siniestro", "region"] + COLUMNAS_NACIONALES,
    )
    base = base[base["region"] == REGION_ARICA].drop(columns="region")
    datos = datos.merge(
        base, on=["anio", "id_siniestro"], how="left", validate="one_to_one"
    )
    if datos[COLUMNAS_NACIONALES].isna().all(axis=1).any():
        raise ValueError("hay filas de Arica sin columnas de la base nacional")
    datos["franja"] = franja_horaria(datos["hora"]).to_numpy()
    return datos


def cargar_arica_entrenamiento() -> pd.DataFrame:
    """Solo las filas de entrenamiento de Arica (4.903), con coordenadas UTM.

    Las coordenadas quedan en memoria; nunca se escriben en ``resultados/``.
    """
    datos = _leer_arica()
    return datos[datos["particion"] == "entrenamiento"].reset_index(drop=True)


def cargar_arica_prueba(seccion_finalistas) -> pd.DataFrame:
    """Filas de prueba de Arica (1.226); exige la sección que da ``abrir_prueba``."""
    if not seccion_finalistas:
        raise RuntimeError("abre la prueba con abrir_prueba('clustering') primero")
    datos = _leer_arica()
    return datos[datos["particion"] == "prueba"].reset_index(drop=True)


def cargar_pais_entrenamiento(columnas: list[str]) -> pd.DataFrame:
    """Entrenamiento de todo el país (incluye Arica) con las columnas pedidas.

    El texto pasa a ``category`` para ahorrar memoria. Si se piden ``lat`` y
    ``lon`` se agregan ``x_utm_m`` e ``y_utm_m`` (UTM 19S, solo en memoria).
    """
    usar = list(dict.fromkeys(["region", "comuna", "particion", "grave"] + columnas))
    datos = pd.read_csv(RUTA_BASE_NACIONAL, encoding="utf-8-sig", usecols=usar)
    datos = datos[datos["particion"] == "entrenamiento"].reset_index(drop=True)
    for columna in datos.columns:
        if datos[columna].dtype == object:
            datos[columna] = datos[columna].astype("category")
    if {"lat", "lon"} <= set(datos.columns):
        from pyproj import Transformer

        transformador = Transformer.from_crs(4326, 32719, always_xy=True)
        x, y = transformador.transform(datos["lon"].to_numpy(), datos["lat"].to_numpy())
        datos["x_utm_m"] = x
        datos["y_utm_m"] = y
        datos = datos.drop(columns=["lat", "lon"])
    return datos


def memoria_libre_gb() -> float:
    import psutil

    return psutil.virtual_memory().available / 1e9


def exigir_memoria(minimo_gb: float = 1.5) -> float:
    """Detiene el paso pesado si quedan menos de ``minimo_gb`` libres."""
    libre = memoria_libre_gb()
    if libre < minimo_gb:
        raise MemoryError(f"solo {libre:.1f} GB libres; se necesitan {minimo_gb}")
    return libre


def preparar_mixtos(
    datos: pd.DataFrame, numericas: list[str], categoricas: list[str]
) -> pd.DataFrame:
    """Numéricas como float (nulos a 0) y categóricas como texto (nulos aparte)."""
    salida = pd.DataFrame(index=datos.index)
    for columna in numericas:
        salida[columna] = pd.to_numeric(datos[columna], errors="coerce").fillna(0.0)
    for columna in categoricas:
        salida[columna] = datos[columna].astype(str).replace("nan", "sin_dato")
    return salida


# --- Modelos: ajustar(datos) -> etiquetas y asignar(nuevos) -> etiquetas ------


class KMeansPesado:
    """k-means con un peso multiplicativo sobre las columnas 0/1."""

    def __init__(self, k, columnas, columnas_01=(), peso_01=1.0, n_init=20):
        self.k = k
        self.columnas = list(columnas)
        self.posiciones_01 = [self.columnas.index(c) for c in columnas_01]
        self.peso_01 = peso_01
        self.n_init = n_init

    def _matriz(self, datos):
        matriz = np.asarray(datos[self.columnas], dtype=float).copy()
        matriz[:, self.posiciones_01] *= self.peso_01
        return matriz

    def ajustar(self, datos):
        from sklearn.cluster import KMeans

        self.modelo_ = KMeans(self.k, n_init=self.n_init, random_state=SEMILLA)
        return self.modelo_.fit_predict(self._matriz(datos))

    def asignar(self, nuevos):
        return self.modelo_.predict(self._matriz(nuevos))

    def espacio(self, datos):
        return self._matriz(datos)


class KModesModelo:
    def __init__(self, k, columnas, n_init=5):
        self.k = k
        self.columnas = list(columnas)
        self.n_init = n_init

    def _matriz(self, datos):
        return datos[self.columnas].astype(str).to_numpy()

    def ajustar(self, datos):
        from kmodes.kmodes import KModes

        self.modelo_ = KModes(
            self.k, n_init=self.n_init, init="Cao", random_state=SEMILLA
        )
        return np.asarray(self.modelo_.fit_predict(self._matriz(datos)))

    def asignar(self, nuevos):
        return np.asarray(self.modelo_.predict(self._matriz(nuevos)))


class KPrototiposModelo:
    """k-prototypes con las numéricas primero.

    ``gamma_factor`` multiplica el gamma por defecto (0,5 x sd media).
    """

    def __init__(self, k, numericas, categoricas, n_init=3, gamma_factor=1.0):
        self.k = k
        self.numericas = list(numericas)
        self.categoricas = list(categoricas)
        self.n_init = n_init
        self.gamma_factor = gamma_factor

    def _matriz(self, datos):
        mixtos = preparar_mixtos(datos, self.numericas, self.categoricas)
        return mixtos[self.numericas + self.categoricas].to_numpy(dtype=object)

    def ajustar(self, datos):
        from kmodes.kprototypes import KPrototypes

        matriz = self._matriz(datos)
        numericos = matriz[:, : len(self.numericas)].astype(float)
        gamma = 0.5 * float(numericos.std(axis=0).mean()) * self.gamma_factor
        self.modelo_ = KPrototypes(
            self.k,
            n_init=self.n_init,
            init="Cao",
            gamma=max(gamma, 1e-6),
            random_state=SEMILLA,
            n_jobs=1,
        )
        categoricas = list(range(len(self.numericas), matriz.shape[1]))
        etiquetas = self.modelo_.fit_predict(matriz, categorical=categoricas)
        self.categoricas_idx_ = categoricas
        return np.asarray(etiquetas)

    def asignar(self, nuevos):
        matriz = self._matriz(nuevos)
        return np.asarray(
            self.modelo_.predict(matriz, categorical=self.categoricas_idx_)
        )


class GMMPCA:
    """One-hot -> PCA -> mezcla gaussiana de covarianza diagonal."""

    def __init__(self, k, columnas, n_componentes=10):
        self.k = k
        self.columnas = list(columnas)
        self.n_componentes = n_componentes

    def ajustar(self, datos):
        from sklearn.decomposition import PCA
        from sklearn.mixture import GaussianMixture
        from sklearn.preprocessing import OneHotEncoder

        self.codificador_ = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
        uno = self.codificador_.fit_transform(datos[self.columnas].astype(str))
        self.pca_ = PCA(self.n_componentes, random_state=SEMILLA).fit(uno)
        componentes = self.pca_.transform(uno)
        self.modelo_ = GaussianMixture(
            self.k, covariance_type="diag", n_init=3, random_state=SEMILLA
        ).fit(componentes)
        self.bic_ = float(self.modelo_.bic(componentes))
        return self.modelo_.predict(componentes)

    def asignar(self, nuevos):
        uno = self.codificador_.transform(nuevos[self.columnas].astype(str))
        return self.modelo_.predict(self.pca_.transform(uno))


class GowerPAM:
    """PAM sobre Gower con una muestra de ``muestra`` filas; el resto va al medoide."""

    def __init__(self, k, numericas, categoricas, muestra=2500):
        self.k = k
        self.numericas = list(numericas)
        self.categoricas = list(categoricas)
        self.muestra = muestra

    def ajustar(self, datos):
        mixtos = preparar_mixtos(datos, self.numericas, self.categoricas)
        self.referencia_ = mixtos
        posiciones = np.arange(len(mixtos))
        if len(mixtos) > self.muestra:
            posiciones = np.sort(
                np.random.default_rng(SEMILLA).choice(
                    len(mixtos), self.muestra, replace=False
                )
            )
        submuestra = mixtos.iloc[posiciones]
        distancias = matriz_gower(submuestra, self.numericas, self.categoricas)
        medoides, _ = pam(distancias, self.k)
        self.medoides_ = submuestra.iloc[medoides].reset_index(drop=True)
        return self.asignar(datos)

    def asignar(self, nuevos):
        mixtos = preparar_mixtos(nuevos, self.numericas, self.categoricas)
        # Rangos numéricos del entrenamiento con el que se ajustó.
        a_medoides = matriz_gower_contra(
            mixtos, self.medoides_, self.numericas, self.categoricas, self.referencia_
        )
        return np.argmin(a_medoides, axis=1)


def matriz_gower_contra(
    filas: pd.DataFrame,
    columnas_destino: pd.DataFrame,
    numericas: list[str],
    categoricas: list[str],
    rango_de: pd.DataFrame,
) -> np.ndarray:
    """Gower de ``filas`` a ``columnas_destino`` con los rangos de ``rango_de``."""
    total = np.zeros((len(filas), len(columnas_destino)))
    for columna in numericas:
        referencia = rango_de[columna].to_numpy(dtype=float)
        rango = np.nanmax(referencia) - np.nanmin(referencia)
        if rango > 0:
            a = filas[columna].to_numpy(dtype=float)
            b = columnas_destino[columna].to_numpy(dtype=float)
            total += np.abs(a[:, None] - b[None, :]) / rango
    for columna in categoricas:
        a = filas[columna].astype(str).to_numpy()
        b = columnas_destino[columna].astype(str).to_numpy()
        total += a[:, None] != b[None, :]
    return total / (len(numericas) + len(categoricas))


class GowerHDBSCAN:
    """HDBSCAN precomputado sobre Gower en una muestra; el resto va al vecino."""

    def __init__(self, min_cluster_size, numericas, categoricas, muestra=2500):
        self.min_cluster_size = min_cluster_size
        self.numericas = list(numericas)
        self.categoricas = list(categoricas)
        self.muestra = muestra

    def ajustar(self, datos):
        from sklearn.cluster import HDBSCAN

        mixtos = preparar_mixtos(datos, self.numericas, self.categoricas)
        posiciones = np.arange(len(mixtos))
        if len(mixtos) > self.muestra:
            posiciones = np.sort(
                np.random.default_rng(SEMILLA).choice(
                    len(mixtos), self.muestra, replace=False
                )
            )
        self.referencia_ = mixtos
        self.submuestra_ = mixtos.iloc[posiciones].reset_index(drop=True)
        distancias = matriz_gower(self.submuestra_, self.numericas, self.categoricas)
        self.etiquetas_muestra_ = HDBSCAN(
            min_cluster_size=self.min_cluster_size, metric="precomputed", copy=True
        ).fit_predict(distancias)
        return self.asignar(datos)

    def asignar(self, nuevos):
        mixtos = preparar_mixtos(nuevos, self.numericas, self.categoricas)
        salida = np.empty(len(mixtos), dtype=int)
        for inicio in range(0, len(mixtos), 1000):
            bloque = mixtos.iloc[inicio : inicio + 1000]
            distancias = matriz_gower_contra(
                bloque,
                self.submuestra_,
                self.numericas,
                self.categoricas,
                self.referencia_,
            )
            salida[inicio : inicio + 1000] = self.etiquetas_muestra_[
                np.argmin(distancias, axis=1)
            ]
        return salida


class DBSCANCoordenadas:
    """DBSCAN en metros; un punto nuevo toma la zona del núcleo a menos de eps."""

    def __init__(self, eps, min_samples=10):
        self.eps = eps
        self.min_samples = min_samples

    def ajustar(self, datos):
        from sklearn.cluster import DBSCAN

        coordenadas = np.asarray(datos[["x_utm_m", "y_utm_m"]], dtype=float)
        modelo = DBSCAN(eps=self.eps, min_samples=self.min_samples).fit(coordenadas)
        nucleos = modelo.core_sample_indices_
        self.nucleos_ = coordenadas[nucleos]
        self.etiquetas_nucleos_ = modelo.labels_[nucleos]
        return modelo.labels_

    def asignar(self, nuevos):
        coordenadas = np.asarray(nuevos[["x_utm_m", "y_utm_m"]], dtype=float)
        if len(self.nucleos_) == 0:
            return np.full(len(coordenadas), -1)
        return asignar_por_vecino(
            self.nucleos_, self.etiquetas_nucleos_, coordenadas, self.eps
        )


class HDBSCANCoordenadas:
    """HDBSCAN en metros; un punto nuevo toma la zona del vecino agrupado si
    está dentro de su distancia núcleo."""

    def __init__(self, min_cluster_size, min_samples=None):
        self.min_cluster_size = min_cluster_size
        self.min_samples = min_samples

    def ajustar(self, datos):
        from sklearn.cluster import HDBSCAN
        from sklearn.neighbors import NearestNeighbors

        coordenadas = np.asarray(datos[["x_utm_m", "y_utm_m"]], dtype=float)
        etiquetas = HDBSCAN(
            min_cluster_size=self.min_cluster_size,
            min_samples=self.min_samples,
            copy=True,
        ).fit_predict(coordenadas)
        vecinos = self.min_samples or self.min_cluster_size
        distancias, _ = (
            NearestNeighbors(n_neighbors=min(vecinos, len(coordenadas)))
            .fit(coordenadas)
            .kneighbors(coordenadas)
        )
        agrupados = etiquetas >= 0
        self.referencia_ = coordenadas[agrupados]
        self.etiquetas_ = etiquetas[agrupados]
        self.nucleo_ = distancias[agrupados, -1]
        return etiquetas

    def asignar(self, nuevos):
        coordenadas = np.asarray(nuevos[["x_utm_m", "y_utm_m"]], dtype=float)
        if len(self.referencia_) == 0:
            return np.full(len(coordenadas), -1)
        distancia, posicion = cKDTree(self.referencia_).query(coordenadas)
        asignadas = self.etiquetas_[posicion].copy()
        asignadas[distancia > self.nucleo_[posicion]] = -1
        return asignadas


# --- Evaluación y selección -------------------------------------------------------


def evaluar_modelo(
    crear: Callable[[], object],
    datos: pd.DataFrame,
    grave: np.ndarray,
    n_bootstrap: int,
    silueta_de: Callable[[np.ndarray], float] | None = None,
) -> dict:
    """Ajusta, mide la separación de la gravedad, la silueta y la estabilidad."""
    inicio = time.perf_counter()
    modelo = crear()
    etiquetas = np.asarray(modelo.ajustar(datos))
    resultado = separacion_gravedad(etiquetas, grave)
    resultado["cramer_v_corregido"] = cramer_v_corregido(etiquetas, grave)
    resultado["silueta"] = silueta_de(etiquetas) if silueta_de else float("nan")
    resultado.update(
        estabilidad_bootstrap(lambda d: crear().ajustar(d), datos, n=n_bootstrap)
    )
    agrupadas = etiquetas[etiquetas >= 0]
    conteos = np.bincount(agrupadas) if len(agrupadas) else np.array([0])
    resultado["grupos_total"] = int((conteos > 0).sum())
    resultado["grupo_min"] = int(conteos[conteos > 0].min()) if len(agrupadas) else 0
    resultado["pct_grupo_mayor"] = float(conteos.max() / len(etiquetas) * 100)
    resultado["pct_ruido"] = float((etiquetas == -1).mean() * 100)
    if hasattr(modelo, "bic_"):
        resultado["bic"] = modelo.bic_
    resultado["etiquetas"] = etiquetas
    resultado["segundos"] = time.perf_counter() - inicio
    return resultado


def cramer_v_corregido(etiquetas: np.ndarray, grave: np.ndarray) -> float:
    """V de Cramér con la corrección de sesgo de Bergsma (2013).

    El V sin corregir crece con el número de grupos aunque no haya relación;
    este no, así que sirve para comparar configuraciones con distinto k.
    """
    etiquetas = np.asarray(etiquetas)
    grave = np.asarray(grave).astype(int)
    tabla = pd.crosstab(etiquetas, grave).to_numpy()
    if tabla.shape[0] < 2 or tabla.shape[1] < 2:
        return 0.0
    n = tabla.sum()
    chi2, _, _, _ = chi2_contingency(tabla, correction=False)
    filas, columnas = tabla.shape
    phi2 = max(0.0, chi2 / n - (filas - 1) * (columnas - 1) / (n - 1))
    filas_c = filas - (filas - 1) ** 2 / (n - 1)
    columnas_c = columnas - (columnas - 1) ** 2 / (n - 1)
    denominador = min(filas_c - 1, columnas_c - 1)
    return float(np.sqrt(phi2 / denominador)) if denominador > 0 else 0.0


def _cramer_rapido(codigos: np.ndarray, grave: np.ndarray, grupos: int) -> float:
    """V de Cramér corregido con bincount (para el bootstrap)."""
    n = len(grave)
    total = np.bincount(codigos, minlength=grupos).astype(float)
    graves = np.bincount(codigos, weights=grave, minlength=grupos)
    presentes = total > 0
    total, graves = total[presentes], graves[presentes]
    p = graves.sum() / n
    if p in (0.0, 1.0) or len(total) < 2:
        return 0.0
    esperado = total * p
    chi2 = (((graves - esperado) ** 2) / esperado).sum() + (
        ((total - graves) - total * (1 - p)) ** 2 / (total * (1 - p))
    ).sum()
    filas = len(total)
    phi2 = max(0.0, chi2 / n - (filas - 1) / (n - 1))
    filas_c = filas - (filas - 1) ** 2 / (n - 1)
    columnas_c = 2 - 1 / (n - 1)
    return float(np.sqrt(phi2 / min(filas_c - 1, columnas_c - 1)))


def diferencia_cramer_bootstrap(
    etiquetas_a: np.ndarray,
    etiquetas_b: np.ndarray,
    grave: np.ndarray,
    n: int = 1000,
    semilla: int = SEMILLA,
) -> dict:
    """IC 95 % de V(a) − V(b) (corregido) remuestreando las mismas filas."""
    _, codigos_a = np.unique(np.asarray(etiquetas_a), return_inverse=True)
    _, codigos_b = np.unique(np.asarray(etiquetas_b), return_inverse=True)
    grave = np.asarray(grave).astype(float)
    grupos_a, grupos_b = codigos_a.max() + 1, codigos_b.max() + 1
    generador = np.random.default_rng(semilla)
    diferencias = np.empty(n)
    for repeticion in range(n):
        filas = generador.integers(0, len(grave), size=len(grave))
        diferencias[repeticion] = _cramer_rapido(
            codigos_a[filas], grave[filas], grupos_a
        ) - _cramer_rapido(codigos_b[filas], grave[filas], grupos_b)
    observada = _cramer_rapido(codigos_a, grave, grupos_a) - _cramer_rapido(
        codigos_b, grave, grupos_b
    )
    inferior, superior = np.percentile(diferencias, [2.5, 97.5])
    return {"diferencia": observada, "ic_inferior": inferior, "ic_superior": superior}


def elegir_k(
    tabla: pd.DataFrame,
    columna_valor: str = "k_o_eps",
    ari_minimo: float = 0.8,
    grupo_minimo: int = 30,
    con_gravedad: bool = True,
):
    """Valor de k con el criterio compuesto fijado antes de mirar la prueba.

    Elegibles: ``ari_minimo >= 0,8`` y grupo más chico ``>= grupo_minimo``.
    Entre ellos gana la mayor suma de rangos de silueta y de V de Cramér
    corregido (solo silueta si ``con_gravedad`` es falso); el empate lo gana
    el k menor. Si ninguno es elegible, gana el de mayor ARI mínimo.
    """
    elegibles = tabla[
        (tabla["ari_minimo"] >= ari_minimo) & (tabla["grupo_min"] >= grupo_minimo)
    ].copy()
    if elegibles.empty:
        return tabla.sort_values(
            ["ari_minimo", columna_valor], ascending=[False, True]
        ).iloc[0][columna_valor]
    puntaje = elegibles["silueta"].rank()
    if con_gravedad:
        puntaje = puntaje + elegibles["cramer_v_corregido"].rank()
    elegibles["puntaje"] = puntaje
    elegibles = elegibles.sort_values(
        ["puntaje", columna_valor], ascending=[False, True]
    )
    return elegibles.iloc[0][columna_valor]


def elegir_densidad(tabla: pd.DataFrame, columna_valor: str = "k_o_eps"):
    """eps o tamaño mínimo de DBSCAN/HDBSCAN fijado con el entrenamiento.

    Elegibles: ruido < 50 %, al menos 3 grupos y ningún grupo con la mitad de
    los puntos. Gana la mayor silueta; si ninguno es elegible, el de menor
    ruido.
    """
    elegibles = tabla[
        (tabla["pct_ruido"] < 50)
        & (tabla["grupos_total"] >= 3)
        & (tabla["pct_grupo_mayor"] < 50)
    ]
    if elegibles.empty:
        return tabla.sort_values("pct_ruido").iloc[0][columna_valor]
    return elegibles.sort_values(
        ["silueta", columna_valor], ascending=[False, True]
    ).iloc[0][columna_valor]


COLUMNAS_COMPARATIVO = [
    "id",
    "ronda",
    "vista",
    "datos",
    "algoritmo",
    "k_o_eps",
    "silueta",
    "ari_medio",
    "rango_pct",
    "cramer_v",
    "cramer_v_corregido",
    "ari_minimo",
    "chi2_p",
    "n_grupos",
    "grupos_total",
    "grupo_min",
    "pct_ruido",
    "metrica_silueta",
    "n_bootstrap",
    "segundos",
]


def fila_comparativo(id_, ronda, vista, datos, algoritmo, valor, resultado, metrica):
    """Fila del comparativo (sin etiquetas por fila)."""
    fila = {
        "id": id_,
        "ronda": ronda,
        "vista": vista,
        "datos": datos,
        "algoritmo": algoritmo,
        "k_o_eps": valor,
        "metrica_silueta": metrica,
    }
    for columna in COLUMNAS_COMPARATIVO:
        if columna not in fila:
            fila[columna] = resultado.get(columna, np.nan)
    return fila


def centro_latlon(hex_id, lado_m: float) -> tuple[np.ndarray, np.ndarray]:
    """Centro de cada hexágono en grados (UTM 19S a WGS84), para el mapa."""
    from pyproj import Transformer

    x, y = centro_hexagono(hex_id, lado_m)
    transformador = Transformer.from_crs(32719, 4326, always_xy=True)
    lon, lat = transformador.transform(x, y)
    return np.round(lat, 5), np.round(lon, 5)


def ocultar_chicos(
    tabla: pd.DataFrame,
    columna_n: str = "n",
    prefijos=("pct_grave", "graves", "ic95"),
    minimo: int = MINIMO_PUBLICAR,
) -> pd.DataFrame:
    """Deja en blanco el % de graves (y derivados) de las filas con n < mínimo."""
    tabla = tabla.copy()
    chicas = tabla[columna_n] < minimo
    for columna in tabla.columns:
        if columna.startswith(prefijos):
            tabla[columna] = tabla[columna].astype(float)
            tabla.loc[chicas, columna] = np.nan
    return tabla


def suprimir_complemento(
    tabla: pd.DataFrame,
    n_region: pd.Series,
    prefijos=("pct_grave", "graves", "ic95"),
    minimo: int = MINIMO_PUBLICAR,
) -> pd.DataFrame:
    """Oculta los graves de la comuna de menor n si las omitidas se despejan.

    ``n_region`` trae los siniestros de cada región en la misma población de la
    tabla. Si los graves publicados de una región, restados de su total
    (``e01_resumen_particion.csv``), dejaran entre 1 y ``minimo - 1``
    siniestros sin graves publicados, se despejarían los graves de esas
    comunas omitidas. Se oculta, de a una, la comuna publicada de menor n hasta
    que el resto sea 0 o de ``minimo`` o más.
    """
    tabla = tabla.copy()
    columnas = [c for c in tabla.columns if c.startswith(prefijos)]
    for region, grupo in tabla.groupby("region"):
        while True:
            visibles = grupo[grupo["graves"].notna()]
            resto = n_region[region] - visibles["n"].sum()
            if resto == 0 or resto >= minimo or visibles.empty:
                break
            ocultar = visibles["n"].idxmin()
            tabla.loc[ocultar, columnas] = np.nan
            grupo = tabla.loc[grupo.index]
    return tabla


# Columnas de una celda que dependen de los graves: con n < 10 van en blanco.
COLUMNAS_HEX_PUBLICAR = (
    "n",
    "graves",
    "pct_grave",
    "pct_grave_suavizado",
    "gi_z",
    "gi_p",
    "clase",
    "gi_z_conteo",
    "clase_conteo",
)


def publicar_hexagonos(
    tabla: pd.DataFrame,
    lado_m: float,
    extra=(),
    minimo: int = MINIMO_PUBLICAR,
    k_vecinos: int = 6,
) -> pd.DataFrame:
    """Tabla de hexágonos para publicar: centro en grados y nada por siniestro.

    Usa solo ``hex_id``, ``n``, ``graves`` y las columnas de ``extra``. El %
    suavizado y Gi* (por % suavizado y por conteo) se recalculan **solo con
    las celdas con n >= minimo**: la vecindad KNN se arma entre ellas y el
    suavizado estima sus parámetros con ellas. Así ningún valor publicado
    depende de los graves de una celda chica. (Si la z de una celda publicada
    sumara vecinas chicas, sus graves se despejarían con mínimos cuadrados.)

    Las celdas con ``n < minimo`` quedan solo con ``hex_id``, ``lado_m``,
    centro, ``extra`` y ``n``. Exige ``n >= MINIMO_HEXAGONO`` en todas.
    """
    if (tabla["n"] < MINIMO_HEXAGONO).any():
        raise ValueError(f"hay hexágonos con n < {MINIMO_HEXAGONO}")
    base = tabla[["hex_id", *extra, "n", "graves"]].reset_index(drop=True)
    grandes = base[base["n"] >= minimo].reset_index(drop=True)
    grandes["x_centro"], grandes["y_centro"] = centro_hexagono(
        grandes["hex_id"], lado_m
    )
    grandes["pct_grave"] = grandes["graves"] / grandes["n"] * 100
    grandes["pct_grave_suavizado"] = tasa_suavizada(grandes["graves"], grandes["n"])
    tasa = hot_spots_gi(grandes, "pct_grave_suavizado", k_vecinos=k_vecinos)
    conteo = hot_spots_gi(grandes, "graves", k_vecinos=k_vecinos)
    tasa["gi_z_conteo"] = conteo["gi_z"]
    tasa["clase_conteo"] = conteo["clase"]
    salida = base[["hex_id", *extra, "n"]].merge(
        tasa[["hex_id", *COLUMNAS_HEX_PUBLICAR[1:]]], on="hex_id", how="left"
    )
    salida["graves"] = salida["graves"].astype(float)
    salida["lado_m"] = lado_m
    salida["lat_centro"], salida["lon_centro"] = centro_latlon(salida["hex_id"], lado_m)
    identidad = ["hex_id", "lado_m", "lat_centro", "lon_centro", *extra]
    return salida[identidad + list(COLUMNAS_HEX_PUBLICAR)].round(4)


# Columnas que sí se publican de los hexágonos de 250 m de Arica de la
# experimentación: identidad, n, etiqueta y clases Gi*. Los graves, los %, el
# IC y las z de estas tablas cuentan solo el entrenamiento; la app publica el %
# de todos los siniestros en los mismos ``hex_id``, y restando ambos se
# despejarían los graves de la parte de prueba.
COLUMNAS_HEX_ARICA_PUBLICAS = (
    "hex_id",
    "lado_m",
    "lat_centro",
    "lon_centro",
    "n",
    "etiqueta",
    "clase",
    "clase_conteo",
    "es_caliente_tasa",
    "es_caliente_conteo",
    "es_frio_tasa",
)


def sin_graves_hexagonos(tabla: pd.DataFrame) -> pd.DataFrame:
    """Deja de una tabla de hexágonos de Arica solo lo publicable (sin graves)."""
    return tabla[[c for c in COLUMNAS_HEX_ARICA_PUBLICAS if c in tabla.columns]]


def fusionar_chicas(
    etiquetas: np.ndarray, destino, minimo: int = MINIMO_PUBLICAR
) -> np.ndarray:
    """Une a ``destino`` las etiquetas con menos de ``minimo`` filas.

    La etiqueta unida se llama ``"destino+chica"``. Sirve para publicar una
    tabla por clase sin filas ocultas cuyos graves salgan por diferencia con
    el total.
    """
    etiquetas = np.asarray(etiquetas, dtype=object)
    valores, conteos = np.unique(etiquetas, return_counts=True)
    chicas = [v for v, c in zip(valores, conteos) if c < minimo and v != destino]
    if not chicas:
        return etiquetas.copy()
    nombre = "+".join([str(destino), *map(str, chicas)])
    unidas = np.isin(etiquetas, [destino, *chicas])
    if unidas.sum() < minimo:
        raise ValueError("la unión sigue con menos de mínimo filas")
    salida = etiquetas.copy()
    salida[unidas] = nombre
    return salida
