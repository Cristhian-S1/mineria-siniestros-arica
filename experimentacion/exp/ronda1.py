"""Ronda 1 de clasificación (tarea 3): los 40 experimentos C01 a C40.

Define cada experimento de ``ideas/plan_experimentos.md`` (sección 3) y lo
corre con el protocolo de ``exp.protocolo``. Cada experimento guarda:

- ``resultados/e02_oof/<id>.npy``: probabilidad fuera de pliegue de cada fila de
  entrenamiento de Arica, en el orden de ``vista_clasificacion.csv`` (``nan``
  fuera del segmento en los modelos segmentados). No lleva ids ni coordenadas.
- ``resultados/e02_oof/<id>.json``: segundos, vista, columnas e
  hiperparámetros elegidos en cada pliegue.

La ejecución es reanudable: un id que ya tiene ``.npy`` no se vuelve a correr.
``V*`` (la vista ganadora del bloque A) se fija con C03 a C06 y queda en
``resultados/e02_v_estrella.json`` antes de correr C07.

Nunca se leen filas de prueba: ``cargar_datos`` filtra ``particion ==
"entrenamiento"`` en las dos fuentes, y este módulo no llama a
``abrir_prueba``.

Uso, desde ``proyecto/``::

    uv run ... python experimentacion/scripts/e02_ronda1.py [C01 C02 ...]
"""

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score
from sklearn.model_selection import (
    ParameterSampler,
    StratifiedKFold,
    train_test_split,
)

from exp.base_nacional import LLAVE, REGION_ARICA
from exp.modelos import (
    ESPACIOS,
    ModeloSegmentado,
    calibrar,
    corregir_tasa_base,
    crear_busqueda,
    crear_modelo,
)
from exp.protocolo import bootstrap_pareado, cv_arica
from exp.vistas import (
    COMPOSICION,
    DETALLE_PARTE,
    INTERACCIONES,
    SEGMENTO_COLISIONES_CHOQUES,
    VARIABLES_MASA,
    VISTAS,
)
from siniestros.config import N_PLIEGUES, PROCESADOS, SEMILLA

CARPETA_EXPERIMENTACION = Path(__file__).resolve().parent.parent
CARPETA_RESULTADOS = CARPETA_EXPERIMENTACION / "resultados"
CARPETA_OOF = CARPETA_RESULTADOS / "e02_oof"
RUTA_V_ESTRELLA = CARPETA_RESULTADOS / "e02_v_estrella.json"
RUTA_BASE_NACIONAL = CARPETA_EXPERIMENTACION / "datos" / "base_nacional.csv"
RUTA_VISTA_ARICA = PROCESADOS / "vista_clasificacion.csv"

HILOS = os.cpu_count() or 1
N_BUSQUEDA = 20
# Búsqueda de los modelos nacionales: sobre un 80/20 del resto del país (sin
# filas de Arica), con menos combinaciones en los modelos lentos.
N_BUSQUEDA_PAIS = {"hgb": 12, "lightgbm": 15, "catboost": 6}
MAX_FILAS_AJUSTE_PAIS = {"catboost": 80_000}
SUBMUESTREO_PAIS_C26 = 4  # no graves por cada grave del resto del país

# Columnas de la base nacional que se agregan a las filas de Arica de la vista.
COLUMNAS_NACIONALES_ARICA = (
    ["region", "comuna"] + DETALLE_PARTE + COMPOSICION + list(VARIABLES_MASA)
)
OPCIONES_F = {"codificacion": "onehot", "hora": "ciclica"}


@dataclass
class Experimento:
    """Una fila de la sección 3 del plan."""

    id: str
    bloque: str
    vista: str  # nombre en VISTAS, o "V*" y "V*+<variable>"
    datos: str  # "arica", "pais_a_arica" o "pais_mas_arica"
    algoritmo: str
    tratamiento: str
    descripcion: str
    opciones: dict = field(default_factory=dict)
    n_busqueda: int = N_BUSQUEDA  # 0: hiperparámetros fijos
    segmento: bool = False
    calibrar: bool = False
    ajuste_pais: str | None = None  # clave de la búsqueda nacional compartida
    params_de: str | None = None  # bloque F: de dónde salen los hiperparámetros
    submuestreo_pais: int | None = None


def _a(id_, vista, descripcion, **kwargs):
    return Experimento(
        id_, "A", vista, "arica", "hgb", "sin_corregir", descripcion, **kwargs
    )


def _f(id_, algoritmo, tratamiento, descripcion, opciones=None, **kwargs):
    params_de = "lightgbm" if algoritmo == "lightgbm" else "hgb"
    return Experimento(
        id_,
        "F",
        "V*",
        "arica",
        algoritmo,
        tratamiento,
        descripcion,
        opciones={**OPCIONES_F, **(opciones or {})},
        n_busqueda=0,
        params_de=params_de,
        **kwargs,
    )


EXPERIMENTOS = [
    # A. Variables sobre HGB, Arica
    _a("C01", "base+osm+parte", "Control actual"),
    _a("C02", "base+parte", "Control sin OSM"),
    _a("C03", "arica_base+parte+detalle", "Detalle del parte"),
    _a("C04", "arica_base+parte+composicion", "Composición de conductores"),
    _a("C05", "arica_base+parte+detalle+composicion", "Detalle más composición"),
    _a("C06", "arica_base+osm+parte+detalle+composicion", "C05 más OSM"),
    _a(
        "C07",
        "V*",
        "Interacciones de V* más noche y fin de semana",
        opciones={"interacciones": "V*", "derivadas": True},
    ),
    _a("C08", "V*", "Hora cíclica y franjas", opciones={"hora": "ciclica_franjas"}),
    _a("C09", "V*+asimetria_masa", "V* más asimetría de masa"),
    _a("C10", "V*+categoria_detalle", "V* más categoría detallada"),
    # B. Algoritmos sobre V*, Arica
    Experimento(
        "C11", "B", "V*", "arica", "lightgbm", "sin_corregir", "Categóricas nativas"
    ),
    Experimento(
        "C12", "B", "V*", "arica", "catboost", "sin_corregir", "Profundidad <= 6"
    ),
    Experimento(
        "C13",
        "B",
        "V*",
        "arica",
        "logistica",
        "sin_corregir",
        "Logística L2 con interacciones de V*",
        opciones={"interacciones": "V*"},
    ),
    Experimento(
        "C14",
        "B",
        "V*",
        "arica",
        "ebm",
        "sin_corregir",
        "EBM, 5 interacciones",
        n_busqueda=6,
    ),
    Experimento(
        "C15",
        "B",
        "V*",
        "arica",
        "naive_bayes",
        "sin_corregir",
        "Naive Bayes categórico",
    ),
    # C. Vistas de una fuente y antes del hecho
    Experimento(
        "C16", "C", "antes_del_hecho", "arica", "hgb", "sin_corregir", "Antes del hecho"
    ),
    Experimento(
        "C17", "C", "minima_parte", "arica", "hgb", "sin_corregir", "Seis variables"
    ),
    # D. Modelos segmentados para colisiones + choques
    Experimento(
        "C18", "D", "V*", "arica", "hgb", "sin_corregir", "Segmento, HGB", segmento=True
    ),
    Experimento(
        "C19",
        "D",
        "V*",
        "arica",
        "logistica",
        "sin_corregir",
        "Segmento, logística con interacciones",
        opciones={"interacciones": "V*"},
        segmento=True,
    ),
    Experimento(
        "C20",
        "D",
        "nacional_detalle+composicion",
        "pais_a_arica",
        "lightgbm",
        "sin_corregir",
        "Segmento, país a Arica",
        segmento=True,
        ajuste_pais="lightgbm_segmento",
    ),
    Experimento(
        "C21",
        "D",
        "nacional_detalle+composicion",
        "pais_mas_arica",
        "lightgbm",
        "sin_corregir",
        "Segmento, país + Arica",
        segmento=True,
        ajuste_pais="lightgbm_segmento",
    ),
    # E. Datos nacionales
    Experimento(
        "C22",
        "E",
        "nacional_base+parte",
        "pais_a_arica",
        "hgb",
        "sin_corregir",
        "País a Arica",
        opciones={"codificacion": "nativa"},
        ajuste_pais="hgb_base_parte",
    ),
    Experimento(
        "C23",
        "E",
        "nacional_base+parte",
        "pais_mas_arica",
        "hgb",
        "sin_corregir",
        "País + Arica, mismo peso",
        opciones={"codificacion": "nativa"},
        ajuste_pais="hgb_base_parte",
    ),
    Experimento(
        "C24",
        "E",
        "nacional_detalle+composicion",
        "pais_mas_arica",
        "lightgbm",
        "sin_corregir",
        "Detalle y composición, país + Arica",
        ajuste_pais="lightgbm_detalle",
    ),
    Experimento(
        "C25",
        "E",
        "nacional_detalle+composicion",
        "pais_mas_arica",
        "catboost",
        "sin_corregir",
        "Comuna con estadística de objetivo ordenada",
        ajuste_pais="catboost_detalle",
    ),
    Experimento(
        "C26",
        "E",
        "nacional_detalle+composicion",
        "pais_mas_arica",
        "lightgbm",
        "sin_corregir",
        "Submuestreo 1:4 del país y corrección de tasa base",
        ajuste_pais="lightgbm_detalle",
        submuestreo_pais=SUBMUESTREO_PAIS_C26,
    ),
    Experimento(
        "C27",
        "E",
        "nacional_base",
        "pais_mas_arica",
        "lightgbm",
        "sin_corregir",
        "Antes del hecho nacional",
        ajuste_pais="lightgbm_base",
    ),
    # F. Desbalance (hiperparámetros fijos, one-hot y hora cíclica)
    _f(
        "C28",
        "hgb",
        "sin_corregir",
        "Solo umbral con calibración sigmoide",
        calibrar=True,
    ),
    _f(
        "C29",
        "hgb",
        "pesos_moderados",
        "Peso 3 a los graves (FN:FP 3:1)",
        {"peso_positivo": 3.0},
    ),
    _f(
        "C30",
        "lightgbm",
        "focal",
        "Pérdida focal gamma 1 con calibración",
        {"gamma": 1.0},
        calibrar=True,
    ),
    _f("C31", "hgb", "oversampling", "Oversampling 0,3", {"sampling_strategy": 0.3}),
    _f("C32", "hgb", "smotenc_parcial", "SMOTENC 0,2", {"sampling_strategy": 0.2}),
    _f("C33", "hgb", "smotenc_parcial", "SMOTENC 0,4", {"sampling_strategy": 0.4}),
    _f("C34", "hgb", "submuestreo_1a1", "Submuestreo 1:1"),
    _f("C35", "hgb", "submuestreo_1a2", "Submuestreo 1:2"),
    _f("C36", "hgb", "submuestreo_1a4", "Submuestreo 1:4"),
    _f("C37", "hgb", "enn", "Edited Nearest Neighbours"),
    _f("C38", "hgb", "instance_hardness", "Instance Hardness Threshold"),
    _f("C39", "hgb", "smote_tomek", "SMOTE + Tomek 0,3", {"sampling_strategy": 0.3}),
    _f(
        "C40",
        "easy_ensemble",
        "sin_corregir",
        "EasyEnsemble con HGB de base",
        {"n_estimadores": 10},
    ),
]
# Referencia del bloque F sin calibrar: no cuenta en los 40 ni va al registro;
# da la fila «sin_corregir» de la tabla del desbalance.
REFERENCIA_F = _f("C28_ref", "hgb", "sin_corregir", "Referencia F sin calibrar")
POR_ID = {experimento.id: experimento for experimento in EXPERIMENTOS + [REFERENCIA_F]}
ORDEN = [experimento.id for experimento in EXPERIMENTOS] + [REFERENCIA_F.id]


def cargar_datos() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Entrenamiento de Arica (con OSM) y entrenamiento del resto del país.

    Arica sale de ``vista_clasificacion.csv`` (mismo orden de filas que el
    notebook 04, así los pliegues son los mismos) con las columnas extra de
    la base nacional, unidas por la llave del proyecto (``anio`` +
    ``id_siniestro``). Las dos fuentes se filtran a ``entrenamiento`` al leer.
    """
    vista = pd.read_csv(RUTA_VISTA_ARICA, encoding="utf-8-sig")
    arica = vista[vista["particion"] == "entrenamiento"].reset_index(drop=True)
    base = pd.read_csv(RUTA_BASE_NACIONAL, encoding="utf-8-sig")
    base = base[base["particion"] == "entrenamiento"].drop(columns=["lat", "lon"])
    es_arica = base["region"] == REGION_ARICA
    extra_arica = base.loc[es_arica, LLAVE + COLUMNAS_NACIONALES_ARICA]
    arica = arica.merge(extra_arica, on=LLAVE, how="left", validate="one_to_one")
    if arica[COLUMNAS_NACIONALES_ARICA].isna().all(axis=1).any():
        raise ValueError("hay filas de Arica sin columnas de la base nacional")
    nacional = base[~es_arica].reset_index(drop=True)
    # Índice distinto del de Arica para que la concatenación no los mezcle.
    nacional.index = nacional.index + len(arica)
    return arica, nacional


def pliegues(y) -> list[np.ndarray]:
    """Índices de validación de los pliegues de ``cv_arica``."""
    y = np.asarray(y).astype(int)
    division = StratifiedKFold(N_PLIEGUES, shuffle=True, random_state=SEMILLA)
    return [validacion for _, validacion in division.split(np.zeros(len(y)), y)]


def pr_auc_por_pliegue(y, prob, mascara=None) -> np.ndarray:
    """PR-AUC de cada pliegue (solo filas de ``mascara``, si se da)."""
    y = np.asarray(y).astype(int)
    prob = np.asarray(prob, dtype=float)
    mascara = np.ones(len(y), bool) if mascara is None else np.asarray(mascara)
    valores = []
    for validacion in pliegues(y):
        filas = validacion[mascara[validacion]]
        valores.append(average_precision_score(y[filas], prob[filas]))
    return np.array(valores)


def leer_v_estrella() -> dict:
    return json.loads(RUTA_V_ESTRELLA.read_text(encoding="utf-8"))


def elegir_v_estrella(y, oofs: dict) -> dict:
    """V*: mayor PR-AUC de CV entre C03 y C06; si el IC pareado no la separa,
    gana la más simple (menos columnas) de las que no se separan."""
    candidatas = {"C03": None, "C04": None, "C05": None, "C06": None}
    media = {}
    for id_ in candidatas:
        media[id_] = float(pr_auc_por_pliegue(y, oofs[id_]).mean())
    mejor = max(media, key=media.get)
    comparaciones = {}
    empatadas = [mejor]
    for id_ in candidatas:
        if id_ == mejor:
            continue
        comparacion = bootstrap_pareado(y, oofs[mejor], oofs[id_])
        comparaciones[id_] = comparacion
        if not comparacion["clara"]:
            empatadas.append(id_)
    elegida = min(
        empatadas, key=lambda id_: (len(VISTAS[POR_ID[id_].vista]), -media[id_])
    )
    return {
        "v_estrella": POR_ID[elegida].vista,
        "experimento": elegida,
        "mejor_por_pr_auc": mejor,
        "pr_auc_cv": media,
        "n_columnas": {id_: len(VISTAS[POR_ID[id_].vista]) for id_ in candidatas},
        "bootstrap_contra_mejor": comparaciones,
        "empatadas_con_la_mejor": empatadas,
    }


def resolver_vista(experimento: Experimento) -> str:
    if not experimento.vista.startswith("V*"):
        return experimento.vista
    v_estrella = leer_v_estrella()["v_estrella"]
    return experimento.vista.replace("V*", v_estrella, 1)


def _opciones(experimento: Experimento, columnas: list[str]) -> dict:
    """Opciones de ``crear_modelo``; resuelve las interacciones de V*."""
    opciones = dict(experimento.opciones)
    if opciones.get("interacciones") == "V*":
        pares = [par for par in INTERACCIONES.values() if set(par) <= set(columnas)]
        opciones["interacciones"] = pares
    return opciones


def tipos_de_columnas(datos: pd.DataFrame, columnas: list[str]):
    """Separa las columnas de la vista en categóricas y numéricas."""
    numericas = [c for c in columnas if pd.api.types.is_numeric_dtype(datos[c])]
    categoricas = [c for c in columnas if c not in numericas]
    return categoricas, numericas


def _a_json(valor):
    if isinstance(valor, dict):
        return {str(k): _a_json(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_a_json(v) for v in valor]
    if hasattr(valor, "item"):
        return valor.item()
    return valor


def _sin_prefijo(params: dict) -> dict:
    return {clave.removeprefix("modelo__"): valor for clave, valor in params.items()}


def _resumen_busquedas(busquedas: list) -> dict:
    """Mejores hiperparámetros por pliegue y el mejor candidato promedio."""
    por_pliegue = [
        {"params": _sin_prefijo(b.best_params_), "pr_auc_interna": b.best_score_}
        for b in busquedas
    ]
    candidatos = [_sin_prefijo(p) for p in busquedas[0].cv_results_["params"]]
    mismos = all(
        [_sin_prefijo(p) for p in b.cv_results_["params"]] == candidatos
        for b in busquedas
    )
    resumen = {"por_pliegue": por_pliegue}
    if mismos:
        puntajes = np.mean(
            [b.cv_results_["mean_test_score"] for b in busquedas], axis=0
        )
        mejor = int(np.argmax(puntajes))
        resumen["mejor_promedio"] = {
            "params": candidatos[mejor],
            "pr_auc_interna_media": float(puntajes[mejor]),
        }
    return resumen


def _params_fijos_f(params_de: str) -> dict:
    """Hiperparámetros del bloque F: el mejor candidato promedio de la búsqueda
    anidada «sin_corregir» sobre V* (HGB: el experimento de V*; LightGBM:
    C11). No se reoptimiza por tratamiento."""
    origen = leer_v_estrella()["experimento"] if params_de == "hgb" else "C11"
    meta = json.loads((CARPETA_OOF / f"{origen}.json").read_text(encoding="utf-8"))
    return dict(meta["busqueda"]["mejor_promedio"]["params"])


def _mascara_segmento(datos: pd.DataFrame) -> np.ndarray:
    return datos["tipo_grupo"].isin(SEGMENTO_COLISIONES_CHOQUES).to_numpy()


def ajustar_pais(clave, experimento, categoricas, numericas, opciones, X_pais, y_pais):
    """Búsqueda de hiperparámetros nacional, solo con filas del resto del país.

    80/20 estratificado del entrenamiento del resto del país; nunca ve filas de
    Arica. Se guarda en ``e02_oof/ajuste_<clave>.json`` y se reutiliza.
    """
    ruta = CARPETA_OOF / f"ajuste_{clave}.json"
    if ruta.exists():
        return json.loads(ruta.read_text(encoding="utf-8"))
    inicio = time.perf_counter()
    algoritmo = experimento.algoritmo
    X_ajuste, X_validacion, y_ajuste, y_validacion = train_test_split(
        X_pais, y_pais, test_size=0.2, stratify=y_pais, random_state=SEMILLA
    )
    maximo = MAX_FILAS_AJUSTE_PAIS.get(algoritmo)
    if maximo and len(X_ajuste) > maximo:
        X_ajuste, _, y_ajuste, _ = train_test_split(
            X_ajuste,
            y_ajuste,
            train_size=maximo,
            stratify=y_ajuste,
            random_state=SEMILLA,
        )
    candidatos = list(
        ParameterSampler(
            ESPACIOS[algoritmo], N_BUSQUEDA_PAIS[algoritmo], random_state=SEMILLA
        )
    )
    puntajes = []
    for numero, candidato in enumerate(candidatos, start=1):
        params = {**opciones, **_sin_prefijo(candidato), "hilos": HILOS}
        modelo = crear_modelo(
            algoritmo, experimento.tratamiento, categoricas, numericas, params
        )
        modelo.fit(X_ajuste, y_ajuste)
        prob = modelo.predict_proba(X_validacion)[:, 1]
        puntajes.append(float(average_precision_score(y_validacion, prob)))
        print(
            f"  ajuste {clave} {numero}/{len(candidatos)}: {puntajes[-1]:.4f}",
            flush=True,
        )
    mejor = int(np.argmax(puntajes))
    resultado = _a_json(
        {
            "clave": clave,
            "params": _sin_prefijo(candidatos[mejor]),
            "pr_auc_validacion_pais": puntajes[mejor],
            "candidatos": [_sin_prefijo(c) for c in candidatos],
            "puntajes": puntajes,
            "n_ajuste": len(X_ajuste),
            "n_validacion": len(X_validacion),
            "segundos": round(time.perf_counter() - inicio, 1),
        }
    )
    ruta.write_text(
        json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return resultado


def submuestrear_pais(y_pais: pd.Series, razon: int) -> pd.Index:
    """Índice de las filas del país que quedan tras submuestrear (C26).

    Quedan todos los graves y ``razon`` no graves por cada grave, elegidos al
    azar con la semilla del proyecto.

    El submuestreo se hace **una sola vez, fuera de** ``cv_arica``, y no en
    cada pliegue. Es equivalente a hacerlo dentro: las filas del país entran
    enteras al lado de ajuste de los 5 pliegues y nunca se predicen ni se
    evalúan, así que ninguna fila de validación de Arica influye en qué filas
    del país quedan, y las filas de Arica no se submuestrean.
    """
    graves = y_pais[y_pais == 1].index
    no_graves = y_pais[y_pais == 0].sample(razon * len(graves), random_state=SEMILLA)
    return graves.union(no_graves.index)


def tasas_submuestreo_pais(
    y_pais: pd.Series, n_filas_pais_elegidas: int, y_arica
) -> tuple[float, float]:
    """Tasa de graves del ajuste completo (π) y del ajuste submuestreado (π_s).

    El ajuste de cada pliegue es el país más 4/5 del entrenamiento de Arica.
    En lugar de contar las filas de Arica de cada pliegue se usa la
    aproximación de 4/5 (``(N_PLIEGUES - 1) / N_PLIEGUES``) de las filas y de
    los graves de Arica, igual para los 5 pliegues. Como los pliegues son
    estratificados, la diferencia con el conteo exacto es de pocas filas y
    no cambia la corrección de forma apreciable. ``corregir_tasa_base`` lleva
    después la probabilidad de π_s a π.
    """
    y_arica = np.asarray(y_arica).astype(int)
    fraccion = (N_PLIEGUES - 1) / N_PLIEGUES
    n_arica_ajuste = len(y_arica) * fraccion
    graves_arica_ajuste = y_arica.sum() * fraccion
    graves = y_pais.sum() + graves_arica_ajuste
    tasa_original = graves / (len(y_pais) + n_arica_ajuste)
    tasa_submuestreo = graves / (n_filas_pais_elegidas + n_arica_ajuste)
    return float(tasa_original), float(tasa_submuestreo)


def correr_experimento(
    experimento: Experimento, arica: pd.DataFrame, nacional: pd.DataFrame
):
    """Corre un experimento y guarda su ``.npy`` y su ``.json``.

    En C26 el submuestreo de los no graves del país se hace una sola vez,
    fuera de ``cv_arica`` (``submuestrear_pais`` explica por qué es
    equivalente a hacerlo en cada pliegue), y la tasa del ajuste usa la
    aproximación de 4/5 de Arica (``tasas_submuestreo_pais``).
    """
    vista = resolver_vista(experimento)
    columnas = list(VISTAS[vista])
    categoricas, numericas = tipos_de_columnas(arica, columnas)
    opciones = _opciones(experimento, columnas)
    X = arica[columnas]
    y = arica["grave"].astype(int)
    meta = {
        "id": experimento.id,
        "vista": vista,
        "columnas": columnas,
        "algoritmo": experimento.algoritmo,
        "tratamiento": experimento.tratamiento,
        "datos": experimento.datos,
        "opciones": opciones,
    }
    inicio = time.perf_counter()
    creados = []

    if experimento.datos == "arica":
        if experimento.n_busqueda:

            def crear():
                return crear_busqueda(
                    experimento.algoritmo,
                    experimento.tratamiento,
                    categoricas,
                    numericas,
                    opciones,
                    n_iter=experimento.n_busqueda,
                )

        else:
            params_fijos = _params_fijos_f(experimento.params_de)
            meta["params"] = params_fijos

            def crear():
                return crear_modelo(
                    experimento.algoritmo,
                    experimento.tratamiento,
                    categoricas,
                    numericas,
                    {**opciones, **params_fijos},
                )

        def fabrica():
            modelo = crear()
            if experimento.calibrar:
                modelo = calibrar(modelo)
            if experimento.segmento:
                modelo = ModeloSegmentado(modelo, valores=SEGMENTO_COLISIONES_CHOQUES)
            creados.append(modelo)
            return modelo

        prob = cv_arica(fabrica, X, y)
        if experimento.n_busqueda:
            busquedas = [
                m.estimator_ if isinstance(m, ModeloSegmentado) else m for m in creados
            ]
            meta["busqueda"] = _resumen_busquedas(busquedas)
    else:
        pais = nacional
        if experimento.segmento:
            pais = nacional[_mascara_segmento(nacional)]
        X_pais = pais[columnas]
        y_pais = pais["grave"].astype(int)
        ajuste = ajustar_pais(
            experimento.ajuste_pais,
            experimento,
            categoricas,
            numericas,
            opciones,
            X_pais,
            y_pais,
        )
        params = {**opciones, **ajuste["params"], "hilos": HILOS}
        meta["params"] = ajuste["params"]
        meta["ajuste_pais"] = {
            k: ajuste[k] for k in ("clave", "pr_auc_validacion_pais", "segundos")
        }
        inicio = time.perf_counter()  # la búsqueda nacional se informa aparte

        if experimento.submuestreo_pais:
            # Una sola vez, fuera de cv_arica: ver submuestrear_pais.
            elegidas = submuestrear_pais(y_pais, experimento.submuestreo_pais)
            tasa_original, tasa_submuestreo = tasas_submuestreo_pais(
                y_pais, len(elegidas), y
            )
            X_pais = X_pais.loc[elegidas]
            y_pais = y_pais.loc[elegidas]
            meta["tasa_original"] = float(tasa_original)
            meta["tasa_submuestreo"] = float(tasa_submuestreo)

        def fabrica():
            modelo = crear_modelo(
                experimento.algoritmo,
                experimento.tratamiento,
                categoricas,
                numericas,
                params,
            )
            if experimento.segmento:
                modelo = ModeloSegmentado(modelo, valores=SEGMENTO_COLISIONES_CHOQUES)
            return modelo

        meta["n_filas_pais"] = len(X_pais)
        if experimento.datos == "pais_a_arica":
            # Sin filas de Arica en el ajuste: un solo modelo predice todos los
            # pliegues (equivale a la CV, porque ningún pliegue entra al ajuste).
            modelo = fabrica()
            modelo.fit(X_pais, y_pais)
            prob = modelo.predict_proba(X)[:, 1]
        else:
            prob = cv_arica(fabrica, X, y, X_pais, y_pais)
        if experimento.submuestreo_pais:
            meta["pr_auc_sin_corregir"] = float(average_precision_score(y, prob))
            prob = corregir_tasa_base(prob, tasa_original, tasa_submuestreo)

    meta["segundos"] = round(time.perf_counter() - inicio, 1)
    np.save(CARPETA_OOF / f"{experimento.id}.npy", prob)
    (CARPETA_OOF / f"{experimento.id}.json").write_text(
        json.dumps(_a_json(meta), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return prob


def leer_oof(id_: str) -> np.ndarray:
    return np.load(CARPETA_OOF / f"{id_}.npy")


def fijar_v_estrella(y) -> dict:
    """Escribe ``e02_v_estrella.json`` con C03 a C06 (una sola vez)."""
    if RUTA_V_ESTRELLA.exists():
        return leer_v_estrella()
    oofs = {id_: leer_oof(id_) for id_ in ("C03", "C04", "C05", "C06")}
    eleccion = elegir_v_estrella(y, oofs)
    RUTA_V_ESTRELLA.write_text(
        json.dumps(_a_json(eleccion), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return eleccion


def correr(ids: list[str] | None = None) -> None:
    """Corre los experimentos pendientes en el orden del plan."""
    CARPETA_OOF.mkdir(parents=True, exist_ok=True)
    arica, nacional = cargar_datos()
    print(f"Arica entrenamiento: {len(arica)} | país entrenamiento: {len(nacional)}")
    pendientes = ids or ORDEN
    v_estrella_fijada = False
    for id_ in pendientes:
        experimento = POR_ID[id_]
        necesita_v_estrella = (
            experimento.vista.startswith("V*") or experimento.params_de
        )
        if necesita_v_estrella and not v_estrella_fijada:
            eleccion = fijar_v_estrella(arica["grave"])
            print(f"V* = {eleccion['v_estrella']}", flush=True)
            v_estrella_fijada = True
        if (CARPETA_OOF / f"{id_}.npy").exists():
            print(f"[{id_}] ya existe, se salta", flush=True)
            continue
        print(f"[{id_}] {experimento.descripcion} ...", flush=True)
        inicio = time.perf_counter()
        correr_experimento(experimento, arica, nacional)
        print(f"[{id_}] listo en {time.perf_counter() - inicio:.0f} s", flush=True)
