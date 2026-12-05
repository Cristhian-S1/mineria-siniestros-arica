"""Genera ``app/datos_app/``: los únicos datos que lee la aplicación Streamlit.

La aplicación se publica en GitHub y en Streamlit Community Cloud, donde no
están ``datos/procesados/`` (ignorado por git) ni el modelo entrenado. Este
script copia y agrega solo lo necesario, con estas reglas de privacidad:

- ningún CSV lleva ``lat``, ``lon``, ``x_utm_m``, ``y_utm_m`` ni
  ``id_siniestro``;
- los mapas se publican en hexágonos de 250 m con 2 o más siniestros
  (``siniestros.privacidad.hexagonos``) y solo con el centro de la celda;
- el porcentaje de graves de un hexágono queda vacío si tiene menos de 10
  siniestros;
- ninguna tabla publica graves, porcentajes, intervalos, soporte, confianza
  ni lift de un grupo con n < 10 (``privacidad.violaciones``); el script se
  detiene si alguna lo hace;
- las tablas ``nacional/`` son copias de ``experimentacion/resultados/e05_*``;
  el mapa de hexágonos de Arica no lleva ni el % ni los graves de cada
  hexágono;
- la carpeta completa no pasa de 50 MB y no incluye ``modelo_final.joblib``.

Uso, desde ``proyecto/``:
    uv run --no-project --python 3.12 --with-requirements requirements.txt \
        python scripts/exportar_app.py
"""

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from siniestros import config, privacidad  # noqa: E402

DATOS_APP = RAIZ_PROYECTO / "app" / "datos_app"
CODIFICACION = "utf-8-sig"

LADO_HEX_M = 250
MINIMO_HEX = 2
MINIMO_PCT_HEX = 10
LIMITE_BYTES = 50 * 1024 * 1024
PUNTOS_MAXIMOS_CURVA = 300

COLUMNAS_PROHIBIDAS = {"lat", "lon", "x_utm_m", "y_utm_m", "id_siniestro"}

# Columnas por siniestro que se publican para la página de exploración.
# No hay fecha exacta, coordenadas ni identificadores.
COLUMNAS_SINIESTROS = [
    "anio",
    "mes",
    "dia_semana",
    "hora",
    "comuna",
    "zona",
    "en_ruta",
    "tipo",
    "tipo_siniestro",
    "causa",
    "ubicacion",
    "bicicleta",
    "motocicleta",
    "grave",
    "sexo_conductor",
    "edad_conductor",
    "vehiculo_conductor",
    "simetria_vehicular",
    "clase_via",
    "surface",
    "maxspeed",
    "lanes",
    "lit",
    "oneway",
]

# Resultados que se copian tal cual: (carpeta de resultados, archivo).
COPIAS = [
    ("clasificacion", "metricas_cv.csv"),
    ("clasificacion", "metricas_prueba.csv"),
    ("clasificacion", "metricas_temporal_2024.csv"),
    ("clasificacion", "importancia_permutacion.csv"),
    ("clasificacion", "coeficientes_logistica.csv"),
    ("clasificacion", "errores_prueba.csv"),
    ("clasificacion", "umbral.json"),
    ("clustering", "seleccion_k.csv"),
    ("clustering", "perfiles_kmeans.csv"),
    ("clustering", "estabilidad.csv"),
    ("reglas", "reglas_finales.csv"),
    ("reglas", "reglas_candidatas.csv"),
    ("reglas", "reglas_por_anio.csv"),
    ("reglas", "conteo_filtros.csv"),
    ("contexto", "comparacion_nacional.csv"),
    ("contexto", "pruebas_arica.csv"),
]

# Tablas de la experimentación (Arica frente al país) para las páginas 6 y 7.
ORIGEN_NACIONAL = RAIZ_PROYECTO / "experimentacion" / "resultados"
COPIAS_NACIONAL = [
    "e05_tipo_grupo.csv",
    "e05_tipo_detalle.csv",
    "e05_zona.csv",
    "e05_franja.csv",
    "e05_hora_dia.csv",
    "e05_region.csv",
    "e05_descomposicion.csv",
]
HEXAGONOS_GI = "e05_hexagonos_arica.csv"
RENOMBRE_GI = {
    "es_caliente_tasa": "vecindario_caliente_gi",
    "es_caliente_conteo": "vecindario_caliente_conteo_gi",
    "es_frio_tasa": "vecindario_frio_gi",
}
COLUMNAS_HEXAGONOS_GI = [
    "hex_id",
    "lat_centro",
    "lon_centro",
    "n",
    "etiqueta",
    *RENOMBRE_GI.values(),
]


def leer_csv(ruta: Path) -> pd.DataFrame:
    return pd.read_csv(ruta, encoding=CODIFICACION, low_memory=False)


def escribir_csv(tabla: pd.DataFrame, ruta: Path) -> None:
    prohibidas = set(tabla.columns) & COLUMNAS_PROHIBIDAS
    if prohibidas:
        raise ValueError(f"{ruta.name} lleva columnas prohibidas: {prohibidas}")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(ruta, index=False, encoding=CODIFICACION)


def limpiar_destino() -> None:
    """Borra la versión anterior de ``datos_app/`` para no dejar restos."""
    if DATOS_APP.exists():
        shutil.rmtree(DATOS_APP)
    DATOS_APP.mkdir(parents=True)


def exportar_siniestros() -> pd.DataFrame:
    """Tabla por siniestro sin coordenadas, fecha exacta ni identificador."""
    base = leer_csv(config.PROCESADOS / "base_integrada.csv")
    vista = leer_csv(config.PROCESADOS / "vista_clasificacion.csv")
    tipos = vista[["id_siniestro", "tipo_grupo"]].rename(
        columns={"tipo_grupo": "tipo"}
    )
    tabla = base.merge(tipos, on="id_siniestro", validate="one_to_one")
    tabla = tabla[COLUMNAS_SINIESTROS]
    # Se baraja con semilla fija para que el orden no delate el original.
    tabla = tabla.sample(frac=1.0, random_state=config.SEMILLA)
    tabla = tabla.reset_index(drop=True)
    escribir_csv(tabla, DATOS_APP / "exploracion" / "siniestros.csv")
    return tabla


def centros_a_grados(tabla_hex: pd.DataFrame) -> pd.DataFrame:
    """Pasa los centros de celda de UTM 19S (metros) a grados WGS84."""
    transformador = Transformer.from_crs(32719, 4326, always_xy=True)
    longitud, latitud = transformador.transform(
        tabla_hex["x_centro"].to_numpy(), tabla_hex["y_centro"].to_numpy()
    )
    resultado = tabla_hex.drop(columns=["x_centro", "y_centro"]).copy()
    resultado["lat_centro"] = np.round(latitud, 5)
    resultado["lon_centro"] = np.round(longitud, 5)
    return resultado


def hexagonos_periodo(puntos: pd.DataFrame) -> pd.DataFrame:
    """Hexágonos con 2 o más siniestros y su % de graves si n >= 10."""
    todos = privacidad.hexagonos(
        puntos["x_utm_m"].to_numpy(),
        puntos["y_utm_m"].to_numpy(),
        lado_m=LADO_HEX_M,
        minimo=MINIMO_HEX,
    )
    graves = puntos[puntos["grave"] == 1]
    conteo_graves = privacidad.hexagonos(
        graves["x_utm_m"].to_numpy(),
        graves["y_utm_m"].to_numpy(),
        lado_m=LADO_HEX_M,
        minimo=1,
    )[["hex_id", "n"]].rename(columns={"n": "graves"})
    tabla = todos.merge(conteo_graves, on="hex_id", how="left")
    tabla["graves"] = tabla["graves"].fillna(0)
    porcentaje = (100.0 * tabla["graves"] / tabla["n"]).round(1)
    tabla["pct_grave"] = porcentaje.where(tabla["n"] >= MINIMO_PCT_HEX)
    # El % solo se publica con n >= 10; la columna de graves no se publica.
    return tabla.drop(columns=["graves"])


def exportar_hexagonos_exploracion() -> pd.DataFrame:
    """Hexágonos de un solo período: todo 2020-2024.

    No se publican períodos parciales. Si hubiera varios que se solapan,
    restándolos se podrían reconstruir hexágonos con 1 siniestro.
    """
    base = leer_csv(config.PROCESADOS / "base_integrada.csv")
    vista = leer_csv(config.PROCESADOS / "vista_clustering.csv")
    puntos = base[["id_siniestro", "anio", "grave"]].merge(
        vista[["id_siniestro", "x_utm_m", "y_utm_m"]],
        on="id_siniestro",
        validate="one_to_one",
    )
    tabla = hexagonos_periodo(puntos)
    tabla.insert(0, "anio_hasta", int(puntos["anio"].max()))
    tabla.insert(0, "anio_desde", int(puntos["anio"].min()))
    resultado = centros_a_grados(tabla)
    resultado = resultado[
        [
            "anio_desde",
            "anio_hasta",
            "hex_id",
            "lat_centro",
            "lon_centro",
            "n",
            "pct_grave",
        ]
    ]
    escribir_csv(resultado, DATOS_APP / "exploracion" / "hexagonos.csv")
    return resultado


def exportar_zonas_densas() -> pd.DataFrame:
    """Hexágonos del clustering, con las reglas de privacidad reaplicadas."""
    tabla = leer_csv(config.RESULTADOS / "clustering" / "zonas_densas_hex.csv")
    tabla = tabla[tabla["n"] >= MINIMO_HEX].copy()
    tabla = privacidad.anular_si_n_chico(tabla, MINIMO_PCT_HEX)
    escribir_csv(tabla, DATOS_APP / "clustering" / "zonas_densas_hex.csv")
    return tabla


def adelgazar_curva(curva: pd.DataFrame) -> pd.DataFrame:
    """Deja hasta ``PUNTOS_MAXIMOS_CURVA`` puntos, con los extremos."""
    curva = curva.sort_values("recall", kind="stable").reset_index(drop=True)
    if len(curva) <= PUNTOS_MAXIMOS_CURVA:
        return curva
    posiciones = np.unique(
        np.linspace(0, len(curva) - 1, PUNTOS_MAXIMOS_CURVA).round().astype(int)
    )
    return curva.iloc[posiciones]


def exportar_curvas_pr() -> pd.DataFrame:
    """Curvas precisión-recall con menos puntos, para que el gráfico sea liviano."""
    curvas = leer_csv(config.RESULTADOS / "clasificacion" / "curvas_pr.csv")
    llaves = ["origen", "modelo", "tratamiento", "conjunto"]
    partes = [adelgazar_curva(grupo) for _, grupo in curvas.groupby(llaves)]
    resultado = pd.concat(partes, ignore_index=True)
    resultado[["precision", "recall", "umbral"]] = resultado[
        ["precision", "recall", "umbral"]
    ].round(5)
    escribir_csv(resultado, DATOS_APP / "clasificacion" / "curvas_pr.csv")
    return resultado


def exportar_nacional() -> None:
    """Copia las tablas ``e05_*`` de la experimentación a ``datos_app/nacional/``.

    El mapa de hexágonos sale sin el % ni los graves de cada hexágono (la app
    no los pinta) y con las clases Gi* renombradas: ``es_caliente_tasa`` era
    verdadero aunque la etiqueta dijera «sin diferencia clara».
    """
    carpeta = DATOS_APP / "nacional"
    for archivo in COPIAS_NACIONAL:
        escribir_csv(leer_csv(ORIGEN_NACIONAL / archivo), carpeta / archivo)
    hexagonos = leer_csv(ORIGEN_NACIONAL / HEXAGONOS_GI)
    hexagonos = hexagonos.rename(columns=RENOMBRE_GI)[COLUMNAS_HEXAGONOS_GI]
    escribir_csv(hexagonos, carpeta / HEXAGONOS_GI)


def copiar_resultados() -> None:
    for carpeta, archivo in COPIAS:
        origen = config.RESULTADOS / carpeta / archivo
        destino = DATOS_APP / carpeta / archivo
        if origen.suffix == ".json":
            contenido = json.loads(origen.read_text(encoding="utf-8"))
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(
                json.dumps(contenido, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        else:
            escribir_csv(leer_csv(origen), destino)


def verificar() -> int:
    """Comprueba las reglas de privacidad y el tamaño. Devuelve los bytes."""
    archivos = [a for a in DATOS_APP.rglob("*") if a.is_file()]
    for archivo in archivos:
        if archivo.suffix == ".joblib":
            raise ValueError(f"no se publica el modelo: {archivo}")
        if archivo.suffix != ".csv":
            continue
        tabla = leer_csv(archivo)
        prohibidas = set(tabla.columns) & COLUMNAS_PROHIBIDAS
        if prohibidas:
            raise ValueError(f"{archivo.name}: columnas {prohibidas}")
        if "hex_id" in tabla.columns:
            if (tabla["n"] < MINIMO_HEX).any():
                raise ValueError(f"{archivo.name}: hexágonos con n < 2")
            if "pct_grave" in tabla.columns:
                pocos = tabla["n"] < MINIMO_PCT_HEX
                if tabla.loc[pocos, "pct_grave"].notna().any():
                    raise ValueError(f"{archivo.name}: % de graves con n < 10")
        chicas = privacidad.violaciones(tabla, MINIMO_PCT_HEX)
        if chicas:
            raise ValueError(f"{archivo.name}: {chicas}")
    hexagonos = leer_csv(DATOS_APP / "exploracion" / "hexagonos.csv")
    periodos = hexagonos[["anio_desde", "anio_hasta"]].drop_duplicates()
    if len(periodos) != 1:
        raise ValueError("hexagonos.csv debe tener un solo período")
    total = sum(a.stat().st_size for a in archivos)
    if total > LIMITE_BYTES:
        raise ValueError(f"datos_app pesa {total} bytes (> 50 MB)")
    return total


def main() -> None:
    limpiar_destino()
    siniestros = exportar_siniestros()
    hexagonos = exportar_hexagonos_exploracion()
    zonas = exportar_zonas_densas()
    curvas = exportar_curvas_pr()
    copiar_resultados()
    exportar_nacional()
    total = verificar()

    print(f"Siniestros publicados: {len(siniestros)} filas")
    print(
        "Hexágonos de exploración 2020-2024 (único período): "
        f"{len(hexagonos)} celdas, {int(hexagonos['n'].sum())} siniestros"
    )
    print(f"Zonas densas del clustering: {len(zonas)} hexágonos")
    print(f"Puntos de curvas PR: {len(curvas)}")
    for archivo in sorted(DATOS_APP.rglob("*")):
        if archivo.is_file():
            relativo = archivo.relative_to(DATOS_APP).as_posix()
            print(f"  {relativo}: {archivo.stat().st_size / 1024:.1f} KB")
    print(f"Total: {total / 1024 / 1024:.2f} MB")


if __name__ == "__main__":
    main()
