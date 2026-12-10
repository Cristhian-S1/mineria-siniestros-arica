"""Construye ``notebooks/04_clasificacion.ipynb`` con nbformat.

Uso, desde ``proyecto/`` (necesita ``black``: ``uv run ... --with black``):

    python scripts/generadores/construir_04_clasificacion.py  # notebook nuevo
    python scripts/generadores/construir_04_clasificacion.py --texto  # solo el markdown

Con ``--texto`` se cargan las celdas del notebook ya ejecutado, se comprueba que
el código no cambió y se reemplaza únicamente el texto de las celdas markdown.
"""

import sys
from pathlib import Path

import black
import nbformat

RUTA_NOTEBOOK = Path("notebooks") / "04_clasificacion.ipynb"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from textos_04_clasificacion import TEXTOS  # noqa: E402

CODIGO = []

CODIGO.append(
    '''import json
import sys
import time
import warnings
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import display
from imblearn.over_sampling import SMOTENC
from imblearn.pipeline import Pipeline
from scipy.stats import loguniform, randint
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_recall_curve
from sklearn.model_selection import (
    RandomizedSearchCV,
    StratifiedKFold,
    cross_val_predict,
)
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

sys.path.insert(0, str(Path("..").resolve()))
from siniestros import config, evaluacion  # noqa: E402

CARPETA_RESULTADOS = config.RESULTADOS / "clasificacion"
CARPETA_FIGURAS = config.RAIZ / "informe" / "figuras"
CARPETA_RESULTADOS.mkdir(parents=True, exist_ok=True)
CONJUNTO_COMPLETO = "base+conductor+osm+parte"
N_JOBS = -1

vista = pd.read_csv(
    config.PROCESADOS / "vista_clasificacion.csv", encoding="utf-8-sig"
)
entrenamiento = vista[vista["particion"] == "entrenamiento"].reset_index(drop=True)
prueba = vista[vista["particion"] == "prueba"].reset_index(drop=True)
y_entrenamiento = entrenamiento["grave"]

for columnas in config.CONJUNTOS.values():
    assert set(columnas).isdisjoint(config.PROHIBIDAS)

por_particion = vista.groupby("particion")["grave"].agg(siniestros="size", graves="sum")
por_particion["pct_graves"] = (
    por_particion["graves"] / por_particion["siniestros"] * 100
).round(2)
display(por_particion)

tamanos = pd.Series(
    {nombre: len(columnas) for nombre, columnas in config.CONJUNTOS.items()},
    name="variables",
)
display(tamanos.to_frame())'''
)

CODIGO.append(
    '''SEMILLA = config.SEMILLA
TRATAMIENTOS = ["sin_corregir", "class_weight", "smotenc"]


def es_categorica(columna):
    """Indica si la columna es de texto y se codifica con one-hot."""
    return not pd.api.types.is_numeric_dtype(vista[columna])


def es_binaria(columna):
    """Indica si la columna numérica solo toma los valores 0 y 1."""
    valores = set(vista[columna].unique())
    return pd.api.types.is_numeric_dtype(vista[columna]) and valores <= {0, 1}


def crear_modelo(nombre_modelo, pesos):
    """Crea el clasificador sin ajustar; ``pesos`` es None o "balanced"."""
    if nombre_modelo == "dummy":
        return DummyClassifier(strategy="prior")
    if nombre_modelo == "logistica":
        return LogisticRegression(max_iter=2000, class_weight=pesos)
    if nombre_modelo == "arbol":
        return DecisionTreeClassifier(class_weight=pesos, random_state=SEMILLA)
    if nombre_modelo == "random_forest":
        return RandomForestClassifier(
            n_estimators=300, class_weight=pesos, random_state=SEMILLA, n_jobs=1
        )
    if nombre_modelo == "hgb":
        return HistGradientBoostingClassifier(
            class_weight=pesos, random_state=SEMILLA
        )
    raise ValueError(nombre_modelo)


def construir_pipeline(nombre_modelo, tratamiento, columnas):
    """Pipeline completo: SMOTENC opcional, preprocesador y clasificador."""
    categoricas = [c for c in columnas if es_categorica(c)]
    numericas = [c for c in columnas if c not in categoricas]
    if nombre_modelo == "logistica":
        escalador = StandardScaler()
    else:
        escalador = "passthrough"
    codificador = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    preprocesador = ColumnTransformer(
        [("categoricas", codificador, categoricas), ("numericas", escalador, numericas)]
    )
    pesos = "balanced" if tratamiento == "class_weight" else None
    pasos = []
    if tratamiento == "smotenc":
        # Las binarias 0/1 se tratan como categóricas para no crear valores 0,4.
        discretas = categoricas + [c for c in numericas if es_binaria(c)]
        sobremuestreo = SMOTENC(categorical_features=discretas, random_state=SEMILLA)
        pasos.append(("smotenc", sobremuestreo))
    pasos.append(("preprocesador", preprocesador))
    pasos.append(("modelo", crear_modelo(nombre_modelo, pesos)))
    return Pipeline(pasos)


ESPACIOS = {
    "dummy": {"modelo__strategy": ["prior"]},
    "logistica": {"modelo__C": loguniform(1e-3, 1e2)},
    "arbol": {
        "modelo__max_depth": [3, 4, 5, 6, 8, 10, 12, None],
        "modelo__min_samples_leaf": randint(5, 150),
        "modelo__criterion": ["gini", "entropy"],
    },
    "random_forest": {
        "modelo__max_depth": [4, 6, 8, 12, 16, None],
        "modelo__min_samples_leaf": randint(1, 40),
        "modelo__max_features": ["sqrt", 0.2, 0.35, 0.5],
    },
    "hgb": {
        "modelo__learning_rate": loguniform(0.01, 0.3),
        "modelo__max_leaf_nodes": randint(4, 48),
        "modelo__min_samples_leaf": randint(10, 150),
        "modelo__l2_regularization": loguniform(1e-3, 10),
        "modelo__max_iter": randint(50, 400),
    },
}
MODELOS = list(ESPACIOS)

VALIDACION = StratifiedKFold(
    n_splits=config.N_PLIEGUES, shuffle=True, random_state=SEMILLA
)
PUNTAJES = {
    "pr_auc": "average_precision",
    "roc_auc": "roc_auc",
    "f1": "f1",
    "recall": "recall",
    "brier": "neg_brier_score",
}
# El Dummy tiene un solo valor posible y la búsqueda avisa que no llega a 20.
warnings.filterwarnings("ignore", message="The total space of parameters")

busquedas = {}


def valor_simple(valor):
    """Convierte tipos de numpy a tipos de Python para guardarlos en JSON."""
    return valor.item() if hasattr(valor, "item") else valor


def evaluar(nombre_modelo, tratamiento, conjunto):
    """Búsqueda aleatoria en 5 pliegues; devuelve una fila de métricas."""
    clave = (nombre_modelo, tratamiento, conjunto)
    columnas = config.CONJUNTOS[conjunto]
    inicio = time.perf_counter()
    if clave not in busquedas:
        busqueda = RandomizedSearchCV(
            construir_pipeline(nombre_modelo, tratamiento, columnas),
            ESPACIOS[nombre_modelo],
            n_iter=20,
            scoring=PUNTAJES,
            refit="pr_auc",
            cv=VALIDACION,
            n_jobs=N_JOBS,
            random_state=SEMILLA,
        )
        busqueda.fit(entrenamiento[columnas], y_entrenamiento)
        busquedas[clave] = busqueda
    busqueda = busquedas[clave]
    resultados = busqueda.cv_results_
    mejor = busqueda.best_index_
    fila = {
        "modelo": nombre_modelo,
        "tratamiento": tratamiento,
        "conjunto": conjunto,
        "n_variables": len(columnas),
    }
    for metrica in PUNTAJES:
        signo = -1 if metrica == "brier" else 1
        fila[metrica] = signo * resultados[f"mean_test_{metrica}"][mejor]
        fila[f"{metrica}_sd"] = resultados[f"std_test_{metrica}"][mejor]
    parametros = {
        nombre.removeprefix("modelo__"): valor_simple(valor)
        for nombre, valor in busqueda.best_params_.items()
    }
    fila["mejores_parametros"] = json.dumps(parametros)
    fila["segundos"] = round(time.perf_counter() - inicio, 1)
    return fila


COLUMNAS_TABLA = ["pr_auc", "pr_auc_sd", "roc_auc", "f1", "recall", "brier"]
print("Modelos:", MODELOS)
print("Tratamientos:", TRATAMIENTOS)'''
)

CODIGO.append(
    '''prevalencia = y_entrenamiento.mean()
linea_base = evaluar("dummy", "sin_corregir", CONJUNTO_COMPLETO)
print(f"Prevalencia de graves en entrenamiento: {prevalencia:.4f}")
print(
    f"Dummy (prior): PR-AUC {linea_base['pr_auc']:.4f} "
    f"± {linea_base['pr_auc_sd']:.4f} | ROC-AUC {linea_base['roc_auc']:.3f} "
    f"| Brier {linea_base['brier']:.4f} | recall {linea_base['recall']:.3f}"
)'''
)

CODIGO.append(
    '''filas_a = []
for nombre_modelo in MODELOS:
    for tratamiento in TRATAMIENTOS:
        fila = evaluar(nombre_modelo, tratamiento, CONJUNTO_COMPLETO)
        filas_a.append(fila)
        print(
            f"{nombre_modelo:>13} {tratamiento:>12}: PR-AUC {fila['pr_auc']:.3f}"
            f" ({fila['segundos']} s)"
        )

comparacion_a = pd.DataFrame(filas_a)
comparacion_a.insert(0, "comparacion", "a")
tabla_a = comparacion_a.set_index(["modelo", "tratamiento"])[COLUMNAS_TABLA]
display(tabla_a.sort_values("pr_auc", ascending=False).round(3))

# Mejor tratamiento de cada modelo y mejor modelo (sin contar el Dummy).
# El orden estable deja el tratamiento más simple cuando hay empate exacto.
ordenada_a = comparacion_a.sort_values("pr_auc", ascending=False, kind="stable")
mejor_tratamiento = ordenada_a.drop_duplicates("modelo").set_index("modelo")[
    "tratamiento"
]
candidatos = ordenada_a[~ordenada_a["modelo"].isin(["dummy", "logistica"])]
mejor_modelo = candidatos.iloc[0]["modelo"]
print("Mejor tratamiento por modelo:", mejor_tratamiento.to_dict())
print("Mejor modelo distinto de la logística:", mejor_modelo)'''
)

CODIGO.append(
    '''def probabilidades_fuera_de_pliegue(nombre_modelo, tratamiento, conjunto):
    """Probabilidad de grave de cada siniestro, predicha sin haberlo visto."""
    columnas = config.CONJUNTOS[conjunto]
    estimador = busquedas[(nombre_modelo, tratamiento, conjunto)].best_estimator_
    return cross_val_predict(
        clone(estimador),
        entrenamiento[columnas],
        y_entrenamiento,
        cv=VALIDACION,
        method="predict_proba",
        n_jobs=N_JOBS,
    )[:, 1]


def tabla_curva(y, probabilidad, origen, nombre_modelo, tratamiento, conjunto):
    """Curva precisión-recall en formato largo."""
    precision, recall, umbrales = precision_recall_curve(y, probabilidad)
    return pd.DataFrame(
        {
            "origen": origen,
            "modelo": nombre_modelo,
            "tratamiento": tratamiento,
            "conjunto": conjunto,
            "precision": precision,
            "recall": recall,
            "umbral": np.append(umbrales, np.nan),
        }
    )


NOMBRES = {
    "dummy": "Dummy",
    "logistica": "Logística",
    "arbol": "Árbol",
    "random_forest": "Random Forest",
    "hgb": "HGB",
}
curvas = []
resumen_curvas = {}
fig, eje = plt.subplots(figsize=(7, 5))
for nombre_modelo in MODELOS:
    tratamiento = mejor_tratamiento[nombre_modelo]
    probabilidad = probabilidades_fuera_de_pliegue(
        nombre_modelo, tratamiento, CONJUNTO_COMPLETO
    )
    curva = tabla_curva(
        y_entrenamiento,
        probabilidad,
        "fuera_de_pliegue",
        nombre_modelo,
        tratamiento,
        CONJUNTO_COMPLETO,
    )
    curvas.append(curva)
    con_recall_medio = curva["recall"] >= 0.5
    con_precision_media = curva["precision"] >= 0.5
    resumen_curvas[nombre_modelo] = {
        "precision_con_recall_0.5": curva.loc[con_recall_medio, "precision"].max(),
        "recall_max_con_precision_0.5": curva.loc[
            con_precision_media, "recall"
        ].max(),
    }
    pr_auc = evaluacion.metricas_binarias(y_entrenamiento, probabilidad, 0.5)["pr_auc"]
    etiqueta = f"{NOMBRES[nombre_modelo]} ({tratamiento}), PR-AUC {pr_auc:.3f}"
    eje.step(curva["recall"], curva["precision"], where="post", label=etiqueta)
eje.axhline(prevalencia, color="grey", linestyle=":", linewidth=1)
eje.set_xlabel("Recall de grave")
eje.set_ylabel("Precisión")
eje.set_title("Curvas precisión-recall fuera de pliegue (conjunto completo)")
eje.legend(fontsize=8)
fig.tight_layout()
fig.savefig(CARPETA_FIGURAS / "fig10_curvas_pr_modelos.png", dpi=150)
plt.show()

# Precisión máxima con recall de al menos 0,5 y recall máximo con precisión de
# al menos 0,5, en las curvas fuera de pliegue.
display(pd.DataFrame(resumen_curvas).T.round(3))'''
)

CODIGO.append(
    '''MODELOS_B = [mejor_modelo, "logistica"]
filas_b = []
for nombre_modelo in MODELOS_B:
    tratamiento = mejor_tratamiento[nombre_modelo]
    for conjunto in config.CONJUNTOS:
        fila = evaluar(nombre_modelo, tratamiento, conjunto)
        filas_b.append(fila)
        print(
            f"{nombre_modelo:>13} {conjunto:>25}: PR-AUC {fila['pr_auc']:.3f}"
            f" ({fila['segundos']} s)"
        )

comparacion_b = pd.DataFrame(filas_b)
comparacion_b.insert(0, "comparacion", "b")
base_por_modelo = comparacion_b[comparacion_b["conjunto"] == "base"].set_index(
    "modelo"
)["pr_auc"]
comparacion_b["delta_vs_base"] = comparacion_b["pr_auc"] - comparacion_b[
    "modelo"
].map(base_por_modelo)

tabla_b = comparacion_b.pivot(
    index="conjunto", columns="modelo", values=["pr_auc", "pr_auc_sd", "delta_vs_base"]
)
display(tabla_b.loc[list(config.CONJUNTOS)].round(3))

metricas_cv = pd.concat([comparacion_a, comparacion_b], ignore_index=True)
# F1 y recall de la búsqueda usan el umbral 0,5 de scikit-learn, no el final.
metricas_cv["umbral_f1_recall"] = 0.5
metricas_cv.to_csv(
    CARPETA_RESULTADOS / "metricas_cv.csv", index=False, encoding="utf-8-sig"
)
print("Filas guardadas en metricas_cv.csv:", metricas_cv["comparacion"].value_counts().to_dict())'''
)

CODIGO.append(
    '''orden_conjuntos = list(config.CONJUNTOS)
posiciones = np.arange(len(orden_conjuntos))
desplazamiento = {MODELOS_B[0]: -0.15, MODELOS_B[1]: 0.15}

fig, eje = plt.subplots(figsize=(8, 5))
for nombre_modelo in MODELOS_B:
    filas = comparacion_b[comparacion_b["modelo"] == nombre_modelo].set_index(
        "conjunto"
    )
    filas = filas.loc[orden_conjuntos]
    eje.errorbar(
        filas["pr_auc"],
        posiciones + desplazamiento[nombre_modelo],
        xerr=filas["pr_auc_sd"],
        fmt="o",
        capsize=3,
        label=f"{NOMBRES[nombre_modelo]} ({mejor_tratamiento[nombre_modelo]})",
    )
eje.axvline(prevalencia, color="grey", linestyle=":", linewidth=1)
eje.set_yticks(posiciones, orden_conjuntos)
eje.invert_yaxis()
eje.set_xlabel("PR-AUC en 5 pliegues (media ± desviación)")
eje.set_title("Aporte de cada fuente de información")
eje.legend(fontsize=8)
fig.tight_layout()
fig.savefig(CARPETA_FIGURAS / "fig11_pr_auc_por_conjunto.png", dpi=150)
plt.show()'''
)

CODIGO.append(
    '''elegido = comparacion_b.sort_values("pr_auc", ascending=False, kind="stable").iloc[0]
MODELO_FINAL = elegido["modelo"]
TRATAMIENTO_FINAL = elegido["tratamiento"]
CONJUNTO_FINAL = elegido["conjunto"]
COLUMNAS_FINALES = config.CONJUNTOS[CONJUNTO_FINAL]

probabilidad_oof = probabilidades_fuera_de_pliegue(
    MODELO_FINAL, TRATAMIENTO_FINAL, CONJUNTO_FINAL
)
umbral = evaluacion.umbral_max_f1(y_entrenamiento, probabilidad_oof)
metricas_oof = evaluacion.metricas_binarias(y_entrenamiento, probabilidad_oof, umbral)
curvas.append(
    tabla_curva(
        y_entrenamiento,
        probabilidad_oof,
        "fuera_de_pliegue_elegido",
        MODELO_FINAL,
        TRATAMIENTO_FINAL,
        CONJUNTO_FINAL,
    )
)

registro_umbral = {
    "umbral": umbral,
    "criterio": "máximo F1 en las predicciones fuera de pliegue del entrenamiento",
    "modelo": MODELO_FINAL,
    "tratamiento": TRATAMIENTO_FINAL,
    "conjunto": CONJUNTO_FINAL,
    "parametros": json.loads(elegido["mejores_parametros"]),
    "metricas_fuera_de_pliegue": metricas_oof,
}
with open(CARPETA_RESULTADOS / "umbral.json", "w", encoding="utf-8") as archivo:
    json.dump(registro_umbral, archivo, ensure_ascii=False, indent=2)

print(f"Modelo elegido: {MODELO_FINAL} | {TRATAMIENTO_FINAL} | {CONJUNTO_FINAL}")
print("Hiperparámetros:", registro_umbral["parametros"])
print(f"Umbral de máximo F1: {umbral:.4f}")
print({nombre: round(valor, 3) for nombre, valor in metricas_oof.items()})'''
)

CODIGO.append(
    '''# Única celda que evalúa el modelo elegido en la partición de prueba.
y_prueba = prueba["grave"].to_numpy()
modelo_final = clone(
    busquedas[(MODELO_FINAL, TRATAMIENTO_FINAL, CONJUNTO_FINAL)].best_estimator_
)
modelo_final.fit(entrenamiento[COLUMNAS_FINALES], y_entrenamiento)
probabilidad_prueba = modelo_final.predict_proba(prueba[COLUMNAS_FINALES])[:, 1]
prediccion_prueba = (probabilidad_prueba >= umbral).astype(int)

metricas_prueba = evaluacion.metricas_binarias(y_prueba, probabilidad_prueba, umbral)
fila_prueba = {
    "modelo": MODELO_FINAL,
    "tratamiento": TRATAMIENTO_FINAL,
    "conjunto": CONJUNTO_FINAL,
    "umbral": umbral,
    "siniestros": len(y_prueba),
    "graves": int(y_prueba.sum()),
}
for metrica, valor in metricas_prueba.items():
    inferior, superior = evaluacion.intervalo_bootstrap(
        y_prueba, probabilidad_prueba, umbral, metrica, n=1000, semilla=SEMILLA
    )
    fila_prueba[metrica] = valor
    fila_prueba[f"{metrica}_ic_inf"] = inferior
    fila_prueba[f"{metrica}_ic_sup"] = superior
vn, fp, fn, vp = confusion_matrix(y_prueba, prediccion_prueba).ravel()
fila_prueba.update({"vp": vp, "fp": fp, "fn": fn, "vn": vn})
tabla_prueba = pd.DataFrame([fila_prueba])
tabla_prueba.to_csv(
    CARPETA_RESULTADOS / "metricas_prueba.csv", index=False, encoding="utf-8-sig"
)

curvas.append(
    tabla_curva(
        y_prueba,
        probabilidad_prueba,
        "prueba",
        MODELO_FINAL,
        TRATAMIENTO_FINAL,
        CONJUNTO_FINAL,
    )
)
pd.concat(curvas, ignore_index=True).to_csv(
    CARPETA_RESULTADOS / "curvas_pr.csv", index=False, encoding="utf-8-sig"
)
ruta_modelo = CARPETA_RESULTADOS / "modelo_final.joblib"
joblib.dump(modelo_final, ruta_modelo, compress=3)

for metrica in metricas_prueba:
    print(
        f"{metrica:>9}: {fila_prueba[metrica]:.3f} "
        f"[{fila_prueba[metrica + '_ic_inf']:.3f}; "
        f"{fila_prueba[metrica + '_ic_sup']:.3f}]"
    )
print(f"VP {vp} | FP {fp} | FN {fn} | VN {vn}")
print(f"Siniestros predichos como graves: {prediccion_prueba.mean():.1%}")
print(f"Tamaño del modelo guardado: {ruta_modelo.stat().st_size / 1e6:.1f} MB")'''
)

CODIGO.append(
    '''hasta_2023 = vista[vista["anio"] <= 2023]
anio_2024 = vista[vista["anio"] == 2024]
y_2024 = anio_2024["grave"].to_numpy()

modelo_temporal = clone(modelo_final)
modelo_temporal.fit(hasta_2023[COLUMNAS_FINALES], hasta_2023["grave"])
probabilidad_2024 = modelo_temporal.predict_proba(anio_2024[COLUMNAS_FINALES])[:, 1]

metricas_2024 = evaluacion.metricas_binarias(y_2024, probabilidad_2024, umbral)
fila_2024 = {
    "modelo": MODELO_FINAL,
    "tratamiento": TRATAMIENTO_FINAL,
    "conjunto": CONJUNTO_FINAL,
    "umbral": umbral,
    "siniestros_entrenamiento": len(hasta_2023),
    "siniestros": len(y_2024),
    "graves": int(y_2024.sum()),
}
for metrica, valor in metricas_2024.items():
    inferior, superior = evaluacion.intervalo_bootstrap(
        y_2024, probabilidad_2024, umbral, metrica, n=1000, semilla=SEMILLA
    )
    fila_2024[metrica] = valor
    fila_2024[f"{metrica}_ic_inf"] = inferior
    fila_2024[f"{metrica}_ic_sup"] = superior
pd.DataFrame([fila_2024]).to_csv(
    CARPETA_RESULTADOS / "metricas_temporal_2024.csv",
    index=False,
    encoding="utf-8-sig",
)
for metrica in metricas_2024:
    print(
        f"{metrica:>9}: {fila_2024[metrica]:.3f} "
        f"[{fila_2024[metrica + '_ic_inf']:.3f}; "
        f"{fila_2024[metrica + '_ic_sup']:.3f}]"
    )
predichos_2024 = (probabilidad_2024 >= umbral).mean()
print(f"Siniestros de 2024 predichos como graves: {predichos_2024:.1%}")

# Cambio de registro: fuga del conductor y vehículos de dos ruedas por año.
registro = vista.assign(
    fuga_u_otro=vista["vehiculo_grupo"] == "fuga_u_otro",
    dos_ruedas=vista["vehiculo_grupo"] == "dos_ruedas",
    grave_con_moto=vista["grave"].where(vista["motocicleta"] == 1),
)
por_anio = registro.groupby("anio").agg(
    siniestros=("grave", "size"),
    pct_graves=("grave", "mean"),
    fuga_u_otro=("fuga_u_otro", "sum"),
    dos_ruedas=("dos_ruedas", "sum"),
    motocicleta=("motocicleta", "sum"),
    pct_graves_moto=("grave_con_moto", "mean"),
    bicicleta=("bicicleta", "sum"),
)
por_anio["pct_graves"] = (por_anio["pct_graves"] * 100).round(1)
por_anio["pct_graves_moto"] = (por_anio["pct_graves_moto"] * 100).round(1)
display(por_anio)'''
)

CODIGO.append(
    '''x_final = entrenamiento[COLUMNAS_FINALES]
importancias = {}
for pliegue, (filas_ajuste, filas_validacion) in enumerate(
    VALIDACION.split(x_final, y_entrenamiento), start=1
):
    modelo_pliegue = clone(modelo_final)
    modelo_pliegue.fit(x_final.iloc[filas_ajuste], y_entrenamiento.iloc[filas_ajuste])
    resultado = permutation_importance(
        modelo_pliegue,
        x_final.iloc[filas_validacion],
        y_entrenamiento.iloc[filas_validacion],
        scoring="average_precision",
        n_repeats=10,
        random_state=SEMILLA,
        n_jobs=N_JOBS,
    )
    importancias[pliegue] = pd.Series(resultado.importances_mean, index=COLUMNAS_FINALES)

por_pliegue = pd.DataFrame(importancias)
grupo_de = {
    columna: grupo for grupo, columnas in config.GRUPOS.items() for columna in columnas
}
importancia = pd.DataFrame(
    {
        "variable": por_pliegue.index,
        "grupo": por_pliegue.index.map(grupo_de),
        "importancia_media": por_pliegue.mean(axis=1).to_numpy(),
        "importancia_sd": por_pliegue.std(axis=1).to_numpy(),
        "pliegues_positivos": (por_pliegue > 0).sum(axis=1).to_numpy(),
    }
).sort_values("importancia_media", ascending=False)
importancia.to_csv(
    CARPETA_RESULTADOS / "importancia_permutacion.csv",
    index=False,
    encoding="utf-8-sig",
)
display(importancia.head(10).round(4))
print("Importancia total por grupo:")
display(importancia.groupby("grupo")["importancia_media"].sum().round(4))'''
)

CODIGO.append(
    '''tratamiento_logistica = mejor_tratamiento["logistica"]
logistica = busquedas[
    ("logistica", tratamiento_logistica, CONJUNTO_COMPLETO)
].best_estimator_
terminos = logistica.named_steps["preprocesador"].get_feature_names_out()
coeficientes = logistica.named_steps["modelo"].coef_[0]
tabla_coeficientes = pd.DataFrame(
    {
        "termino": [t.split("__", 1)[1] for t in terminos],
        "bloque": [t.split("__", 1)[0] for t in terminos],
        "coeficiente": coeficientes,
        "razon_odds": np.exp(coeficientes),
    }
)
tabla_coeficientes = tabla_coeficientes.reindex(
    tabla_coeficientes["coeficiente"].abs().sort_values(ascending=False).index
)
tabla_coeficientes.to_csv(
    CARPETA_RESULTADOS / "coeficientes_logistica.csv",
    index=False,
    encoding="utf-8-sig",
)
c_logistica = logistica.named_steps["modelo"].C
print(f"Logística ({tratamiento_logistica}), conjunto completo, C = {c_logistica:.4f}")
display(tabla_coeficientes.head(12).round(3))
TERMINOS_CITADOS = [
    "comuna_grupo_Arica",
    "tipo_grupo_VOLCADURA",
    "causa_grupo_VELOCIDAD IMPRUDENTE",
    "causa_grupo_ALCOHOL EN CONDUCTOR",
    "motocicleta",
    "vehiculo_grupo_fuga_u_otro",
    "simetria_vehicular_multiple_con_vulnerable",
    "sexo_conductor_MASCULINO",
    "edad_conductor",
]
citados = tabla_coeficientes.set_index("termino").loc[TERMINOS_CITADOS]
display(citados[["coeficiente", "razon_odds"]].round(3))

fig, (eje_importancia, eje_odds) = plt.subplots(1, 2, figsize=(12, 5.5))
principales = importancia.head(12).iloc[::-1]
eje_importancia.barh(
    principales["variable"],
    principales["importancia_media"],
    xerr=principales["importancia_sd"],
    capsize=2,
)
eje_importancia.set_xlabel("Caída de PR-AUC al permutar (media en 5 pliegues)")
eje_importancia.set_title(f"Importancia por permutación ({NOMBRES[MODELO_FINAL]})")

mayores = tabla_coeficientes.head(15).iloc[::-1]
colores = np.where(mayores["razon_odds"] > 1, "tab:red", "tab:blue")
eje_odds.barh(mayores["termino"], mayores["razon_odds"], color=colores)
eje_odds.axvline(1, color="black", linewidth=0.8)
eje_odds.set_xscale("log")
eje_odds.set_xticks([0.25, 0.5, 1, 2, 4], ["0,25", "0,5", "1", "2", "4"])
eje_odds.minorticks_off()
eje_odds.set_xlabel("Razón de odds (escala log)")
eje_odds.set_title("Logística: 15 términos de mayor efecto")
fig.tight_layout()
fig.savefig(CARPETA_FIGURAS / "fig12_importancia_y_odds.png", dpi=150)
plt.show()'''
)

CODIGO.append(
    '''es_grave = y_prueba == 1
es_predicho = prediccion_prueba == 1
errores = pd.DataFrame(
    {
        "tipo_grupo": prueba["tipo_grupo"],
        "siniestros": 1,
        "graves": es_grave.astype(int),
        "verdaderos_positivos": (es_grave & es_predicho).astype(int),
        "falsos_negativos": (es_grave & ~es_predicho).astype(int),
        "falsos_positivos": (~es_grave & es_predicho).astype(int),
    }
)
errores_por_tipo = errores.groupby("tipo_grupo").sum()
errores_por_tipo["predichos_graves"] = (
    errores_por_tipo["verdaderos_positivos"] + errores_por_tipo["falsos_positivos"]
)
errores_por_tipo["recall"] = (
    errores_por_tipo["verdaderos_positivos"] / errores_por_tipo["graves"]
).round(3)
errores_por_tipo = errores_por_tipo.reset_index()
errores_por_tipo.to_csv(
    CARPETA_RESULTADOS / "errores_prueba.csv", index=False, encoding="utf-8-sig"
)
display(errores_por_tipo)

matriz = confusion_matrix(y_prueba, prediccion_prueba)
fig, (eje_matriz, eje_fn) = plt.subplots(1, 2, figsize=(11, 4.5))
eje_matriz.imshow(matriz, cmap="Blues")
for fila in range(2):
    for columna in range(2):
        color = "white" if matriz[fila, columna] > matriz.max() / 2 else "black"
        eje_matriz.text(
            columna,
            fila,
            matriz[fila, columna],
            ha="center",
            va="center",
            color=color,
        )
eje_matriz.set_xticks([0, 1], ["no grave", "grave"])
eje_matriz.set_yticks([0, 1], ["no grave", "grave"])
eje_matriz.set_xlabel("Predicción")
eje_matriz.set_ylabel("Real")
eje_matriz.set_title(f"Matriz de confusión en prueba (umbral {umbral:.3f})")

ordenado = errores_por_tipo.sort_values("graves")
eje_fn.barh(ordenado["tipo_grupo"], ordenado["verdaderos_positivos"], label="detectados")
eje_fn.barh(
    ordenado["tipo_grupo"],
    ordenado["falsos_negativos"],
    left=ordenado["verdaderos_positivos"],
    label="falsos negativos",
)
eje_fn.set_xlabel("Siniestros graves en prueba")
eje_fn.set_title("Graves detectados y no detectados por tipo")
eje_fn.legend(fontsize=8)
fig.tight_layout()
fig.savefig(CARPETA_FIGURAS / "fig13_errores_prueba.png", dpi=150)
plt.show()'''
)


def formatear(codigo):
    """Formato tipo black con líneas de hasta 88 caracteres."""
    formateado = black.format_str(codigo, mode=black.Mode(line_length=88))
    largas = [linea for linea in formateado.splitlines() if len(linea) > 88]
    assert not largas, largas
    return formateado.rstrip("\n")


def construir_celdas():
    """Intercala los textos y el código: md, code, md, ..., code, md."""
    assert len(TEXTOS) == len(CODIGO) + 1
    celdas = []
    for texto, codigo in zip(TEXTOS, CODIGO):
        celdas.append(nbformat.v4.new_markdown_cell(texto.strip()))
        celdas.append(nbformat.v4.new_code_cell(formatear(codigo)))
    celdas.append(nbformat.v4.new_markdown_cell(TEXTOS[-1].strip()))
    return celdas


def main():
    celdas = construir_celdas()
    if "--texto" in sys.argv:
        cuaderno = nbformat.read(RUTA_NOTEBOOK, as_version=4)
        assert len(cuaderno.cells) == len(celdas)
        for actual, nueva in zip(cuaderno.cells, celdas):
            assert actual.cell_type == nueva.cell_type
            if actual.cell_type == "code":
                assert actual.source == nueva.source, "el código cambió: re-ejecuta"
            else:
                actual.source = nueva.source
    else:
        cuaderno = nbformat.v4.new_notebook()
        cuaderno.cells = celdas
        cuaderno.metadata = {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.12"},
        }
    nbformat.write(cuaderno, RUTA_NOTEBOOK)
    print(f"{RUTA_NOTEBOOK}: {len(cuaderno.cells)} celdas")


if __name__ == "__main__":
    main()
