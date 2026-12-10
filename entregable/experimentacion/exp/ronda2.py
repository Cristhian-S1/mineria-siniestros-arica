"""Ronda 2 de clasificación (tarea 4): afinado, finalistas y prueba única.

La ronda 2 toma las 2 o 3 mejores configuraciones de la ronda 1 en cada una de
las cuatro categorías de finalistas (``despues_del_hecho``, ``antes_del_hecho``,
``nacional`` e ``interpretable``) y les da más presupuesto de búsqueda:

- **Arica:** búsqueda aleatoria anidada de 60 combinaciones (3 pliegues
  internos) dentro de cada pliegue de ``cv_arica``. Los hiperparámetros con
  que se reajusta para la prueba salen de la misma búsqueda sobre todo el
  entrenamiento de Arica.
- **Nacionales:** búsqueda sobre un 80/20 del entrenamiento del resto del país
  (nunca ve filas de Arica): 60 combinaciones en LightGBM y 40 en CatBoost, que
  supera la hora con 60. La comparación es siempre ``cv_arica`` con las filas
  del país solo del lado de ajuste.

Todo lo que corre el script ``scripts/e02_ronda2.py`` usa solo el
entrenamiento (``cargar_datos``). La prueba se lee únicamente con
``cargar_prueba``, que exige la sección ya congelada por ``abrir_prueba``.

Salidas en ``resultados/e02b_oof/``: ``<id>.npy`` (probabilidad fuera de
pliegue, en el orden de las filas de entrenamiento de ``vista_clasificacion.csv``),
``<id>.json`` (vista, hiperparámetros, presupuesto y segundos) y
``<id>_temporal.npy`` (probabilidad de las filas de entrenamiento de 2024 con
ajuste 2020-2023). No llevan ids ni coordenadas.
"""

import json
import os
import re
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

import nbformat
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy.special import expit, logit
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import (
    ParameterSampler,
    StratifiedKFold,
    train_test_split,
)

from exp.base_nacional import LLAVE, REGION_ARICA
from exp.modelos import ESPACIOS, calibrar, corregir_tasa_base, crear_modelo
from exp.protocolo import (
    FINALISTAS,
    bootstrap_pareado,
    cv_arica,
    metricas_subgrupo,
    precision_a_recall,
    validacion_temporal,
)
from exp.ronda1 import (
    CARPETA_OOF,
    CARPETA_RESULTADOS,
    COLUMNAS_NACIONALES_ARICA,
    HILOS,
    OPCIONES_F,
    RUTA_BASE_NACIONAL,
    RUTA_VISTA_ARICA,
    _a_json,
    cargar_datos,
    leer_v_estrella,
    pliegues,
    pr_auc_por_pliegue,
    submuestrear_pais,
    tasas_submuestreo_pais,
    tipos_de_columnas,
)
from exp.vistas import INTERACCIONES, SEGMENTO_COLISIONES_CHOQUES, VISTAS
from siniestros.config import SEMILLA

CARPETA_R2 = CARPETA_RESULTADOS / "e02b_oof"
N_BUSQUEDA_R2 = 60
N_BUSQUEDA_CATBOOST = 40  # 60 combinaciones superan la hora (ver el informe)
MAX_FILAS_BUSQUEDA_CATBOOST = 80_000  # igual que la ronda 1
CATEGORIAS = ("despues_del_hecho", "antes_del_hecho", "nacional", "interpretable")
# Si sobran cupos tras el mejor de cada categoría, entra el segundo de estas.
SEGUNDOS_DE = ("despues_del_hecho", "nacional")
MAX_FINALISTAS = 6
V_ESTRELLA = "arica_base+parte+detalle"  # fijada en la tarea 3 (C03)
SIN_SENSIBLES = ("n_vehiculos", "n_conductores_hombres")
VISTA_ACTUAL = "base+osm+parte"
# Procesos de la búsqueda anidada en Arica. Cada proceso copia los datos y la
# máquina tiene 13,8 GB: con 16 procesos y la base nacional cargada se agotó la
# memoria. Se puede bajar con la variable de entorno E02_TRABAJOS.
TRABAJOS_ARICA = int(os.environ.get("E02_TRABAJOS", min(HILOS, 8)))
# Antes de cada candidato se mira la memoria libre: bajo este umbral se reduce
# a la mitad el número de procesos de la búsqueda en Arica. Los modelos
# nacionales no usan procesos: paralelizan con hilos dentro del estimador.
MEMORIA_MINIMA_GB = 1.5


@dataclass
class Candidato:
    """Una configuración de la ronda 1 que pasa a la ronda 2."""

    id: str
    origen: str  # id de la ronda 1
    categoria: str
    vista: str
    datos: str  # "arica" o "pais_mas_arica"
    algoritmo: str
    tratamiento: str
    descripcion: str
    opciones: dict = field(default_factory=dict)
    n_busqueda: int = N_BUSQUEDA_R2
    espacio_extra: dict = field(default_factory=dict)
    calibrar_interno: bool = False
    submuestreo_pais: int | None = None
    max_filas_busqueda: int | None = None


CANDIDATOS = [
    # Después del hecho, solo Arica: las tres mejores de la ronda 1 que no son
    # interpretables (C09 0,391; C30 0,390; C03 0,389).
    Candidato(
        "R2_C09",
        "C09",
        "despues_del_hecho",
        V_ESTRELLA + "+asimetria_masa",
        "arica",
        "hgb",
        "sin_corregir",
        "HGB, V* más asimetría de masa",
    ),
    Candidato(
        "R2_C30",
        "C30",
        "despues_del_hecho",
        V_ESTRELLA,
        "arica",
        "lightgbm",
        "focal",
        "LightGBM, pérdida focal (gamma buscado) y calibración sigmoide",
        opciones=dict(OPCIONES_F),
        espacio_extra={"gamma": [0.5, 1.0, 2.0]},
        calibrar_interno=True,
    ),
    Candidato(
        "R2_C03",
        "C03",
        "despues_del_hecho",
        V_ESTRELLA,
        "arica",
        "hgb",
        "sin_corregir",
        "HGB, V*",
    ),
    # Interpretables: EBM (C14, 6 combinaciones en la ronda 1) y la logística
    # con interacciones (C13).
    Candidato(
        "R2_C14",
        "C14",
        "interpretable",
        V_ESTRELLA,
        "arica",
        "ebm",
        "sin_corregir",
        "EBM, 5 interacciones",
    ),
    Candidato(
        "R2_C13",
        "C13",
        "interpretable",
        V_ESTRELLA,
        "arica",
        "logistica",
        "sin_corregir",
        "Logística L2 con interacciones de V*",
        opciones={"interacciones": "V*"},
    ),
    # Antes del hecho: Arica con OSM (C16) y país + Arica sin OSM (C27).
    Candidato(
        "R2_C16",
        "C16",
        "antes_del_hecho",
        "antes_del_hecho",
        "arica",
        "hgb",
        "sin_corregir",
        "HGB, antes del hecho (base + OSM)",
    ),
    Candidato(
        "R2_C27",
        "C27",
        "antes_del_hecho",
        "nacional_base",
        "pais_mas_arica",
        "lightgbm",
        "sin_corregir",
        "LightGBM, antes del hecho nacional",
    ),
    # Nacionales: las tres mejores de la ronda 1 (C26, C24 y C25).
    Candidato(
        "R2_C26",
        "C26",
        "nacional",
        "nacional_detalle+composicion",
        "pais_mas_arica",
        "lightgbm",
        "sin_corregir",
        "LightGBM, país 1:4 y corrección de tasa base; búsqueda en el submuestreo",
        submuestreo_pais=4,
    ),
    Candidato(
        "R2_C24",
        "C24",
        "nacional",
        "nacional_detalle+composicion",
        "pais_mas_arica",
        "lightgbm",
        "sin_corregir",
        "LightGBM, país + Arica",
    ),
    Candidato(
        "R2_C25",
        "C25",
        "nacional",
        "nacional_detalle+composicion",
        "pais_mas_arica",
        "catboost",
        "sin_corregir",
        "CatBoost, país + Arica",
        n_busqueda=N_BUSQUEDA_CATBOOST,
        max_filas_busqueda=MAX_FILAS_BUSQUEDA_CATBOOST,
    ),
]
POR_ID = {candidato.id: candidato for candidato in CANDIDATOS}
# Orden de ejecución: los rápidos primero y CatBoost al final.
ORDEN = [
    "R2_C16",
    "R2_C13",
    "R2_C03",
    "R2_C09",
    "R2_C30",
    "R2_C27",
    "R2_C24",
    "R2_C26",
    "R2_C14",
    "R2_C25",
]


# --- Búsqueda -----------------------------------------------------------------


def sin_prefijo(espacio: dict) -> dict:
    """Quita ``modelo__`` de las claves de ``ESPACIOS``."""
    return {clave.removeprefix("modelo__"): valor for clave, valor in espacio.items()}


def candidatos(espacio: dict, n_iter: int) -> list[dict]:
    """Combinaciones de ``ParameterSampler`` con la semilla del proyecto.

    Con la misma semilla, las primeras 20 de 60 son las 20 de la ronda 1 (si
    el espacio es continuo), así que la ronda 2 amplía la búsqueda anterior.
    """
    muestreo = ParameterSampler(espacio, n_iter, random_state=SEMILLA)
    return [{clave: _a_json(valor) for clave, valor in c.items()} for c in muestreo]


def _puntaje_interno(fabricar, params, X, y, indices_ajuste, indices_validacion):
    modelo = fabricar(params)
    modelo.fit(X.iloc[indices_ajuste], y[indices_ajuste])
    prob = modelo.predict_proba(X.iloc[indices_validacion])[:, 1]
    return float(average_precision_score(y[indices_validacion], prob))


class BusquedaR2(ClassifierMixin, BaseEstimator):
    """Búsqueda aleatoria con PR-AUC y pliegues internos estratificados.

    Igual que ``RandomizedSearchCV``, pero sobre ``fabricar(params)``, así
    que admite modelos envueltos (calibración, pérdida focal) y claves
    especiales de ``crear_modelo`` como ``gamma``. Se ajusta solo con las filas
    que recibe: dentro de ``cv_arica`` nunca ve el pliegue de validación.
    """

    def __init__(
        self,
        fabricar: Callable[[dict], object],
        espacio: dict,
        n_iter: int = N_BUSQUEDA_R2,
        pliegues_internos: int = 3,
        n_jobs: int = 1,
    ):
        self.fabricar = fabricar
        self.espacio = espacio
        self.n_iter = n_iter
        self.pliegues_internos = pliegues_internos
        self.n_jobs = n_jobs

    def fit(self, X, y):
        X = pd.DataFrame(X)
        y = np.asarray(y).astype(int)
        lista = candidatos(self.espacio, self.n_iter)
        division = StratifiedKFold(
            self.pliegues_internos, shuffle=True, random_state=SEMILLA
        )
        divisiones = list(division.split(np.zeros(len(y)), y))
        puntajes = Parallel(n_jobs=self.n_jobs)(
            delayed(_puntaje_interno)(self.fabricar, params, X, y, ajuste, valida)
            for params in lista
            for ajuste, valida in divisiones
        )
        medias = np.asarray(puntajes).reshape(len(lista), len(divisiones)).mean(1)
        mejor = int(np.argmax(medias))
        self.candidatos_ = lista
        self.puntajes_ = [float(p) for p in medias]
        self.mejores_params_ = lista[mejor]
        self.mejor_puntaje_ = float(medias[mejor])
        self.modelo_ = self.fabricar(self.mejores_params_)
        self.modelo_.fit(X, y)
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X):
        return self.modelo_.predict_proba(X)

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


@dataclass
class Fabrica:
    """Arma el modelo de un candidato con unos hiperparámetros (serializable)."""

    algoritmo: str
    tratamiento: str
    categoricas: list
    numericas: list
    opciones: dict
    calibrar_interno: bool = False
    hilos: int = 1

    def __call__(self, params: dict):
        todos = {**self.opciones, **params, "hilos": self.hilos}
        modelo = crear_modelo(
            self.algoritmo, self.tratamiento, self.categoricas, self.numericas, todos
        )
        if self.calibrar_interno:
            modelo = calibrar(modelo)
        return modelo


def _opciones(opciones: dict, columnas: list[str]) -> dict:
    """Resuelve las interacciones de V* (solo pares presentes en la vista)."""
    opciones = dict(opciones)
    if opciones.get("interacciones") == "V*":
        pares = [par for par in INTERACCIONES.values() if set(par) <= set(columnas)]
        opciones["interacciones"] = pares
    if "interacciones" in opciones:
        opciones["interacciones"] = [tuple(par) for par in opciones["interacciones"]]
    return opciones


def fabrica_de(
    algoritmo, tratamiento, vista, opciones, calibrar_interno, datos, hilos=1
) -> tuple[Fabrica, list[str]]:
    """``Fabrica`` y columnas de una configuración (candidato o finalista)."""
    columnas = list(VISTAS[vista])
    categoricas, numericas = tipos_de_columnas(datos, columnas)
    fabrica = Fabrica(
        algoritmo,
        tratamiento,
        categoricas,
        numericas,
        _opciones(opciones, columnas),
        calibrar_interno,
        hilos,
    )
    return fabrica, columnas


def espacio_de(candidato: Candidato) -> dict:
    return {**sin_prefijo(ESPACIOS[candidato.algoritmo]), **candidato.espacio_extra}


# --- Ejecución de la ronda 2 (solo entrenamiento) ------------------------------


def _guardar_json(ruta: Path, contenido: dict) -> None:
    ruta.write_text(
        json.dumps(_a_json(contenido), indent=2, ensure_ascii=False), encoding="utf-8"
    )


def ajustar_pais_r2(candidato, fabrica, X_pais, y_pais) -> dict:
    """Búsqueda nacional sobre un 80/20 del resto del país (sin Arica).

    Si el candidato submuestrea el país (C26), se submuestrea solo el lado de
    ajuste y la validación conserva la tasa real. Guarda el avance tras cada
    combinación en ``<id>_busqueda.json``: si se corta, sigue donde quedó.
    """
    ruta = CARPETA_R2 / f"{candidato.id}_busqueda.json"
    avance = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    if avance.get("completa"):
        return avance
    X_ajuste, X_validacion, y_ajuste, y_validacion = train_test_split(
        X_pais, y_pais, test_size=0.2, stratify=y_pais, random_state=SEMILLA
    )
    if candidato.submuestreo_pais:
        elegidas = submuestrear_pais(y_ajuste, candidato.submuestreo_pais)
        X_ajuste, y_ajuste = X_ajuste.loc[elegidas], y_ajuste.loc[elegidas]
    maximo = candidato.max_filas_busqueda
    if maximo and len(X_ajuste) > maximo:
        X_ajuste, _, y_ajuste, _ = train_test_split(
            X_ajuste,
            y_ajuste,
            train_size=maximo,
            stratify=y_ajuste,
            random_state=SEMILLA,
        )
    lista = candidatos(espacio_de(candidato), candidato.n_busqueda)
    puntajes = list(avance.get("puntajes", []))
    segundos = float(avance.get("segundos", 0.0))
    for numero in range(len(puntajes), len(lista)):
        inicio = time.perf_counter()
        modelo = fabrica(lista[numero])
        modelo.fit(X_ajuste, y_ajuste)
        prob = modelo.predict_proba(X_validacion)[:, 1]
        puntajes.append(float(average_precision_score(y_validacion, prob)))
        segundos += time.perf_counter() - inicio
        _guardar_json(
            ruta,
            {"puntajes": puntajes, "segundos": round(segundos, 1), "completa": False},
        )
        print(
            f"  {candidato.id} país {numero + 1}/{len(lista)}: {puntajes[-1]:.4f}",
            flush=True,
        )
    mejor = int(np.argmax(puntajes))
    resultado = {
        "params": lista[mejor],
        "pr_auc_validacion_pais": puntajes[mejor],
        "candidatos": lista,
        "puntajes": puntajes,
        "n_ajuste": len(X_ajuste),
        "n_validacion": len(X_validacion),
        "segundos": round(segundos, 1),
        "completa": True,
    }
    _guardar_json(ruta, resultado)
    return resultado


def correr_candidato(candidato: Candidato, arica: pd.DataFrame, nacional):
    """Corre un candidato: OOF de ``cv_arica``, hiperparámetros finales y la
    comprobación temporal (2020-2023 → 2024, dentro del entrenamiento)."""
    hilos = 1 if candidato.datos == "arica" else HILOS
    fabrica, columnas = fabrica_de(
        candidato.algoritmo,
        candidato.tratamiento,
        candidato.vista,
        candidato.opciones,
        candidato.calibrar_interno,
        arica,
        hilos,
    )
    X = arica[columnas]
    y = arica["grave"].astype(int)
    meta = {
        **asdict(candidato),
        "columnas": columnas,
        "opciones": fabrica.opciones,
    }
    inicio = time.perf_counter()
    if candidato.datos == "arica":
        espacio = espacio_de(candidato)
        creadas = []

        def crear():
            busqueda = BusquedaR2(
                fabrica, espacio, candidato.n_busqueda, n_jobs=TRABAJOS_ARICA
            )
            creadas.append(busqueda)
            return busqueda

        prob = cv_arica(crear, X, y)
        meta["busqueda_por_pliegue"] = [
            {"params": b.mejores_params_, "pr_auc_interna": b.mejor_puntaje_}
            for b in creadas
        ]
        meta["segundos_cv"] = round(time.perf_counter() - inicio, 1)
        inicio_final = time.perf_counter()
        final = BusquedaR2(
            fabrica, espacio, candidato.n_busqueda, n_jobs=TRABAJOS_ARICA
        )
        final.fit(X, y)
        meta["params"] = final.mejores_params_
        meta["pr_auc_interna_final"] = final.mejor_puntaje_
        meta["n_combinaciones"] = len(final.candidatos_)
        meta["segundos_busqueda_final"] = round(time.perf_counter() - inicio_final, 1)
        params = final.mejores_params_
        X_pais = y_pais = anio_pais = None
    else:
        X_pais = nacional[columnas]
        y_pais = nacional["grave"].astype(int)
        ajuste = ajustar_pais_r2(candidato, fabrica, X_pais, y_pais)
        params = ajuste["params"]
        meta["params"] = params
        meta["n_combinaciones"] = len(ajuste["puntajes"])
        meta["busqueda_pais"] = {
            k: ajuste[k]
            for k in ("pr_auc_validacion_pais", "n_ajuste", "n_validacion", "segundos")
        }
        inicio = time.perf_counter()  # la búsqueda nacional se informa aparte
        if candidato.submuestreo_pais:
            elegidas = submuestrear_pais(y_pais, candidato.submuestreo_pais)
            tasa_original, tasa_submuestreo = tasas_submuestreo_pais(
                y_pais, len(elegidas), y
            )
            X_pais, y_pais = X_pais.loc[elegidas], y_pais.loc[elegidas]
            meta["tasa_original"] = tasa_original
            meta["tasa_submuestreo"] = tasa_submuestreo
        meta["n_filas_pais"] = len(X_pais)
        prob = cv_arica(lambda: fabrica(params), X, y, X_pais, y_pais)
        if candidato.submuestreo_pais:
            prob = corregir_tasa_base(prob, tasa_original, tasa_submuestreo)
        meta["segundos_cv"] = round(time.perf_counter() - inicio, 1)
        anio_pais = nacional.loc[X_pais.index, "anio"]

    inicio_temporal = time.perf_counter()
    prob_temporal = validacion_temporal(
        lambda: fabrica(params), X, y, arica["anio"], X_pais, y_pais, anio_pais
    )
    meta["segundos_temporal"] = round(time.perf_counter() - inicio_temporal, 1)
    np.save(CARPETA_R2 / f"{candidato.id}.npy", prob)
    np.save(CARPETA_R2 / f"{candidato.id}_temporal.npy", prob_temporal)
    _guardar_json(CARPETA_R2 / f"{candidato.id}.json", meta)
    return prob


def params_actual() -> dict:
    """Hiperparámetros del control C01 (mejor candidato promedio de su búsqueda
    anidada; coinciden con los del modelo actual de la etapa 04)."""
    meta = json.loads((CARPETA_OOF / "C01.json").read_text(encoding="utf-8"))
    return dict(meta["busqueda"]["mejor_promedio"]["params"])


def correr_actual_temporal(arica: pd.DataFrame) -> np.ndarray:
    """Comprobación temporal del modelo actual (C01 con hiperparámetros fijos)."""
    fabrica, columnas = fabrica_de(
        "hgb", "sin_corregir", VISTA_ACTUAL, {}, False, arica, HILOS
    )
    params = params_actual()
    prob = validacion_temporal(
        lambda: fabrica(params),
        arica[columnas],
        arica["grave"].astype(int),
        arica["anio"],
    )
    np.save(CARPETA_R2 / "ACTUAL_temporal.npy", prob)
    return prob


def mejor_nacional() -> str:
    """Candidato nacional con mayor PR-AUC de CV (media de los 5 pliegues)."""
    y = cargar_y()
    medias = {
        c.id: float(pr_auc_por_pliegue(y, leer_r2(c.id)).mean())
        for c in CANDIDATOS
        if c.categoria == "nacional"
    }
    return max(medias, key=medias.get)


def correr_sensibilidad(arica: pd.DataFrame, nacional: pd.DataFrame) -> str:
    """El mejor nacional sin ``n_vehiculos`` ni ``n_conductores_hombres``.

    Mismos hiperparámetros que el candidato completo; solo cambian las
    columnas. Se guarda como ``SENS_<id>.npy`` y ``SENS_<id>.json``.
    """
    id_mejor = mejor_nacional()
    candidato = POR_ID[id_mejor]
    meta_mejor = json.loads((CARPETA_R2 / f"{id_mejor}.json").read_text("utf-8"))
    columnas = [c for c in VISTAS[candidato.vista] if c not in SIN_SENSIBLES]
    categoricas, numericas = tipos_de_columnas(arica, columnas)
    fabrica = Fabrica(
        candidato.algoritmo,
        candidato.tratamiento,
        categoricas,
        numericas,
        _opciones(candidato.opciones, columnas),
        candidato.calibrar_interno,
        HILOS,
    )
    params = meta_mejor["params"]
    X_pais = nacional[columnas]
    y_pais = nacional["grave"].astype(int)
    y = arica["grave"].astype(int)
    inicio = time.perf_counter()
    if candidato.submuestreo_pais:
        elegidas = submuestrear_pais(y_pais, candidato.submuestreo_pais)
        tasas = tasas_submuestreo_pais(y_pais, len(elegidas), y)
        X_pais, y_pais = X_pais.loc[elegidas], y_pais.loc[elegidas]
    prob = cv_arica(lambda: fabrica(params), arica[columnas], y, X_pais, y_pais)
    if candidato.submuestreo_pais:
        prob = corregir_tasa_base(prob, *tasas)
    np.save(CARPETA_R2 / f"SENS_{id_mejor}.npy", prob)
    _guardar_json(
        CARPETA_R2 / f"SENS_{id_mejor}.json",
        {
            "id": f"SENS_{id_mejor}",
            "base": id_mejor,
            "sin": list(SIN_SENSIBLES),
            "columnas": columnas,
            "params": params,
            "segundos": round(time.perf_counter() - inicio, 1),
        },
    )
    return id_mejor


def memoria_libre_gb() -> float:
    import psutil

    return psutil.virtual_memory().available / 2**30


def _revisar_memoria() -> None:
    """Reduce los procesos de la búsqueda si queda poca memoria libre."""
    global TRABAJOS_ARICA
    libre = memoria_libre_gb()
    print(f"  memoria libre: {libre:.1f} GB | procesos: {TRABAJOS_ARICA}", flush=True)
    if libre < MEMORIA_MINIMA_GB and TRABAJOS_ARICA > 1:
        TRABAJOS_ARICA = max(1, TRABAJOS_ARICA // 2)
        print(f"  poca memoria: se baja a {TRABAJOS_ARICA} procesos", flush=True)


def correr(ids: list[str] | None = None) -> None:
    """Corre los candidatos pendientes, el temporal del actual y la
    sensibilidad. Es reanudable: lo que ya tiene ``.npy`` se salta."""
    CARPETA_R2.mkdir(parents=True, exist_ok=True)
    if leer_v_estrella()["v_estrella"] != V_ESTRELLA:
        raise RuntimeError("V* no coincide con la fijada en la tarea 3")
    arica, nacional = cargar_datos()
    print(f"Arica entrenamiento: {len(arica)} | país entrenamiento: {len(nacional)}")
    for id_ in ids or ORDEN:
        if (CARPETA_R2 / f"{id_}.npy").exists():
            print(f"[{id_}] ya existe, se salta", flush=True)
            continue
        print(f"[{id_}] {POR_ID[id_].descripcion} ...", flush=True)
        _revisar_memoria()
        inicio = time.perf_counter()
        correr_candidato(POR_ID[id_], arica, nacional)
        print(f"[{id_}] listo en {time.perf_counter() - inicio:.0f} s", flush=True)
    if ids:
        return
    if not (CARPETA_R2 / "ACTUAL_temporal.npy").exists():
        correr_actual_temporal(arica)
        print("[ACTUAL] temporal listo", flush=True)
    if not list(CARPETA_R2.glob("SENS_*.npy")):
        inicio = time.perf_counter()
        id_mejor = correr_sensibilidad(arica, nacional)
        print(
            f"[SENS_{id_mejor}] listo en {time.perf_counter() - inicio:.0f} s",
            flush=True,
        )


# --- Lectura y métricas --------------------------------------------------------


def leer_r2(id_: str) -> np.ndarray:
    return np.load(CARPETA_R2 / f"{id_}.npy")


def leer_meta_r2(id_: str) -> dict:
    return json.loads((CARPETA_R2 / f"{id_}.json").read_text(encoding="utf-8"))


def cargar_y() -> np.ndarray:
    """``grave`` del entrenamiento de Arica, en el orden de las predicciones."""
    vista = pd.read_csv(RUTA_VISTA_ARICA, encoding="utf-8-sig")
    entrenamiento = vista[vista["particion"] == "entrenamiento"]
    return entrenamiento["grave"].to_numpy().astype(int)


def umbral_max_f1(y, prob) -> float:
    """Umbral de máximo F1 sobre las predicciones fuera de pliegue."""
    precision, recall, umbrales = precision_recall_curve(
        np.asarray(y).astype(int), np.asarray(prob, dtype=float)
    )
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
    return float(umbrales[np.argmax(f1[:-1])])


def _logit(prob) -> np.ndarray:
    return logit(np.clip(np.asarray(prob, dtype=float), 1e-6, 1 - 1e-6))


def ajustar_platt(y, prob) -> tuple[float, float]:
    """Calibración de Platt: ``p' = σ(a·logit(p) + b)``, sin regularizar."""
    regresion = LogisticRegression(C=1e6, max_iter=1_000)
    regresion.fit(_logit(prob).reshape(-1, 1), np.asarray(y).astype(int))
    return float(regresion.coef_[0, 0]), float(regresion.intercept_[0])


def aplicar_platt(prob, a: float, b: float) -> np.ndarray:
    return expit(a * _logit(prob) + b)


def platt_cruzado(y, prob, pliegues_validacion: list[np.ndarray]) -> np.ndarray:
    """Platt ajustado con los otros pliegues y aplicado a cada pliegue.

    Mide la calibración sin evaluar el calibrador sobre las filas con que se
    ajustó.
    """
    y = np.asarray(y).astype(int)
    prob = np.asarray(prob, dtype=float)
    calibrada = np.full(len(y), np.nan)
    for validacion in pliegues_validacion:
        ajuste = np.setdiff1d(np.arange(len(y)), validacion)
        a, b = ajustar_platt(y[ajuste], prob[ajuste])
        calibrada[validacion] = aplicar_platt(prob[validacion], a, b)
    return calibrada


def resumir_oof(y, prob, tipo: pd.Series, umbral: float | None = None) -> dict:
    """Métricas de CV de un candidato con sus predicciones fuera de pliegue.

    ``valor_cv`` y ``sd_cv`` son la media y la sd de la PR-AUC de los 5
    pliegues (la escala del registro); el resto usa los pliegues unidos.
    """
    y = np.asarray(y).astype(int)
    prob = np.asarray(prob, dtype=float)
    por_pliegue = pr_auc_por_pliegue(y, prob)
    umbral = umbral_max_f1(y, prob) if umbral is None else umbral
    alerta = prob >= umbral
    subgrupo = metricas_subgrupo(
        y, prob, tipo, SEGMENTO_COLISIONES_CHOQUES, umbral=umbral
    )
    return {
        "valor_cv": float(por_pliegue.mean()),
        "sd_cv": float(por_pliegue.std()),
        "pr_auc_oof": float(average_precision_score(y, prob)),
        "roc_auc": float(roc_auc_score(y, prob)),
        "brier": float(brier_score_loss(y, prob)),
        "umbral_f1": umbral,
        "f1": float(f1_score(y, alerta)),
        "recall": float(recall_score(y, alerta)),
        "precision": float(precision_score(y, alerta)),
        "prec_a_recall_060": precision_a_recall(y, prob, 0.60),
        "pr_auc_col_choque": subgrupo["pr_auc"],
        "recall_col_choque": subgrupo["recall"],
        "n_col_choque": subgrupo["n"],
        "graves_col_choque": subgrupo["graves"],
    }


def elegir_finalistas(
    resumen: pd.DataFrame,
    oofs: dict,
    y,
    max_finalistas: int = MAX_FINALISTAS,
    segundos_de: tuple[str, ...] = SEGUNDOS_DE,
) -> list[dict]:
    """Finalistas por categoría, solo con la CV del entrenamiento.

    ``resumen`` trae ``id``, ``categoria``, ``valor_cv`` y ``n_columnas``.

    - En cada categoría, la de mayor PR-AUC de CV; si el IC pareado (bootstrap
      de las predicciones fuera de pliegue) no la separa de otras, gana la de
      menos columnas entre las empatadas, y con igual número, la de mayor CV.
    - Después, mientras haya cupo (6 como máximo), entra el segundo de cada
      categoría de ``segundos_de``: el mejor por CV de los que quedan.
    """
    eleccion = []
    segundos = {}
    for categoria in CATEGORIAS:
        grupo = resumen[resumen["categoria"] == categoria]
        grupo = grupo.sort_values("valor_cv", ascending=False)
        if grupo.empty:
            continue
        mejor = grupo["id"].iloc[0]
        comparaciones = {}
        empatadas = [mejor]
        for id_ in grupo["id"].iloc[1:]:
            comparacion = bootstrap_pareado(y, oofs[mejor], oofs[id_])
            comparaciones[id_] = comparacion
            if not comparacion["clara"]:
                empatadas.append(id_)
        datos = grupo.set_index("id")
        ganador = min(
            empatadas,
            key=lambda i: (datos.loc[i, "n_columnas"], -datos.loc[i, "valor_cv"]),
        )
        eleccion.append(
            {
                "id": ganador,
                "categoria": categoria,
                "rol": "ganador",
                "valor_cv": float(datos.loc[ganador, "valor_cv"]),
                "mejor_por_cv": mejor,
                "empatadas": empatadas,
                "bootstrap_contra_mejor": comparaciones,
            }
        )
        restantes = [i for i in grupo["id"] if i != ganador]
        if restantes:
            segundos[categoria] = restantes[0]
    for categoria in segundos_de:
        if len(eleccion) >= max_finalistas or categoria not in segundos:
            continue
        id_ = segundos[categoria]
        valor = resumen.loc[resumen["id"] == id_, "valor_cv"].iloc[0]
        eleccion.append(
            {
                "id": id_,
                "categoria": categoria,
                "rol": "segundo",
                "valor_cv": float(valor),
            }
        )
    return eleccion[:max_finalistas]


def _metricas_punto(y, prob, umbral) -> dict:
    alerta = prob >= umbral
    return {
        "pr_auc": float(average_precision_score(y, prob)),
        "roc_auc": float(roc_auc_score(y, prob)),
        "f1": float(f1_score(y, alerta, zero_division=0)),
        "recall": float(recall_score(y, alerta, zero_division=0)),
        "precision": float(precision_score(y, alerta, zero_division=0)),
        "brier": float(brier_score_loss(y, prob)),
        "prec_a_recall_060": precision_a_recall(y, prob, 0.60),
    }


def metricas_prueba(y, prob, umbral: float, n: int = 2000) -> dict:
    """Métricas de prueba con IC al 95 % (bootstrap por percentiles).

    Trae PR-AUC, ROC-AUC, F1, recall, precisión, Brier y precisión con recall
    0,60, cada una con ``_ic_inf`` y ``_ic_sup``, más VP, FP, FN y VN al
    ``umbral`` fijado fuera de pliegue.
    """
    y = np.asarray(y).astype(int)
    prob = np.asarray(prob, dtype=float)
    punto = _metricas_punto(y, prob, umbral)
    generador = np.random.default_rng(SEMILLA)
    replicas = []
    for _ in range(n):
        indices = generador.integers(0, len(y), size=len(y))
        if np.unique(y[indices]).size < 2:
            continue
        replicas.append(_metricas_punto(y[indices], prob[indices], umbral))
    replicas = pd.DataFrame(replicas)
    alerta = prob >= umbral
    resultado = {
        "umbral": float(umbral),
        "siniestros": int(len(y)),
        "graves": int(y.sum()),
    }
    for nombre, valor in punto.items():
        resultado[nombre] = valor
        resultado[f"{nombre}_ic_inf"] = float(replicas[nombre].quantile(0.025))
        resultado[f"{nombre}_ic_sup"] = float(replicas[nombre].quantile(0.975))
    resultado.update(
        {
            "vp": int((alerta & (y == 1)).sum()),
            "fp": int((alerta & (y == 0)).sum()),
            "fn": int((~alerta & (y == 1)).sum()),
            "vn": int((~alerta & (y == 0)).sum()),
        }
    )
    return resultado


# --- Prueba única ----------------------------------------------------------------


def posiciones_finalistas_y_prueba(ruta_notebook) -> tuple[int | None, int | None]:
    """Índice de la celda que escribe ``finalistas.json`` y de la primera que
    llama a ``abrir_prueba`` (``None`` si no hay)."""
    cuaderno = nbformat.read(str(ruta_notebook), as_version=4)
    escribe = abre = None
    for indice, celda in enumerate(cuaderno.cells):
        if celda.cell_type != "code":
            continue
        fuente = celda.source
        nombra_finalistas = "FINALISTAS" in fuente or "finalistas.json" in fuente
        escribe_archivo = "write_text(" in fuente or "json.dump(" in fuente
        if escribe is None and nombra_finalistas and escribe_archivo:
            escribe = indice
        if abre is None and re.search(r"\babrir_prueba\(", fuente):
            abre = indice
    return escribe, abre


COLUMNAS_FIJAS = ["region", "particion", "grave", "anio", "tipo_grupo"]
HILOS_REAJUSTE = 4  # hilos del reajuste final (memoria de la máquina)


def columnas_finalistas(seccion) -> list[str]:
    """Columnas que necesitan los finalistas (unión de sus vistas)."""
    columnas = []
    for finalista in seccion:
        for columna in VISTAS[finalista["vista"]]:
            if columna not in columnas:
                columnas.append(columna)
    return columnas


def _leer_base_ligera(particion: str, columnas: list[str]) -> pd.DataFrame:
    """Base nacional de una partición, solo con las columnas pedidas.

    Los numéricos pasan a ``float32`` y el texto a ``category`` para bajar la
    memoria (``PrepararVariables`` convierte cada categórica a texto, así que
    el modelo ve los mismos valores). ``anio``, ``grave`` y la llave quedan
    enteros.
    """
    encabezado = pd.read_csv(RUTA_BASE_NACIONAL, nrows=0, encoding="utf-8-sig")
    pedidas = set(LLAVE + COLUMNAS_FIJAS + list(columnas))
    usar = [columna for columna in encabezado.columns if columna in pedidas]
    base = pd.read_csv(RUTA_BASE_NACIONAL, usecols=usar, encoding="utf-8-sig")
    base = base[base["particion"] == particion].drop(columns="particion")
    for columna in base.columns:
        if columna in LLAVE or columna in ("anio", "grave"):
            continue
        if pd.api.types.is_numeric_dtype(base[columna]):
            base[columna] = base[columna].astype("float32")
        else:
            base[columna] = base[columna].astype("category")
    return base


def cargar_ligero(particion: str, columnas: list[str]):
    """Arica (vista + columnas nacionales) y resto del país de una partición.

    Mismas filas y mismo orden que ``cargar_datos`` (entrenamiento) o que la
    prueba, pero solo con ``columnas`` y tipos compactos.
    """
    vista = pd.read_csv(RUTA_VISTA_ARICA, encoding="utf-8-sig")
    arica = vista[vista["particion"] == particion].reset_index(drop=True)
    del vista
    base = _leer_base_ligera(particion, columnas)
    es_arica = (base["region"] == REGION_ARICA).to_numpy()
    extra = [c for c in COLUMNAS_NACIONALES_ARICA if c in base.columns]
    arica = arica.merge(
        base.loc[es_arica, LLAVE + extra], on=LLAVE, how="left", validate="one_to_one"
    )
    if extra and arica[extra].isna().all(axis=1).any():
        raise ValueError("hay filas de Arica sin columnas de la base nacional")
    nacional = base[~es_arica].reset_index(drop=True)
    nacional.index = nacional.index + len(arica)
    return arica, nacional


def cargar_prueba(seccion, ruta_finalistas: Path = FINALISTAS):
    """Prueba de Arica (con OSM y las columnas nacionales) y prueba nacional.

    ``seccion`` es lo que devolvió ``abrir_prueba("clasificacion")``. Se exige
    que coincida con lo escrito en ``finalistas.json``: sin finalistas
    congelados no se lee ninguna fila de prueba. Solo se leen las columnas de
    las vistas de los finalistas.
    """
    ruta_finalistas = Path(ruta_finalistas)
    if not ruta_finalistas.exists():
        raise RuntimeError("no existe finalistas.json: llama antes a abrir_prueba")
    congelados = json.loads(ruta_finalistas.read_text(encoding="utf-8"))
    if not congelados.get("clasificacion") or congelados["clasificacion"] != seccion:
        raise RuntimeError(
            "los finalistas no coinciden con finalistas.json: usa abrir_prueba"
        )
    return cargar_ligero("prueba", columnas_finalistas(seccion))


def tasas_ajuste_completo(y_pais, n_filas_pais_elegidas: int, y_arica):
    """π y π_s del reajuste final (país + todo el entrenamiento de Arica)."""
    y_arica = np.asarray(y_arica).astype(int)
    graves = int(np.asarray(y_pais).sum()) + int(y_arica.sum())
    tasa_original = graves / (len(y_pais) + len(y_arica))
    tasa_submuestreo = graves / (n_filas_pais_elegidas + len(y_arica))
    return float(tasa_original), float(tasa_submuestreo)


def ajustar_finalista(
    finalista: dict,
    arica: pd.DataFrame,
    nacional: pd.DataFrame,
    hilos: int = HILOS_REAJUSTE,
):
    """Reajusta un finalista con todo su entrenamiento.

    Devuelve una función que da la probabilidad final de cualquier conjunto
    de filas: modelo, corrección de tasa base (si submuestrea el país) y
    calibración de Platt aprendida con los OOF (si el finalista la declara).
    """
    fabrica, columnas = fabrica_de(
        finalista["algoritmo"],
        finalista["tratamiento"],
        finalista["vista"],
        finalista.get("opciones", {}),
        finalista.get("calibrar_interno", False),
        arica,
        hilos,
    )
    modelo = fabrica(finalista["params"])
    y = arica["grave"].astype(int)
    tasas = None
    if finalista["datos"] == "arica":
        modelo.fit(arica[columnas], y)
    else:
        X_pais = nacional[columnas]
        y_pais = nacional["grave"].astype(int)
        razon = finalista.get("submuestreo_pais")
        if razon:
            elegidas = submuestrear_pais(y_pais, razon)
            tasas = tasas_ajuste_completo(y_pais, len(elegidas), y)
            X_pais, y_pais = X_pais.loc[elegidas], y_pais.loc[elegidas]
        modelo.fit(pd.concat([arica[columnas], X_pais]), pd.concat([y, y_pais]))
    calibracion = finalista.get("calibracion")

    def predecir(datos: pd.DataFrame) -> np.ndarray:
        prob = modelo.predict_proba(datos[columnas])[:, 1]
        if tasas is not None:
            prob = corregir_tasa_base(prob, *tasas)
        if calibracion:
            prob = aplicar_platt(prob, calibracion["a"], calibracion["b"])
        return prob

    return predecir


__all__ = [
    "BusquedaR2",
    "CANDIDATOS",
    "CARPETA_R2",
    "CATEGORIAS",
    "ESPACIOS",
    "Fabrica",
    "ajustar_finalista",
    "ajustar_platt",
    "aplicar_platt",
    "candidatos",
    "cargar_ligero",
    "cargar_prueba",
    "columnas_finalistas",
    "correr",
    "elegir_finalistas",
    "metricas_prueba",
    "pliegues",
    "platt_cruzado",
    "posiciones_finalistas_y_prueba",
    "resumir_oof",
    "umbral_max_f1",
]
