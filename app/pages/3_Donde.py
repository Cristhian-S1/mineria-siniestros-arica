"""¿Dónde se concentran? Mapa de siniestros y cuatro «retratos» de siniestro."""

import sys
from pathlib import Path

import streamlit as st

CARPETA_APP = Path(__file__).resolve().parent.parent
if str(CARPETA_APP) not in sys.path:
    sys.path.insert(0, str(CARPETA_APP))

import comun  # noqa: E402

TIPOS = {"COLISION": "Colisiones", "CHOQUE": "Choques", "VOLCADURA": "Volcaduras"}
ZONAS = {"URBANA": "la ciudad", "RURAL": "el campo"}
FRANJAS = {
    "madrugada": "de madrugada",
    "manana": "de mañana",
    "tarde": "de tarde",
    "noche": "de noche",
}

comun.barra_lateral()
hexagonos = comun.cargar_csv("exploracion/hexagonos.csv")
espacial = comun.cargar_csv("nacional/e05_hexagonos_arica.csv")
perfiles = comun.cargar_csv("clustering/perfiles_kmeans.csv")

st.title("¿Dónde se concentran?")

# Marcados por el análisis espacial (etiqueta ya publicada): vecindario con más
# graves de lo esperado, o hexágono que se separa del resto por sí solo.
vecindario = espacial["vecindario_caliente_gi"]
solas = espacial["etiqueta"].str.startswith("más grave") & ~vecindario
marcados = set(espacial.loc[vecindario | solas, "hex_id"])
st.metric("Zonas con más graves de lo esperado", comun.numero(len(marcados)))

vista = st.radio("Ver", list(comun.VISTAS_MAPA), horizontal=True, key="vista_mapa")
comun.mostrar(
    comun.mapa_hexagonos(hexagonos, hexagonos["hex_id"].isin(marcados), vista)
)
comun.como_leerlo(
    "cuanto más oscuro el hexágono, más siniestros hubo allí. En rojo, las zonas "
    f"con más graves de lo esperado: {comun.numero(vecindario.sum())} se marcan "
    "por estar rodeadas de zonas con muchos graves y "
    f"{comun.numero(solas.sum())} por sí sola."
)
comun.pie_mapa()
st.markdown(
    "Donde hay más siniestros, no siempre son más graves. Las zonas rojas son "
    "pocas y la señal es débil: sirven para ubicarse, no para juzgar una calle."
)

st.header("Cuatro retratos de siniestro")
st.markdown("Agrupamos los siniestros por parecido. Salieron cuatro retratos.")
perfiles = perfiles.sort_values("pct_grave", ascending=False).reset_index(drop=True)
columnas = st.columns(2)
for i, perfil in perfiles.iterrows():
    tipo = TIPOS.get(perfil["tipo_dominante"], perfil["tipo_dominante"].capitalize())
    zona = ZONAS[perfil["zona_dominante"]]
    franja = FRANJAS[perfil["franja_dominante"]]
    with columnas[i % 2].container(border=True):
        marca = f"{comun.ICONO_GRAVE} " if i == 0 else ""
        st.markdown(f"**{marca}{tipo} en {zona}, {franja}**")
        if comun.muy_pocos(perfil["n"]):
            st.metric("Graves", "muy pocos casos")
        else:
            st.metric("De cada 100, graves", comun.numero(perfil["pct_grave"], 1))
        st.caption(
            f"{comun.numero(perfil['n'])} siniestros. Casi todos en {zona}. "
            f"{tipo} son el tipo más frecuente: cerca de 1 de cada "
            f"{round(100 / perfil['pct_tipo_dominante'])}."
        )
comun.como_leerlo(
    "cada tarjeta es un tipo de siniestro; el número dice cuántos, de cada 100, "
    "fueron graves. El de campo y volcaduras es el que termina peor."
)

comun.nota("Que un lugar o un retrato tenga más graves no prueba que sea su causa.")
