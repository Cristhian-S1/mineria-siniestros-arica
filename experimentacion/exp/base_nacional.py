"""Base nacional de siniestros 2020-2024 con las reglas de Arica.

Reimplementa, para todo el país, la derivación de variables de los notebooks
``01_integracion.ipynb`` y ``03_preprocesamiento.ipynb``. Las filas de Arica y
Parinacota reproducen ``datos/procesados/vista_clasificacion.csv`` en las
columnas que no dependen de OpenStreetMap.

Diferencias con el flujo de Arica, todas a propósito:

- ``comuna_grupo`` (que junta Putre y General Lagos en "Parinacota") se
  reemplaza por ``region`` y ``comuna``.
- Las categorías poco frecuentes de tipo, causa y ubicación se agrupan con el
  vocabulario de Arica (las categorías con al menos 1 % del entrenamiento de
  Arica, notebook 03). Así Arica y el país comparten categorías y un modelo
  nacional se puede aplicar a Arica. El detalle sin agrupar queda en
  ``tipo_detalle``, ``causa_detalle`` y ``ubicacion_detalle``.
- La edad desconocida del conductor se imputa con la mediana del entrenamiento
  de Arica (37 años). Como ``edad_desconocida`` marca esas filas, el valor
  imputado es una constante y no trae información de la prueba.
- ``Triciclo`` (no aparece en Arica) se trata como vehículo vulnerable.

Las variables de personas salen solo de las filas con ``Calidad`` igual a
``CONDUCTOR``. Nunca se cuentan pasajeros ni peatones, ni se usan los conteos
de víctimas (ver la skill ``proyecto-siniestros``).
"""

import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from siniestros.config import SEMILLA

REGION_ARICA = "Arica y Parinacota"
ANIO_INICIO = 2020
ANIO_FIN = 2024
ANIOS_COVID = [2020, 2021]
EDAD_NO_INFORMADA = 999
MEDIANA_EDAD_ARICA = 37.0  # mediana del entrenamiento de Arica (notebook 03)
PROPORCION_PRUEBA = 0.20
LLAVE = ["anio", "id_siniestro"]

COLUMNAS_SINIESTROS = {
    "ID": "id_siniestro",
    "AÑO": "anio",
    "FECHA": "fecha_ms",
    "Dia_semana": "dia_semana",
    "Hora_aprox": "hora",
    "REGION": "region",
    "COMUNA": "comuna",
    "ZONA": "zona",
    "TIPO__CONA": "tipo_siniestro",
    "TIPO_SINIE": "tipo_detalle",
    "CAUSA_NUEV": "causa",
    "CAUSA_SINI": "causa_detalle",
    "UBICACION": "ubicacion_cruda",
    "Ruta": "ruta",
    "Bicicleta": "bicicleta",
    "Motociclet": "motocicleta",
    "Latitud": "lat",
    "longitud": "lon",
    "lat": "lat_geometria",
    "lon": "lon_geometria",
    # Solo para calcular ``grave``; no quedan en la base.
    "FALLECIDOS": "fallecidos",
    "GRAVES": "graves",
}

TIPOS_SINIESTROS = {
    "ID": "int64",
    "AÑO": "int64",
    "FECHA": "int64",
    "Hora_aprox": "int64",
    "Bicicleta": "int64",
    "Motociclet": "int64",
    "FALLECIDOS": "int64",
    "GRAVES": "int64",
    "Latitud": "float64",
    "longitud": "float64",
    "lat": "float64",
    "lon": "float64",
}

COLUMNAS_PERSONAS = [
    "Año",
    "Idaccidente",
    "ObjectId",
    "Calidad",
    "Sexo",
    "Edad",
    "Categoria_CONASET",
    "Servicio",
]

TIPOS_PERSONAS = {
    "Año": "int64",
    "Idaccidente": "int64",
    "ObjectId": "int64",
    "Edad": "float64",
}

# Vocabulario de Arica: categorías con al menos 1 % del entrenamiento de Arica
# (notebook 03). El resto pasa a la etiqueta "otra" de cada variable.
TIPOS_FRECUENTES = {"ATROPELLO", "CHOQUE", "COLISION", "VOLCADURA"}
OTRO_TIPO = "OTRO TIPO"
CAUSAS_FRECUENTES = {
    "ALCOHOL EN CONDUCTOR",
    "CAUSAS NO DETERMINADAS",
    "DESOBEDIENCIA A SEÑALIZACION",
    "DISTRACCION DEL CONDUCTOR",
    "FALLAS MECANICAS",
    "IMPRUDENCIA DEL CONDUCTOR",
    "IMPRUDENCIA DEL PEATON",
    "VELOCIDAD IMPRUDENTE",
}
OTRAS_CAUSAS = "OTRAS CAUSAS"
UBICACIONES_FRECUENTES = {
    "CRUCE CON SEMAFORO FUNCIONANDO",
    "CRUCE CON SENAL CEDA EL PASO",
    "CRUCE CON SENAL PARE",
    "CRUCE SIN SENALIZACION",
    "OTROS NO CONSIDERADOS",
    "ROTONDA",
    "TRAMO DE VIA CURVA HORIZONTAL",
    "TRAMO DE VIA RECTA",
}
OTRA_UBICACION = "OTRA"

VEHICULOS_PESADOS = {"Camión", "Bus/Taxibus", "Minibus"}
VEHICULOS_BUS = {"Bus/Taxibus", "Minibus"}
VEHICULOS_MOTO = {"Motocicleta"}
VEHICULOS_BICI = {"Bicicleta"}
VEHICULOS_VULNERABLES = {"Motocicleta", "Bicicleta", "Patín motorizado", "Triciclo"}

FAMILIAS_VEHICULO = {
    "Automóvil": "liviano",
    "Camioneta": "liviano",
    "Jeep": "liviano",
    "Furgón": "liviano",
    "Camión": "pesado",
    "Bus/Taxibus": "pesado",
    "Minibus": "pesado",
    "Motocicleta": "dos_ruedas",
    "Bicicleta": "dos_ruedas",
    "Patín motorizado": "dos_ruedas",
    "Triciclo": "dos_ruedas",
    "Dado a la fuga": "fuga_u_otro",
    "Otros": "fuga_u_otro",
}

# Servicio del vehículo de cada conductor, agrupado.
GRUPOS_SERVICIO = {
    "PARTICULAR": "particular",
    "TAXI BASICO": "publico",
    "TAXI COLEC. URBANO": "publico",
    "TAXI COLEC. RURAL": "publico",
    "LOC. COLEC. URBANA": "publico",
    "LOC. COLEC. URBANO": "publico",
    "LOC. COLEC. RURAL": "publico",
    "SERV.INTERURBANO": "publico",
    "SERV.INTERNACIONAL": "publico",
    "TRANSP. ESCOLAR": "publico",
    "RED MOVILIDAD (R.M.)": "publico",
    "TRANSPORTE PRIVADO": "publico",
    "CARGA NORMAL": "carga",
    "CARGA PELIGROSA": "carga",
    "CARABINEROS": "emergencia_fiscal",
    "FISCAL": "emergencia_fiscal",
    "SALUD": "emergencia_fiscal",
    "BOMBEROS": "emergencia_fiscal",
    "DADO A LA FUGA": "fuga",
}
SERVICIO_SIN_DATO = "otro_o_sin_dato"  # OTROS SIN ESPEC, LEY EAT y nulos
# Cuando hay varios conductores, el siniestro toma el servicio más alto de
# esta lista (por ejemplo, un auto particular contra un camión es "carga").
PRIORIDAD_SERVICIO = [
    "carga",
    "publico",
    "emergencia_fiscal",
    "particular",
    "fuga",
    SERVICIO_SIN_DATO,
]

COLUMNAS_SALIDA = [
    "id_siniestro",
    "anio",
    "fecha",
    "region",
    "comuna",
    "grave",
    "lat",
    "lon",
    "lat_geometria",
    "lon_geometria",
    # base
    "hora",
    "mes",
    "dia_semana",
    "zona",
    "en_ruta",
    "periodo_covid",
    # parte
    "tipo_grupo",
    "causa_grupo",
    "ubicacion_grupo",
    "bicicleta",
    "motocicleta",
    # conductor
    "con_conductor",
    "sexo_conductor",
    "edad_conductor",
    "edad_desconocida",
    "vehiculo_grupo",
    "simetria_vehicular",
    # extra: detalle del parte
    "tipo_detalle",
    "causa_detalle",
    "ubicacion_detalle",
    # extra: composición de los conductores
    "n_vehiculos",
    "hay_pesado",
    "hay_bus",
    "hay_moto",
    "hay_bici",
    "servicio_grupo",
    "edad_conductor_min",
    "edad_conductor_max",
    "n_conductores_hombres",
    "asimetria_masa",
    "categoria_detalle",
]


def _leer_siniestros(ruta_siniestros: Path) -> pd.DataFrame:
    """Lee los siniestros 2020-2024 con las columnas que se usan."""
    siniestros = pd.read_csv(
        ruta_siniestros,
        encoding="utf-8-sig",
        usecols=list(COLUMNAS_SINIESTROS),
        dtype=TIPOS_SINIESTROS,
    )
    siniestros = siniestros.rename(columns=COLUMNAS_SINIESTROS)
    en_periodo = siniestros["anio"].between(ANIO_INICIO, ANIO_FIN)
    siniestros = siniestros[en_periodo].reset_index(drop=True)
    if siniestros.duplicated(LLAVE).any():
        raise ValueError("hay siniestros repetidos por AÑO + ID")
    return siniestros


def _leer_personas(ruta_personas: Path) -> pd.DataFrame:
    """Lee las columnas de personas que se necesitan para los conductores."""
    return pd.read_csv(
        ruta_personas,
        encoding="utf-8-sig",
        usecols=COLUMNAS_PERSONAS,
        dtype=TIPOS_PERSONAS,
    )


def _normalizar_ubicacion(ubicacion: pd.Series) -> pd.Series:
    """Misma limpieza que el notebook 01: primer tramo, sin Ñ y sin vacíos."""
    limpia = ubicacion.fillna("").str.split(";").str[0]
    limpia = limpia.str.replace("Ñ", "N").str.strip()
    return limpia.replace("", "SIN DATO")


def _agrupar(serie: pd.Series, frecuentes: set[str], otra: str) -> pd.Series:
    """Deja las categorías del vocabulario de Arica y junta el resto en ``otra``."""
    return serie.where(serie.isin(frecuentes), otra)


def resumir_conductores(personas: pd.DataFrame) -> pd.DataFrame:
    """Resume, por siniestro, las variables que salen de los conductores.

    ``personas`` trae las columnas crudas de ``COLUMNAS_PERSONAS``. Solo se
    usan las filas con ``Calidad == "CONDUCTOR"``: pasajeros y peatones no
    entran en ningún conteo. El conductor principal es el primero por
    ``ObjectId``, como en el notebook 01. Los siniestros sin conductor no
    aparecen en el resultado. ``asimetria_masa`` y ``categoria_detalle``
    (tarea 3) resumen los vehículos de todos los conductores.
    """
    es_conductor = personas["Calidad"] == "CONDUCTOR"
    conductores = personas[es_conductor].rename(
        columns={"Año": "anio", "Idaccidente": "id_siniestro"}
    )
    conductores = conductores.sort_values(LLAVE + ["ObjectId"])
    categoria = conductores["Categoria_CONASET"]
    desconocidas = set(categoria.dropna()) - set(FAMILIAS_VEHICULO)
    if desconocidas or categoria.isna().any():
        raise ValueError(f"vehículos de conductor sin familia: {desconocidas}")

    edad = conductores["Edad"].where(conductores["Edad"] != EDAD_NO_INFORMADA)
    servicio = conductores["Servicio"].map(GRUPOS_SERVICIO)
    conductores = conductores.assign(
        edad=edad,
        es_pesado=categoria.isin(VEHICULOS_PESADOS),
        es_bus=categoria.isin(VEHICULOS_BUS),
        es_moto=categoria.isin(VEHICULOS_MOTO),
        es_bici=categoria.isin(VEHICULOS_BICI),
        es_vulnerable=categoria.isin(VEHICULOS_VULNERABLES),
        es_hombre=conductores["Sexo"] == "MASCULINO",
        servicio=servicio.fillna(SERVICIO_SIN_DATO),
    )

    rango_servicio = conductores["servicio"].map(
        {servicio: rango for rango, servicio in enumerate(PRIORIDAD_SERVICIO)}
    )
    conductores = conductores.assign(rango_servicio=rango_servicio)

    resumen = conductores.groupby(LLAVE, sort=True).agg(
        n_vehiculos=("ObjectId", "size"),
        hay_pesado=("es_pesado", "any"),
        hay_bus=("es_bus", "any"),
        hay_moto=("es_moto", "any"),
        hay_bici=("es_bici", "any"),
        hay_vulnerable=("es_vulnerable", "any"),
        edad_conductor_min=("edad", "min"),
        edad_conductor_max=("edad", "max"),
        n_conductores_hombres=("es_hombre", "sum"),
        rango_servicio=("rango_servicio", "min"),
    )
    # Conductor principal: la primera fila por ObjectId, aunque su edad sea
    # nula (como drop_duplicates del notebook 01).
    principal = conductores.drop_duplicates(LLAVE, keep="first").set_index(LLAVE)
    resumen["sexo_conductor"] = principal["Sexo"]
    resumen["edad_conductor"] = principal["edad"]
    resumen["vehiculo_conductor"] = principal["Categoria_CONASET"]
    resumen["servicio_grupo"] = resumen["rango_servicio"].map(
        dict(enumerate(PRIORIDAD_SERVICIO))
    )
    resumen["simetria_vehicular"] = np.select(
        [
            resumen["n_vehiculos"] == 1,
            resumen["hay_vulnerable"],
            resumen["hay_pesado"],
        ],
        ["un_conductor", "multiple_con_vulnerable", "multiple_con_pesado"],
        default="multiple_livianos",
    )
    resumen["asimetria_masa"] = _asimetria_masa(conductores, resumen["n_vehiculos"])
    resumen["categoria_detalle"] = _categoria_detalle(conductores)
    indicadoras = ["hay_pesado", "hay_bus", "hay_moto", "hay_bici"]
    resumen[indicadoras] = resumen[indicadoras].astype(int)
    resumen["n_conductores_hombres"] = resumen["n_conductores_hombres"].astype(int)
    resumen["con_conductor"] = 1
    resumen = resumen.drop(columns=["hay_vulnerable", "rango_servicio"])
    return resumen.reset_index()


def _asimetria_masa(conductores: pd.DataFrame, n_vehiculos: pd.Series) -> pd.Series:
    """Clase de asimetría de masa entre los vehículos de los conductores.

    Usa la familia del vehículo de cada conductor (``FAMILIAS_VEHICULO``): un
    vehículo; moto o bici con pesado o bus; moto o bici con liviano; liviano
    con pesado o bus; solo livianos. El resto (solo pesados, solo dos ruedas o
    con un vehículo dado a la fuga u "otros" sin otra señal) queda en
    ``otra_combinacion``. Se evalúa en ese orden.
    """
    familia = conductores["Categoria_CONASET"].map(FAMILIAS_VEHICULO)
    presencia = pd.crosstab(
        [conductores["anio"], conductores["id_siniestro"]], familia
    ).reindex(columns=["liviano", "pesado", "dos_ruedas", "fuga_u_otro"], fill_value=0)
    presencia = presencia.reindex(n_vehiculos.index) > 0
    clase = np.select(
        [
            n_vehiculos.to_numpy() == 1,
            presencia["dos_ruedas"] & presencia["pesado"],
            presencia["dos_ruedas"] & presencia["liviano"],
            presencia["liviano"] & presencia["pesado"],
            presencia["liviano"]
            & ~presencia["pesado"]
            & ~presencia["dos_ruedas"]
            & ~presencia["fuga_u_otro"],
        ],
        [
            "un_vehiculo",
            "dos_ruedas_con_pesado",
            "dos_ruedas_con_liviano",
            "liviano_con_pesado",
            "solo_livianos",
        ],
        default="otra_combinacion",
    )
    return pd.Series(clase, index=n_vehiculos.index)


def _sin_tildes(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def _categoria_detalle(conductores: pd.DataFrame) -> pd.Series:
    """Categorías CONASET distintas de los conductores, ordenadas y unidas.

    Por ejemplo ``AUTOMOVIL+CAMION``. Van en mayúsculas y sin tildes. Las
    combinaciones raras se agrupan después, dentro de cada pliegue.
    """
    categoria = conductores["Categoria_CONASET"].map(
        lambda nombre: _sin_tildes(nombre).upper()
    )
    agrupada = categoria.groupby([conductores["anio"], conductores["id_siniestro"]])
    return agrupada.agg(lambda valores: "+".join(sorted(set(valores))))


def construir_base_nacional(ruta_siniestros: Path, ruta_personas: Path) -> pd.DataFrame:
    """Una fila por siniestro 2020-2024 del país con las variables de Arica.

    Devuelve identificadores (``id_siniestro``, ``anio``, ``fecha``,
    ``region``, ``comuna``), el objetivo ``grave``, los dos pares de
    coordenadas (``lat``/``lon`` desde ``Latitud``/``longitud``, el par que
    usa Arica, y ``lat_geometria``/``lon_geometria`` desde ``lat``/``lon``),
    las variables base, parte y conductor con los nombres y categorías de
    ``vista_clasificacion.csv``, y las variables extra (detalle del parte y
    composición de los conductores). El orden es ``COLUMNAS_SALIDA``.
    """
    siniestros = _leer_siniestros(ruta_siniestros)
    base = siniestros[LLAVE + ["region", "comuna", "zona", "dia_semana"]].copy()

    fecha = pd.to_datetime(siniestros["fecha_ms"], unit="ms")
    base["fecha"] = fecha.dt.strftime("%Y-%m-%d")
    base["mes"] = fecha.dt.month.astype("int64")
    base["hora"] = siniestros["hora"]
    base["periodo_covid"] = base["anio"].isin(ANIOS_COVID).astype(int)
    ruta = siniestros["ruta"].fillna("").str.strip()
    base["en_ruta"] = (ruta != "").astype(int)
    hay_victima_grave = (siniestros["fallecidos"] > 0) | (siniestros["graves"] > 0)
    base["grave"] = hay_victima_grave.astype(int)
    for columna in ["lat", "lon", "lat_geometria", "lon_geometria"]:
        base[columna] = siniestros[columna]

    base["tipo_detalle"] = siniestros["tipo_detalle"]
    base["causa_detalle"] = siniestros["causa_detalle"]
    base["ubicacion_detalle"] = _normalizar_ubicacion(siniestros["ubicacion_cruda"])
    base["tipo_grupo"] = _agrupar(
        siniestros["tipo_siniestro"], TIPOS_FRECUENTES, OTRO_TIPO
    )
    base["causa_grupo"] = _agrupar(siniestros["causa"], CAUSAS_FRECUENTES, OTRAS_CAUSAS)
    base["ubicacion_grupo"] = _agrupar(
        base["ubicacion_detalle"], UBICACIONES_FRECUENTES, OTRA_UBICACION
    )
    base["bicicleta"] = siniestros["bicicleta"]
    base["motocicleta"] = siniestros["motocicleta"]

    conductores = resumir_conductores(_leer_personas(ruta_personas))
    base = base.merge(conductores, on=LLAVE, how="left", validate="one_to_one")

    sin_conductor = base["con_conductor"].isna()
    base["con_conductor"] = base["con_conductor"].fillna(0).astype(int)
    base["sexo_conductor"] = base["sexo_conductor"].fillna("desconocido")
    base["edad_desconocida"] = base["edad_conductor"].isna().astype(int)
    base["edad_conductor"] = base["edad_conductor"].fillna(MEDIANA_EDAD_ARICA)
    familia = base["vehiculo_conductor"].map(FAMILIAS_VEHICULO)
    base["vehiculo_grupo"] = familia.where(~sin_conductor, "sin_conductor")
    base.loc[sin_conductor, "simetria_vehicular"] = "sin_conductor"
    base.loc[sin_conductor, "servicio_grupo"] = "sin_conductor"
    base.loc[sin_conductor, "asimetria_masa"] = "sin_conductor"
    base.loc[sin_conductor, "categoria_detalle"] = "sin_conductor"
    conteos = [
        "n_vehiculos",
        "hay_pesado",
        "hay_bus",
        "hay_moto",
        "hay_bici",
        "n_conductores_hombres",
    ]
    base[conteos] = base[conteos].fillna(0).astype(int)
    return base[COLUMNAS_SALIDA]


def asignar_particion(base: pd.DataFrame, particion_arica: pd.Series) -> pd.Series:
    """Partición ``entrenamiento``/``prueba`` para toda la base nacional.

    ``particion_arica`` va indexada por ``id_siniestro`` (la columna
    ``particion`` de ``vista_clasificacion.csv``). Arica conserva ese valor.
    El resto del país se parte 80/20 estratificado por año × grave, con la
    semilla del proyecto. Devuelve una serie alineada con ``base``.
    """
    es_arica = base["region"] == REGION_ARICA
    ids_arica = base.loc[es_arica, "id_siniestro"]
    if set(ids_arica) != set(particion_arica.index):
        raise ValueError("los ids de Arica no coinciden con particion_arica")
    valores_validos = {"entrenamiento", "prueba"}
    if not set(particion_arica) <= valores_validos:
        raise ValueError(f"particion_arica solo admite {valores_validos}")

    particion = pd.Series(pd.NA, index=base.index, name="particion", dtype=object)
    particion[es_arica] = ids_arica.map(particion_arica).to_numpy()

    resto = base[~es_arica]
    estrato = resto["anio"].astype(str) + "_" + resto["grave"].astype(str)
    indices_entrenamiento, indices_prueba = train_test_split(
        resto.index,
        test_size=PROPORCION_PRUEBA,
        stratify=estrato,
        random_state=SEMILLA,
    )
    particion[indices_entrenamiento] = "entrenamiento"
    particion[indices_prueba] = "prueba"
    return particion


# Rango de Chile, incluidas Isla de Pascua (-109,4) y el archipiélago de Juan
# Fernández (-80,8).
RANGO_LAT = (-56.0, -17.4)
RANGO_LON = (-109.5, -66.0)
MARGEN_REGIONAL_GRADOS = 1.0
DISCREPANCIA_GRADOS = 0.001  # unos 100 m
PARES_COORDENADAS = {
    "Latitud/longitud": ("lat", "lon"),
    "lat/lon": ("lat_geometria", "lon_geometria"),
}


def _marcas_par(base: pd.DataFrame, columna_lat: str, columna_lon: str) -> dict:
    """Marca nulos, fuera de Chile y atípicos respecto de la propia región."""
    lat = base[columna_lat]
    lon = base[columna_lon]
    nulo = lat.isna() | lon.isna()
    fuera_chile = ~nulo & ~(lat.between(*RANGO_LAT) & lon.between(*RANGO_LON))
    # Caja regional: percentiles 1 y 99 de la región, más un grado de margen.
    region = base["region"]
    lat_bajo = lat.groupby(region).transform("quantile", 0.01)
    lat_alto = lat.groupby(region).transform("quantile", 0.99)
    lon_bajo = lon.groupby(region).transform("quantile", 0.01)
    lon_alto = lon.groupby(region).transform("quantile", 0.99)
    margen = MARGEN_REGIONAL_GRADOS
    dentro_caja = lat.between(lat_bajo - margen, lat_alto + margen) & lon.between(
        lon_bajo - margen, lon_alto + margen
    )
    atipico_region = ~nulo & ~fuera_chile & ~dentro_caja
    return {
        "nulos": nulo,
        "fuera_chile": fuera_chile,
        "atipicos_region": atipico_region,
    }


def auditar_coordenadas(base: pd.DataFrame) -> pd.DataFrame:
    """Calidad de los dos pares de coordenadas por año y región.

    Para cada par (``Latitud/longitud`` y ``lat/lon``) cuenta los nulos, los
    puntos fuera del rango de Chile y los atípicos respecto de la caja de su
    región (percentiles 1-99 más un grado). También cuenta los siniestros
    donde los dos pares difieren en más de unos 100 m. El par elegido, el de
    menos nulos más puntos fuera de Chile (con empate gana ``Latitud/longitud``,
    el que usa Arica), queda en ``auditoria.attrs["par_elegido"]``.
    """
    marcas = pd.DataFrame(
        {"anio": base["anio"], "region": base["region"], "n": 1}, index=base.index
    )
    invalidos = {}
    for nombre, (columna_lat, columna_lon) in PARES_COORDENADAS.items():
        for marca, valores in _marcas_par(base, columna_lat, columna_lon).items():
            marcas[f"{marca}_{nombre}"] = valores.astype(int)
        invalidos[nombre] = int(
            marcas[f"nulos_{nombre}"].sum() + marcas[f"fuera_chile_{nombre}"].sum()
        )
    diferencia_lat = (base["lat"] - base["lat_geometria"]).abs()
    diferencia_lon = (base["lon"] - base["lon_geometria"]).abs()
    discrepan = (diferencia_lat > DISCREPANCIA_GRADOS) | (
        diferencia_lon > DISCREPANCIA_GRADOS
    )
    marcas["pares_discrepan"] = discrepan.astype(int)

    auditoria = marcas.groupby(["anio", "region"], as_index=False).sum()
    menos_invalidos = min(invalidos.values())
    par_elegido = next(
        nombre for nombre, total in invalidos.items() if total == menos_invalidos
    )
    auditoria.attrs["par_elegido"] = par_elegido
    auditoria.attrs["invalidos_por_par"] = invalidos
    return auditoria
