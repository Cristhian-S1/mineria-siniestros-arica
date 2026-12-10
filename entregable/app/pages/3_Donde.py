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

MAPAS = ["Cuántos siniestros", "Más detalle", "Zonas que destacan"]

comun.barra_lateral()
hexagonos = comun.cargar_csv("exploracion/hexagonos.csv")
try:
    hexagonos_100 = comun.cargar_csv("exploracion/hexagonos_100m.csv")
except FileNotFoundError:
    hexagonos_100 = None
espacial = comun.cargar_csv("nacional/e05_hexagonos_arica.csv")
perfiles = comun.cargar_csv("clustering/perfiles_kmeans.csv")

st.title("¿Dónde se concentran?")

# Marcados por el análisis espacial (etiqueta ya publicada): vecindario con más
# graves de lo esperado, o hexágono que se separa del resto por sí solo.
vecindario = espacial["vecindario_caliente_gi"]
solas = espacial["etiqueta"].str.startswith("más grave") & ~vecindario
marcados = set(espacial.loc[vecindario | solas, "hex_id"])

opciones = MAPAS if hexagonos_100 is not None else [m for m in MAPAS if m != MAPAS[1]]
if hexagonos_100 is None:
    st.info("Falta el mapa con más detalle; se muestran los otros dos.")
tipo = st.radio("Tipo de mapa", opciones, horizontal=True, key="tipo_mapa")
vista = st.radio("Ver", list(comun.VISTAS_MAPA), horizontal=True, key="vista_mapa")

# El % de graves por hexágono no se pinta en ninguna resolución.
if tipo == MAPAS[1]:
    comun.mostrar(
        comun.mapa_hexagonos(hexagonos_100, vista, comun.LADO_HEX_M_FINO)
    )
    comun.como_leerlo(
        "las celdas son más chicas (100 m de lado), así que se ve mejor dónde se "
        "juntan los siniestros. Cuanto más oscuro, más siniestros. Es más detalle, "
        "pero sigue sin mostrar ubicaciones exactas."
    )
    comun.pie_mapa(comun.LADO_HEX_M_FINO)
elif tipo == MAPAS[2]:
    comun.mostrar(
        comun.mapa_hexagonos(
            hexagonos, vista, comun.LADO_HEX_M, hexagonos["hex_id"].isin(marcados)
        )
    )
    comun.como_leerlo(
        f"en rojo, las {comun.numero(len(marcados))} zonas con más graves de lo "
        f"esperado: {comun.numero(vecindario.sum())} por estar rodeadas de zonas "
        f"con muchos graves y {comun.numero(solas.sum())} por sí sola. El resto "
        "va en gris."
    )
    comun.pie_mapa()
else:
    comun.mostrar(comun.mapa_hexagonos(hexagonos, vista))
    comun.como_leerlo(
        "cada hexágono es una celda del mapa; cuanto más oscura, más siniestros "
        "hubo en ella."
    )
    comun.pie_mapa()
st.markdown(
    "Donde hay más siniestros, no siempre son más graves."
    + (
        " Las zonas rojas son pocas y la señal es débil: sirven para ubicarse, "
        "no para juzgar una calle."
        if tipo == MAPAS[2]
        else ""
    )
)

st.header("Cuatro retratos de siniestro")
st.markdown("Agrupamos los siniestros por parecido. Salieron cuatro retratos.")
perfiles = perfiles.sort_values("pct_grave", ascending=False).reset_index(drop=True)
for i, perfil in perfiles.iterrows():
    if i % 2 == 0:  # una fila nueva cada dos tarjetas, del mismo alto
        columnas = st.columns(2)
    tipo = TIPOS.get(perfil["tipo_dominante"], perfil["tipo_dominante"].capitalize())
    zona = ZONAS[perfil["zona_dominante"]]
    franja = FRANJAS[perfil["franja_dominante"]]
    with columnas[i % 2].container(border=True, height="stretch"):
        marca = f"{comun.ICONO_GRAVE} " if i == 0 else ""
        st.markdown(f"##### {marca}{tipo} en {zona}, {franja}")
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
