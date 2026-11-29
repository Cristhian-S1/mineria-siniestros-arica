#!/usr/bin/env python3
"""
Descarga los siniestros de tránsito de Arica y Parinacota (2020-2025)
desde la capa pública de CONASET en ArcGIS REST y los guarda en CSV.

Uso:
    python descargar_siniestros_arica.py
    python descargar_siniestros_arica.py --out datos/siniestros_arica.csv
    python descargar_siniestros_arica.py --region "Arica y Parinacota"
    python descargar_siniestros_arica.py --nacional --out siniestros_nacional_2020_2025.csv
    python descargar_siniestros.py --personas --out datos/crudos/personas_vehiculos_arica.csv

Con `--personas` descarga, en vez de los siniestros, la base de personas y
vehículos (`Base_de_persona_vehiculo_4`, 1 fila = 1 persona/vehículo) de la
misma región (o de todo el país con `--nacional`).

No requiere dependencias externas: usa solo la biblioteca estándar de Python.
El servicio entrega como máximo 2.000 registros por consulta, por eso el
script pagina con `resultOffset` hasta descargar todos.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = (
    "https://services3.arcgis.com/vaJl1B5HEzZj7154/arcgis/rest/services/"
    "{servicio}/FeatureServer/0/query"
)
SERVICIO_SINIESTROS = "Base_SINIESTROS_2020_2025"
SERVICIO_PERSONAS = "Base_de_persona_vehiculo_4"
PAGE_SIZE = 2000
MAX_REINTENTOS = 4
TIMEOUT = 60


def consultar(params: dict, servicio: str = SERVICIO_SINIESTROS, intento: int = 1) -> dict:
    """Hace una consulta a ArcGIS REST con reintentos y backoff exponencial."""
    url = BASE.format(servicio=servicio) + "?" + urlencode(params)
    req = Request(url, headers={"User-Agent": "descarga-siniestros-arica/1.0"})
    try:
        with urlopen(req, timeout=TIMEOUT) as respuesta:
            data = json.loads(respuesta.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        if intento >= MAX_REINTENTOS:
            raise RuntimeError(
                f"Falló la consulta tras {MAX_REINTENTOS} intentos: {exc}"
            ) from exc
        espera = 2 ** intento
        print(f"  Reintentando en {espera}s ({exc})...", file=sys.stderr)
        time.sleep(espera)
        return consultar(params, servicio, intento + 1)

    if "error" in data:
        raise RuntimeError(f"Error de ArcGIS: {data['error']}")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Descarga los siniestros de Arica y Parinacota desde CONASET."
    )
    parser.add_argument(
        "--region",
        default="Arica y Parinacota",
        help="Región a descargar (por defecto: Arica y Parinacota).",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Ruta del CSV de salida (por defecto, siniestros_arica_2020_2025.csv "
        "o personas_vehiculos_arica.csv con --personas).",
    )
    parser.add_argument(
        "--personas",
        action="store_true",
        help="Descarga la base de personas y vehículos en vez de los siniestros.",
    )
    parser.add_argument(
        "--page-size",
        type=int,
        default=PAGE_SIZE,
        help=f"Registros por página (máximo del servicio: {PAGE_SIZE}).",
    )
    parser.add_argument(
        "--nacional",
        action="store_true",
        help="Descarga todas las regiones (ignora --region).",
    )
    parser.add_argument(
        "--sin-geometria",
        action="store_true",
        help="No incluye las columnas lon/lat.",
    )
    args = parser.parse_args()

    if args.page_size > PAGE_SIZE:
        parser.error(f"--page-size no puede ser mayor que {PAGE_SIZE}")

    # Las dos capas nombran distinto el campo de región, el de orden y el del año.
    if args.personas:
        servicio, campo_region, campo_orden, campo_anio = SERVICIO_PERSONAS, "Region", "ObjectId", "Año"
        salida_por_defecto, sin_geometria = "personas_vehiculos_arica.csv", True  # la capa no tiene coordenadas
    else:
        servicio, campo_region, campo_orden, campo_anio = SERVICIO_SINIESTROS, "REGION", "FID", "AÑO"
        salida_por_defecto, sin_geometria = "siniestros_arica_2020_2025.csv", args.sin_geometria
    if args.nacional and args.out is None:
        salida_por_defecto = salida_por_defecto.replace("arica", "nacional")

    where = "1=1" if args.nacional else f"{campo_region} = '{args.region}'"
    params = {
        "where": where,
        "outFields": "*",
        "returnGeometry": "false" if sin_geometria else "true",
        "f": "geojson",
        "resultRecordCount": args.page_size,
        "orderByFields": f"{campo_orden} ASC",
    }

    filas: list[dict] = []
    offset = 0

    print(f"Filtro: {where}")
    print(f"Servicio: {BASE.format(servicio=servicio)}\n")

    while True:
        params["resultOffset"] = offset
        print(
            f"Descargando desde el registro {offset:,}...",
            flush=True,
        )
        data = consultar(params, servicio)
        features = data.get("features", [])

        if not features:
            break

        for feature in features:
            fila = dict(feature.get("properties") or {})
            geometry = feature.get("geometry") or {}
            coordinates = geometry.get("coordinates")
            if coordinates and len(coordinates) >= 2:
                fila["lon"], fila["lat"] = coordinates[0], coordinates[1]
            filas.append(fila)

        # Se sigue hasta recibir una página vacía: algunas capas (p. ej. personas)
        # devuelven menos registros por página que los pedidos (tope de 1.000).
        offset += len(features)

    if not filas:
        raise SystemExit(
            "No se descargó ningún registro. Revisa el nombre de la región, "
            "la conexión o el estado del servicio."
        )

    # Columnas en orden de aparición, sin duplicados.
    columnas: list[str] = []
    for fila in filas:
        for clave in fila:
            if clave not in columnas:
                columnas.append(clave)

    salida = Path(args.out or salida_por_defecto).expanduser()
    salida.parent.mkdir(parents=True, exist_ok=True)
    with salida.open("w", encoding="utf-8-sig", newline="") as archivo:
        writer = csv.DictWriter(archivo, fieldnames=columnas, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(filas)

    print(f"\nListo: {len(filas):,} registros, {len(columnas)} columnas.")
    print(f"Archivo: {salida.resolve()}")

    # Resumen rápido de gravedad, útil para verificar la descarga (solo siniestros).
    def conteo(predicado) -> int:
        return sum(1 for fila in filas if predicado(fila))

    if not args.personas:
        fallecidos = conteo(lambda f: (f.get("FALLECIDOS") or 0) > 0)
        graves = conteo(lambda f: (f.get("GRAVES") or 0) > 0)
        graves_union = conteo(
            lambda f: (f.get("FALLECIDOS") or 0) > 0 or (f.get("GRAVES") or 0) > 0
        )
        print("\nResumen de gravedad:")
        print(f"  Con fallecidos:       {fallecidos:,}")
        print(f"  Con lesionados graves:{graves:>7,}")
        print(f"  Graves (unión):       {graves_union:,}")
    else:
        accidentes = len({(f.get("Año"), f.get("Idaccidente")) for f in filas})
        print(f"\nAccidentes distintos (Año + Idaccidente): {accidentes:,}")

    anios = Counter(str(fila.get(campo_anio, "sin año")) for fila in filas)
    print("\nRegistros por año:")
    for anio in sorted(anios):
        print(f"  {anio}: {anios[anio]:,}")


if __name__ == "__main__":
    main()
