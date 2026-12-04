"""Construye notebooks/06_reglas.ipynb con nbformat (código y textos)."""

import json
from pathlib import Path

import nbformat as nbf

from nuevas_celdas_06 import NUEVAS

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]  # proyecto/ (este archivo está en proyecto/scripts/generadores/)
TEXTOS = json.loads((AQUI / "textos_06.json").read_text(encoding="utf-8"))

CODIGO = {}

CODIGO["c1"] = '''import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import display
from matplotlib.ticker import FuncFormatter

# El notebook corre desde notebooks/: se agrega proyecto/ para importar el paquete
sys.path.insert(0, str(Path("..").resolve()))

from siniestros import privacidad, reglas
from siniestros.config import PROCESADOS, RAIZ, RESULTADOS

CARPETA_FIGURAS = RAIZ / "informe" / "figuras"
CARPETA_REGLAS = RESULTADOS / "reglas"
CARPETA_FIGURAS.mkdir(parents=True, exist_ok=True)
CARPETA_REGLAS.mkdir(parents=True, exist_ok=True)

# Umbrales fijados antes de minar
MIN_SUPPORT = 0.005
MAX_LEN = 4
MIN_CONF = 0.25
MIN_LIFT = 1.5
Q_MAXIMO = 0.05

# Una regla se repite si su lift supera 1 en al menos 4 de los 5 años
MIN_ANIOS = 4
MAX_FINALES = 15
MAX_JACCARD = 0.5

# Colores y estilo de las figuras
AZUL = "#0072B2"
NARANJA = "#E69F00"
GRIS = "#8C8C8C"
plt.rcParams.update(
    {
        "savefig.dpi": 150,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "font.size": 9,
    }
)


def formato_coma(valor, decimales=1):
    """Número con coma decimal."""
    return f"{valor:.{decimales}f}".replace(".", ",")


def guardar(fig, nombre):
    fig.savefig(CARPETA_FIGURAS / nombre, bbox_inches="tight")
    print("Guardada:", nombre)


transacciones = pd.read_csv(
    PROCESADOS / "transacciones_reglas.csv", encoding="utf-8-sig"
)
anios = pd.read_csv(
    PROCESADOS / "vista_clasificacion.csv",
    encoding="utf-8-sig",
    usecols=["id_siniestro", "anio"],
)
transacciones = transacciones.merge(
    anios, on="id_siniestro", how="left", validate="one_to_one"
)

entrenamiento = transacciones[transacciones["particion"] == "entrenamiento"]
entrenamiento = entrenamiento.reset_index(drop=True)
prueba = transacciones[transacciones["particion"] == "prueba"]
prueba = prueba.reset_index(drop=True)

print("Siniestros sin año:", transacciones["anio"].isna().sum())
print("Entrenamiento:", len(entrenamiento), "| prueba:", len(prueba))
print("Ítems por transacción (mediana):", transacciones["n_items"].median())
print(entrenamiento["anio"].value_counts().sort_index().to_string())'''

CODIGO["c2"] = '''matriz_completa = reglas.a_matriz(entrenamiento["items"])
grave = matriz_completa["grave=1"]

# Para Fisher y las métricas se usa la matriz sin los ítems de la variable objetivo
matriz = matriz_completa.drop(columns=["grave=0", "grave=1"])

minimo_casos = int(np.ceil(MIN_SUPPORT * len(matriz)))
print("Matriz de ítems:", matriz_completa.shape)
print("Tasa de graves en entrenamiento:", formato_coma(grave.mean() * 100, 2), "%")
print("Mínimo de siniestros para el soporte:", minimo_casos)
print("Ítems con 'fuga':", [c for c in matriz.columns if "fuga" in c])
print("Ítems de dos ruedas:", sorted(reglas.ITEMS_DOS_RUEDAS))'''

CODIGO["c3"] = '''frecuentes, candidatas = reglas.minar_reglas(
    matriz_completa, MIN_SUPPORT, MAX_LEN, MIN_CONF
)

largo_itemset = frecuentes["itemsets"].apply(len)
print("Conjuntos frecuentes:", len(frecuentes))
print(largo_itemset.value_counts().sort_index().to_string())
print("Reglas con confianza >= 0,25 y cualquier consecuente:", len(candidatas))'''

CODIGO["c4"] = '''solo_grave = candidatas["consequents"].apply(lambda c: set(c) == {"grave=1"})
estructura = reglas.hacia_grave(candidatas, min_conf=0.0, min_lift=0.0)
con_confianza = reglas.hacia_grave(candidatas, min_conf=MIN_CONF, min_lift=0.0)
reglas_grave = reglas.hacia_grave(candidatas, min_conf=MIN_CONF, min_lift=MIN_LIFT)

print("Con consecuente grave=1:", int(solo_grave.sum()))
print("Sin 'grave=' en el antecedente ni solo desconocidos:", len(estructura))
print("Con confianza >= 0,25:", len(con_confianza))
print("Con lift >= 1,5:", len(reglas_grave))
print(
    "Lift mínimo entre las reglas con confianza >= 0,25:",
    formato_coma(con_confianza["lift"].min(), 2),
)
print(reglas_grave["antecedents"].apply(len).value_counts().sort_index().to_string())'''

CODIGO["c5"] = '''sin_redundantes = reglas.sin_redundancia(reglas_grave)

print("Antes:", len(reglas_grave), "| después:", len(sin_redundantes))
print(sin_redundantes["antecedents"].apply(len).value_counts().sort_index().to_string())'''

CODIGO["c6"] = '''antecedentes = list(sin_redundantes["antecedents"])

metricas_train = pd.DataFrame(
    [reglas.metricas_de_regla(matriz, grave, a) for a in antecedentes]
)
significancia = reglas.fisher_bh(matriz, grave, antecedentes)

tabla = pd.concat([metricas_train, significancia], axis=1)
tabla.insert(0, "antecedente", [reglas.texto_antecedente(a) for a in antecedentes])
tabla["marca_registro_2023"] = [reglas.marca_registro_2023(a) for a in antecedentes]
tabla["items"] = antecedentes

# La confianza recalculada debe coincidir con la de mlxtend
diferencia = (sin_redundantes["confidence"].to_numpy() - tabla["confianza"]).abs()
print("Diferencia máxima de confianza con mlxtend:", float(diferencia.max()))

significativas = tabla[tabla["q_bh"] < Q_MAXIMO].reset_index(drop=True)
print("Reglas evaluadas con Fisher:", len(tabla))
print("Con q de Benjamini-Hochberg < 0,05:", len(significativas))
print("Mayor p de Fisher:", f"{tabla['p_fisher'].max():.2e}")
print("Mayor q de Benjamini-Hochberg:", f"{tabla['q_bh'].max():.2e}")
print("Reglas con ítems de fuga o dos ruedas:", int(tabla["marca_registro_2023"].sum()))

tabla.drop(columns="items").to_csv(
    CARPETA_REGLAS / "reglas_candidatas.csv", index=False, encoding="utf-8-sig"
)'''

CODIGO["c7"] = '''matriz_prueba_completa = reglas.a_matriz(prueba["items"])
grave_prueba = matriz_prueba_completa["grave=1"]
matriz_prueba = matriz_prueba_completa.reindex(columns=matriz.columns, fill_value=False)

metricas_prueba = pd.DataFrame(
    [
        reglas.metricas_de_regla(matriz_prueba, grave_prueba, a)
        for a in significativas["items"]
    ]
)
significativas["n_antecedente_prueba"] = metricas_prueba["n_antecedente"]
significativas["confianza_prueba"] = metricas_prueba["confianza"]
significativas["lift_prueba"] = metricas_prueba["lift"]

validadas = significativas[significativas["lift_prueba"] > 1].reset_index(drop=True)

print("Tasa de graves en prueba:", formato_coma(grave_prueba.mean() * 100, 2), "%")
print("Reglas con casos en la prueba:", int((metricas_prueba["n_antecedente"] > 0).sum()))
print("Con lift > 1 en la prueba:", len(validadas))
print("Con lift >= 1,5 en la prueba:", int((significativas["lift_prueba"] >= MIN_LIFT).sum()))
print(
    "Mediana de la confianza (entrenamiento | prueba):",
    formato_coma(significativas["confianza"].median() * 100, 1),
    "|",
    formato_coma(significativas["confianza_prueba"].median() * 100, 1),
)'''

CODIGO["c8"] = '''por_anio = reglas.metricas_por_anio(
    matriz, grave, entrenamiento["anio"], list(validadas["items"])
)

por_anio["lift_mayor_1"] = por_anio["lift"] > 1
conteo_anios = por_anio.groupby("antecedente")["lift_mayor_1"].sum()
validadas["anios_lift_mayor_1"] = conteo_anios.reindex(
    validadas["antecedente"]
).to_numpy()
validadas["se_repite"] = validadas["anios_lift_mayor_1"] >= MIN_ANIOS

print("Reglas según años con lift > 1:")
print(validadas["anios_lift_mayor_1"].value_counts().sort_index().to_string())
print("Reglas que se repiten:", int(validadas["se_repite"].sum()), "de", len(validadas))
print("Casos del antecedente por regla y año (mediana):", por_anio["n_antecedente"].median())
print("Lift mínimo en un año:", formato_coma(por_anio["lift"].min(), 2))'''

CODIGO["c9"] = '''repetidas = validadas[validadas["se_repite"]]
ordenadas = repetidas.sort_values("lift", ascending=False).reset_index(drop=True)

posiciones = reglas.diversificar(
    matriz, list(ordenadas["items"]), MAX_JACCARD, MAX_FINALES
)
finales = ordenadas.iloc[posiciones].reset_index(drop=True)

COLUMNAS_FINALES = [
    "antecedente",
    "n_antecedente",
    "soporte",
    "confianza",
    "lift",
    "p_fisher",
    "q_bh",
    "n_antecedente_prueba",
    "confianza_prueba",
    "lift_prueba",
    "anios_lift_mayor_1",
    "se_repite",
    "marca_registro_2023",
]
finales[COLUMNAS_FINALES].to_csv(
    CARPETA_REGLAS / "reglas_finales.csv", index=False, encoding="utf-8-sig"
)

por_anio_finales = por_anio[por_anio["antecedente"].isin(finales["antecedente"])]
por_anio_finales = por_anio_finales.drop(columns="lift_mayor_1")
por_anio_finales.to_csv(
    CARPETA_REGLAS / "reglas_por_anio.csv", index=False, encoding="utf-8-sig"
)

print("Reglas que se repiten:", len(repetidas))
print("Reglas finales:", len(finales))
print("Finales con ítems de fuga o dos ruedas:", int(finales["marca_registro_2023"].sum()))
print("Finales que se repiten:", int(finales["se_repite"].sum()))
print("Filas de reglas_por_anio.csv:", len(por_anio_finales))
print("Lift mínimo anual entre las finales:", formato_coma(por_anio_finales["lift"].min(), 2))
print("Casos mínimos del antecedente en un año:", por_anio_finales["n_antecedente"].min())

con_atropello = finales["antecedente"].str.contains("tipo=ATROPELLO")
con_peaton = finales["antecedente"].str.contains("IMPRUDENCIA_DEL_PEATON")
print("Finales con tipo=ATROPELLO:", int(con_atropello.sum()))
print("Finales con IMPRUDENCIA_DEL_PEATON:", int(con_peaton.sum()))
print("Finales con atropello o imprudencia del peatón:", int((con_atropello | con_peaton).sum()))

columnas_corto = ["antecedente", "n_antecedente", "confianza", "lift", "lift_prueba"]
print("Las tres reglas con menor q:")
print(validadas.sort_values("q_bh").head(3)[columnas_corto].round(3).to_string(index=False))'''

CODIGO["c10"] = '''tabla_finales = finales[COLUMNAS_FINALES].copy()
tabla_finales["soporte"] = tabla_finales["soporte"] * 100
tabla_finales["confianza"] = tabla_finales["confianza"] * 100
tabla_finales["confianza_prueba"] = tabla_finales["confianza_prueba"] * 100
tabla_finales["q_bh"] = tabla_finales["q_bh"].map(lambda q: f"{q:.1e}")
tabla_finales = tabla_finales.drop(columns=["p_fisher", "se_repite"])
tabla_finales = tabla_finales.rename(
    columns={
        "soporte": "soporte_%",
        "confianza": "confianza_%",
        "confianza_prueba": "confianza_prueba_%",
    }
)
pd.set_option("display.max_colwidth", 90)
display(tabla_finales.round(2))'''

CODIGO["c11"] = '''def etiqueta(fila):
    partes = fila["antecedente"].split(" + ")
    lineas = [" + ".join(partes[i : i + 2]) for i in range(0, len(partes), 2)]
    return "\\n".join(lineas) + (" *" if fila["marca_registro_2023"] else "")


orden = finales.iloc[::-1].reset_index(drop=True)
posicion = np.arange(len(orden))
alto = 0.38

fig, ax = plt.subplots(figsize=(8.5, 0.62 * len(orden) + 1.2))
ax.barh(posicion + alto / 2, orden["lift"], alto, color=AZUL, label="Entrenamiento")
ax.barh(posicion - alto / 2, orden["lift_prueba"], alto, color=NARANJA, label="Prueba")
ax.axvline(1, color=GRIS, linestyle="--", linewidth=1)
ax.set_yticks(posicion)
ax.set_yticklabels([etiqueta(fila) for _, fila in orden.iterrows()], fontsize=7)
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: formato_coma(v, 0)))
ax.set_xlabel("Lift de la regla hacia grave=1 (1 = sin asociación)")
ax.legend(frameon=False, loc="lower right")
ax.set_title("Reglas finales: lift en entrenamiento y en prueba")
fig.text(
    0.01,
    -0.02,
    "* Incluye ítems de fuga o de dos ruedas (cambio de registro de 2023).",
    fontsize=7,
)
guardar(fig, "fig18_reglas_lift_entrenamiento_prueba.png")
plt.show()'''

CODIGO["c12"] = '''lift_anual = por_anio_finales.pivot(
    index="antecedente", columns="anio", values="lift"
)
lift_anual = lift_anual.reindex(finales["antecedente"])
maximo = np.nanmax(lift_anual.to_numpy())

fig, ax = plt.subplots(figsize=(8, 0.5 * len(lift_anual) + 1.4))
imagen = ax.imshow(lift_anual.to_numpy(), cmap="Blues", vmin=0, aspect="auto")
ax.set_xticks(range(len(lift_anual.columns)))
ax.set_xticklabels(lift_anual.columns)
ax.set_yticks(range(len(lift_anual)))
etiquetas = [etiqueta(fila).replace("\\n", " + ") for _, fila in finales.iterrows()]
ax.set_yticklabels(etiquetas, fontsize=6.5)
for i in range(lift_anual.shape[0]):
    for j in range(lift_anual.shape[1]):
        valor = lift_anual.iat[i, j]
        if not np.isnan(valor):
            color = "white" if valor > 0.6 * maximo else "black"
            ax.text(
                j, i, formato_coma(valor, 1), ha="center", va="center",
                color=color, fontsize=7,
            )
ax.grid(False)
ax.set_title("Lift de cada regla por año (entrenamiento)")
fig.colorbar(imagen, ax=ax, label="Lift")
fig.text(
    0.01,
    0.0,
    "* Incluye ítems de fuga o de dos ruedas (cambio de registro de 2023).",
    fontsize=7,
)
guardar(fig, "fig19_reglas_lift_por_anio.png")
plt.show()'''

CODIGO["c13"] = '''resumen = pd.DataFrame(
    [
        ("Conjuntos frecuentes (soporte >= 0,005, hasta 4 ítems)", len(frecuentes)),
        ("Reglas con confianza >= 0,25 y cualquier consecuente", len(candidatas)),
        ("Consecuente exactamente grave=1", int(solo_grave.sum())),
        ("Sin 'grave=' en el antecedente ni solo desconocidos", len(estructura)),
        ("Confianza >= 0,25", len(con_confianza)),
        ("Lift >= 1,5", len(reglas_grave)),
        ("Sin redundancia", len(sin_redundantes)),
        ("Fisher con q de Benjamini-Hochberg < 0,05", len(significativas)),
        ("Lift > 1 en la prueba", len(validadas)),
        ("Se repiten (lift > 1 en 4 de 5 años)", len(repetidas)),
        ("Finales (cobertura distinta, hasta 15)", len(finales)),
    ],
    columns=["filtro", "reglas"],
)
resumen.to_csv(CARPETA_REGLAS / "conteo_filtros.csv", index=False, encoding="utf-8-sig")
display(resumen)'''

CODIGO.update(NUEVAS)

ORDEN = [
    ("m0", None),
    ("m1", "c1"),
    ("m2", "c2"),
    ("m3", "c3"),
    ("m4", "c4"),
    ("m5", "c5"),
    ("m6", "c6"),
    ("m7", "c7"),
    ("m8", "c8"),
    ("m9", "c8b"),
    ("m9b", "c9"),
    ("m10", "c10"),
    ("m11", "c11"),
    ("m12", "c12"),
    ("m13", "c13"),
]

celdas = []
for md, cod in ORDEN:
    celdas.append(nbf.v4.new_markdown_cell(TEXTOS[md]))
    if cod:
        celdas.append(nbf.v4.new_code_cell(CODIGO[cod]))
celdas.append(nbf.v4.new_markdown_cell(TEXTOS["m14"]))

nb = nbf.v4.new_notebook()
nb.cells = celdas
nb.metadata["kernelspec"] = {
    "display_name": "Python 3",
    "language": "python",
    "name": "python3",
}
destino = RAIZ / "notebooks" / "06_reglas.ipynb"
nbf.write(nb, destino)
print("Escrito:", destino, "con", len(celdas), "celdas")
