"""Reglas de asociación de la experimentación (tarea 6).

Reúne lo que necesita ``notebooks/e04_reglas.ipynb``:

- ``transacciones_nacionales``: ítems ``atributo=valor`` con el mismo formato
  que ``datos/procesados/transacciones_reglas.csv``, para cualquier fila de la
  base nacional. Nunca agrega el objetivo: ``grave`` va aparte, como vector, y
  solo puede ser consecuente.
- ``MatrizItems`` y ``minar_hacia_grave``: matriz booleana empaquetada en bits
  y Apriori por niveles que cuenta en bits solo las reglas ``X -> grave=1``.
  Con soporte mínimo en conteo da las mismas reglas que FP-Growth de
  ``siniestros.reglas`` sin materializar los 300 mil conjuntos de otros
  consecuentes, y escala a las 289 mil filas del país.
- ``seleccionar_reglas``: los filtros de la referencia (notebook 06) con
  umbrales configurables: conteo, percentiles, Fisher con Benjamini-Hochberg,
  repetición por año y diversificación por cobertura.
- ``reglas_como_clasificador`` y ``cv_reglas``: las reglas como puntaje
  (confianza máxima de las reglas que cumple) en los pliegues de ``cv_arica``,
  minando dentro de cada pliegue.
- ``subgrupos_wracc``: descubrimiento de subgrupos con ``pysubgroup``.
- ``contraste_arica_pais`` y las funciones de privacidad
  (``filtrar_publicables``, ``pares_con_diferencia_chica``).

Las filas de prueba de Arica solo se leen con ``cargar_arica("prueba",
seccion)``, que exige la sección que devuelve ``abrir_prueba("reglas")``.
"""

import math
import time
from collections.abc import Callable, Iterable, Sequence
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import false_discovery_control, hypergeom
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedKFold

from exp.base_nacional import LLAVE, REGION_ARICA
from siniestros.config import N_PLIEGUES, PROCESADOS, RESULTADOS, SEMILLA
from siniestros.evaluacion import wilson

CARPETA_EXPERIMENTACION = Path(__file__).resolve().parent.parent
CARPETA_RESULTADOS = CARPETA_EXPERIMENTACION / "resultados"
CARPETA_CACHE = CARPETA_EXPERIMENTACION / "datos" / "e04_cache"
RUTA_BASE_NACIONAL = CARPETA_EXPERIMENTACION / "datos" / "base_nacional.csv"
RUTA_TRANSACCIONES = PROCESADOS / "transacciones_reglas.csv"
RUTA_VISTA = PROCESADOS / "vista_clasificacion.csv"
CARPETA_REGLAS_REFERENCIA = RESULTADOS / "reglas"

N_MINIMO_PUBLICAR = 10
OBJETIVO = "grave=1"
SUFIJOS_DESCONOCIDO = ("=desconocido", "=desconocida")

# --- Ítems ---------------------------------------------------------------------

# Mismos cortes que el notebook 03 (transacciones_reglas.csv).
CORTES_HORA = [-1, 6, 12, 19, 23]
ETIQUETAS_FRANJA = ["madrugada", "manana", "tarde", "noche"]
CORTES_EDAD = [0, 24, 44, 64, 120]
ETIQUETAS_EDAD = ["<25", "25-44", "45-64", "65+"]

# Atributo del ítem -> columna de la base nacional.
ORIGEN_ITEMS = {
    "franja": "hora",
    "dia": "dia_semana",
    "zona": "zona",
    "tipo": "tipo_grupo",
    "causa": "causa_grupo",
    "ubicacion": "ubicacion_grupo",
    "edad": "edad_conductor",
    "sexo": "sexo_conductor",
    "vehiculo": "vehiculo_grupo",
    "simetria": "simetria_vehicular",
    "tipo_detalle": "tipo_detalle",
    "n_vehiculos": "n_vehiculos",
    "servicio": "servicio_grupo",
}
# Banderas 0/1: dan un ítem solo cuando valen 1 (todas sus columnas en 1).
BANDERAS = {
    "motocicleta": ["motocicleta"],
    "bicicleta": ["bicicleta"],
    "hay_pesado": ["hay_pesado"],
    "hay_bus": ["hay_bus"],
    "hay_moto": ["hay_moto"],
    "hay_bici": ["hay_bici"],
    "moto_y_pesado": ["hay_moto", "hay_pesado"],
}

# Ítems actuales sin OSM: los que existen en todo el país.
ATRIBUTOS_NACIONALES = [
    "franja",
    "dia",
    "zona",
    "tipo",
    "causa",
    "ubicacion",
    "edad",
    "sexo",
    "vehiculo",
    "simetria",
    "motocicleta",
    "bicicleta",
]
ATRIBUTOS_OSM = ["clase_via", "maxspeed", "dist_colegio", "dist_salud"]
ATRIBUTOS_SIMPLES = ["tipo", "causa", "zona", "vehiculo", "franja"]
ATRIBUTOS_COMPOSICION = [
    "n_vehiculos",
    "servicio",
    "hay_pesado",
    "hay_bus",
    "moto_y_pesado",
]
ATRIBUTOS_COLISION = [
    "tipo_detalle",
    "causa",
    "zona",
    "franja",
    "dia",
    "edad",
    "sexo",
    "vehiculo",
    "simetria",
    "n_vehiculos",
    "servicio",
    "hay_pesado",
    "hay_bus",
    "hay_moto",
    "hay_bici",
    "moto_y_pesado",
]
ATRIBUTOS_TODOS = list(ORIGEN_ITEMS) + list(BANDERAS)
COLUMNAS_BASE_ITEMS = sorted(
    {ORIGEN_ITEMS[a] for a in ORIGEN_ITEMS}
    | {c for columnas in BANDERAS.values() for c in columnas}
    | {"edad_desconocida"}
)
SEGMENTO_COLISIONES = ("COLISION", "CHOQUE")


def _valores_atributo(base: pd.DataFrame, atributo: str) -> pd.Series:
    """Valor de texto de un atributo, como en el notebook 03."""
    columna = base[ORIGEN_ITEMS[atributo]]
    if atributo == "franja":
        return pd.cut(columna, CORTES_HORA, labels=ETIQUETAS_FRANJA).astype(str)
    if atributo == "edad":
        tramos = pd.cut(columna, CORTES_EDAD, labels=ETIQUETAS_EDAD).astype(object)
        # Fuera de los tramos (edad 0, solo en otras regiones) cuenta como
        # desconocida; en Arica no ocurre.
        conocida = (base["edad_desconocida"].to_numpy() == 0) & tramos.notna()
        return tramos.where(conocida, "desconocida").astype(str)
    if atributo == "n_vehiculos":
        numero = pd.to_numeric(columna, errors="coerce")
        return pd.Series(
            np.where(numero >= 3, "3+", numero.astype("Int64").astype(str)),
            index=base.index,
        )
    # Como astype(str) del notebook 03: un nulo se escribe «nan».
    return columna.astype(object).where(columna.notna(), "nan").astype(str)


def transacciones_nacionales(base: pd.DataFrame, columnas: list[str]) -> pd.Series:
    """Ítems ``atributo=valor`` separados por ``;`` para cada fila de ``base``.

    ``columnas`` son nombres de atributos (claves de ``ORIGEN_ITEMS`` o de
    ``BANDERAS``). El formato es el de ``transacciones_reglas.csv``: espacios
    por ``_`` y banderas solo cuando valen 1. Nunca incluye ``grave``.
    """
    partes = []
    for atributo in columnas:
        if atributo in BANDERAS:
            activa = np.logical_and.reduce(
                [base[c].to_numpy() == 1 for c in BANDERAS[atributo]]
            )
            partes.append(np.where(activa, f"{atributo}=1", ""))
        elif atributo in ORIGEN_ITEMS:
            valores = _valores_atributo(base, atributo).str.replace(" ", "_")
            partes.append((atributo + "=" + valores).to_numpy())
        else:
            raise ValueError(f"atributo desconocido: {atributo!r}")
    textos = [";".join(item for item in fila if item) for fila in zip(*partes)]
    return pd.Series(textos, index=base.index, dtype=object)


def filtrar_atributos(items: pd.Series, atributos: Iterable[str]) -> pd.Series:
    """Deja solo los ítems cuyos atributos están en ``atributos``."""
    permitidos = set(atributos)
    return items.map(
        lambda texto: ";".join(
            i for i in texto.split(";") if i and i.split("=")[0] in permitidos
        )
    )


def unir_items(*series: pd.Series) -> pd.Series:
    """Une varias columnas de ítems fila a fila."""
    unidas = series[0]
    for otra in series[1:]:
        unidas = unidas + ";" + otra
    return unidas.str.strip(";").str.replace(";;", ";", regex=False)


def atributo(item: str) -> str:
    return item.split("=")[0]


def solo_desconocidos(items: Iterable[str]) -> bool:
    return all(item.endswith(SUFIJOS_DESCONOCIDO) for item in items)


def texto_antecedente(items: Iterable[str]) -> str:
    return " + ".join(sorted(items))


def items_de_texto(antecedente: str) -> tuple[str, ...]:
    return tuple(sorted(antecedente.split(" + ")))


# --- Carga de datos ------------------------------------------------------------


def items_arica(datos: pd.DataFrame, atributos: list[str]) -> pd.Series:
    """Ítems de ``atributos`` para filas de Arica, desde la base nacional.

    ``datos`` trae la llave (``anio`` e ``id_siniestro``); el resultado sigue
    su orden. Sirve para ítems que no están en ``transacciones_reglas.csv``
    (detalle del tipo, ``hay_moto``) y que existen igual en el país.
    """
    columnas = LLAVE + ["region"] + COLUMNAS_BASE_ITEMS
    base = pd.read_csv(RUTA_BASE_NACIONAL, usecols=columnas, encoding="utf-8-sig")
    base = base[base["region"] == REGION_ARICA].reset_index(drop=True)
    base["items_pedidos"] = transacciones_nacionales(base, atributos)
    unida = datos[LLAVE].merge(
        base[LLAVE + ["items_pedidos"]], on=LLAVE, how="left", validate="one_to_one"
    )
    if unida["items_pedidos"].isna().any():
        raise ValueError("hay filas de Arica sin ítems en la base nacional")
    return pd.Series(unida["items_pedidos"].to_numpy(), index=datos.index)


def _leer_arica() -> pd.DataFrame:
    """Todas las filas de Arica, en el orden de ``vista_clasificacion.csv``."""
    vista = pd.read_csv(
        RUTA_VISTA,
        encoding="utf-8-sig",
        usecols=["id_siniestro", "anio", "particion", "grave", "tipo_grupo"],
    )
    transacciones = pd.read_csv(RUTA_TRANSACCIONES, encoding="utf-8-sig")
    datos = vista.merge(
        transacciones[["id_siniestro", "items"]],
        on="id_siniestro",
        how="left",
        validate="one_to_one",
    )
    sin_objetivo = datos["items"].map(
        lambda t: ";".join(i for i in t.split(";") if not i.startswith("grave="))
    )
    datos["items_actuales"] = sin_objetivo
    composicion = items_arica(datos, ATRIBUTOS_COMPOSICION)
    datos["items_composicion"] = unir_items(sin_objetivo, composicion)
    datos["items_simples"] = filtrar_atributos(sin_objetivo, ATRIBUTOS_SIMPLES)
    return datos.drop(columns="items")


def cargar_arica(particion: str = "entrenamiento", seccion_finalistas=None):
    """Filas de Arica de una partición con sus ítems (sin ``grave=``).

    La prueba exige la sección que devuelve ``abrir_prueba("reglas")``.
    """
    if particion == "prueba" and not seccion_finalistas:
        raise RuntimeError("abre la prueba con abrir_prueba('reglas') primero")
    if particion not in ("entrenamiento", "prueba"):
        raise ValueError(f"partición desconocida: {particion!r}")
    datos = _leer_arica()
    return datos[datos["particion"] == particion].reset_index(drop=True)


def cargar_pais(particion: str, atributos: list[str], solo_segmento: bool = False):
    """Filas del país sin Arica de una partición: ítems, grave, año y tipo.

    ``prueba`` es el 20 % del resto del país (no la prueba de Arica).
    """
    columnas = ["anio", "region", "particion", "grave"] + COLUMNAS_BASE_ITEMS
    base = pd.read_csv(RUTA_BASE_NACIONAL, usecols=columnas, encoding="utf-8-sig")
    base = base[(base["region"] != REGION_ARICA) & (base["particion"] == particion)]
    if solo_segmento:
        base = base[base["tipo_grupo"].isin(SEGMENTO_COLISIONES)]
    base = base.reset_index(drop=True)
    return pd.DataFrame(
        {
            "anio": base["anio"].to_numpy(),
            "grave": base["grave"].to_numpy().astype(bool),
            "tipo_grupo": base["tipo_grupo"].to_numpy(),
            "items": transacciones_nacionales(base, atributos).to_numpy(),
        }
    )


# --- Matriz de ítems en bits ---------------------------------------------------


class MatrizItems:
    """Matriz booleana filas × ítems, con las columnas empaquetadas en bits."""

    def __init__(self, densa: np.ndarray, nombres: list[str]):
        self.densa = np.asarray(densa, dtype=bool)
        self.nombres = list(nombres)
        self.indice = {nombre: j for j, nombre in enumerate(self.nombres)}
        self._bits = None

    @classmethod
    def desde_items(cls, items: pd.Series, vocabulario: list[str] | None = None):
        """Matriz desde textos ``a=1;b=2``; ``vocabulario`` fija las columnas."""
        textos = list(items)
        if vocabulario is None:
            vocabulario = sorted({i for t in textos for i in t.split(";") if i})
        indice = {nombre: j for j, nombre in enumerate(vocabulario)}
        filas, columnas = [], []
        for fila, texto in enumerate(textos):
            for item in texto.split(";"):
                j = indice.get(item)
                if j is not None:
                    filas.append(fila)
                    columnas.append(j)
        densa = np.zeros((len(textos), len(vocabulario)), dtype=bool)
        densa[filas, columnas] = True
        return cls(densa, vocabulario)

    @property
    def n(self) -> int:
        return self.densa.shape[0]

    @property
    def bits(self) -> np.ndarray:
        """Columnas empaquetadas: forma (ítems, bytes)."""
        if self._bits is None:
            self._bits = np.ascontiguousarray(np.packbits(self.densa, axis=0).T)
        return self._bits

    def filas(self, posiciones) -> "MatrizItems":
        return MatrizItems(self.densa[np.asarray(posiciones)], self.nombres)

    def cobertura(self, items: Iterable[str]) -> np.ndarray:
        """Filas que cumplen todos los ítems (falso si alguno no existe)."""
        items = list(items)
        if any(item not in self.indice for item in items):
            return np.zeros(self.n, dtype=bool)
        columnas = [self.indice[item] for item in items]
        return self.densa[:, columnas].all(axis=1)


def _contar(bits: np.ndarray, candidatos: np.ndarray, bits_grave: np.ndarray):
    """n del antecedente y graves cubiertos de cada candidato (por bloques)."""
    n_bytes = bits.shape[1]
    bloque = max(1, int(64e6 // max(n_bytes, 1)))
    n_ant = np.empty(len(candidatos), dtype=np.int64)
    n_g = np.empty(len(candidatos), dtype=np.int64)
    for inicio in range(0, len(candidatos), bloque):
        sub = candidatos[inicio : inicio + bloque]
        cubre = bits[sub[:, 0]].copy()
        for k in range(1, sub.shape[1]):
            np.bitwise_and(cubre, bits[sub[:, k]], out=cubre)
        n_ant[inicio : inicio + bloque] = np.bitwise_count(cubre).sum(
            axis=1, dtype=np.int64
        )
        np.bitwise_and(cubre, bits_grave, out=cubre)
        n_g[inicio : inicio + bloque] = np.bitwise_count(cubre).sum(
            axis=1, dtype=np.int64
        )
    return n_ant, n_g


def minar_hacia_grave(
    matriz: MatrizItems, grave, min_graves: int, max_antecedente: int
) -> pd.DataFrame:
    """Todas las reglas ``X -> grave=1`` con al menos ``min_graves`` graves.

    Apriori por niveles: un antecedente de largo k se evalúa solo si todos sus
    subconjuntos de largo k - 1 alcanzan el mínimo. No combina dos valores del
    mismo atributo (son excluyentes). Devuelve una fila por antecedente con
    ``items`` (tupla ordenada), ``antecedente``, ``largo``, ``n_antecedente``,
    ``n_graves``, ``soporte``, ``confianza`` y ``lift``.
    """
    grave = np.asarray(grave, dtype=bool)
    n_total = grave.size
    tasa_base = grave.mean()
    bits = matriz.bits
    bits_grave = np.packbits(grave)
    atributos = np.array([atributo(n) for n in matriz.nombres])

    todos = np.arange(len(matriz.nombres)).reshape(-1, 1)
    n_ant, n_g = _contar(bits, todos, bits_grave)
    frecuentes = n_g >= min_graves
    nivel = [(int(j),) for j in np.flatnonzero(frecuentes)]
    unos = [j for (j,) in nivel]
    resultados = [(t, a, g) for t, a, g in zip(nivel, n_ant[frecuentes], n_g[frecuentes])]

    for largo in range(2, max_antecedente + 1):
        anteriores = set(nivel)
        candidatos = []
        for tupla in nivel:
            usados = {atributos[i] for i in tupla}
            for j in unos:
                if j <= tupla[-1] or atributos[j] in usados:
                    continue
                nueva = tupla + (j,)
                if largo > 2 and not all(
                    sub in anteriores for sub in combinations(nueva, largo - 1)
                ):
                    continue
                candidatos.append(nueva)
        if not candidatos:
            break
        arreglo = np.array(candidatos, dtype=np.int64)
        n_ant, n_g = _contar(bits, arreglo, bits_grave)
        frecuentes = n_g >= min_graves
        nivel = [candidatos[i] for i in np.flatnonzero(frecuentes)]
        resultados.extend(
            zip(nivel, n_ant[frecuentes].tolist(), n_g[frecuentes].tolist())
        )
        if not nivel:
            break

    nombres = matriz.nombres
    items = [tuple(nombres[i] for i in tupla) for tupla, _, _ in resultados]
    tabla = pd.DataFrame(
        {
            "items": items,
            "antecedente": [" + ".join(t) for t in items],
            "largo": [len(t) for t in items],
            "n_antecedente": np.array([a for _, a, _ in resultados], dtype=np.int64),
            "n_graves": np.array([g for _, _, g in resultados], dtype=np.int64),
        }
    )
    tabla["soporte"] = tabla["n_graves"] / n_total
    tabla["confianza"] = tabla["n_graves"] / tabla["n_antecedente"]
    tabla["lift"] = tabla["confianza"] / tasa_base
    return tabla


def sin_redundancia_rapida(tabla: pd.DataFrame) -> pd.DataFrame:
    """Igual que ``siniestros.reglas.sin_redundancia``, con búsqueda por subconjuntos.

    Descarta una regla si otra de la tabla, con antecedente subconjunto propio
    del suyo, tiene lift igual o mayor.
    """
    lift_de = dict(zip(tabla["items"].map(frozenset), tabla["lift"]))
    conservar = []
    for items, lift in zip(tabla["items"], tabla["lift"]):
        redundante = False
        for largo in range(1, len(items)):
            for sub in combinations(items, largo):
                otro = lift_de.get(frozenset(sub))
                if otro is not None and otro >= lift:
                    redundante = True
                    break
            if redundante:
                break
        conservar.append(not redundante)
    return tabla[np.array(conservar, dtype=bool)].reset_index(drop=True)


def fisher_bh_conteos(n_antecedente, n_graves, n_total: int, total_graves: int):
    """Fisher unilateral (hipergeométrica) y Benjamini-Hochberg desde conteos."""
    n_antecedente = np.asarray(n_antecedente, dtype=np.int64)
    n_graves = np.asarray(n_graves, dtype=np.int64)
    if n_antecedente.size == 0:
        return pd.DataFrame({"p_fisher": [], "q_bh": []})
    p = hypergeom.sf(n_graves - 1, n_total, total_graves, n_antecedente)
    p = np.clip(p, 0.0, 1.0)
    q = false_discovery_control(p, method="bh")
    return pd.DataFrame({"p_fisher": p, "q_bh": q})


def metricas_por_anio(
    matriz: MatrizItems, grave, anios, antecedentes: Sequence[tuple]
) -> pd.DataFrame:
    """n, graves, confianza y lift de cada regla en cada año (formato largo)."""
    grave = np.asarray(grave, dtype=bool)
    anios = np.asarray(anios)
    filas = []
    for anio in sorted(np.unique(anios)):
        en_anio = anios == anio
        sub = matriz.filas(np.flatnonzero(en_anio))
        grave_anio = grave[en_anio]
        tasa = grave_anio.mean()
        for items in antecedentes:
            cubre = sub.cobertura(items)
            n = int(cubre.sum())
            g = int((cubre & grave_anio).sum())
            confianza = g / n if n else np.nan
            filas.append(
                {
                    "antecedente": texto_antecedente(items),
                    "anio": int(anio),
                    "n_antecedente": n,
                    "n_graves": g,
                    "confianza": confianza,
                    "lift": confianza / tasa if n and tasa else np.nan,
                }
            )
    return pd.DataFrame(filas)


def diversificar_bits(
    matriz: MatrizItems,
    antecedentes,
    max_jaccard: float,
    max_reglas: int,
    previas: Sequence[np.ndarray] | None = None,
) -> list[int]:
    """Igual que ``siniestros.reglas.diversificar`` sobre ``MatrizItems``.

    Con ``previas`` (coberturas ya publicadas en el mismo ámbito) salta además
    las reglas que no pasan ``filtrar_publicables`` frente a ellas y a las ya
    elegidas, y sigue con la siguiente candidata.
    """
    elegidas: list[int] = []
    coberturas: list[np.ndarray] = []
    for posicion, items in enumerate(antecedentes):
        if len(elegidas) == max_reglas:
            break
        cubre = matriz.cobertura(items)
        parecida = any(
            (cubre & otra).sum() / (cubre | otra).sum() >= max_jaccard
            for otra in coberturas
        )
        if not parecida and previas is not None:
            parecida = not filtrar_publicables([cubre], list(previas) + coberturas)[0]
        if not parecida:
            elegidas.append(posicion)
            coberturas.append(cubre)
    return elegidas


# --- Selección de reglas -------------------------------------------------------

# Filtros del notebook 06 (la referencia del proyecto).
CONFIG_REFERENCIA = {
    "min_soporte": 0.005,  # fracción de siniestros con antecedente y grave
    "min_graves": 0,  # graves cubiertos, en conteo
    "min_n_antecedente": 0,
    "max_antecedente": 3,
    "min_conf_base": 0.25,  # confianza de las candidatas (base del percentil)
    "min_conf": 0.25,
    "min_lift": 1.5,
    "lift_percentil": None,  # p. ej. 90: lift >= percentil de las candidatas
    "q_max": 0.05,
    "min_anios": 4,  # años (de 5) con lift > 1; 0 desactiva el filtro
    "orden": "lift",  # o "wilson_inf": límite inferior de la confianza
    "max_jaccard": 0.5,
    "max_reglas": 15,
}


def _min_graves(config: dict, n_total: int) -> int:
    por_soporte = math.ceil(config["min_soporte"] * n_total - 1e-9)
    return max(1, por_soporte, int(config["min_graves"]))


def filtrar_reglas(matriz: MatrizItems, grave, anios, config: dict) -> dict:
    """Pasos de la referencia hasta las reglas que se repiten (sin diversificar).

    Devuelve ``repetidas`` (candidatas a final), ``significativas`` (tras
    Fisher, con ``anios_lift_mayor_1`` y ``se_repite``), los conteos de
    ``pasos`` y los umbrales usados.
    """
    config = {**CONFIG_REFERENCIA, **config}
    grave = np.asarray(grave, dtype=bool)
    n_total = grave.size
    total_graves = int(grave.sum())
    minadas = minar_hacia_grave(
        matriz, grave, _min_graves(config, n_total), config["max_antecedente"]
    )
    pasos = {"minadas": len(minadas)}
    tabla = minadas[~minadas["items"].map(solo_desconocidos)]
    tabla = tabla[tabla["n_antecedente"] >= config["min_n_antecedente"]]
    pasos["informativas_y_n_minimo"] = len(tabla)
    tabla = tabla[tabla["confianza"] >= config["min_conf_base"]]
    pasos["confianza_base"] = len(tabla)
    umbral_lift = config["min_lift"]
    if config["lift_percentil"] is not None and len(tabla):
        percentil = np.percentile(tabla["lift"], config["lift_percentil"])
        umbral_lift = max(umbral_lift, float(percentil))
    tabla = tabla[
        (tabla["confianza"] >= config["min_conf"]) & (tabla["lift"] >= umbral_lift)
    ]
    pasos["confianza_y_lift"] = len(tabla)
    tabla = sin_redundancia_rapida(tabla.reset_index(drop=True))
    pasos["sin_redundancia"] = len(tabla)
    significancia = fisher_bh_conteos(
        tabla["n_antecedente"], tabla["n_graves"], n_total, total_graves
    )
    tabla = pd.concat([tabla, significancia], axis=1)
    tabla = tabla[tabla["q_bh"] < config["q_max"]].reset_index(drop=True)
    pasos["significativas"] = len(tabla)

    por_anio = metricas_por_anio(matriz, grave, anios, list(tabla["items"]))
    if len(tabla):
        conteo = (
            por_anio.assign(mayor=por_anio["lift"] > 1)
            .groupby("antecedente")["mayor"]
            .sum()
        )
        tabla["anios_lift_mayor_1"] = conteo.reindex(tabla["antecedente"]).to_numpy()
    else:
        tabla["anios_lift_mayor_1"] = pd.Series(dtype=int)
    tabla["se_repite"] = tabla["anios_lift_mayor_1"] >= config["min_anios"]
    repetidas = tabla[tabla["se_repite"]].reset_index(drop=True)
    pasos["se_repiten"] = len(repetidas)
    return {
        "repetidas": repetidas,
        "significativas": tabla,
        "por_anio": por_anio,
        "pasos": pasos,
        "umbral_lift": umbral_lift,
        "tasa_base": total_graves / n_total,
        "n_total": n_total,
    }


def agregar_wilson(tabla: pd.DataFrame) -> pd.DataFrame:
    """Columnas ``ic_inf`` e ``ic_sup`` (Wilson 95 %) de la confianza."""
    tabla = tabla.copy()
    limites = [
        wilson(int(g), int(n)) for g, n in zip(tabla["n_graves"], tabla["n_antecedente"])
    ]
    tabla["ic_inf"] = [a for a, _ in limites]
    tabla["ic_sup"] = [b for _, b in limites]
    return tabla


def elegir_finales(
    matriz: MatrizItems, repetidas: pd.DataFrame, config: dict, previas=None
):
    """Ordena las candidatas y elige las de cobertura distinta.

    ``previas``: coberturas ya publicadas; ver ``diversificar_bits``.
    """
    config = {**CONFIG_REFERENCIA, **config}
    tabla = agregar_wilson(repetidas)
    clave = "lift" if config["orden"] == "lift" else "ic_inf"
    tabla = tabla.sort_values(
        [clave, "antecedente"], ascending=[False, True], kind="mergesort"
    ).reset_index(drop=True)
    posiciones = diversificar_bits(
        matriz,
        list(tabla["items"]),
        config["max_jaccard"],
        config["max_reglas"],
        previas,
    )
    return tabla.iloc[posiciones].reset_index(drop=True)


def seleccionar_reglas(matriz: MatrizItems, grave, anios, config: dict) -> dict:
    """Filtros completos: ``filtrar_reglas`` y luego ``elegir_finales``."""
    resultado = filtrar_reglas(matriz, grave, anios, config)
    resultado["finales"] = elegir_finales(matriz, resultado["repetidas"], config)
    resultado["pasos"]["finales"] = len(resultado["finales"])
    return resultado


def reglas_triviales(
    matriz: MatrizItems, grave, items: Sequence[str]
) -> pd.DataFrame:
    """Reglas de un ítem (p. ej. ``tipo=ATROPELLO``) con sus métricas."""
    grave = np.asarray(grave, dtype=bool)
    tasa = grave.mean()
    filas = []
    for item in items:
        cubre = matriz.cobertura([item])
        n = int(cubre.sum())
        g = int((cubre & grave).sum())
        filas.append(
            {
                "items": (item,),
                "antecedente": item,
                "largo": 1,
                "n_antecedente": n,
                "n_graves": g,
                "soporte": g / grave.size,
                "confianza": g / n if n else np.nan,
                "lift": (g / n) / tasa if n else np.nan,
            }
        )
    return pd.DataFrame(filas)


# --- Reglas como clasificador --------------------------------------------------


def puntaje_matriz(
    matriz: MatrizItems, antecedentes, confianzas, tasa_base: float
) -> np.ndarray:
    """Confianza máxima de las reglas que cumple cada fila, o la tasa base."""
    maximo = np.full(matriz.n, -np.inf)
    for items, confianza in zip(antecedentes, confianzas):
        cubre = matriz.cobertura(items)
        maximo[cubre] = np.maximum(maximo[cubre], confianza)
    return np.where(np.isfinite(maximo), maximo, tasa_base)


def reglas_como_clasificador(
    reglas: pd.DataFrame, items: pd.Series, tasa_base: float | None = None
) -> np.ndarray:
    """Puntaje por siniestro para evaluar las reglas con PR-AUC.

    Es la confianza máxima de las reglas cuyo antecedente cumple el siniestro;
    si no cumple ninguna, la tasa base (``tasa_base`` o
    ``reglas.attrs["tasa_base"]``). ``reglas`` trae ``antecedente`` (texto
    ``a=1 + b=2``) o ``items`` (tupla) y ``confianza``.
    """
    if tasa_base is None:
        tasa_base = reglas.attrs.get("tasa_base")
    if tasa_base is None:
        raise ValueError("falta la tasa base")
    if "items" in reglas.columns:
        antecedentes = list(reglas["items"])
    else:
        antecedentes = [items_de_texto(a) for a in reglas["antecedente"]]
    vocabulario = sorted({i for a in antecedentes for i in a})
    matriz = MatrizItems.desde_items(items, vocabulario)
    return puntaje_matriz(matriz, antecedentes, reglas["confianza"], tasa_base)


def pliegues_arica(y) -> list[tuple[np.ndarray, np.ndarray]]:
    """Mismos pliegues que ``exp.protocolo.cv_arica``."""
    y = np.asarray(y).astype(int)
    division = StratifiedKFold(N_PLIEGUES, shuffle=True, random_state=SEMILLA)
    return list(division.split(np.zeros(len(y)), y))


def pr_auc_por_pliegue(y, prob, mascara=None) -> np.ndarray:
    """PR-AUC de cada pliegue de validación (solo filas de ``mascara``)."""
    y = np.asarray(y).astype(int)
    prob = np.asarray(prob, dtype=float)
    mascara = np.ones(len(y), bool) if mascara is None else np.asarray(mascara)
    valores = []
    for _, validacion in pliegues_arica(y):
        filas = validacion[mascara[validacion]]
        valores.append(average_precision_score(y[filas], prob[filas]))
    return np.array(valores)


def cv_reglas(
    matriz: MatrizItems,
    grave,
    anios,
    ajustar: Callable[[MatrizItems, np.ndarray, np.ndarray], dict],
) -> dict:
    """Puntaje fuera de pliegue de un método de reglas en la CV de Arica.

    ``ajustar(matriz_ajuste, grave_ajuste, anios_ajuste)`` mina y selecciona
    solo con la parte de ajuste del pliegue y devuelve un diccionario con
    ``puntuar(matriz_validacion) -> np.ndarray`` y, si aplica, ``finales``.
    La parte de validación no participa en ningún umbral.
    """
    grave = np.asarray(grave, dtype=bool)
    anios = np.asarray(anios)
    oof = np.full(grave.size, np.nan)
    por_pliegue = []
    inicio = time.perf_counter()
    for ajuste, validacion in pliegues_arica(grave):
        ajustado = ajustar(matriz.filas(ajuste), grave[ajuste], anios[ajuste])
        oof[validacion] = ajustado["puntuar"](matriz.filas(validacion))
        finales = ajustado.get("finales")
        por_pliegue.append(
            {
                "antecedentes": (
                    [] if finales is None else list(finales["antecedente"])
                ),
                "extra": {k: v for k, v in ajustado.items() if k not in ("puntuar", "finales")},
            }
        )
    pr_auc = pr_auc_por_pliegue(grave, oof)
    return {
        "oof": oof,
        "pr_auc_pliegues": pr_auc,
        "pr_auc_cv": float(pr_auc.mean()),
        "sd_cv": float(pr_auc.std(ddof=1)),
        "pr_auc_oof": float(average_precision_score(grave, oof)),
        "por_pliegue": por_pliegue,
        "segundos": time.perf_counter() - inicio,
    }


def ajustador_seleccion(config: dict) -> Callable:
    """``ajustar`` para ``cv_reglas`` con los filtros de ``config``."""

    def ajustar(matriz, grave, anios):
        resultado = seleccionar_reglas(matriz, grave, anios, config)
        finales = resultado["finales"]
        tasa = resultado["tasa_base"]

        def puntuar(validacion):
            return puntaje_matriz(validacion, finales["items"], finales["confianza"], tasa)

        return {
            "puntuar": puntuar,
            "finales": finales,
            "repetidas": resultado["repetidas"][
                ["items", "antecedente", "n_antecedente", "n_graves", "confianza", "lift"]
            ],
            "pasos": resultado["pasos"],
            "tasa_base": tasa,
        }

    return ajustar


def ajustador_trivial(items: Sequence[str]) -> Callable:
    """``ajustar`` con reglas de un ítem (líneas base sin minería)."""

    def ajustar(matriz, grave, anios):
        finales = reglas_triviales(matriz, grave, items)
        tasa = float(np.mean(grave))

        def puntuar(validacion):
            return puntaje_matriz(validacion, finales["items"], finales["confianza"], tasa)

        return {"puntuar": puntuar, "finales": finales, "tasa_base": tasa}

    return ajustar


def estabilidad_entre_pliegues(por_pliegue: list[dict]) -> float:
    """Jaccard medio entre los conjuntos de reglas finales de cada par de pliegues."""
    conjuntos = [set(p["antecedentes"]) for p in por_pliegue]
    valores = []
    for a, b in combinations(conjuntos, 2):
        union = a | b
        valores.append(len(a & b) / len(union) if union else np.nan)
    return float(np.nanmean(valores)) if valores else np.nan


# --- Subgrupos (pysubgroup) ----------------------------------------------------


def subgrupos_wracc(
    matriz: MatrizItems,
    grave,
    profundidad: int = 2,
    min_n: int = 50,
    min_graves: int = 10,
    max_subgrupos: int = 15,
) -> pd.DataFrame:
    """Subgrupos con mayor WRAcc (``pysubgroup``, Apriori) hacia ``grave``.

    Cada ítem es un selector ``ítem == True``. Pide más subgrupos de los que
    devuelve y descarta los que cubren menos de ``min_graves`` graves.
    """
    import pysubgroup as ps

    grave = np.asarray(grave, dtype=bool)
    datos = pd.DataFrame(matriz.densa, columns=matriz.nombres)
    datos["__grave__"] = grave
    objetivo = ps.BinaryTarget("__grave__", True)
    espacio = [ps.EqualitySelector(nombre, True) for nombre in matriz.nombres]
    tarea = ps.SubgroupDiscoveryTask(
        datos,
        objetivo,
        espacio,
        qf=ps.WRAccQF(),
        result_set_size=max_subgrupos * 6,
        depth=profundidad,
        constraints=[ps.MinSupportConstraint(min_n)],
    )
    resultado = ps.Apriori(use_numba=False).execute(tarea)
    tasa = grave.mean()
    filas = []
    for _, subgrupo, *_ in resultado.results:
        items = tuple(sorted(s.attribute_name for s in subgrupo.selectors))
        cubre = matriz.cobertura(items)
        n = int(cubre.sum())
        g = int((cubre & grave).sum())
        if n < min_n or g < min_graves:
            continue
        filas.append(
            {
                "items": items,
                "antecedente": texto_antecedente(items),
                "largo": len(items),
                "n_antecedente": n,
                "n_graves": g,
                "confianza": g / n,
                "lift": (g / n) / tasa,
                # WRAcc desde los conteos: igual para coberturas idénticas.
                "wracc": n / grave.size * (g / n - tasa),
                "_cubre": cubre,
            }
        )
    tabla = pd.DataFrame(filas)
    if tabla.empty:
        return tabla
    tabla = tabla.sort_values(
        ["wracc", "largo", "antecedente"],
        ascending=[False, True, True],
        kind="mergesort",
    )
    # Dos descripciones de los mismos siniestros (p. ej. n_vehiculos=1 y
    # simetria=un_conductor) cuentan una vez: queda la más corta.
    elegidas, coberturas = [], []
    for posicion, cubre in enumerate(tabla["_cubre"]):
        if any(np.array_equal(cubre, otra) for otra in coberturas):
            continue
        elegidas.append(posicion)
        coberturas.append(cubre)
    tabla = tabla.iloc[elegidas].drop(columns="_cubre")
    return tabla.head(max_subgrupos).reset_index(drop=True)


def ajustador_subgrupos(**opciones) -> Callable:
    """``ajustar`` para ``cv_reglas`` con subgrupos WRAcc."""

    def ajustar(matriz, grave, anios):
        finales = subgrupos_wracc(matriz, grave, **opciones)
        tasa = float(np.mean(grave))

        def puntuar(validacion):
            return puntaje_matriz(validacion, finales["items"], finales["confianza"], tasa)

        return {"puntuar": puntuar, "finales": finales, "tasa_base": tasa}

    return ajustar


def indicadores(matriz: MatrizItems, antecedentes) -> np.ndarray:
    """Matriz 0/1 filas × reglas (1 si la fila cumple el antecedente)."""
    if not len(antecedentes):
        return np.zeros((matriz.n, 0), dtype=np.float32)
    return np.column_stack([matriz.cobertura(a) for a in antecedentes]).astype(
        np.float32
    )


def ajustador_logistica(config: dict) -> Callable:
    """R09: logística L1 sobre indicadores de las reglas minadas en el pliegue.

    Las reglas son las ``repetidas`` de ``filtrar_reglas`` (antes de
    diversificar). El C de la penalización se elige con una CV interna de 3
    pliegues sobre la parte de ajuste, con PR-AUC.
    """
    from sklearn.linear_model import LogisticRegressionCV

    def ajustar(matriz, grave, anios):
        filtradas = filtrar_reglas(matriz, grave, anios, config)
        antecedentes = list(filtradas["repetidas"]["items"])
        modelo = LogisticRegressionCV(
            Cs=[0.01, 0.03, 0.1, 0.3, 1.0, 3.0],
            l1_ratios=(1.0,),
            solver="liblinear",
            scoring="average_precision",
            cv=StratifiedKFold(3, shuffle=True, random_state=SEMILLA),
            max_iter=2000,
            use_legacy_attributes=True,
        )
        X = indicadores(matriz, antecedentes)
        modelo.fit(X, np.asarray(grave, dtype=int))

        def puntuar(validacion):
            return modelo.predict_proba(indicadores(validacion, antecedentes))[:, 1]

        return {
            "puntuar": puntuar,
            "n_indicadores": len(antecedentes),
            "n_no_nulos": int((np.abs(modelo.coef_) > 0).sum()),
            "c": float(np.ravel(modelo.C_)[0]),
        }

    return ajustar


def cv_hgb_con_reglas(
    X: pd.DataFrame,
    matriz: MatrizItems,
    grave,
    anios,
    params_por_pliegue: list[dict],
    config: dict | None,
) -> dict:
    """R10: HGB del control C01 con las reglas del pliegue como variables 0/1.

    ``X`` son las columnas de C01; ``params_por_pliegue`` los
    hiperparámetros que eligió C01 en cada pliegue. Con ``config=None`` no
    agrega reglas (sirve para comprobar que se reproduce C01).
    """
    from exp.modelos import crear_modelo

    grave = np.asarray(grave, dtype=bool)
    anios = np.asarray(anios)
    numericas = [c for c in X.columns if pd.api.types.is_numeric_dtype(X[c])]
    categoricas = [c for c in X.columns if c not in numericas]
    oof = np.full(grave.size, np.nan)
    n_reglas = []
    inicio = time.perf_counter()
    for (ajuste, validacion), params in zip(pliegues_arica(grave), params_por_pliegue):
        X_ajuste = X.iloc[ajuste].reset_index(drop=True)
        X_validacion = X.iloc[validacion].reset_index(drop=True)
        extra = []
        if config is not None:
            filtradas = filtrar_reglas(
                matriz.filas(ajuste), grave[ajuste], anios[ajuste], config
            )
            antecedentes = list(filtradas["repetidas"]["items"])
            extra = [f"regla_{i}" for i in range(len(antecedentes))]
            ind_ajuste = indicadores(matriz.filas(ajuste), antecedentes)
            ind_validacion = indicadores(matriz.filas(validacion), antecedentes)
            X_ajuste = pd.concat(
                [X_ajuste, pd.DataFrame(ind_ajuste, columns=extra)], axis=1
            )
            X_validacion = pd.concat(
                [X_validacion, pd.DataFrame(ind_validacion, columns=extra)], axis=1
            )
        n_reglas.append(len(extra))
        modelo = crear_modelo("hgb", "sin_corregir", categoricas, numericas + extra, params)
        modelo.fit(X_ajuste, grave[ajuste].astype(int))
        oof[validacion] = modelo.predict_proba(X_validacion)[:, 1]
    pr_auc = pr_auc_por_pliegue(grave, oof)
    return {
        "oof": oof,
        "pr_auc_pliegues": pr_auc,
        "pr_auc_cv": float(pr_auc.mean()),
        "sd_cv": float(pr_auc.std(ddof=1)),
        "pr_auc_oof": float(average_precision_score(grave, oof)),
        "n_reglas": n_reglas,
        "segundos": time.perf_counter() - inicio,
    }


# --- Experimentos de la ronda 1 (plan, sección 5) -----------------------------

ITEMS_TIPO = [
    "tipo=ATROPELLO",
    "tipo=CHOQUE",
    "tipo=COLISION",
    "tipo=OTRO_TIPO",
    "tipo=VOLCADURA",
]
CONFIG_CONTEO = {
    "min_soporte": 0.0,
    "min_graves": 10,
    "min_n_antecedente": 30,
    "q_max": 0.01,
}
EXPERIMENTOS = {
    "REF": {
        "items": "items_actuales",
        "datos": "Arica",
        "metodo": "seleccion",
        "config": {},
        "descripcion": "Referencia del proyecto (notebook 06)",
    },
    "BASE_ATROPELLO": {
        "items": "items_actuales",
        "datos": "Arica",
        "metodo": "trivial",
        "reglas": ["tipo=ATROPELLO"],
        "descripcion": "Línea base trivial: tipo=ATROPELLO -> grave",
    },
    "BASE_TIPO": {
        "items": "items_actuales",
        "datos": "Arica",
        "metodo": "trivial",
        "reglas": ITEMS_TIPO,
        "descripcion": "Línea base trivial: una regla por tipo (tasa por tipo)",
    },
    "R01": {
        "items": "items_actuales",
        "datos": "Arica",
        "metodo": "seleccion",
        "config": {"min_conf": 0.35, "lift_percentil": 90},
        "descripcion": "Lift >= percentil 90 de las candidatas y confianza >= 0,35",
    },
    "R02": {
        "items": "items_actuales",
        "datos": "Arica",
        "metodo": "seleccion",
        "config": CONFIG_CONTEO,
        "descripcion": "Soporte en conteo (>= 30 siniestros, >= 10 graves), q < 0,01",
    },
    "R03": {
        "items": "items_simples",
        "datos": "Arica",
        "metodo": "seleccion",
        "config": {"max_antecedente": 2},
        "descripcion": "Ítems simples (tipo, causa, zona, vehículo, franja), largo 3",
    },
    "R04": {
        "items": "items_composicion",
        "datos": "Arica",
        "metodo": "seleccion",
        "config": {},
        "descripcion": "Ítems actuales más composición de conductores",
    },
    "R05": {
        "items": "items_simples",
        "datos": "País",
        "metodo": "seleccion",
        "config": {**CONFIG_CONTEO, "min_soporte": 0.001},
        "descripcion": "Ítems simples, país sin Arica, soporte 0,001 y filtros de R02",
    },
    "R07": {
        "items": "items_composicion",
        "datos": "Arica",
        "metodo": "subgrupos",
        "opciones": {"profundidad": 2, "min_n": 50, "min_graves": 10},
        "descripcion": "pysubgroup WRAcc, profundidad 2, n >= 50 y graves >= 10",
    },
    "R09": {
        "items": "items_actuales",
        "datos": "Arica",
        "metodo": "logistica",
        "config": CONFIG_CONTEO,
        "descripcion": "Logística L1 sobre indicadores de las reglas de R02",
    },
    "R10": {
        "items": "items_composicion",
        "datos": "Arica",
        "metodo": "hgb",
        "config": {},
        "descripcion": "HGB de C01 más las reglas de R04 como variables 0/1",
    },
}
# Conjuntos de reglas que compiten por la ronda 2 (las líneas base, el
# contraste, el segmento y los modelos se informan aparte).
CONJUNTOS_DE_REGLAS = ["REF", "R01", "R02", "R03", "R04", "R05", "R07"]


def ajustador_de(experimento: dict) -> Callable:
    metodo = experimento["metodo"]
    if metodo == "seleccion":
        return ajustador_seleccion(experimento["config"])
    if metodo == "trivial":
        return ajustador_trivial(experimento["reglas"])
    if metodo == "subgrupos":
        return ajustador_subgrupos(**experimento["opciones"])
    if metodo == "logistica":
        return ajustador_logistica(experimento["config"])
    raise ValueError(f"método sin ajustador por pliegue: {metodo!r}")


def resumen_conjunto(finales: pd.DataFrame, pct_se_repite: float) -> dict:
    """Columnas del comparativo para un conjunto de reglas ajustado."""
    if finales is None or finales.empty:
        return {
            "n_reglas": 0,
            "lift_mediano": np.nan,
            "conf_mediana": np.nan,
            "soporte_min_n": np.nan,
            "pct_se_repite": pct_se_repite,
        }
    return {
        "n_reglas": len(finales),
        "lift_mediano": float(finales["lift"].median()),
        "conf_mediana": float(finales["confianza"].median()),
        "soporte_min_n": int(finales["n_antecedente"].min()),
        "pct_se_repite": pct_se_repite,
    }


def pct_repite(matriz: MatrizItems, grave, anios, tabla: pd.DataFrame, minimo=4):
    """% de reglas con lift > 1 en al menos ``minimo`` de los años."""
    if tabla is None or tabla.empty:
        return np.nan
    por_anio = metricas_por_anio(matriz, grave, anios, list(tabla["items"]))
    conteo = por_anio.assign(m=por_anio["lift"] > 1).groupby("antecedente")["m"].sum()
    return float((conteo >= minimo).mean() * 100)


# --- Contraste Arica-país ------------------------------------------------------


def contraste_arica_pais(reglas_arica: pd.DataFrame, reglas_pais: pd.DataFrame):
    """Lift de cada regla en Arica y en el país sin Arica, y su razón con IC.

    Cada tabla trae ``antecedente``, ``n_antecedente`` y ``n_graves``, y en
    ``attrs`` ``n_total`` y ``tasa_base`` de su ámbito. El IC 95 % de la razón
    de lifts usa el método delta sobre el logaritmo, con las cuatro
    proporciones (dos confianzas y dos tasas base) tratadas como
    independientes; con 0 graves se suma 0,5 (corrección de Haldane).
    """
    columnas = ["antecedente", "n_antecedente", "n_graves"]
    tabla = reglas_arica[columnas].merge(
        reglas_pais[columnas], on="antecedente", suffixes=("_arica", "_pais")
    )
    salida = pd.DataFrame({"antecedente": tabla["antecedente"]})
    var_log = np.zeros(len(tabla))
    for ambito, reglas_ambito in (("arica", reglas_arica), ("pais", reglas_pais)):
        n = tabla[f"n_antecedente_{ambito}"].to_numpy(dtype=float)
        g = tabla[f"n_graves_{ambito}"].to_numpy(dtype=float)
        base = float(reglas_ambito.attrs["tasa_base"])
        n_total = float(reglas_ambito.attrs["n_total"])
        confianza = np.divide(g, n, out=np.full_like(g, np.nan), where=n > 0)
        salida[f"n_{ambito}"] = n.astype(int)
        salida[f"conf_{ambito}"] = confianza
        salida[f"lift_{ambito}"] = confianza / base
        g_corr = np.where(g == 0, 0.5, g)
        n_corr = np.where(g == 0, n + 1.0, n)
        p_corr = g_corr / n_corr
        var_log += (1 - p_corr) / (n_corr * p_corr)
        var_log += (1 - base) / (n_total * base)
    salida["razon_lift"] = salida["lift_arica"] / salida["lift_pais"]
    margen = 1.959964 * np.sqrt(var_log)
    log_razon = np.log(np.where(salida["razon_lift"] > 0, salida["razon_lift"], np.nan))
    salida["ic_razon_inf"] = np.exp(log_razon - margen)
    salida["ic_razon_sup"] = np.exp(log_razon + margen)
    return salida


# --- Privacidad ----------------------------------------------------------------

# Columna de n -> columnas que dependen de los graves de ese grupo. Con n < 10
# todas van en blanco (y la n también).
COLUMNAS_PRIVADAS = {
    "n_antecedente": [
        "confianza",
        "lift",
        "ic_inf",
        "ic_sup",
        "n_graves",
        "wracc",
        "q_bh",
        "texto_ciudadano",
    ],
    "n_prueba": ["confianza_prueba", "lift_prueba", "ic_inf_prueba", "ic_sup_prueba"],
    "n_arica": ["conf_arica", "lift_arica", "razon_lift", "ic_razon_inf", "ic_razon_sup"],
    "n_pais": ["conf_pais", "lift_pais"],
    "n_pais_prueba": ["conf_pais_prueba", "lift_pais_prueba"],
    "n_anio": ["confianza_anio", "lift_anio"],
}


def _anidadas(a: np.ndarray, b: np.ndarray) -> bool:
    """Si una cobertura contiene a la otra."""
    return not (a & ~b).any() or not (b & ~a).any()


def filtrar_publicables(
    coberturas: Sequence[np.ndarray],
    previas: Sequence[np.ndarray] = (),
    n_minimo: int = N_MINIMO_PUBLICAR,
) -> np.ndarray:
    """Qué grupos se pueden publicar, en el orden dado (voraz).

    Un grupo se publica si tiene al menos ``n_minimo`` filas y, para cada grupo
    ya publicado (``previas`` o aceptado antes) cuya cobertura contiene a la
    suya o está contenida en ella, la diferencia de tamaños es 0 o al menos
    ``n_minimo``: así ningún conteo de graves de un grupo chico se deduce por
    resta. Todas las coberturas son del mismo ámbito (mismas filas).
    """
    aceptadas = [np.asarray(p, dtype=bool) for p in previas]
    publicar = []
    for cobertura in coberturas:
        cobertura = np.asarray(cobertura, dtype=bool)
        n = int(cobertura.sum())
        ok = n >= n_minimo
        if ok:
            for otra in aceptadas:
                diferencia = abs(n - int(otra.sum()))
                if 0 < diferencia < n_minimo and _anidadas(cobertura, otra):
                    ok = False
                    break
        publicar.append(ok)
        if ok:
            aceptadas.append(cobertura)
    return np.array(publicar, dtype=bool)


def elegir_publicables(
    matriz: MatrizItems, tabla: pd.DataFrame, maximo: int, previas=()
) -> pd.DataFrame:
    """Primeras filas de ``tabla`` (ya ordenada) que se pueden publicar.

    Recorre en orden y acepta una regla si pasa ``filtrar_publicables`` frente
    a ``previas`` y a las aceptadas; para en ``maximo``.
    """
    aceptadas, coberturas = [], list(previas)
    for posicion, items in enumerate(tabla["items"]):
        if len(aceptadas) == maximo:
            break
        cubre = matriz.cobertura(items)
        if filtrar_publicables([cubre], coberturas)[0]:
            aceptadas.append(posicion)
            coberturas.append(cubre)
    return tabla.iloc[aceptadas].reset_index(drop=True)


def previas_publicadas(ambito: str, matriz: MatrizItems) -> list[np.ndarray]:
    """Coberturas de las reglas del proyecto ya publicadas en ``ambito``.

    ``matriz`` debe ser la del mismo ámbito (mismas filas) y contener los
    ítems actuales.
    """
    previas = reglas_publicadas({})
    previas = previas[previas["ambito"] == ambito]
    return [matriz.cobertura(items_de_texto(a)) for a in previas["antecedente"]]


def _arica_para_privacidad() -> pd.DataFrame:
    """Todas las filas de Arica con sus ítems, solo para contar n por ámbito.

    No calcula ninguna métrica de gravedad: sirve para revisar que las tablas
    publicadas no permitan deducir grupos chicos por diferencia.
    """
    return _leer_arica()


def reglas_publicadas(tablas: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Antecedentes publicados con métricas, por ámbito, en tablas e04 y previas.

    Devuelve ``ambito``, ``antecedente``, ``n`` y ``origen`` (``e04`` o
    ``previa``). Los ámbitos de Arica son ``arica_entrenamiento``,
    ``arica_prueba`` y ``arica_entrenamiento_<año>``.
    """
    filas = []

    def agregar(tabla, ambito_de, columna_n, origen):
        for _, fila in tabla.iterrows():
            n = fila.get(columna_n)
            if pd.isna(n):
                continue
            filas.append(
                {
                    "ambito": ambito_de(fila),
                    "antecedente": fila["antecedente"],
                    "n": int(n),
                    "origen": origen,
                }
            )

    for nombre, tabla in tablas.items():
        if "antecedente" not in tabla.columns:
            continue
        if "ambito" in tabla.columns and "n_antecedente" in tabla.columns:
            agregar(tabla, lambda f: f["ambito"], "n_antecedente", "e04")
        if "n_prueba" in tabla.columns:
            agregar(tabla, lambda f: "arica_prueba", "n_prueba", "e04")
        if "n_arica" in tabla.columns:
            agregar(tabla, lambda f: "arica_entrenamiento", "n_arica", "e04")
        if "n_anio" in tabla.columns:
            agregar(
                tabla,
                lambda f: f"{f['ambito']}_{int(f['anio'])}",
                "n_anio",
                "e04",
            )
    carpeta = CARPETA_REGLAS_REFERENCIA
    previas = [
        ("reglas_candidatas.csv", "n_antecedente", lambda f: "arica_entrenamiento"),
        ("reglas_finales.csv", "n_antecedente", lambda f: "arica_entrenamiento"),
        ("reglas_finales.csv", "n_antecedente_prueba", lambda f: "arica_prueba"),
        (
            "reglas_por_anio.csv",
            "n_antecedente",
            lambda f: f"arica_entrenamiento_{int(f['anio'])}",
        ),
    ]
    for archivo, columna, ambito_de in previas:
        ruta = carpeta / archivo
        if ruta.exists():
            agregar(pd.read_csv(ruta, encoding="utf-8-sig"), ambito_de, columna, "previa")
    tabla = pd.DataFrame(filas, columns=["ambito", "antecedente", "n", "origen"])
    return tabla.drop_duplicates(["ambito", "antecedente", "origen"]).reset_index(
        drop=True
    )


def _matrices_por_ambito(ambitos: set[str]) -> dict[str, MatrizItems]:
    """Matriz de ítems (con composición) de cada ámbito de Arica pedido."""
    datos = _arica_para_privacidad()
    matrices = {}
    for ambito in ambitos:
        partes = ambito.split("_")
        particion = partes[1]
        filas = datos["particion"] == particion
        if len(partes) == 3:
            filas &= datos["anio"] == int(partes[2])
        matrices[ambito] = MatrizItems.desde_items(
            datos.loc[filas, "items_composicion"]
        )
    return matrices


def pares_con_diferencia_chica(
    publicadas: pd.DataFrame, n_minimo: int = N_MINIMO_PUBLICAR
) -> list[tuple]:
    """Pares anidados (al menos uno de e04) que difieren en 1 a 9 siniestros.

    Revisa solo los ámbitos de Arica. Recalcula la cobertura de cada
    antecedente; también avisa si la n recalculada no coincide con la
    publicada.
    """
    arica = publicadas[publicadas["ambito"].str.startswith("arica_")]
    matrices = _matrices_por_ambito(set(arica["ambito"]))
    problemas = []
    for ambito, grupo in arica.groupby("ambito"):
        matriz = matrices[ambito]
        unicos = grupo.drop_duplicates("antecedente")
        coberturas = {
            a: matriz.cobertura(items_de_texto(a)) for a in unicos["antecedente"]
        }
        for _, fila in grupo[grupo["origen"] == "e04"].iterrows():
            n_calculada = int(coberturas[fila["antecedente"]].sum())
            if n_calculada != fila["n"]:
                problemas.append((ambito, fila["antecedente"], "n distinta", n_calculada))
        e04 = set(grupo.loc[grupo["origen"] == "e04", "antecedente"])
        lista = list(coberturas)
        for a, b in combinations(lista, 2):
            if a not in e04 and b not in e04:
                continue
            cubre_a, cubre_b = coberturas[a], coberturas[b]
            diferencia = abs(int(cubre_a.sum()) - int(cubre_b.sum()))
            if 0 < diferencia < n_minimo and _anidadas(cubre_a, cubre_b):
                problemas.append((ambito, a, b, diferencia))
    return problemas


# --- Lenguaje ciudadano --------------------------------------------------------

FRASES = {
    "franja=madrugada": "de madrugada (0 a 6 h)",
    "franja=manana": "en la mañana (7 a 12 h)",
    "franja=tarde": "en la tarde (13 a 19 h)",
    "franja=noche": "de noche",
    "zona=URBANA": "en zona urbana",
    "zona=RURAL": "en zona rural",
    "tipo=ATROPELLO": "atropello",
    "tipo=COLISION": "colisión entre vehículos en movimiento",
    "tipo=CHOQUE": "choque contra un objeto o vehículo detenido",
    "tipo=VOLCADURA": "volcadura",
    "tipo=OTRO_TIPO": "otro tipo de siniestro",
    "motocicleta=1": "con motocicleta",
    "bicicleta=1": "con bicicleta",
    "hay_pesado=1": "con un vehículo pesado",
    "hay_bus=1": "con un bus",
    "hay_moto=1": "con motocicleta",
    "hay_bici=1": "con bicicleta",
    "moto_y_pesado=1": "con moto y vehículo pesado",
    "n_vehiculos=0": "sin vehículos registrados",
    "n_vehiculos=1": "un solo vehículo",
    "n_vehiculos=2": "dos vehículos",
    "n_vehiculos=3+": "tres o más vehículos",
    "servicio=particular": "vehículo particular",
    "servicio=publico": "vehículo de transporte público",
    "servicio=carga": "vehículo de carga",
    "dist_colegio=>300m": "a más de 300 m de un colegio",
    "dist_colegio=<100m": "a menos de 100 m de un colegio",
    "dist_colegio=100-300m": "a 100–300 m de un colegio",
    "sexo=MASCULINO": "conductor hombre",
    "sexo=FEMENINO": "conductora mujer",
    "sexo=desconocido": "sin datos del conductor",
    "edad=desconocida": "edad del conductor desconocida",
    "vehiculo=liviano": "vehículo liviano",
    "vehiculo=pesado": "vehículo pesado",
    "vehiculo=dos_ruedas": "en moto o bicicleta",
    "vehiculo=fuga_u_otro": "conductor que huyó u otro vehículo",
    "vehiculo=sin_conductor": "sin conductor registrado",
    "simetria=un_conductor": "un solo vehículo",
    "simetria=multiple_livianos": "varios vehículos livianos",
    "simetria=multiple_con_pesado": "varios vehículos, uno pesado",
    "simetria=multiple_con_vulnerable": "varios vehículos, uno de ellos moto o bicicleta",
    "maxspeed=desconocido": "vía sin velocidad máxima en OSM",
    "causa=IMPRUDENCIA_DEL_PEATON": "por imprudencia del peatón",
    "causa=IMPRUDENCIA_DEL_CONDUCTOR": "por imprudencia del conductor",
    "causa=ALCOHOL_EN_CONDUCTOR": "con alcohol en el conductor",
    "causa=VELOCIDAD_IMPRUDENTE": "por velocidad imprudente",
    "causa=DISTRACCION_DEL_CONDUCTOR": "por distracción del conductor",
    "causa=DESOBEDIENCIA_A_SEÑALIZACION": "por desobedecer la señalización",
    "causa=FALLAS_MECANICAS": "por fallas mecánicas",
    "causa=CAUSAS_NO_DETERMINADAS": "de causa no determinada",
    "causa=OTRAS_CAUSAS": "por otras causas",
}
PLANTILLAS = {
    "dia": "un {v}",
    "ubicacion": "en {v}",
    "clase_via": "en vía {v}",
    "maxspeed": "en vía de {v} km/h",
    "dist_colegio": "a {v} de un colegio",
    "dist_salud": "a {v} de un centro de salud",
    "edad": "conductor de {v} años",
    "n_vehiculos": "{v} vehículos",
    "servicio": "vehículo de servicio {v}",
    "tipo_detalle": "{v}",
}


def frase(item: str) -> str:
    """Ítem en lenguaje ciudadano."""
    if item in FRASES:
        return FRASES[item]
    nombre, valor = item.split("=", 1)
    valor = valor.replace("_", " ")
    if nombre in PLANTILLAS:
        texto = valor.lower() if nombre in ("dia", "ubicacion", "tipo_detalle") else valor
        return PLANTILLAS[nombre].format(v=texto)
    return f"{nombre.replace('_', ' ')}: {valor}"


def _coma(valor: float, decimales: int = 0) -> str:
    return f"{valor:.{decimales}f}".replace(".", ",")


def texto_ciudadano(
    items: Sequence[str],
    graves: int,
    n: int,
    tasa_base: float,
    anios_lift_mayor_1: int | None = None,
    n_anios: int = 5,
) -> str:
    """«De noche, con motocicleta → 42 % graves (IC 95 % 33–52 %); ...».

    El orden de los ítems es el de la tupla (franja y día primero si están).
    """
    prioridad = {"franja": 0, "dia": 1}
    ordenados = sorted(items, key=lambda i: (prioridad.get(atributo(i), 2), i))
    partes = [frase(i) for i in ordenados]
    condicion = ", ".join(partes)
    condicion = condicion[0].upper() + condicion[1:]
    confianza = graves / n
    inf, sup = wilson(int(graves), int(n))
    texto = (
        f"{condicion} → {_coma(confianza * 100)} % graves "
        f"(IC 95 % {_coma(inf * 100)}–{_coma(sup * 100)} %); "
        f"{_coma(confianza / tasa_base, 1)} veces la tasa base"
    )
    if anios_lift_mayor_1 is not None:
        texto += (
            f"; más grave que el promedio en {int(anios_lift_mayor_1)} de "
            f"{n_anios} años"
        )
    return texto
