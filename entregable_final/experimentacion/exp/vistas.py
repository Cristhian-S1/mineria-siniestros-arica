"""Vistas de la experimentación: nombre de la vista → lista de variables.

Las vistas de Arica usan las columnas de ``vista_clasificacion.csv`` (con
``comuna_grupo`` y OpenStreetMap). Las nacionales (``VISTAS_NACIONALES``) usan
solo columnas de la base nacional: ``region`` y ``comuna`` en lugar de
``comuna_grupo``, y nada de OpenStreetMap, que solo existe para Arica.

Ninguna vista lleva conteos de víctimas, de pasajeros ni de personas por
siniestro. La prueba ``test_vistas_sin_prohibidas`` lo comprueba.
"""

from siniestros.config import CONJUNTOS, GRUPOS

BASE_ARICA = GRUPOS["base"]
PARTE = GRUPOS["parte"]
CONDUCTOR = GRUPOS["conductor"]
OSM = GRUPOS["osm"]

BASE_NACIONAL = [
    "hora",
    "mes",
    "dia_semana",
    "zona",
    "region",
    "comuna",
    "en_ruta",
    "periodo_covid",
]
BASE_TEMPORAL = ["hora", "mes", "dia_semana", "periodo_covid"]

# Variables extra de la base nacional (también existen para Arica).
DETALLE_PARTE = ["tipo_detalle", "causa_detalle", "ubicacion_detalle"]
COMPOSICION = [
    "n_vehiculos",
    "hay_pesado",
    "hay_bus",
    "hay_moto",
    "hay_bici",
    "servicio_grupo",
    "edad_conductor_min",
    "edad_conductor_max",
    "n_conductores_hombres",
]

VISTAS: dict[str, list[str]] = {
    # Las ocho vistas de la etapa anterior (siniestros.config.CONJUNTOS).
    **{nombre: list(columnas) for nombre, columnas in CONJUNTOS.items()},
    # Lo que se sabe antes del hecho: lugar, fecha, hora y vía (sin tipo,
    # causa ni personas).
    "antes_del_hecho": BASE_ARICA + OSM,
    # Seis variables del parte y del lugar.
    "minima_parte": [
        "tipo_grupo",
        "causa_grupo",
        "zona",
        "en_ruta",
        "hora",
        "motocicleta",
    ],
    "solo_conductor": list(CONDUCTOR),
    "solo_osm": BASE_TEMPORAL + OSM,
    # Ablaciones para separar colisiones y choques graves de leves (plan T2):
    # primero el detalle del parte, después la composición de los conductores.
    "arica_base+parte+detalle": BASE_ARICA + PARTE + DETALLE_PARTE,
    "arica_base+parte+composicion": BASE_ARICA + PARTE + COMPOSICION,
    "arica_base+parte+detalle+composicion": (
        BASE_ARICA + PARTE + DETALLE_PARTE + COMPOSICION
    ),
    # Arica con el detalle del parte y la composición de los conductores.
    "arica_detalle+composicion": (
        BASE_ARICA + PARTE + DETALLE_PARTE + CONDUCTOR + COMPOSICION
    ),
    "arica_base+osm+parte+detalle+composicion": (
        BASE_ARICA + OSM + PARTE + DETALLE_PARTE + COMPOSICION
    ),
    # Nacionales: sin OpenStreetMap y con region y comuna.
    # nacional_base es también la vista nacional "antes del hecho".
    "nacional_base": list(BASE_NACIONAL),
    "nacional_base+parte": BASE_NACIONAL + PARTE,
    "nacional_base+conductor+parte": BASE_NACIONAL + CONDUCTOR + PARTE,
    "nacional_detalle+composicion": (
        BASE_NACIONAL + PARTE + DETALLE_PARTE + CONDUCTOR + COMPOSICION
    ),
}


# Candidatas a V*, la vista ganadora del bloque A (C03 a C06). V* se fija con
# los resultados de C03 a C06, así que las vistas de C09 y C10 (V* más la
# asimetría de masa o la categoría detallada) se arman para las cuatro.
# Las dos columnas salen solo de las filas de conductor (resumir_conductores).
CANDIDATAS_V_ESTRELLA = (
    "arica_base+parte+detalle",
    "arica_base+parte+composicion",
    "arica_base+parte+detalle+composicion",
    "arica_base+osm+parte+detalle+composicion",
)
VARIABLES_MASA = ("asimetria_masa", "categoria_detalle")
for _candidata in CANDIDATAS_V_ESTRELLA:
    for _variable in VARIABLES_MASA:
        VISTAS[f"{_candidata}+{_variable}"] = VISTAS[_candidata] + [_variable]

VISTAS_NACIONALES = (
    "nacional_base",
    "nacional_base+parte",
    "nacional_base+conductor+parte",
    "nacional_detalle+composicion",
)

# Segmento donde se pierde el rendimiento: de los 75 graves no detectados en la
# prueba de Arica, 53 son colisiones y choques. Se define por ``tipo_grupo``
# (se conoce en el parte), nunca por ``grave``.
SEGMENTO_COLISIONES_CHOQUES = ("COLISION", "CHOQUE")

# Pares de columnas que se cruzan como interacción explícita (plan T2, C07).
# Todas existen en ``arica_detalle+composicion``; ``noche`` y ``fin_de_semana``
# se derivan de ``hora`` y ``dia_semana`` dentro del pipeline, no son columnas.
INTERACCIONES: dict[str, tuple[str, str]] = {
    "tipo_x_zona": ("tipo_grupo", "zona"),
    "tipo_x_ruta": ("tipo_grupo", "en_ruta"),
    "moto_x_ruta": ("hay_moto", "en_ruta"),
    "pesado_x_tipo": ("hay_pesado", "tipo_grupo"),
    "tipo_detalle_x_ubicacion_detalle": ("tipo_detalle", "ubicacion_detalle"),
}
