"""Celdas de código del notebook 05_clustering (una cadena por celda)."""

C_SETUP = '''
import sys
from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import display
from matplotlib.patches import Patch, RegularPolygon
from pyproj import Transformer
from scipy.spatial import cKDTree
from scipy.stats import chi2_contingency, spearmanr
from sklearn.cluster import DBSCAN, HDBSCAN, KMeans
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)
from sklearn.neighbors import NearestNeighbors
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path("..").resolve()))
from siniestros import config, privacidad  # noqa: E402
from siniestros.evaluacion import wilson  # noqa: E402

threadpool_limits(limits=4)  # la CPU es compartida: 4 hilos como máximo
SEMILLA = config.SEMILLA
RUTA_RESULTADOS = config.RESULTADOS / "clustering"
RUTA_FIGURAS = config.RAIZ / "informe" / "figuras"
RUTA_RESULTADOS.mkdir(parents=True, exist_ok=True)
ATRIBUCION = (
    "© OpenStreetMap contributors (ODbL) · "
    "CONASET, a partir de registros de Carabineros (OS2)"
)

vista = pd.read_csv(config.PROCESADOS / "vista_clustering.csv", encoding="utf-8-sig")
horas = pd.read_csv(
    config.PROCESADOS / "base_integrada.csv",
    encoding="utf-8-sig",
    usecols=["id_siniestro", "hora"],
)
vista = vista.merge(horas, on="id_siniestro", how="left", validate="one_to_one")

# Las listas se reconstruyen igual que en 03_preprocesamiento.ipynb
COLUMNAS_NUMERICAS = ["hora_sin", "hora_cos", "dist_colegio_z", "dist_salud_z"]
PREFIJOS_INDICADORAS = ("tipo_grupo=", "zona=", "clase_via=", "maxspeed_cat=")
COLUMNAS_INDICADORAS = [c for c in vista.columns if c.startswith(PREFIJOS_INDICADORAS)]
COLUMNAS_KMEANS = COLUMNAS_NUMERICAS + ["fin_semana"] + COLUMNAS_INDICADORAS
COLUMNAS_01 = ["fin_semana"] + COLUMNAS_INDICADORAS  # bloque de variables 0/1
COLUMNAS_DBSCAN = ["x_utm_m", "y_utm_m"]
assert len(COLUMNAS_KMEANS) == 23 and len(COLUMNAS_01) == 19
assert not set(COLUMNAS_KMEANS) & config.PROHIBIDAS

es_entrenamiento = (vista["particion"] == "entrenamiento").to_numpy()
X_entrenamiento = vista.loc[es_entrenamiento, COLUMNAS_KMEANS].to_numpy()
X_prueba = vista.loc[~es_entrenamiento, COLUMNAS_KMEANS].to_numpy()
TASA_GLOBAL = vista["grave"].mean()

resumen = vista.groupby("particion")["grave"].agg(n="size", graves="sum")
resumen["pct_grave"] = resumen["graves"] / resumen["n"] * 100
display(resumen.round(2))
print(f"Siniestros: {len(vista)} | graves: {vista['grave'].sum()} ({TASA_GLOBAL:.2%})")
print(f"Columnas de k-means: {len(COLUMNAS_KMEANS)}")
print(f"Variables 0/1: {len(COLUMNAS_01)}")
'''

C_SELECCION = '''
K_MIN, K_MAX = 2, 10
N_INIT = 20
N_BOOTSTRAP = 50
TAMANO_MUESTRA_SILUETA = 3000

indices_silueta = np.random.RandomState(SEMILLA).choice(
    len(X_entrenamiento), size=TAMANO_MUESTRA_SILUETA, replace=False
)


def ajustar_kmeans(datos, k, semilla=SEMILLA):
    """Ajusta k-means con 20 inicializaciones."""
    return KMeans(n_clusters=k, n_init=N_INIT, random_state=semilla).fit(datos)


def etiquetas_bootstrap(datos, k):
    """Etiquetas que cada ajuste sobre una muestra bootstrap da a todos los datos."""
    azar = np.random.RandomState(SEMILLA)
    etiquetas = []
    for repeticion in range(N_BOOTSTRAP):
        filas = azar.choice(len(datos), size=len(datos), replace=True)
        modelo = ajustar_kmeans(datos[filas], k, semilla=SEMILLA + 1 + repeticion)
        etiquetas.append(modelo.predict(datos))
    return np.array(etiquetas)


filas_seleccion = []
bootstrap_por_k = {}
modelos_por_k = {}
for k in range(K_MIN, K_MAX + 1):
    modelo_k = ajustar_kmeans(X_entrenamiento, k)
    etiquetas_k = modelo_k.labels_
    bootstrap_por_k[k] = etiquetas_bootstrap(X_entrenamiento, k)
    modelos_por_k[k] = modelo_k
    ari_k = [adjusted_rand_score(etiquetas_k, e) for e in bootstrap_por_k[k]]
    filas_seleccion.append(
        {
            "k": k,
            "inercia": modelo_k.inertia_,
            "silueta": silhouette_score(
                X_entrenamiento[indices_silueta], etiquetas_k[indices_silueta]
            ),
            "davies_bouldin": davies_bouldin_score(X_entrenamiento, etiquetas_k),
            "calinski_harabasz": calinski_harabasz_score(
                X_entrenamiento, etiquetas_k
            ),
            "ari_bootstrap_medio": np.mean(ari_k),
            "ari_bootstrap_minimo": np.min(ari_k),
            "grupo_mas_chico": int(np.bincount(etiquetas_k).min()),
        }
    )

seleccion_k = pd.DataFrame(filas_seleccion)
seleccion_k.insert(
    2, "caida_inercia_pct", -seleccion_k["inercia"].pct_change().mul(100)
)
display(seleccion_k.round(3))

# ¿Qué separa k = 2? Se compara con la variable zona
es_rural = X_entrenamiento[:, COLUMNAS_KMEANS.index("zona=RURAL")]
composicion_k2 = pd.DataFrame(
    {"grupo": modelos_por_k[2].labels_, "pct_rural": es_rural * 100}
)
resumen_k2 = composicion_k2.groupby("grupo")["pct_rural"]
display(resumen_k2.agg(n="size", pct_rural="mean").round(1))
'''

C_FIG14 = '''
paneles = [
    ("inercia", "Inercia (codo)"),
    ("caida_inercia_pct", "Caída de la inercia respecto de k - 1 (%)"),
    ("silueta", "Silueta (muestra de 3.000)"),
    ("davies_bouldin", "Davies-Bouldin (menor es mejor)"),
    ("calinski_harabasz", "Calinski-Harabasz"),
    ("ari_bootstrap_medio", "ARI medio entre ajustes bootstrap"),
]
fig, ejes = plt.subplots(2, 3, figsize=(13, 7))
for eje, (columna, titulo) in zip(ejes.ravel(), paneles):
    eje.plot(seleccion_k["k"], seleccion_k[columna], marker="o", color="#0072B2")
    eje.set_title(titulo, fontsize=10)
    eje.set_xticks(seleccion_k["k"])
    eje.set_xlabel("k")
    eje.grid(alpha=0.3)
fig.suptitle("Selección de k para k-means (entrenamiento, n = 4.903)")
fig.text(0.01, -0.01, ATRIBUCION, fontsize=7, color="gray")
fig.tight_layout()
fig.savefig(RUTA_FIGURAS / "fig14_seleccion_k.png", dpi=150, bbox_inches="tight")
plt.show()
'''

C_AJUSTE = '''
K_ELEGIDO = 4

modelo = modelos_por_k[K_ELEGIDO]
# Los grupos se numeran de mayor a menor tamaño en el entrenamiento
orden = np.argsort(-np.bincount(modelo.labels_))
renumerar = np.empty(K_ELEGIDO, dtype=int)
renumerar[orden] = np.arange(K_ELEGIDO)

etiquetas_entrenamiento = renumerar[modelo.labels_]
etiquetas_prueba = renumerar[modelo.predict(X_prueba)]  # centroides del entrenamiento
grupo_kmeans = np.zeros(len(vista), dtype=int)
grupo_kmeans[es_entrenamiento] = etiquetas_entrenamiento
grupo_kmeans[~es_entrenamiento] = etiquetas_prueba
vista["grupo_kmeans"] = grupo_kmeans

tamanos = pd.crosstab(vista["grupo_kmeans"], vista["particion"])
tamanos["total"] = tamanos.sum(axis=1)
display(tamanos)

centroides = pd.DataFrame(
    modelo.cluster_centers_[orden], columns=COLUMNAS_KMEANS
).rename_axis("grupo_kmeans")
display(centroides.T.round(2))
'''

C_ESTABILIDAD = '''
filas_estabilidad = []

# 1. Estabilidad frente al remuestreo: 50 ajustes sobre muestras bootstrap
ajustes = bootstrap_por_k[K_ELEGIDO]
ari_con_referencia = [adjusted_rand_score(modelo.labels_, e) for e in ajustes]
ari_entre_pares = [adjusted_rand_score(a, b) for a, b in combinations(ajustes, 2)]
filas_estabilidad.append(
    {
        "comparacion": "bootstrap_vs_ajuste_completo",
        "n_comparaciones": len(ari_con_referencia),
        "ari_medio": np.mean(ari_con_referencia),
        "ari_desviacion": np.std(ari_con_referencia, ddof=1),
        "ari_minimo": np.min(ari_con_referencia),
    }
)
filas_estabilidad.append(
    {
        "comparacion": "bootstrap_entre_pares",
        "n_comparaciones": len(ari_entre_pares),
        "ari_medio": np.mean(ari_entre_pares),
        "ari_desviacion": np.std(ari_entre_pares, ddof=1),
        "ari_minimo": np.min(ari_entre_pares),
    }
)

# 2. Estabilidad frente a siniestros nuevos: centroides del entrenamiento sobre la
# prueba frente a un k-means ajustado solo con la prueba
modelo_solo_prueba = ajustar_kmeans(X_prueba, K_ELEGIDO)
ari_prueba = adjusted_rand_score(etiquetas_prueba, modelo_solo_prueba.labels_)
filas_estabilidad.append(
    {
        "comparacion": "prueba_centroides_vs_ajuste_solo_prueba",
        "n_comparaciones": 1,
        "ari_medio": ari_prueba,
        "ari_desviacion": np.nan,
        "ari_minimo": ari_prueba,
    }
)

estabilidad_parcial = pd.DataFrame(filas_estabilidad)
display(estabilidad_parcial.round(3))
'''

C_PESO = '''
# 3. Sensibilidad al peso del bloque 0/1 (cerca del 45 % de la varianza)
posicion_01 = [COLUMNAS_KMEANS.index(c) for c in COLUMNAS_01]
varianza_entrenamiento = X_entrenamiento.var(axis=0)
varianza_numerica = varianza_entrenamiento[:4].sum()
varianza_01 = varianza_entrenamiento[posicion_01].sum()
factor_peso = np.sqrt(varianza_numerica / varianza_01)
pct_numerica = varianza_numerica / (varianza_numerica + varianza_01)
print(
    f"Varianza numérica: {varianza_numerica:.2f} ({pct_numerica:.1%}) "
    f"| bloque 0/1: {varianza_01:.2f} ({1 - pct_numerica:.1%}) "
    f"| factor de escala: {factor_peso:.3f}"
)


def con_peso_igualado(datos):
    """Multiplica las 19 variables 0/1 por el factor que iguala las varianzas."""
    escalados = datos.copy()
    escalados[:, posicion_01] *= factor_peso
    return escalados


modelo_peso = ajustar_kmeans(con_peso_igualado(X_entrenamiento), K_ELEGIDO)
etiquetas_peso_prueba = modelo_peso.predict(con_peso_igualado(X_prueba))
ari_peso_entrenamiento = adjusted_rand_score(
    etiquetas_entrenamiento, modelo_peso.labels_
)
ari_peso_prueba = adjusted_rand_score(etiquetas_prueba, etiquetas_peso_prueba)
for nombre, valor in [
    ("peso_igualado_entrenamiento", ari_peso_entrenamiento),
    ("peso_igualado_prueba", ari_peso_prueba),
]:
    filas_estabilidad.append(
        {
            "comparacion": nombre,
            "n_comparaciones": 1,
            "ari_medio": valor,
            "ari_desviacion": np.nan,
            "ari_minimo": valor,
        }
    )

estabilidad = pd.DataFrame(filas_estabilidad)
display(estabilidad.round(3))
print("Cruce de grupos base (filas) y con peso igualado (columnas), entrenamiento:")
display(pd.crosstab(etiquetas_entrenamiento, modelo_peso.labels_))

# ¿Sobrevive el grupo de mayor gravedad con el otro peso?
grupo_peso = np.zeros(len(vista), dtype=int)
grupo_peso[es_entrenamiento] = modelo_peso.labels_
grupo_peso[~es_entrenamiento] = etiquetas_peso_prueba
gravedad_con_peso = vista.groupby(grupo_peso)["grave"].agg(n="size", graves="sum")
gravedad_con_peso["pct_grave"] = (
    gravedad_con_peso["graves"] / gravedad_con_peso["n"] * 100
)
gravedad_con_peso["pct_rural"] = vista.groupby(grupo_peso)["zona=RURAL"].mean() * 100
display(gravedad_con_peso.round(1))
'''

C_PERFILES = '''
vista["franja"] = pd.cut(
    vista["hora"],
    bins=[-1, 6, 12, 19, 23],
    labels=["madrugada", "manana", "tarde", "noche"],
).astype(str)


def dominante(datos, prefijo):
    """Categoría más frecuente de una variable codificada con indicadoras."""
    columnas = [c for c in COLUMNAS_INDICADORAS if c.startswith(prefijo)]
    proporciones = datos[columnas].mean()
    return proporciones.idxmax().split("=", 1)[1], proporciones.max()


filas_perfil = []
for grupo, datos in vista.groupby("grupo_kmeans"):
    n = len(datos)
    graves = int(datos["grave"].sum())
    inferior, superior = wilson(graves, n)
    tipo, pct_tipo = dominante(datos, "tipo_grupo=")
    zona, pct_zona = dominante(datos, "zona=")
    via, pct_via = dominante(datos, "clase_via=")
    velocidad, pct_velocidad = dominante(datos, "maxspeed_cat=")
    franjas = datos["franja"].value_counts(normalize=True)
    por_particion = datos.groupby("particion")["grave"].mean()
    filas_perfil.append(
        {
            "grupo_kmeans": grupo,
            "n": n,
            "n_entrenamiento": int((datos["particion"] == "entrenamiento").sum()),
            "n_prueba": int((datos["particion"] == "prueba").sum()),
            "graves": graves,
            "pct_grave": graves / n * 100,
            "ic95_inferior": inferior * 100,
            "ic95_superior": superior * 100,
            "lift_grave": graves / n / TASA_GLOBAL,
            "pct_grave_entrenamiento": por_particion["entrenamiento"] * 100,
            "pct_grave_prueba": por_particion["prueba"] * 100,
            "tipo_dominante": tipo,
            "pct_tipo_dominante": pct_tipo * 100,
            "zona_dominante": zona,
            "pct_zona_dominante": pct_zona * 100,
            "franja_dominante": franjas.index[0],
            "pct_franja_dominante": franjas.iloc[0] * 100,
            "clase_via_dominante": via,
            "pct_clase_via_dominante": pct_via * 100,
            "velocidad_dominante": velocidad,
            "pct_velocidad_dominante": pct_velocidad * 100,
            "pct_fin_semana": datos["fin_semana"].mean() * 100,
        }
    )

perfiles = pd.DataFrame(filas_perfil)
assert perfiles["n"].sum() == len(vista)
display(perfiles.round(2).T)

tabla_contingencia = pd.crosstab(vista["grupo_kmeans"], vista["grave"])
chi2, p_valor, _, _ = chi2_contingency(tabla_contingencia)
print(f"Chi cuadrado de gravedad entre grupos: {chi2:.2f}, p = {p_valor:.4g}")
print(f"Tasa global de graves: {TASA_GLOBAL:.2%}")
'''

C_FIG15 = '''
composicion = vista.groupby("grupo_kmeans")[COLUMNAS_01].mean()
franjas_por_grupo = pd.crosstab(
    vista["grupo_kmeans"], vista["franja"], normalize="index"
)[["madrugada", "manana", "tarde", "noche"]]
composicion = pd.concat([composicion, franjas_por_grupo.add_prefix("franja=")], axis=1)
composicion.columns = [c.replace("tipo_grupo=", "tipo=") for c in composicion.columns]
composicion.columns = [c.replace("maxspeed_cat=", "vel=") for c in composicion.columns]

colores_grupo = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00"]
fig, (eje_a, eje_b) = plt.subplots(
    1, 2, figsize=(17, 5), gridspec_kw={"width_ratios": [1, 3]}
)
posiciones = np.arange(len(perfiles))
error = np.vstack(
    [
        perfiles["pct_grave"] - perfiles["ic95_inferior"],
        perfiles["ic95_superior"] - perfiles["pct_grave"],
    ]
)
eje_a.bar(
    posiciones,
    perfiles["pct_grave"],
    yerr=error,
    capsize=4,
    color=colores_grupo[: len(perfiles)],
)
eje_a.axhline(TASA_GLOBAL * 100, color="black", linestyle="--", linewidth=1)
eje_a.text(
    len(perfiles) - 0.5, TASA_GLOBAL * 100 + 0.4, "global", ha="right", fontsize=8
)
eje_a.set_xticks(posiciones)
eje_a.set_xticklabels(
    [
        f"Grupo {g}\\nn = {n:,}".replace(",", ".")
        for g, n in zip(perfiles.grupo_kmeans, perfiles.n)
    ]
)
eje_a.set_ylabel("% de siniestros graves (IC 95 % de Wilson)")
eje_a.set_title("Gravedad por grupo", fontsize=10)

eje_b.imshow(composicion.to_numpy(), cmap="Blues", vmin=0, vmax=1, aspect="auto")
eje_b.set_xticks(np.arange(composicion.shape[1]))
eje_b.set_xticklabels(composicion.columns, rotation=75, ha="right", fontsize=8)
eje_b.set_yticks(posiciones)
eje_b.set_yticklabels([f"Grupo {g}" for g in perfiles.grupo_kmeans])
for fila in range(composicion.shape[0]):
    for columna in range(composicion.shape[1]):
        valor = composicion.iloc[fila, columna]
        eje_b.text(
            columna,
            fila,
            f"{valor * 100:.0f}",
            ha="center",
            va="center",
            fontsize=7,
            color="white" if valor > 0.6 else "black",
        )
eje_b.set_title("Composición de cada grupo (% de sus siniestros)", fontsize=10)
fig.text(0.01, -0.02, ATRIBUCION, fontsize=7, color="gray")
fig.tight_layout()
fig.savefig(RUTA_FIGURAS / "fig15_perfiles_kmeans.png", dpi=150, bbox_inches="tight")
plt.show()
'''

C_EPS = '''
MIN_SAMPLES = 10
coordenadas = vista[COLUMNAS_DBSCAN].to_numpy()
assert np.isfinite(coordenadas).all()

vecinos = NearestNeighbors(n_neighbors=MIN_SAMPLES + 1).fit(coordenadas)
distancias, _ = vecinos.kneighbors(coordenadas)
distancia_10 = np.sort(distancias[:, MIN_SAMPLES])  # el vecino 0 es el propio punto


def indice_del_codo(valores):
    """Punto de la curva más alejado de la recta que une sus extremos."""
    x = np.linspace(0, 1, len(valores))
    y = (valores - valores.min()) / (valores.max() - valores.min())
    return int(np.argmax(x - y))


# Las distancias van de 0 a más de 10 km: el codo se busca en escala logarítmica
posicion_codo = indice_del_codo(np.log1p(distancia_10))
EPS = round(float(distancia_10[posicion_codo]))
print(
    f"Codo en escala log1p: siniestro ordenado {posicion_codo + 1} de "
    f"{len(distancia_10)} (percentil {posicion_codo / len(distancia_10):.1%}): "
    f"eps = {EPS} m"
)
posicion_codo_lineal = indice_del_codo(distancia_10)
print(
    f"Codo en escala lineal: percentil "
    f"{posicion_codo_lineal / len(distancia_10):.1%}: "
    f"eps = {distancia_10[posicion_codo_lineal]:.0f} m"
)
print(
    f"Siniestros con distancia 0 al 10.º vecino (coordenadas repetidas): "
    f"{(distancia_10 == 0).sum()}"
)

filas_eps = []
for eps_prueba in [100, 150, 200, EPS, 400, 600, 1000]:
    etiquetas_prueba_eps = DBSCAN(eps=eps_prueba, min_samples=MIN_SAMPLES).fit_predict(
        coordenadas
    )
    zonas_eps = etiquetas_prueba_eps[etiquetas_prueba_eps >= 0]
    filas_eps.append(
        {
            "eps_m": eps_prueba,
            "n_zonas": len(np.unique(zonas_eps)),
            "pct_ruido": (etiquetas_prueba_eps == -1).mean() * 100,
            "pct_en_zona_mayor": (
                np.bincount(zonas_eps).max() / len(coordenadas) * 100
                if len(zonas_eps)
                else 0.0
            ),
        }
    )
sensibilidad_eps = pd.DataFrame(filas_eps)
display(sensibilidad_eps.round(1))

fig, (eje_a, eje_b) = plt.subplots(1, 2, figsize=(12, 4.5))
eje_a.plot(np.arange(len(distancia_10)), distancia_10, color="#0072B2")
eje_a.axhline(EPS, color="#D55E00", linestyle="--")
eje_a.axvline(posicion_codo, color="#D55E00", linestyle=":")
eje_a.set_yscale("symlog", linthresh=10)
eje_a.set_ylim(bottom=0)
eje_a.set_xlabel("Siniestros ordenados por distancia")
eje_a.set_ylabel("Distancia al 10.º vecino (m, escala symlog)")
eje_a.set_title(f"Codo en eps = {EPS} m", fontsize=10)
eje_b.plot(
    sensibilidad_eps["eps_m"], sensibilidad_eps["n_zonas"], marker="o", color="#0072B2"
)
eje_b.set_xlabel("eps (m)")
eje_b.set_ylabel("Número de zonas de DBSCAN", color="#0072B2")
eje_c = eje_b.twinx()
eje_c.plot(
    sensibilidad_eps["eps_m"],
    sensibilidad_eps["pct_ruido"],
    marker="s",
    color="#D55E00",
)
eje_c.set_ylabel("% de ruido", color="#D55E00")
eje_b.set_title("Sensibilidad a eps", fontsize=10)
fig.text(0.01, -0.02, ATRIBUCION, fontsize=7, color="gray")
fig.tight_layout()
fig.savefig(RUTA_FIGURAS / "fig16_dbscan_eps.png", dpi=150, bbox_inches="tight")
plt.show()
'''

C_DBSCAN = '''
def renumerar_por_tamano(etiquetas):
    """Numera las zonas de la mayor a la menor; el ruido sigue siendo -1."""
    zonas, conteos = np.unique(etiquetas[etiquetas >= 0], return_counts=True)
    nuevo = {zona: i for i, zona in enumerate(zonas[np.argsort(-conteos)])}
    return np.array([nuevo.get(e, -1) for e in etiquetas])


def tabla_de_zonas(etiquetas):
    """Tamaño, gravedad e IC de Wilson de cada zona (el ruido va aparte)."""
    filas = []
    for zona in sorted(set(etiquetas)):
        mascara = etiquetas == zona
        n = int(mascara.sum())
        graves = int(vista.loc[mascara, "grave"].sum())
        inferior, superior = wilson(graves, n)
        filas.append(
            {
                "zona": zona,
                "n": n,
                "graves": graves,
                "pct_grave": graves / n * 100,
                "ic95_inferior": inferior * 100,
                "ic95_superior": superior * 100,
                "pct_rural": vista.loc[mascara, "zona=RURAL"].mean() * 100,
            }
        )
    return pd.DataFrame(filas)


etiquetas_dbscan = renumerar_por_tamano(
    DBSCAN(eps=EPS, min_samples=MIN_SAMPLES).fit_predict(coordenadas)
)
vista["zona_dbscan"] = etiquetas_dbscan
zonas_dbscan = tabla_de_zonas(etiquetas_dbscan)
n_zonas_dbscan = int((zonas_dbscan["zona"] >= 0).sum())
pct_ruido_dbscan = (etiquetas_dbscan == -1).mean() * 100
print(
    f"DBSCAN (eps = {EPS} m, min_samples = {MIN_SAMPLES}): {n_zonas_dbscan} zonas, "
    f"{pct_ruido_dbscan:.1f} % de ruido"
)
display(zonas_dbscan.round(1))

en_zona = etiquetas_dbscan >= 0
print(
    f"% de graves dentro de zonas: {vista.loc[en_zona, 'grave'].mean():.2%} "
    f"| en el ruido: {vista.loc[~en_zona, 'grave'].mean():.2%}"
)
sobre_la_media = zonas_dbscan[
    (zonas_dbscan["zona"] >= 0) & (zonas_dbscan["ic95_inferior"] > TASA_GLOBAL * 100)
]
print("Zonas con IC inferior sobre el 11,76 % global:", sobre_la_media["zona"].tolist())
'''

C_HDBSCAN = '''
etiquetas_hdbscan = renumerar_por_tamano(
    HDBSCAN(min_cluster_size=15, copy=True, n_jobs=4).fit_predict(coordenadas)
)
vista["grupo_hdbscan"] = etiquetas_hdbscan
zonas_hdbscan = tabla_de_zonas(etiquetas_hdbscan)
zonas_reales = zonas_hdbscan[zonas_hdbscan["zona"] >= 0]
pct_ruido_hdbscan = (etiquetas_hdbscan == -1).mean() * 100
print(
    f"HDBSCAN (min_cluster_size = 15): {len(zonas_reales)} zonas, "
    f"{pct_ruido_hdbscan:.1f} % de ruido"
)
print("Tamaño de las zonas:")
display(zonas_reales["n"].describe().round(1).to_frame().T)
print("% de graves por zona:")
display(zonas_reales["pct_grave"].describe().round(1).to_frame().T)

en_zona_h = etiquetas_hdbscan >= 0
print(
    f"% de graves dentro de zonas: {vista.loc[en_zona_h, 'grave'].mean():.2%} "
    f"| en el ruido: {vista.loc[~en_zona_h, 'grave'].mean():.2%}"
)
sobre_la_media_h = zonas_reales[zonas_reales["ic95_inferior"] > TASA_GLOBAL * 100]
esperadas_por_azar = 0.025 * len(zonas_reales)
print(
    f"Zonas con IC inferior sobre el 11,76 %: {len(sobre_la_media_h)} "
    f"(por azar se esperarían unas {esperadas_por_azar:.1f})"
)
display(sobre_la_media_h.drop(columns="graves").round(1))
print(
    "Zonas con n >= 30 y % de graves sobre el global:",
    int(
        (
            (zonas_reales["n"] >= 30) & (zonas_reales["pct_grave"] > TASA_GLOBAL * 100)
        ).sum()
    ),
    "de",
    int((zonas_reales["n"] >= 30).sum()),
)

# Contraste con DBSCAN
ari_densidad = adjusted_rand_score(etiquetas_dbscan, etiquetas_hdbscan)
dentro_zona_mayor = etiquetas_dbscan == 0
zonas_hdbscan_en_mayor = np.unique(
    etiquetas_hdbscan[dentro_zona_mayor & en_zona_h]
)
print(f"ARI entre DBSCAN y HDBSCAN (el ruido es una etiqueta): {ari_densidad:.3f}")
print(
    f"La zona mayor de DBSCAN ({dentro_zona_mayor.sum()} siniestros) contiene "
    f"{len(zonas_hdbscan_en_mayor)} zonas de HDBSCAN y "
    f"{(etiquetas_hdbscan[dentro_zona_mayor] == -1).mean():.1%} de ruido de HDBSCAN"
)
print(
    f"Ruido de DBSCAN que HDBSCAN asigna a una zona: "
    f"{(etiquetas_hdbscan[etiquetas_dbscan == -1] >= 0).mean():.1%}"
)
'''

C_HEX = '''
LADO_HEX_M = 250
MINIMO_HEX = 2
MINIMO_PORCENTAJE = 10

# Todos los hexágonos con al menos un siniestro, para asignar cada siniestro al suyo
celdas = privacidad.hexagonos(
    coordenadas[:, 0], coordenadas[:, 1], lado_m=LADO_HEX_M, minimo=1
)
centros = celdas[["x_centro", "y_centro"]].to_numpy()
_, posicion_celda = cKDTree(centros).query(coordenadas)
vista["hex_id"] = celdas["hex_id"].to_numpy()[posicion_celda]

# Control: la asignación reproduce los conteos de privacidad.hexagonos
conteo_oficial = privacidad.hexagonos(
    coordenadas[:, 0], coordenadas[:, 1], lado_m=LADO_HEX_M, minimo=MINIMO_HEX
).set_index("hex_id")["n"]
conteo_propio = vista["hex_id"].value_counts()
assert (conteo_propio.loc[conteo_oficial.index] == conteo_oficial).all()


def moda(serie):
    """Valor más frecuente de la celda."""
    return serie.value_counts().idxmax()


hexagonos = vista.groupby("hex_id").agg(
    n=("grave", "size"),
    graves=("grave", "sum"),
    grupo_kmeans_dominante=("grupo_kmeans", moda),
    zona_dbscan_dominante=("zona_dbscan", moda),
    zona_hdbscan_dominante=("grupo_hdbscan", moda),
)
hexagonos["pct_grupo_dominante"] = (
    vista.groupby("hex_id")["grupo_kmeans"]
    .agg(lambda g: g.value_counts(normalize=True).iloc[0])
    .mul(100)
)
hexagonos = hexagonos[hexagonos["n"] >= MINIMO_HEX].reset_index()
# En celdas con menos de 10 siniestros el porcentaje podría delatar un caso
hexagonos["pct_grave"] = np.where(
    hexagonos["n"] >= MINIMO_PORCENTAJE,
    hexagonos["graves"] / hexagonos["n"] * 100,
    np.nan,
)
hexagonos = hexagonos.merge(celdas[["hex_id", "x_centro", "y_centro"]], on="hex_id")
a_geograficas = Transformer.from_crs(32719, 4326, always_xy=True)
longitud, latitud = a_geograficas.transform(
    hexagonos["x_centro"].to_numpy(), hexagonos["y_centro"].to_numpy()
)
hexagonos["lat_centro"] = np.round(latitud, 5)
hexagonos["lon_centro"] = np.round(longitud, 5)
hexagonos = hexagonos.sort_values("n", ascending=False, kind="stable")

print(
    f"{len(hexagonos)} hexágonos de {LADO_HEX_M} m con 2 o más siniestros; "
    f"cubren {hexagonos['n'].sum()} de {len(vista)} siniestros "
    f"({hexagonos['n'].sum() / len(vista):.1%})"
)
publicados = hexagonos["pct_grave"].dropna()
print(
    f"Con % de graves publicado (n >= {MINIMO_PORCENTAJE}): "
    f"{len(publicados)} hexágonos"
)
print(
    f"De ellos, con 0 % de graves: {int((publicados == 0).sum())} "
    f"| con 100 %: {int((publicados == 100).sum())}"
)
display(
    hexagonos[
        ["hex_id", "n", "pct_grave", "grupo_kmeans_dominante", "zona_dbscan_dominante"]
    ]
    .head(8)
    .round(1)
)
print("Hexágonos por grupo dominante de k-means:")
print(hexagonos["grupo_kmeans_dominante"].value_counts().sort_index().to_dict())
'''

C_MAPA = '''
# Recuadro de la ciudad: hexágonos cuya zona dominante de DBSCAN es la mayor
publicados_n_pct = hexagonos.dropna(subset=["pct_grave"])
ciudad = hexagonos[hexagonos["zona_dbscan_dominante"] == 0]
x_min, x_max = ciudad["x_centro"].quantile([0.01, 0.99]) + np.array([-300, 300])
y_min, y_max = ciudad["y_centro"].quantile([0.01, 0.99]) + np.array([-300, 300])
en_recuadro = (
    hexagonos["x_centro"].between(x_min, x_max)
    & hexagonos["y_centro"].between(y_min, y_max)
)
mapa = hexagonos[en_recuadro]
print(
    f"El mapa muestra {len(mapa)} de {len(hexagonos)} hexágonos "
    f"({mapa['n'].sum()} de {hexagonos['n'].sum()} siniestros); el resto es rural "
    "o periférico"
)


def dibujar(eje, tabla, colores, titulo):
    """Dibuja hexágonos de punta arriba con el color indicado."""
    for (_, fila), color in zip(tabla.iterrows(), colores):
        eje.add_patch(
            RegularPolygon(
                (fila["x_centro"], fila["y_centro"]),
                numVertices=6,
                radius=LADO_HEX_M,
                facecolor=color,
                edgecolor="white",
                linewidth=0.4,
            )
        )
    eje.set_xlim(x_min, x_max)
    eje.set_ylim(y_min, y_max)
    eje.set_aspect("equal")
    eje.set_xticks([])
    eje.set_yticks([])
    eje.set_title(titulo, fontsize=10)


fig, (eje_a, eje_b, eje_c) = plt.subplots(1, 3, figsize=(18, 6.5))
mapa_color = plt.get_cmap("Blues")
escala_n = np.log1p(mapa["n"]) / np.log1p(mapa["n"].max())
colores_a = [mapa_color(0.15 + 0.85 * v) for v in escala_n]
dibujar(eje_a, mapa, colores_a, "Siniestros por hexágono")

mapa_graves = plt.get_cmap("YlOrRd")
techo = max(mapa["pct_grave"].max(), 1)
colores_b = [
    "#d9d9d9" if np.isnan(p) else mapa_graves(0.1 + 0.9 * p / techo)
    for p in mapa["pct_grave"]
]
dibujar(
    eje_b,
    mapa,
    colores_b,
    f"% de graves (hexágonos con {MINIMO_PORCENTAJE} o más; gris: sin dato)",
)

zona_color = {-1: "#bdbdbd", 0: "#9ecae1"}
colores_c = [zona_color.get(z, "#D55E00") for z in mapa["zona_dbscan_dominante"]]
dibujar(eje_c, mapa, colores_c, f"Zonas de DBSCAN (eps = {EPS} m)")
eje_c.legend(
    handles=[
        Patch(color="#9ecae1", label="Zona mayor (la ciudad)"),
        Patch(color="#D55E00", label="Otras zonas"),
        Patch(color="#bdbdbd", label="Ruido"),
    ],
    loc="upper left",
    fontsize=8,
)
fig.suptitle(f"Hexágonos de {LADO_HEX_M} m con 2 o más siniestros, Arica")
fig.text(0.01, 0.0, ATRIBUCION, fontsize=8, color="gray")
fig.tight_layout()
fig.savefig(RUTA_FIGURAS / "fig17_mapa_hexagonos.png", dpi=150, bbox_inches="tight")
plt.show()

correlacion, p_correlacion = spearmanr(
    publicados_n_pct["n"], publicados_n_pct["pct_grave"]
)
print(
    f"Correlación de Spearman entre n y % de graves (hexágonos publicados): "
    f"{correlacion:.2f} (p = {p_correlacion:.3g}, {len(publicados_n_pct)} hexágonos)"
)
print(
    "Escala de color de la izquierda: siniestros por hexágono, de",
    int(mapa["n"].min()),
    "a",
    int(mapa["n"].max()),
    "(escala logarítmica); en el centro, % de graves de",
    round(float(mapa["pct_grave"].min()), 1),
    "a",
    round(float(mapa["pct_grave"].max()), 1),
)
'''

C_GUARDAR = '''
COLUMNAS_PROHIBIDAS_EN_CSV = {"lat", "lon", "x_utm_m", "y_utm_m"}

asignacion = vista[["id_siniestro", "grupo_kmeans", "grupo_hdbscan"]]
zonas_densas_hex = hexagonos[
    [
        "hex_id",
        "lat_centro",
        "lon_centro",
        "n",
        "pct_grave",
        "grupo_kmeans_dominante",
        "pct_grupo_dominante",
        "zona_dbscan_dominante",
        "zona_hdbscan_dominante",
    ]
].round({"pct_grave": 1, "pct_grupo_dominante": 1})
# Con n < 10 no se publica ningún % (ni el de graves ni el del grupo dominante).
zonas_densas_hex = privacidad.anular_si_n_chico(zonas_densas_hex)

salidas = {
    "seleccion_k.csv": seleccion_k,
    "perfiles_kmeans.csv": perfiles,
    "estabilidad.csv": estabilidad,
    "asignacion.csv": asignacion,
    "zonas_densas_hex.csv": zonas_densas_hex,
}
assert len(asignacion) == 6129 and perfiles["n"].sum() == 6129
assert zonas_densas_hex["n"].min() >= 2
chicas = zonas_densas_hex["n"] < MINIMO_PORCENTAJE
assert zonas_densas_hex.loc[chicas, "pct_grave"].isna().all()
assert zonas_densas_hex.loc[chicas, "pct_grupo_dominante"].isna().all()
for nombre, tabla in salidas.items():
    assert not COLUMNAS_PROHIBIDAS_EN_CSV & set(tabla.columns), nombre
    tabla.to_csv(RUTA_RESULTADOS / nombre, index=False, encoding="utf-8-sig")
    print(f"{nombre}: {tabla.shape[0]} filas, columnas {list(tabla.columns)}")
'''

CODIGO = [
    C_SETUP,
    C_SELECCION,
    C_FIG14,
    C_AJUSTE,
    C_ESTABILIDAD,
    C_PESO,
    C_PERFILES,
    C_FIG15,
    C_EPS,
    C_DBSCAN,
    C_HDBSCAN,
    C_HEX,
    C_MAPA,
    C_GUARDAR,
]
