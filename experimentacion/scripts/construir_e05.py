"""Construye ``experimentacion/notebooks/e05_nacional_y_ciudadania.ipynb``.

Uso, desde ``proyecto/``::

    uv run --no-project --python 3.12 --with-requirements experimentacion/requirements.txt python experimentacion/scripts/construir_e05.py

Después se ejecuta el notebook una sola vez con ``jupyter nbconvert --execute``.
El texto está en las constantes ``P00`` a ``P15`` y el código en ``C_*``. Toda
cifra de la prosa sale de una celda ejecutada del notebook.
"""

from pathlib import Path

import nbformat

from textos_e05 import TEXTOS

RUTA = (
    Path(__file__).resolve().parents[1]
    / "notebooks"
    / "e05_nacional_y_ciudadania.ipynb"
)

C_SETUP = r'''import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from IPython.display import display

RAIZ_PROYECTO = Path("..", "..").resolve()
for carpeta in (RAIZ_PROYECTO, RAIZ_PROYECTO / "experimentacion"):
    if str(carpeta) not in sys.path:
        sys.path.insert(0, str(carpeta))

from exp import graficos_nacional as gf  # noqa: E402
from exp import nacional as nac  # noqa: E402
from exp.agrupamiento import exigir_memoria, sin_graves_hexagonos  # noqa: E402

warnings.filterwarnings("ignore", category=FutureWarning)
CARPETA = RAIZ_PROYECTO / "experimentacion"
RESULTADOS = CARPETA / "resultados"
FIGURAS = CARPETA / "figuras"
RUTA_BASE = CARPETA / "datos" / "base_nacional.csv"
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 40)
pd.set_option("display.float_format", lambda x: f"{x:,.2f}")


def guardar(tabla, nombre):
    """Escribe una tabla agregada en resultados/ (utf-8-sig, 5 decimales)."""
    tabla.round(5).to_csv(RESULTADOS / nombre, index=False, encoding="utf-8-sig")
    return tabla


def ver(tabla, columnas):
    """Muestra solo las columnas pedidas, para leer la tabla en el notebook."""
    display(tabla[columnas].reset_index(drop=True))


print(f"Memoria libre: {exigir_memoria(1.5):.1f} GB (mínimo 1,5 GB)")'''

C_DATOS = r'''COLUMNAS = {
    "anio": "int16",
    "region": "category",
    "zona": "category",
    "tipo_grupo": "category",
    "tipo_detalle": "category",
    "hora": "float32",
    "dia_semana": "category",
    "grave": "int8",
}
base = pd.read_csv(
    RUTA_BASE, usecols=list(COLUMNAS), dtype=COLUMNAS, encoding="utf-8-sig"
)
NOMBRES_TIPO = {
    "COLISION": "Colisión",
    "CHOQUE": "Choque",
    "ATROPELLO": "Atropello",
    "VOLCADURA": "Volcadura",
    "OTRO TIPO": "Otro tipo",
}


def nombre_tipo(texto):
    """Pasa «COLISION LATERAL» a «Colisión lateral» (la base viene sin tildes)."""
    if texto in NOMBRES_TIPO:
        return NOMBRES_TIPO[texto]
    texto = texto.lower().replace("colision", "colisión").replace("caida", "caída")
    return texto.capitalize()


base["zona"] = base["zona"].cat.rename_categories(str.capitalize)
base["tipo_grupo"] = base["tipo_grupo"].cat.rename_categories(nombre_tipo)
base["tipo_detalle"] = base["tipo_detalle"].cat.rename_categories(nombre_tipo)
base = nac.con_franja_gruesa(nac.con_franja_3h(base))

es_arica = base["region"] == nac.REGION_ARICA
resumen = pd.DataFrame(
    {
        "siniestros": [len(base), int(es_arica.sum())],
        "graves": [int(base["grave"].sum()), int(base.loc[es_arica, "grave"].sum())],
        "años": [f"{base['anio'].min()}-{base['anio'].max()}"] * 2,
    },
    index=["País (16 regiones)", "Arica y Parinacota"],
)
resumen["% graves"] = resumen["graves"] / resumen["siniestros"] * 100
display(resumen)
print("Memoria de la base:", round(base.memory_usage(deep=True).sum() / 1e6), "MB")
print("Nulos en las columnas usadas:", int(base.isna().sum().sum()))'''

C_REGION = r"""region = nac.tabla_region(base)
guardar(region, "e05_region.csv")
puesto = int(region.index[region["es_arica"]][0]) + 1
print(f"Arica ocupa el puesto {puesto} de 16 regiones, de mayor a menor % de graves.")
fila_arica = region[region["es_arica"]].iloc[0]
traslapan = region[
    (region["region"] != "Todo el país")
    & ~region["es_arica"]
    & (region["pct_grave_lo"] <= fila_arica["pct_grave_hi"])
    & (region["pct_grave_hi"] >= fila_arica["pct_grave_lo"])
]
print("Regiones con IC que se traslapa con el de Arica:", ", ".join(traslapan["region"]))
ver(
    region,
    ["region", "n", "graves", "pct_grave", "pct_grave_lo", "pct_grave_hi",
     "pct_resto", "dif_pp", "dif_lo", "dif_hi", "q_valor", "etiqueta",
     "sensibilidad_registro_pct"],
)
ruta = gf.figura_region(region, FIGURAS / "e05_region_ic.png")
print("Figura:", ruta.name)"""

C_ZONA = r"""def tabla_y_guardar(dimension, nombre, orden=None):
    tabla = nac.tabla_dimension(base, dimension, orden=orden)
    guardar(tabla, nombre)
    return tabla


COLUMNAS_VISTA = [
    "ambito", "n", "graves", "pct_grave", "pct_grave_lo", "pct_grave_hi",
    "etiqueta_interna", "pct_resto_pais", "dif_arica_pp", "dif_arica_lo",
    "dif_arica_hi", "q_arica", "etiqueta_arica", "estable_periodos",
]
zona = tabla_y_guardar("zona", "e05_zona.csv", orden=["Urbana", "Rural"])
ver(zona, ["zona", *COLUMNAS_VISTA])
urbana = zona[zona["zona"] == "Urbana"].set_index("ambito")["n"]
totales = zona.groupby("ambito")["n"].sum()
for ambito in ["Arica", "País"]:
    print(f"{ambito}: {urbana[ambito] / totales[ambito] * 100:.1f} % de los siniestros son urbanos")"""

C_TIPOS = r"""tipo_grupo = tabla_y_guardar("tipo_grupo", "e05_tipo_grupo.csv")
ver(tipo_grupo, ["tipo_grupo", *COLUMNAS_VISTA])

# Tipo detallado: las categorías con menos de 30 siniestros en Arica se unen en
# una sola, la misma para Arica y el país, para que ninguna celda quede chica.
conteo_arica = base.loc[es_arica, "tipo_detalle"].value_counts()
raros = conteo_arica[conteo_arica < nac.MINIMO_ETIQUETA].index.tolist()
OTROS = "Otros tipos poco frecuentes"
base["tipo_detalle_f"] = (
    base["tipo_detalle"].astype(str).where(~base["tipo_detalle"].isin(raros), OTROS)
)
print("Se unen en «Otros tipos poco frecuentes»:", ", ".join(sorted(raros)))
print("Siniestros de Arica en esa categoría:", int((base.loc[es_arica, "tipo_detalle_f"] == OTROS).sum()))
tipo_detalle = nac.tabla_dimension(base, "tipo_detalle_f")
tipo_detalle = tipo_detalle.rename(columns={"tipo_detalle_f": "tipo_detalle"})
guardar(tipo_detalle, "e05_tipo_detalle.csv")
ver(tipo_detalle.sort_values(["ambito", "pct_grave"], ascending=[True, False]), ["tipo_detalle", *COLUMNAS_VISTA[:7]])
COLUMNAS_MARCADAS = ["n", "pct_grave", "pct_resto_pais", "dif_arica_pp", "dif_arica_lo",
                     "dif_arica_hi", "q_arica", "etiqueta_arica", "estable_periodos"]
for nombre, tabla, columna in [("tipo", tipo_grupo, "tipo_grupo"), ("tipo detallado", tipo_detalle, "tipo_detalle")]:
    arica_tabla = tabla[tabla["ambito"] == "Arica"]
    print()
    print(f"Arica frente al resto del país, {nombre}:", arica_tabla["etiqueta_arica"].value_counts().to_dict())
    marcados = arica_tabla[~arica_tabla["etiqueta_arica"].isin(["sin diferencia clara", "pocos datos"])]
    if len(marcados):
        ver(marcados, [columna, *COLUMNAS_MARCADAS])"""

C_FIG_TIPOS = r"""ruta = gf.figura_dimension_arica_pais(
    [("Tipo de siniestro (detalle)", tipo_detalle.assign(columna=tipo_detalle["tipo_detalle"]), "columna")],
    FIGURAS / "e05_tipo_detalle_ic.png",
    alto=6.4,
    titulo="Gravedad por tipo de siniestro: Arica y el país",
)
ruta2 = gf.figura_dimension_arica_pais(
    [
        ("Tipo de siniestro", tipo_grupo.assign(columna=tipo_grupo["tipo_grupo"]), "columna"),
        ("Zona", zona.assign(columna=zona["zona"]), "columna"),
    ],
    FIGURAS / "e05_tipo_zona_ic.png",
    alto=3.2,
    titulo="Gravedad por tipo y por zona: Arica y el país",
)
print("Figuras:", ruta.name, ruta2.name)"""

C_HORARIOS = r"""franja_gruesa = tabla_y_guardar(
    "franja_gruesa", "e05_franja_gruesa.csv", orden=nac.FRANJAS_GRUESAS
)
ver(franja_gruesa, ["franja_gruesa", *COLUMNAS_VISTA])
franja = tabla_y_guardar("franja", "e05_franja.csv", orden=nac.FRANJAS_3H)
ver(franja, ["franja", *COLUMNAS_VISTA])
dia = tabla_y_guardar("dia_semana", "e05_dia_semana.csv", orden=nac.DIAS_SEMANA)
ver(dia, ["dia_semana", *COLUMNAS_VISTA])

# Qué se separa del resto del país en Arica con franjas fijas de 3 horas y con
# los 7 días (valores q con 3 decimales).
for nombre, tabla, columna in [("franja de 3 h", franja, "franja"), ("día", dia, "dia_semana")]:
    arica_h = tabla[tabla["ambito"] == "Arica"]
    marcadas = arica_h[arica_h["etiqueta_arica"].str.startswith("más grave")]
    print(f"\nArica más grave que el resto del país por {nombre}: {len(marcadas)} de {len(arica_h)}")
    print(marcadas[[columna, "n", "pct_grave", "pct_resto_pais", "dif_arica_pp", "dif_arica_lo", "dif_arica_hi"]].round(2).to_string(index=False))
    print("q:", {fila[columna]: round(float(fila["q_arica"]), 3) for _, fila in arica_h.iterrows()})
ruta = gf.figura_dimension_arica_pais(
    [
        ("Tres bloques (post hoc)", franja_gruesa.assign(columna=franja_gruesa["franja_gruesa"]), "columna", False),
        ("Franja de 3 horas", franja.assign(columna=franja["franja"]), "columna"),
        ("Día de la semana", dia.assign(columna=dia["dia_semana"]), "columna"),
    ],
    FIGURAS / "e05_horarios_ic.png",
    alto=3.8,
    titulo="Gravedad por franja horaria y por día: Arica y el país",
)
print("Figura:", ruta.name)"""

C_HORA_DIA = r"""hora_dia = nac.tabla_hora_dia(base)
guardar(hora_dia, "e05_hora_dia.csv")
for ambito in ["Arica", "País"]:
    datos = hora_dia[hora_dia["ambito"] == ambito]
    print(ambito, "- celdas:", len(datos), "| n mínimo:", int(datos["n"].min()),
          "| suma de n:", int(datos["n"].sum()))
    print(datos["etiqueta_interna"].value_counts().to_dict())
for ambito in ["Arica", "País"]:
    print(f"\n{ambito}: celdas que se separan del resto del ámbito")
    separadas = hora_dia[
        (hora_dia["ambito"] == ambito)
        & hora_dia["etiqueta_interna"].isin(["más grave que el resto", "menos grave que el resto"])
    ]
    if len(separadas):
        ver(
            separadas.sort_values("pct_grave", ascending=False).head(15),
            ["dia_semana", "franja", "n", "graves", "pct_grave", "pct_grave_lo",
             "pct_grave_hi", "q_interno", "etiqueta_interna"],
        )
    else:
        print("ninguna")
marcadas_pais = hora_dia[
    (hora_dia["ambito"] == "País") & (hora_dia["etiqueta_interna"] != "sin diferencia clara")
]
print(
    "\nEn el país, las", len(marcadas_pais), "celdas marcadas difieren del resto entre",
    f"{marcadas_pais['dif_interna_pp'].abs().min():.2f} y {marcadas_pais['dif_interna_pp'].abs().max():.2f} puntos:",
    "con tantos siniestros casi toda diferencia es clara, también las chicas.",
)
print("\nCelda de mayor % de graves de cada ámbito (la más ruidosa, no un hallazgo):")
ver(
    hora_dia.sort_values("pct_grave", ascending=False).groupby("ambito").head(1),
    ["ambito", "dia_semana", "franja", "n", "graves", "pct_grave", "pct_grave_lo",
     "pct_grave_hi", "q_interno", "etiqueta_interna"],
)
print("\nArica frente al resto del país, por celda:",
      hora_dia["etiqueta_arica"].value_counts().to_dict())
ruta = gf.figura_hora_dia(hora_dia, nac.DIAS_SEMANA, nac.FRANJAS_3H, FIGURAS / "e05_hora_dia_calor.png")
print("Figura:", ruta.name)"""

C_MEZCLA = r"""base["tipo_y_zona"] = base["tipo_grupo"].astype(str) + " · " + base["zona"].astype(str)
tipo_zona = nac.tabla_dimension(base, "tipo_y_zona")
partes = tipo_zona["tipo_y_zona"].str.split(" · ", expand=True)
tipo_zona.insert(1, "tipo_grupo", partes[0])
tipo_zona.insert(2, "zona", partes[1])
tipo_zona = tipo_zona.drop(columns="tipo_y_zona")
guardar(tipo_zona, "e05_tipo_zona.csv")
ver(
    tipo_zona[tipo_zona["ambito"] == "Arica"].sort_values("pct_grave", ascending=False),
    ["tipo_grupo", "zona", "n", "graves", "pct_grave", "pct_grave_lo", "pct_grave_hi",
     "pct_resto_pais", "dif_arica_pp", "dif_arica_lo", "dif_arica_hi", "q_arica", "etiqueta_arica"],
)

fuera = base[~es_arica]
dentro = base[es_arica]
NIVELES = {
    "tipo": ["tipo_grupo"],
    "tipo detallado": ["tipo_detalle_f"],
    "tipo × zona": ["tipo_grupo", "zona"],
}
filas = []
for nivel, estratos in NIVELES.items():
    cuenta_arica = nac.exigir_celdas_publicables(nac.contar(dentro, estratos))
    cuenta_resto = nac.contar(fuera, estratos)
    r = nac.descomponer_con_ic(cuenta_arica, cuenta_resto, estratos, replicas=2000, semilla=42)
    filas.append(
        {
            "nivel": nivel,
            "n_estratos": len(cuenta_arica),
            "n_minimo_arica": int(cuenta_arica["n"].min()),
            "pct_arica": r["pct_a"],
            "pct_resto_pais": r["pct_b"],
            "diferencia_pp": r["diferencia_pp"],
            "diferencia_pp_lo": r["diferencia_pp_lo"],
            "diferencia_pp_hi": r["diferencia_pp_hi"],
            "efecto_mezcla_pp": r["efecto_mezcla_pp"],
            "efecto_mezcla_pp_lo": r["efecto_mezcla_pp_lo"],
            "efecto_mezcla_pp_hi": r["efecto_mezcla_pp_hi"],
            "efecto_gravedad_pp": r["efecto_gravedad_pp"],
            "efecto_gravedad_pp_lo": r["efecto_gravedad_pp_lo"],
            "efecto_gravedad_pp_hi": r["efecto_gravedad_pp_hi"],
            "pct_arica_con_mezcla_pais": r["pct_a_con_mezcla_b"],
            "pct_arica_con_mezcla_pais_lo": r["pct_a_con_mezcla_b_lo"],
            "pct_arica_con_mezcla_pais_hi": r["pct_a_con_mezcla_b_hi"],
        }
    )
descomposicion = pd.DataFrame(filas)

# Solo la zona (no se guarda): muestra cuánto pesa la zona urbana en la mezcla.
solo_zona = nac.descomponer(nac.contar(dentro, "zona"), nac.contar(fuera, "zona"), "zona")
print(
    "Solo zona: mezcla {:.2f} pp, gravedad {:.2f} pp, diferencia {:.2f} pp".format(
        solo_zona["efecto_mezcla_pp"], solo_zona["efecto_gravedad_pp"], solo_zona["diferencia_pp"]
    )
)
guardar(descomposicion, "e05_descomposicion.csv")
display(descomposicion.T)
ruta = gf.figura_descomposicion(descomposicion.iloc[[0, 2]], FIGURAS / "e05_descomposicion.png")
print("Figura:", ruta.name)"""

C_SERIE = r"""TIPOS = sorted(base["tipo_grupo"].astype(str).unique())
serie = nac.tabla_serie_anual(base, TIPOS)
guardar(serie, "e05_serie_anual.csv")
ver(
    serie,
    ["ambito", "anio", "n", "graves", "pct_grave", "pct_grave_lo", "pct_grave_hi",
     "pct_resto_pais", "dif_arica_pp", "dif_arica_lo", "dif_arica_hi", "etiqueta_arica"],
)
ver(serie, ["ambito", "anio"] + [c for c in serie.columns if c.startswith("pct_tipo_")])
for ambito in ["Arica", "País"]:
    datos = serie[serie["ambito"] == ambito]
    pendiente, p_valor = nac.tendencia_cochran_armitage(datos["graves"], datos["n"], datos["anio"])
    print(f"{ambito}: pendiente {pendiente:+.2f} pp por año, p de tendencia = {p_valor:.4f}")
    datos22 = datos[datos["anio"] >= 2022]
    pendiente22, p22 = nac.tendencia_cochran_armitage(datos22["graves"], datos22["n"], datos22["anio"])
    print(f"   solo 2022-2024: {pendiente22:+.2f} pp por año, p = {p22:.4f}")
ruta = gf.figura_serie_anual(serie, FIGURAS / "e05_serie_anual.png")
print("Figura:", ruta.name)"""

C_HEX_ARICA = r"""hex_arica = pd.read_csv(CARPETA / "datos" / "e03_hot_spots_hex_completo.csv", encoding="utf-8-sig")
hexagonos = nac.tabla_hexagonos_arica(hex_arica)
guardar(sin_graves_hexagonos(hexagonos), "e05_hexagonos_arica.csv")
print("Hexágonos en e03:", len(hex_arica), "| con n >= 10:", len(hexagonos))
print("Siniestros en hexágonos con n >= 10:", int(hexagonos["n"].sum()),
      "de", int(es_arica.sum()), "de Arica")
print("Calientes por % de graves:", int(hexagonos["es_caliente_tasa"].sum()),
      "| por conteo:", int(hexagonos["es_caliente_conteo"].sum()),
      "| fríos:", int(hexagonos["es_frio_tasa"].sum()))
ver(
    hexagonos[hexagonos["es_caliente_tasa"] | hexagonos["es_caliente_conteo"]],
    ["hex_id", "n", "graves", "pct_grave", "pct_grave_lo", "pct_grave_hi",
     "pct_resto_hexagonos", "dif_pp", "dif_lo", "dif_hi", "q_valor", "etiqueta",
     "es_caliente_tasa", "es_caliente_conteo"],
)
print("Etiquetas de los hexágonos con n >= 10:", hexagonos["etiqueta"].value_counts().to_dict())
ver(
    hexagonos[hexagonos["etiqueta"].str.startswith("más grave")],
    ["hex_id", "n", "graves", "pct_grave", "pct_grave_lo", "pct_grave_hi", "pct_resto_hexagonos", "q_valor"],
)
ruta = gf.mapa_hexagonos_arica(hex_arica, hexagonos, FIGURAS / "e05_mapa_hexagonos_arica.png")
print("Figura:", ruta.name)"""

C_HEX_PAIS = r"""hex_pais = pd.read_csv(RESULTADOS / "e03_hot_spots_hex_pais.csv", encoding="utf-8-sig")
hex_region = nac.resumen_hexagonos_region(hex_pais, region)
guardar(hex_region, "e05_hexagonos_region.csv")
print("Hexágonos de 1 km con n >= 10:", int(hex_region["hexagonos_publicados"].sum()),
      "| calientes por % de graves:", int(hex_region["hex_calientes_tasa"].sum()),
      "| calientes por conteo:", int(hex_region["hex_calientes_conteo"].sum()))
ver(hex_region, list(hex_region.columns))
ruta = gf.mapa_hexagonos_pais(hex_pais, hex_region, FIGURAS / "e05_mapa_hexagonos_pais.png")
print("Figura:", ruta.name)"""

C_PREVIOS = r"""prueba = pd.read_csv(RESULTADOS / "e02_prueba_arica.csv", encoding="utf-8-sig")
clasificacion = prueba[["id", "rol", "vista", "algoritmo", "pr_auc", "pr_auc_ic_inf", "pr_auc_ic_sup"]]
display(clasificacion.reset_index(drop=True))
print("Referencia de azar (PR-AUC de un modelo sin información) = % de graves de la prueba de Arica:",
      round(prueba["graves"].iloc[0] / prueba["siniestros"].iloc[0], 3))

perfiles = pd.read_csv(RESULTADOS / "e03_perfiles_finalistas.csv", encoding="utf-8-sig")
print("\nPerfiles de la tipología de clustering (tarea 5):")
display(
    perfiles[["configuracion", "grupo", "n", "pct_grave", "ic95_inferior", "ic95_superior",
              "franja_dominante", "tipo_grupo_dominante"]]
)
prueba_cluster = pd.read_csv(RESULTADOS / "e03_prueba_arica.csv", encoding="utf-8-sig")
display(prueba_cluster[["id", "n", "n_grupos", "pct_min", "pct_max", "rango_pct", "cramer_v_corregido"]])

reglas = pd.read_csv(RESULTADOS / "e04_reglas_finales_F1_R03.csv", encoding="utf-8-sig")
print("\nReglas finales (tarea 6, entrenamiento de Arica y confirmación en la prueba):")
for _, fila in reglas.iterrows():
    print(" -", fila["texto_ciudadano"], "| en la prueba:", f"{fila['confianza_prueba']*100:.0f} % de {int(fila['n_prueba'])}")
reglas["cambio_pp"] = (reglas["confianza_prueba"] - reglas["confianza"]) * 100
resumen_reglas = pd.DataFrame(
    {
        "regla": reglas["antecedente"],
        "% entrenamiento": reglas["confianza"] * 100,
        "% prueba": reglas["confianza_prueba"] * 100,
        "n prueba": reglas["n_prueba"],
        "cambio (pp)": reglas["cambio_pp"],
        "IC prueba inf.": reglas["ic_inf_prueba"] * 100,
        "IC prueba sup.": reglas["ic_sup_prueba"] * 100,
    }
)
display(resumen_reglas)
print("Reglas cuyo % en la prueba bajó:", int((reglas["cambio_pp"] < 0).sum()), "de", len(reglas))"""

C_VERIFICA = r"""# Sensibilidad al sesgo de registro y comprobaciones de privacidad.
arica = region[region["es_arica"]].iloc[0]
print(f"Arica: {arica['pct_grave']:.2f} % de graves frente a {arica['pct_resto']:.2f} % en el resto del país.")
print(f"Para igualar al resto del país, Arica tendría que tener {arica['sensibilidad_registro_pct']:.1f} % más "
      "siniestros no graves que no se registraron.")

total_arica = int(region.loc[region["es_arica"], "n"].iloc[0])
total_pais = int(region.loc[region["region"] == "Todo el país", "n"].iloc[0])
tablas = {
    "e05_zona.csv": zona, "e05_tipo_grupo.csv": tipo_grupo, "e05_tipo_detalle.csv": tipo_detalle,
    "e05_franja_gruesa.csv": franja_gruesa, "e05_franja.csv": franja, "e05_dia_semana.csv": dia, "e05_hora_dia.csv": hora_dia,
    "e05_tipo_zona.csv": tipo_zona, "e05_serie_anual.csv": serie,
}
filas = []
for nombre, tabla in tablas.items():
    suma = tabla.groupby("ambito")["n"].sum()
    filas.append(
        {
            "tabla": nombre,
            "suma_n_arica": int(suma["Arica"]),
            "suma_n_pais": int(suma["País"]),
            "n_minimo": int(tabla["n"].min()),
            "cubre_todo": bool(suma["Arica"] == total_arica and suma["País"] == total_pais),
        }
    )
cierre = pd.DataFrame(filas)
display(cierre)
assert cierre["cubre_todo"].all() and (cierre["n_minimo"] >= nac.MINIMO_PUBLICAR).all()
assert region.loc[region["region"] != "Todo el país", "n"].sum() == total_pais
for nombre in sorted(p.name for p in RESULTADOS.glob("e05_*.csv")):
    columnas = pd.read_csv(RESULTADOS / nombre, nrows=0, encoding="utf-8-sig").columns
    prohibidas = {"lat", "lon", "x_utm_m", "y_utm_m", "id_siniestro", "fecha"} & set(columnas)
    assert not prohibidas, (nombre, prohibidas)
print("Cada tabla cubre todos los siniestros de su ámbito, con n >= 10 en cada fila, y no hay coordenadas por fila.")"""

SECUENCIA = [
    ("md", "P00"),
    ("code", C_SETUP),
    ("md", "P01"),
    ("code", C_DATOS),
    ("md", "P02"),
    ("code", C_REGION),
    ("md", "P03"),
    ("code", C_ZONA),
    ("md", "P04"),
    ("code", C_TIPOS),
    ("md", "P05"),
    ("code", C_FIG_TIPOS),
    ("md", "P06"),
    ("code", C_HORARIOS),
    ("md", "P07"),
    ("code", C_HORA_DIA),
    ("md", "P08"),
    ("code", C_MEZCLA),
    ("md", "P09"),
    ("code", C_SERIE),
    ("md", "P10"),
    ("code", C_HEX_ARICA),
    ("md", "P11"),
    ("code", C_HEX_PAIS),
    ("md", "P12"),
    ("code", C_PREVIOS),
    ("md", "P13"),
    ("code", C_VERIFICA),
    ("md", "P14"),
]


def main():
    cuaderno = nbformat.v4.new_notebook()
    celdas = []
    for tipo, contenido in SECUENCIA:
        if tipo == "md":
            celdas.append(nbformat.v4.new_markdown_cell(TEXTOS[contenido]))
        else:
            celdas.append(nbformat.v4.new_code_cell(contenido))
    cuaderno.cells = celdas
    cuaderno.metadata = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python"},
    }
    nbformat.write(cuaderno, str(RUTA))
    print("celdas:", len(SECUENCIA))


if __name__ == "__main__":
    main()
