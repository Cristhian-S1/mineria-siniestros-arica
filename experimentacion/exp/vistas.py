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
    # Arica con el detalle del parte y la composición de los conductores.
    "arica_detalle+composicion": (
        BASE_ARICA + PARTE + DETALLE_PARTE + CONDUCTOR + COMPOSICION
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

VISTAS_NACIONALES = (
    "nacional_base",
    "nacional_base+parte",
    "nacional_base+conductor+parte",
    "nacional_detalle+composicion",
)
