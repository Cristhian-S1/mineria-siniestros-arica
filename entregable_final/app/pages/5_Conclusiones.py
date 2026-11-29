"""Módulo 6. Conclusiones: respuestas a RQ1-RQ3, recomendaciones y límites.

Los textos interpretativos son fijos, pero las cifras se leen de
``datos_app/`` para que sigan a los resultados si estos cambian.
"""

import sys
from pathlib import Path

import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

NOMBRES_VARIABLES = {
    "tipo_grupo": "el tipo de siniestro",
    "motocicleta": "la participación de una motocicleta",
    "causa_grupo": "la causa registrada",
    "hora": "la hora",
    "dist_colegio_m": "la distancia al colegio más cercano",
    "bicicleta": "la participación de una bicicleta",
    "comuna_grupo": "la comuna",
    "dist_salud_m": "la distancia al centro de salud más cercano",
    "dia_semana": "el día de la semana",
    "ubicacion_grupo": "la ubicación en la vía",
    "clase_via": "la clase de vía",
    "maxspeed_cat": "la velocidad máxima",
    "lanes_cat": "el número de pistas",
    "zona": "la zona",
    "mes": "el mes",
    "en_ruta": "estar en ruta",
    "periodo_covid": "el período de pandemia",
}

comun.barra_lateral()
metricas_cv = comun.cargar_csv("clasificacion/metricas_cv.csv")
prueba = comun.cargar_csv("clasificacion/metricas_prueba.csv").iloc[0]
temporal = comun.cargar_csv("clasificacion/metricas_temporal_2024.csv").iloc[0]
importancia = comun.cargar_csv("clasificacion/importancia_permutacion.csv")
perfiles = comun.cargar_csv("clustering/perfiles_kmeans.csv")
estabilidad = comun.cargar_csv("clustering/estabilidad.csv")
zonas = comun.cargar_csv("clustering/zonas_densas_hex.csv")
finales = comun.cargar_csv("reglas/reglas_finales.csv")
conteo = comun.cargar_csv("reglas/conteo_filtros.csv")
pruebas_nacional = comun.cargar_csv("contexto/pruebas_arica.csv")
nacional = comun.cargar_csv("contexto/comparacion_nacional.csv")

st.title("Conclusiones")
st.markdown(
    "Esta página responde las tres preguntas de investigación con los "
    "resultados de las páginas anteriores. Todas las cifras se leen de los "
    "archivos de resultados."
)

# ---------------------------------------------------------------------------
# RQ1
# ---------------------------------------------------------------------------
st.header("RQ1. Atributos asociados y aporte de cada fuente")
st.markdown(f"*{comun.RQ['RQ1']}*")
hgb = (
    metricas_cv[(metricas_cv["comparacion"] == "b") & (metricas_cv["modelo"] == "hgb")]
    .set_index("conjunto")["pr_auc"]
)
importantes = importancia.sort_values("importancia_media", ascending=False).head(5)
lista_importantes = [
    NOMBRES_VARIABLES.get(v, v) for v in importantes["variable"]
]
texto_importantes = ", ".join(lista_importantes[:-1]) + " y " + lista_importantes[-1]
linea_base = metricas_cv[metricas_cv["modelo"] == "dummy"]["pr_auc"].iloc[0]
st.markdown(
    f"""
- **Qué se asocia a la gravedad.** Las variables que más usa el modelo son
  {texto_importantes}. Los atropellos y las volcaduras concentran los
  siniestros graves; del conductor solo pesan la fuga y el tipo de vehículos
  involucrados.
- **Cuánto aporta cada fuente.** Con las variables base la PR-AUC es
  {comun.numero(hgb.get("base"), 3)}; al sumar el parte policial sube a
  {comun.numero(hgb.get("base+parte"), 3)}. El conductor ayuda solo cuando
  falta el parte ({comun.numero(hgb.get("base+conductor"), 3)}) y OSM agrega
  {comun.numero(hgb.get("base+osm+parte") - hgb.get("base+parte"), 3)} junto al
  parte, menos que la variación entre pliegues.
- **Qué tan bien clasifica.** En la prueba, la PR-AUC es
  {comun.numero(prueba["pr_auc"], 3)} (azar: {comun.numero(linea_base, 3)}):
  el modelo encuentra {comun.numero(prueba["vp"])} de
  {comun.numero(prueba["graves"])} graves con una precisión de
  {comun.porcentaje(100 * prueba["precision"], 0)}. Entrenado con 2020-2023,
  en 2024 mantiene una PR-AUC de {comun.numero(temporal["pr_auc"], 3)}.
"""
)
st.warning(
    "El modelo describe y no predice: usa el tipo y la causa, que se conocen "
    "después del siniestro."
)

# ---------------------------------------------------------------------------
# RQ2
# ---------------------------------------------------------------------------
st.header("RQ2. Tipologías, concentración y gravedad")
st.markdown(f"*{comun.RQ['RQ2']}*")
mas_grave = perfiles.sort_values("pct_grave", ascending=False).iloc[0]
resto = perfiles[perfiles["grupo_kmeans"] != mas_grave["grupo_kmeans"]]
bootstrap = estabilidad[estabilidad["comparacion"] == "bootstrap_vs_ajuste_completo"]
peso = estabilidad[estabilidad["comparacion"] == "peso_igualado_entrenamiento"]
con_pct = zonas[zonas["pct_grave"].notna()]
st.markdown(
    f"""
- **Tipologías.** k-means encuentra {len(perfiles)} grupos. El que más
  graves tiene es el **{mas_grave["zona_dominante"].lower()}, de
  {mas_grave["tipo_dominante"].lower()} en vía {mas_grave["clase_via_dominante"]}**:
  {comun.porcentaje(mas_grave["pct_grave"])} de graves
  (IC 95 %:
  {comun.intervalo(mas_grave["ic95_inferior"], mas_grave["ic95_superior"])} %),
  frente a {comun.numero(resto["pct_grave"].min(), 1)} a
  {comun.porcentaje(resto["pct_grave"].max())} en los grupos urbanos, cuyos
  intervalos se solapan.
- **Estabilidad.** Los grupos se repiten al remuestrear (ARI medio
  {comun.numero(bootstrap["ari_medio"].iloc[0], 3) if not bootstrap.empty else "s/d"}),
  pero cambian al dar otro peso a las variables 0/1 (ARI
  {comun.numero(peso["ari_medio"].iloc[0], 3) if not peso.empty else "s/d"}): la
  estructura firme es rural, urbano de vía local y urbano de vía secundaria.
- **Dónde se concentran.** Los siniestros se agrupan en la ciudad de Arica
  ({comun.numero(len(zonas))} hexágonos de 250 m con 2 o más casos y
  {comun.numero(int(zonas["n"].sum()))} siniestros). Los hexágonos más densos
  de la ciudad tienen porcentajes de graves bajos; los siniestros aislados de
  las rutas rurales son menos, pero más graves.
"""
)

# ---------------------------------------------------------------------------
# RQ3
# ---------------------------------------------------------------------------
st.header("RQ3. Combinaciones asociadas a la gravedad")
st.markdown(f"*{comun.RQ['RQ3']}*")
peatonales = finales["antecedente"].str.contains(
    "tipo=ATROPELLO|causa=IMPRUDENCIA_DEL_PEATON", regex=True
)
dos_ruedas = finales["marca_registro_2023"]
mejor = finales.sort_values("lift", ascending=False).iloc[0]
informativo = conteo[conteo["tipo"] == "informativo"]
candidatas = conteo[conteo["paso"].str.startswith("Sin redundancia")]
replican = informativo[informativo["paso"].str.startswith("Lift > 1")]
texto_replica = ""
if not replican.empty and not candidatas.empty:
    texto_replica = (
        f" En la prueba, {comun.numero(replican['reglas'].iloc[0])} de las "
        f"{comun.numero(candidatas['reglas'].iloc[0])} reglas candidatas "
        "mantienen un lift mayor que 1."
    )
st.markdown(
    f"""
- **Qué combinaciones.** De las {len(finales)} reglas finales,
  {int(peatonales.sum())} incluyen un atropello o la imprudencia del peatón, y
  {int(dos_ruedas.sum())} incluyen motocicletas o vehículos de dos ruedas. La
  de mayor lift es «{mejor["antecedente"].replace(" + ", " y ")}»: grave en el
  {comun.porcentaje(100 * mejor["confianza"])} de los casos,
  {comun.numero(mejor["lift"], 2)} veces la tasa general.
- **Se repiten en el tiempo.** {int(finales["se_repite"].sum())} de las
  {len(finales)} tienen lift mayor que 1 en al menos 4 de los 5 años.{texto_replica}
"""
)
st.warning("Las reglas son asociaciones, no causas.")

# ---------------------------------------------------------------------------
# Contexto nacional
# ---------------------------------------------------------------------------
st.header("Arica y Parinacota en el contexto nacional")
arica = nacional[
    (nacional["dimension"] == "total")
    & (nacional["ambito"] == "Arica y Parinacota")
    & (nacional["anio"] == "2020-2024")
]
frente_pais = pruebas_nacional[
    (pruebas_nacional["dimension"] == "total")
    & (pruebas_nacional["anio"] == "2020-2024")
    & (pruebas_nacional["contraste"].str.contains("resto del país"))
]
urbana = pruebas_nacional[
    (pruebas_nacional["dimension"] == "zona")
    & (pruebas_nacional["categoria"] == "URBANA")
    & (pruebas_nacional["contraste"].str.contains("resto del país"))
]
if not arica.empty and not frente_pais.empty:
    fila_arica = arica.iloc[0]
    fila_pais = frente_pais.iloc[0]
    texto_urbana = ""
    if not urbana.empty:
        fila_urbana = urbana.iloc[0]
        texto_urbana = (
            f" La diferencia está sobre todo en la zona urbana "
            f"({comun.porcentaje(fila_urbana['pct_arica'])} frente a "
            f"{comun.porcentaje(fila_urbana['pct_comparador'])})."
        )
    st.markdown(
        f"En 2020-2024 fue grave el {comun.porcentaje(fila_arica['pct'], 2)} de "
        f"los siniestros de Arica y Parinacota (IC 95 %: "
        f"{comun.intervalo(fila_arica['ic_inf'], fila_arica['ic_sup'], 2)} %), "
        f"frente al {comun.porcentaje(fila_pais['pct_comparador'], 2)} en el "
        f"resto del país.{texto_urbana} Parte de la diferencia puede deberse a "
        "qué tan completo es el registro en cada región."
    )

# ---------------------------------------------------------------------------
# Recomendaciones
# ---------------------------------------------------------------------------
st.header("Recomendaciones")
st.markdown(
    """
Son sugerencias que se apoyan en asociaciones; antes de aplicarlas conviene
contrastarlas con datos de tránsito y con quienes conocen el territorio.

1. **Proteger a los peatones.** Los atropellos dominan las reglas y la
   importancia del modelo. Las combinaciones de atropello de madrugada, de
   noche y en fin de semana sugieren revisar iluminación, cruces y
   fiscalización del alcohol en esos horarios.
2. **Atender a los motociclistas.** La participación de una motocicleta es la
   segunda variable del modelo y aparece en varias reglas finales. Conviene
   priorizar campañas y control para conductores de dos ruedas.
3. **Rutas rurales.** El grupo rural de volcaduras en vías troncales es el
   más grave. Las rutas hacia el altiplano merecen señalización, control de
   velocidad y tiempos de respuesta de emergencia acordes.
4. **Mejorar los datos.** Completar la velocidad máxima, la iluminación y los
   centros de salud en OpenStreetMap, y mantener estable el registro de fugas
   y vehículos de dos ruedas, permitiría medir mejor el aporte de la vía.
"""
)

# ---------------------------------------------------------------------------
# Limitaciones
# ---------------------------------------------------------------------------
st.header("Limitaciones")
st.markdown("\n".join(f"- {limitacion}" for limitacion in comun.limitaciones()))

comun.fuentes_pagina()
