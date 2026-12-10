#!/usr/bin/env python3
"""
Descarga de OpenStreetMap (Overpass API) la red vial y los puntos de interés de la
región de Arica y Parinacota, y guarda un snapshot con fecha para poder reproducir.

Qué descarga (todo limitado al área administrativa de la región, así no entran vías
de Perú ni de Bolivia, como pasaría con un rectángulo):
    - vias: todos los `way[highway]`, con su geometría (`out geom;`)
    - pois: `amenity` in (school, college, university, hospital, clinic), como nodos
            o ways, con un punto central (`out center;`)

Salida: datos/crudos/osm_arica_AAAA-MM-DD.json.gz con las claves
    {"meta": {...}, "vias": [...elementos...], "pois": [...elementos...]}

Uso (desde la carpeta proyecto/):
    python scripts/descargar_osm.py
    python scripts/descargar_osm.py --endpoint https://overpass.kumi.systems/api/interpreter

Solo usa la biblioteca estándar. Si un servidor responde 429/502/503/504 o no
contesta, espera (backoff exponencial) y reintenta; después prueba el siguiente
servidor de la lista.

Datos © OpenStreetMap contributors (licencia ODbL).
"""

from __future__ import annotations

import argparse
import gzip
import json
import sys
import time
from datetime import date
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
USER_AGENT = "proyecto-mineria-datos/1.0"
CODIGOS_REINTENTABLES = {429, 502, 503, 504}

# Dos formas de delimitar la región; la segunda solo se usa si la primera no devuelve nada.
AREAS = [
    'area["ISO3166-2"="CL-AP"]->.r;',
    'rel[boundary=administrative][admin_level=4][name~"Arica"];map_to_area->.r;',
]
CONSULTAS = {
    "vias": '[out:json][timeout:300];{area}way[highway](area.r);out geom;',
    "pois": (
        '[out:json][timeout:300];{area}'
        'nwr[amenity~"^(school|college|university|hospital|clinic)$"](area.r);'
        "out center;"
    ),
}


def pedir(endpoint: str, consulta: str, timeout: int) -> dict:
    """Una sola petición POST a Overpass; devuelve el JSON o lanza la excepción."""
    cuerpo = urlencode({"data": consulta}).encode("utf-8")
    req = Request(endpoint, data=cuerpo, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def consultar(consulta: str, endpoints: list[str], reintentos: int, espera: int) -> tuple[dict, str]:
    """Prueba cada servidor con backoff exponencial. Devuelve (json, endpoint usado)."""
    ultimo_error = None
    for endpoint in endpoints:
        for intento in range(1, reintentos + 1):
            try:
                return pedir(endpoint, consulta, timeout=400), endpoint
            except HTTPError as exc:
                ultimo_error = f"HTTP {exc.code}"
                if exc.code not in CODIGOS_REINTENTABLES:
                    break  # error definitivo (p. ej. consulta mal formada): siguiente servidor
            except (URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                ultimo_error = str(exc)
            pausa = espera * 2 ** (intento - 1)
            print(f"  {endpoint} -> {ultimo_error}; reintento {intento}/{reintentos} en {pausa}s",
                  file=sys.stderr, flush=True)
            time.sleep(pausa)
    raise SystemExit(f"No se pudo consultar Overpass. Último error: {ultimo_error}")


def descargar(nombre: str, endpoints: list[str], reintentos: int, espera: int) -> tuple[dict, str, int]:
    """Descarga una capa probando cada definición de área hasta obtener elementos."""
    for i, area in enumerate(AREAS):
        consulta = CONSULTAS[nombre].format(area=area)
        print(f"[{nombre}] definición de área {i + 1}/{len(AREAS)}", flush=True)
        datos, endpoint = consultar(consulta, endpoints, reintentos, espera)
        if datos.get("elements"):
            return datos, endpoint, i
        print(f"[{nombre}] sin elementos con esta área; probando la siguiente", file=sys.stderr)
    raise SystemExit(f"La capa '{nombre}' llegó vacía con todas las definiciones de área.")


def main() -> None:
    raiz = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Descarga red vial y POIs de OSM para Arica y Parinacota.")
    parser.add_argument("--out-dir", default=str(raiz / "datos" / "crudos"), help="Carpeta de salida.")
    parser.add_argument("--endpoint", help="Servidor Overpass a usar primero (por defecto, una lista).")
    parser.add_argument("--reintentos", type=int, default=4, help="Reintentos por servidor.")
    parser.add_argument("--espera", type=int, default=20, help="Segundos del primer backoff.")
    args = parser.parse_args()

    endpoints = ([args.endpoint] if args.endpoint else []) + [e for e in ENDPOINTS if e != args.endpoint]
    capas, usados, areas, base = {}, set(), set(), set()
    for nombre in CONSULTAS:
        datos, endpoint, i_area = descargar(nombre, endpoints, args.reintentos, args.espera)
        capas[nombre] = datos["elements"]
        usados.add(endpoint)
        areas.add(i_area)
        base.add(datos.get("osm3s", {}).get("timestamp_osm_base", ""))
        print(f"[{nombre}] {len(capas[nombre]):,} elementos desde {endpoint}", flush=True)

    hoy = date.today().isoformat()
    meta = {
        "fecha_descarga": hoy,
        "osm_base_timestamp": sorted(base),
        "endpoints": sorted(usados),
        "area_consultada": [AREAS[i] for i in sorted(areas)],
        "consultas": CONSULTAS,
        "licencia": "© OpenStreetMap contributors (ODbL)",
    }
    salida = Path(args.out_dir) / f"osm_arica_{hoy}.json.gz"
    salida.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(salida, "wt", encoding="utf-8") as f:
        json.dump({"meta": meta, **capas}, f, ensure_ascii=False)

    print(f"\nListo: {salida} ({salida.stat().st_size / 1e6:.1f} MB)")
    print(f"Vías (ways con highway): {len(capas['vias']):,}")
    print(f"POIs (colegios, universidades y centros de salud): {len(capas['pois']):,}")


if __name__ == "__main__":
    main()
