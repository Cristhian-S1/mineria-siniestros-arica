"""Rutas, semilla y grupos de predictores del proyecto."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PROCESADOS = RAIZ / "datos" / "procesados"
RESULTADOS = RAIZ / "resultados"

SEMILLA = 42
N_PLIEGUES = 5

# Grupos de predictores de la vista de clasificación. El orden importa:
# define el orden de las columnas en cada conjunto.
GRUPOS = {
    "base": [
        "hora",
        "mes",
        "dia_semana",
        "zona",
        "comuna_grupo",
        "en_ruta",
        "periodo_covid",
    ],
    "parte": [
        "tipo_grupo",
        "causa_grupo",
        "ubicacion_grupo",
        "bicicleta",
        "motocicleta",
    ],
    "conductor": [
        "con_conductor",
        "sexo_conductor",
        "edad_conductor",
        "edad_desconocida",
        "vehiculo_grupo",
        "simetria_vehicular",
    ],
    "osm": [
        "clase_via",
        "maxspeed_cat",
        "lanes_cat",
        "dist_colegio_m",
        "dist_salud_m",
    ],
}

CONJUNTOS = {
    "base": GRUPOS["base"],
    "base+conductor": GRUPOS["base"] + GRUPOS["conductor"],
    "base+osm": GRUPOS["base"] + GRUPOS["osm"],
    "base+conductor+osm": (
        GRUPOS["base"] + GRUPOS["conductor"] + GRUPOS["osm"]
    ),
    "base+parte": GRUPOS["base"] + GRUPOS["parte"],
    "base+conductor+parte": (
        GRUPOS["base"] + GRUPOS["conductor"] + GRUPOS["parte"]
    ),
    "base+osm+parte": GRUPOS["base"] + GRUPOS["osm"] + GRUPOS["parte"],
    "base+conductor+osm+parte": (
        GRUPOS["base"] + GRUPOS["conductor"] + GRUPOS["osm"] + GRUPOS["parte"]
    ),
}

# Columnas que nunca se usan como predictoras: resultado, identificadores y
# coordenadas exactas.
PROHIBIDAS = {
    "fallecidos",
    "graves",
    "total_lesionados",
    "grave",
    "id_siniestro",
    "anio",
    "particion",
    "lat",
    "lon",
    "x_utm_m",
    "y_utm_m",
}
