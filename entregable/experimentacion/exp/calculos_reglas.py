"""Cálculos pesados de las reglas (tarea 6), con caché en ``datos/e04_cache``.

Los usan ``scripts/e04_reglas.py`` (para precalcular) y el notebook
``e04_reglas.ipynb`` (que solo lee si la caché existe). Todo es entrenamiento:
Arica ``particion == "entrenamiento"`` y el país sin Arica, también de
entrenamiento. Aquí no se llama a ``abrir_prueba``.
"""

import itertools
import json
import time

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from exp import reglas_exp as rx
from exp.agrupamiento import ejecutar_con_cache, exigir_memoria
from exp.protocolo import bootstrap_pareado

CARPETA_OOF_C01 = rx.CARPETA_RESULTADOS / "e02_oof"
MIN_ANIOS = 4

# Ronda 2: rejilla de afinado de los dos mejores conjuntos de la ronda 1.
REJILLA_SELECCION = {
    "min_n_antecedente": None,  # None: el valor de la ronda 1 y 50
    "orden": ["lift", "wilson_inf"],
    "max_jaccard": [0.3, 0.5, 0.8],
    "max_reglas": [10, 15, 25, 40],
}
REJILLA_SUBGRUPOS = {
    "profundidad": [2, 3],
    "min_n": [30, 50, 100],
    "max_subgrupos": [10, 15, 25, 40],
}


def cache(clave, funcion):
    return ejecutar_con_cache(clave, funcion, carpeta=rx.CARPETA_CACHE)


class Contexto:
    """Datos de entrenamiento cargados una vez (Arica en el orden de la vista)."""

    def __init__(self):
        self.arica = rx.cargar_arica("entrenamiento")
        self.grave = self.arica["grave"].to_numpy().astype(bool)
        self.anios = self.arica["anio"].to_numpy()
        self._matrices = {}
        self._pais = {}

    def matriz(self, columna: str) -> rx.MatrizItems:
        if columna not in self._matrices:
            self._matrices[columna] = rx.MatrizItems.desde_items(self.arica[columna])
        return self._matrices[columna]

    def pais(self, atributos: tuple, solo_segmento: bool = False):
        clave = (atributos, solo_segmento)
        if clave not in self._pais:
            exigir_memoria(1.5)
            datos = rx.cargar_pais("entrenamiento", list(atributos), solo_segmento)
            matriz = rx.MatrizItems.desde_items(datos["items"])
            self._pais[clave] = (datos.drop(columns="items"), matriz)
        return self._pais[clave]

    def oof_c01(self) -> np.ndarray:
        return np.load(CARPETA_OOF_C01 / "C01.npy")


def _resultado_cv(cv: dict) -> dict:
    return {
        "oof": cv["oof"],
        "pr_auc_pliegues": cv["pr_auc_pliegues"],
        "pr_auc_cv": cv["pr_auc_cv"],
        "sd_cv": cv["sd_cv"],
        "pr_auc_oof": cv["pr_auc_oof"],
        "estabilidad": rx.estabilidad_entre_pliegues(cv.get("por_pliegue", [])),
        "por_pliegue": [
            {"antecedentes": p["antecedentes"], **_simple(p.get("extra", {}))}
            for p in cv.get("por_pliegue", [])
        ],
    }


def _simple(extra: dict) -> dict:
    """Solo los valores livianos del pliegue (sin tablas)."""
    return {
        k: v for k, v in extra.items() if isinstance(v, (int, float, str, dict))
    }


def _ronda1_arica(contexto: Contexto, id_: str) -> dict:
    experimento = rx.EXPERIMENTOS[id_]
    matriz = contexto.matriz(experimento["items"])
    grave, anios = contexto.grave, contexto.anios
    inicio = time.perf_counter()
    if experimento["metodo"] == "hgb":
        return _ronda1_hgb(contexto, experimento)
    cv = rx.cv_reglas(matriz, grave, anios, rx.ajustador_de(experimento))
    resultado = {"id": id_, **_resultado_cv(cv), "tasa_base": float(grave.mean())}
    resultado["n_total"] = int(grave.size)
    if experimento["metodo"] == "seleccion":
        completo = rx.seleccionar_reglas(matriz, grave, anios, experimento["config"])
        finales = completo["finales"]
        resultado["significativas"] = completo["significativas"]
        resultado["pasos"] = completo["pasos"]
        resultado["umbral_lift"] = completo["umbral_lift"]
        significativas = completo["significativas"]
        resultado["pct_significativas_repite"] = (
            float(significativas["se_repite"].mean() * 100)
            if len(significativas)
            else np.nan
        )
    elif experimento["metodo"] == "trivial":
        finales = rx.reglas_triviales(matriz, grave, experimento["reglas"])
    elif experimento["metodo"] == "subgrupos":
        finales = rx.subgrupos_wracc(matriz, grave, **experimento["opciones"])
    else:  # logística: el «conjunto» son los indicadores, no reglas finales
        finales = None
    if finales is not None:
        finales = rx.agregar_wilson(finales)
        resultado["finales"] = finales
        repite = rx.pct_repite(matriz, grave, anios, finales, MIN_ANIOS)
        resultado["resumen"] = rx.resumen_conjunto(finales, repite)
    else:
        resultado["resumen"] = rx.resumen_conjunto(None, np.nan)
    resultado["segundos"] = time.perf_counter() - inicio
    return resultado


def _columnas_c01() -> list[str]:
    meta = json.loads((CARPETA_OOF_C01 / "C01.json").read_text(encoding="utf-8"))
    return meta["columnas"], [p["params"] for p in meta["busqueda"]["por_pliegue"]]


def _x_c01(contexto: Contexto) -> tuple[pd.DataFrame, list[dict]]:
    columnas, params = _columnas_c01()
    vista = pd.read_csv(rx.RUTA_VISTA, encoding="utf-8-sig")
    vista = vista[vista["particion"] == "entrenamiento"].reset_index(drop=True)
    if not (vista["id_siniestro"].to_numpy() == contexto.arica["id_siniestro"]).all():
        raise ValueError("el orden de Arica no coincide con la vista")
    return vista[columnas], params


def _ronda1_hgb(contexto: Contexto, experimento: dict) -> dict:
    X, params = _x_c01(contexto)
    matriz = contexto.matriz(experimento["items"])
    cv = rx.cv_hgb_con_reglas(
        X, matriz, contexto.grave, contexto.anios, params, experimento["config"]
    )
    return {
        "id": "R10",
        **{k: cv[k] for k in ("oof", "pr_auc_pliegues", "pr_auc_cv", "sd_cv")},
        "pr_auc_oof": cv["pr_auc_oof"],
        "n_reglas_pliegue": cv["n_reglas"],
        "resumen": rx.resumen_conjunto(None, np.nan),
        "segundos": cv["segundos"],
        "estabilidad": np.nan,
    }


def c01_reajustado(contexto: Contexto) -> dict:
    """C01 reajustado con sus hiperparámetros por pliegue (control de R10)."""

    def calcular():
        X, params = _x_c01(contexto)
        cv = rx.cv_hgb_con_reglas(
            X, contexto.matriz("items_actuales"), contexto.grave, contexto.anios,
            params, None,
        )
        original = contexto.oof_c01()
        cv["diferencia_maxima"] = float(np.nanmax(np.abs(cv["oof"] - original)))
        return cv

    return cache("c01_reajustado", calcular)


def _ronda1_pais(contexto: Contexto, id_: str) -> dict:
    """R05: reglas del país sin Arica, evaluadas como puntaje en Arica."""
    experimento = rx.EXPERIMENTOS[id_]
    datos, matriz_pais = contexto.pais(tuple(rx.ATRIBUTOS_SIMPLES))
    grave_pais = datos["grave"].to_numpy()
    inicio = time.perf_counter()
    completo = rx.seleccionar_reglas(
        matriz_pais, grave_pais, datos["anio"].to_numpy(), experimento["config"]
    )
    finales = rx.agregar_wilson(completo["finales"])
    tasa_pais = completo["tasa_base"]
    matriz_arica = contexto.matriz(experimento["items"])
    oof = rx.puntaje_matriz(matriz_arica, finales["items"], finales["confianza"], tasa_pais)
    pr_auc = rx.pr_auc_por_pliegue(contexto.grave, oof)
    repite = rx.pct_repite(
        matriz_pais, grave_pais, datos["anio"].to_numpy(), finales, MIN_ANIOS
    )
    significativas = completo["significativas"]
    return {
        "id": id_,
        "oof": oof,
        "pr_auc_pliegues": pr_auc,
        "pr_auc_cv": float(pr_auc.mean()),
        "sd_cv": float(pr_auc.std(ddof=1)),
        "pr_auc_oof": float(average_precision_score(contexto.grave, oof)),
        "estabilidad": np.nan,
        "finales": finales,
        "significativas": significativas,
        "pasos": completo["pasos"],
        "umbral_lift": completo["umbral_lift"],
        "tasa_base": tasa_pais,
        "n_total": completo["n_total"],
        "pct_significativas_repite": float(significativas["se_repite"].mean() * 100),
        "resumen": rx.resumen_conjunto(finales, repite),
        "segundos": time.perf_counter() - inicio,
    }


def ronda1(contexto: Contexto, id_: str) -> dict:
    experimento = rx.EXPERIMENTOS[id_]
    if experimento["datos"] == "País":
        return cache(f"r1_{id_}", lambda: _ronda1_pais(contexto, id_))
    return cache(f"r1_{id_}", lambda: _ronda1_arica(contexto, id_))


def ronda1_r08(contexto: Contexto) -> dict:
    """R08: subgrupos de colisiones y choques graves en el país sin Arica."""

    def calcular():
        atributos = tuple(rx.ATRIBUTOS_COLISION)
        datos, matriz = contexto.pais(atributos, solo_segmento=True)
        grave_pais = datos["grave"].to_numpy()
        inicio = time.perf_counter()
        subgrupos = rx.subgrupos_wracc(
            matriz, grave_pais, profundidad=2, min_n=50, min_graves=10,
            max_subgrupos=15,
        )
        subgrupos = rx.agregar_wilson(subgrupos)
        repite = rx.pct_repite(
            matriz, grave_pais, datos["anio"].to_numpy(), subgrupos, MIN_ANIOS
        )
        segundos = time.perf_counter() - inicio
        # Puntaje en las colisiones y choques de Arica (mismos pliegues).
        items = rx.items_arica(contexto.arica, list(atributos))
        matriz_arica = rx.MatrizItems.desde_items(items)
        tasa = float(grave_pais.mean())
        puntaje = rx.puntaje_matriz(
            matriz_arica, subgrupos["items"], subgrupos["confianza"], tasa
        )
        segmento = contexto.arica["tipo_grupo"].isin(rx.SEGMENTO_COLISIONES).to_numpy()
        pr_r08 = rx.pr_auc_por_pliegue(contexto.grave, puntaje, segmento)
        pr_c01 = rx.pr_auc_por_pliegue(contexto.grave, contexto.oof_c01(), segmento)
        comparacion = bootstrap_pareado(
            contexto.grave[segmento], puntaje[segmento], contexto.oof_c01()[segmento]
        )
        return {
            "subgrupos": subgrupos,
            "n_total": int(grave_pais.size),
            "tasa_base": tasa,
            "pct_se_repite": repite,
            "oof_segmento": puntaje,
            "segmento": segmento,
            "pr_auc_segmento": float(pr_r08.mean()),
            "sd_segmento": float(pr_r08.std(ddof=1)),
            "pr_auc_segmento_c01": float(pr_c01.mean()),
            "bootstrap_vs_c01": comparacion,
            "n_segmento": int(segmento.sum()),
            "graves_segmento": int(contexto.grave[segmento].sum()),
            "segundos": segundos,
        }

    return cache("r1_R08", calcular)


def mejores_ronda1(contexto: Contexto, cuantos: int = 2) -> list[str]:
    """Los conjuntos de reglas con mayor PR-AUC de CV (criterio fijado antes)."""
    valores = {
        id_: ronda1(contexto, id_)["pr_auc_cv"] for id_ in rx.CONJUNTOS_DE_REGLAS
    }
    return sorted(valores, key=lambda i: (-valores[i], i))[:cuantos]


# --- Ronda 2 -------------------------------------------------------------------


def _fila_variante(id_, variante, config, oof, grave, finales, repite, extra=None):
    pr_auc = rx.pr_auc_por_pliegue(grave, oof)
    return {
        "origen": id_,
        "variante": variante,
        "config": json.dumps(config, ensure_ascii=False, sort_keys=True),
        "pr_auc_cv": float(pr_auc.mean()),
        "sd_cv": float(pr_auc.std(ddof=1)),
        "pr_auc_oof": float(average_precision_score(grave, oof)),
        **rx.resumen_conjunto(finales, repite),
        **(extra or {}),
    }


def _previas_pliegue(previas, filas):
    """Coberturas ya publicadas, restringidas a las filas de ajuste."""
    return None if previas is None else [p[filas] for p in previas]


def _ronda2_seleccion_arica(contexto, id_, experimento, previas=None):
    """Rejilla de la selección por umbrales.

    Con ``previas`` (coberturas ya publicadas en el entrenamiento) la
    selección de cada pliegue y la final saltan las reglas no publicables.
    """
    matriz = contexto.matriz(experimento["items"])
    grave, anios = contexto.grave, contexto.anios
    base = {**rx.CONFIG_REFERENCIA, **experimento["config"]}
    valores_n = sorted({base["min_n_antecedente"], 50})
    filas, oofs = [], {}
    pliegues = rx.pliegues_arica(grave)
    for min_n in valores_n:
        config_n = {**base, "min_n_antecedente": min_n}
        filtradas = [
            rx.filtrar_reglas(matriz.filas(a), grave[a], anios[a], config_n)
            for a, _ in pliegues
        ]
        completo = rx.filtrar_reglas(matriz, grave, anios, config_n)
        for orden, jaccard, maximo in itertools.product(
            REJILLA_SELECCION["orden"],
            REJILLA_SELECCION["max_jaccard"],
            REJILLA_SELECCION["max_reglas"],
        ):
            config = {
                **config_n, "orden": orden, "max_jaccard": jaccard, "max_reglas": maximo
            }
            oof = np.full(grave.size, np.nan)
            por_pliegue = []
            for (ajuste, validacion), filtro in zip(pliegues, filtradas):
                finales = rx.elegir_finales(
                    matriz.filas(ajuste), filtro["repetidas"], config,
                    previas=_previas_pliegue(previas, ajuste),
                )
                oof[validacion] = rx.puntaje_matriz(
                    matriz.filas(validacion), finales["items"], finales["confianza"],
                    filtro["tasa_base"],
                )
                por_pliegue.append({"antecedentes": list(finales["antecedente"])})
            finales = rx.elegir_finales(
                matriz, completo["repetidas"], config, previas=previas
            )
            repite = rx.pct_repite(matriz, grave, anios, finales, MIN_ANIOS)
            variante = f"{id_}_n{min_n}_{orden}_j{jaccard}_m{maximo}"
            oofs[variante] = oof
            filas.append(
                _fila_variante(
                    id_, variante, config, oof, grave, finales, repite,
                    {"estabilidad": rx.estabilidad_entre_pliegues(por_pliegue)},
                )
            )
    return pd.DataFrame(filas), oofs


def _recortar(matriz, ranking, maximo, previas):
    if previas is None:
        return ranking.head(maximo)
    return rx.elegir_publicables(matriz, ranking, maximo, previas)


def _ronda2_subgrupos(contexto, id_, experimento, previas=None):
    """Rejilla de subgrupos; con ``previas`` recorta solo a los publicables."""
    matriz = contexto.matriz(experimento["items"])
    grave, anios = contexto.grave, contexto.anios
    filas, oofs = [], {}
    # Con privacidad se piden más subgrupos para poder saltar los no publicables.
    pedidos = 100 if previas is not None else max(REJILLA_SUBGRUPOS["max_subgrupos"])
    for profundidad, min_n in itertools.product(
        REJILLA_SUBGRUPOS["profundidad"], REJILLA_SUBGRUPOS["min_n"]
    ):
        opciones = {
            "profundidad": profundidad, "min_n": min_n, "min_graves": 10,
            "max_subgrupos": pedidos,
        }
        # Se piden los mejores una vez y se recortan (el orden es por WRAcc).
        por_pliegue = []
        for ajuste, validacion in rx.pliegues_arica(grave):
            ranking = rx.subgrupos_wracc(matriz.filas(ajuste), grave[ajuste], **opciones)
            por_pliegue.append(
                (ajuste, validacion, ranking, float(grave[ajuste].mean()))
            )
        completo = rx.subgrupos_wracc(matriz, grave, **opciones)
        for maximo in REJILLA_SUBGRUPOS["max_subgrupos"]:
            oof = np.full(grave.size, np.nan)
            conjuntos = []
            for ajuste, validacion, ranking, tasa in por_pliegue:
                tabla = _recortar(
                    matriz.filas(ajuste), ranking, maximo,
                    _previas_pliegue(previas, ajuste),
                )
                oof[validacion] = rx.puntaje_matriz(
                    matriz.filas(validacion), tabla["items"], tabla["confianza"], tasa
                )
                conjuntos.append({"antecedentes": list(tabla["antecedente"])})
            finales = _recortar(matriz, completo, maximo, previas)
            repite = rx.pct_repite(matriz, grave, anios, finales, MIN_ANIOS)
            config = {**opciones, "max_subgrupos": maximo}
            variante = f"{id_}_p{profundidad}_n{min_n}_m{maximo}"
            oofs[variante] = oof
            filas.append(
                _fila_variante(
                    id_, variante, config, oof, grave, finales, repite,
                    {"estabilidad": rx.estabilidad_entre_pliegues(conjuntos)},
                )
            )
    return pd.DataFrame(filas), oofs


def _ronda2_pais(contexto, id_, experimento):
    datos, matriz_pais = contexto.pais(tuple(rx.ATRIBUTOS_SIMPLES))
    grave_pais = datos["grave"].to_numpy()
    anios_pais = datos["anio"].to_numpy()
    matriz_arica = contexto.matriz(experimento["items"])
    base = {**rx.CONFIG_REFERENCIA, **experimento["config"]}
    filas, oofs = [], {}
    for min_n in sorted({base["min_n_antecedente"], 50}):
        config_n = {**base, "min_n_antecedente": min_n}
        completo = rx.filtrar_reglas(matriz_pais, grave_pais, anios_pais, config_n)
        for orden, jaccard, maximo in itertools.product(
            REJILLA_SELECCION["orden"],
            REJILLA_SELECCION["max_jaccard"],
            REJILLA_SELECCION["max_reglas"],
        ):
            config = {
                **config_n, "orden": orden, "max_jaccard": jaccard, "max_reglas": maximo
            }
            finales = rx.elegir_finales(matriz_pais, completo["repetidas"], config)
            oof = rx.puntaje_matriz(
                matriz_arica, finales["items"], finales["confianza"],
                completo["tasa_base"],
            )
            repite = rx.pct_repite(matriz_pais, grave_pais, anios_pais, finales, MIN_ANIOS)
            variante = f"{id_}_n{min_n}_{orden}_j{jaccard}_m{maximo}"
            oofs[variante] = oof
            filas.append(
                _fila_variante(
                    id_, variante, config, oof, contexto.grave, finales, repite,
                    {"estabilidad": np.nan},
                )
            )
    return pd.DataFrame(filas), oofs


def previas_entrenamiento(contexto: Contexto) -> list[np.ndarray]:
    """Coberturas de las reglas que el proyecto ya publicó (entrenamiento)."""
    return rx.previas_publicadas(
        "arica_entrenamiento", contexto.matriz("items_composicion")
    )


def _clave_r2(id_: str, privada: bool) -> str:
    return f"r2p_{id_}" if privada else f"r2_{id_}"


def ronda2(contexto: Contexto, id_: str, privada: bool = False) -> pd.DataFrame:
    """Rejilla de afinado de un conjunto de la ronda 1 (tabla y OOF en caché).

    ``privada=True`` aplica, dentro de cada pliegue, la regla de privacidad
    frente a las reglas que el proyecto ya publicó.
    """
    experimento = rx.EXPERIMENTOS[id_]

    def calcular():
        inicio = time.perf_counter()
        previas = previas_entrenamiento(contexto) if privada else None
        if experimento["datos"] == "País":
            if privada:
                raise ValueError("la privacidad por pliegue es solo para Arica")
            tabla, oofs = _ronda2_pais(contexto, id_, experimento)
        elif experimento["metodo"] == "subgrupos":
            tabla, oofs = _ronda2_subgrupos(contexto, id_, experimento, previas)
        else:
            tabla, oofs = _ronda2_seleccion_arica(contexto, id_, experimento, previas)
        return {"tabla": tabla, "oofs": oofs, "segundos": time.perf_counter() - inicio}

    return cache(_clave_r2(id_, privada), calcular)["tabla"]


def oofs_ronda2(contexto: Contexto, id_: str, privada: bool = False) -> dict:
    ronda2(contexto, id_, privada)
    return cache(_clave_r2(id_, privada), lambda: None)["oofs"]
