"""Análisis nacional y vistas para la ciudadanía (tarea 7, notebook e05).

Funciones puras sobre la base nacional (``base_nacional.csv``). Todo lo que
devuelven son agregados con intervalo de Wilson. Las reglas de privacidad son
las de la especificación:

- cada celda publicada tiene al menos ``MINIMO_PUBLICAR`` (10) siniestros, de
  modo que los graves y el intervalo se pueden mostrar sin despejar un grupo
  chico por diferencia entre filas o tablas;
- las tablas cubren **todos** los siniestros de su ámbito (partición
  completa): ninguna fila queda oculta y nada se puede restar;
- no hay coordenadas ni identificadores por siniestro.

Esta tarea es descriptiva, sin prueba ni finalistas: usa todas las filas de
2020 a 2024 y la partición entrenamiento/prueba no interviene.
"""

import numpy as np
import pandas as pd
from scipy.stats import norm

from siniestros.evaluacion import wilson

REGION_ARICA = "Arica y Parinacota"
AMBITO_ARICA = "Arica"
AMBITO_PAIS = "País"

MINIMO_PUBLICAR = 10  # n mínimo para publicar graves, % e IC
MINIMO_ETIQUETA = 30  # n mínimo para decir «más grave» o «menos grave»
ALFA = 0.05

DIAS_SEMANA = [
    "Lunes",
    "Martes",
    "Miércoles",
    "Jueves",
    "Viernes",
    "Sábado",
    "Domingo",
]
FRANJAS_3H = [f"{inicio:02d}-{inicio + 2:02d} h" for inicio in range(0, 24, 3)]
FRANJAS_GRUESAS = [
    "Mañana (06-11 h)",
    "Tarde (12-20 h)",
    "Noche y madrugada (21-05 h)",
]
PERIODOS = {"2020-2022": (2020, 2022), "2023-2024": (2023, 2024)}

COLUMNAS_COMPARACION = [
    "pct_resto",
    "dif_pp",
    "dif_lo",
    "dif_hi",
    "q_valor",
    "etiqueta",
]


# --- Intervalos y pruebas ---------------------------------------------------


def con_wilson(tabla: pd.DataFrame, minimo: int = MINIMO_PUBLICAR) -> pd.DataFrame:
    """Agrega ``pct_grave`` y su IC de Wilson (en %) a una tabla ``n``/``graves``.

    Con ``n < minimo`` el conteo de graves, el % y el IC quedan nulos.
    """
    salida = tabla.copy()
    limites = [wilson(int(g), int(n)) for g, n in zip(salida["graves"], salida["n"])]
    salida["pct_grave"] = salida["graves"] / salida["n"] * 100
    salida["pct_grave_lo"] = [lo * 100 for lo, _ in limites]
    salida["pct_grave_hi"] = [hi * 100 for _, hi in limites]
    chico = salida["n"] < minimo
    columnas = ["pct_grave", "pct_grave_lo", "pct_grave_hi"]
    salida[columnas] = salida[columnas].astype(float)
    salida.loc[chico, columnas] = np.nan
    salida["graves"] = salida["graves"].astype("Int64").mask(chico)
    return salida


def exigir_celdas_publicables(tabla: pd.DataFrame, minimo: int = MINIMO_PUBLICAR):
    """Detiene la publicación si alguna celda tiene menos de ``minimo`` filas."""
    chicas = tabla[tabla["n"] < minimo]
    if len(chicas):
        raise ValueError(f"{len(chicas)} celdas con n < {minimo}; fusiona antes")
    return tabla


def diferencia_newcombe(
    graves_1, n_1, graves_2, n_2
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Diferencia de proporciones (en pp) con el IC híbrido de Newcombe.

    Usa los límites de Wilson de cada proporción (método 10 de Newcombe,
    1998). Devuelve ``(dif, lo, hi)`` como arreglos.
    """
    graves_1 = np.atleast_1d(graves_1).astype(float)
    graves_2 = np.atleast_1d(graves_2).astype(float)
    n_1 = np.atleast_1d(n_1).astype(float)
    n_2 = np.atleast_1d(n_2).astype(float)
    p_1 = graves_1 / n_1
    p_2 = graves_2 / n_2
    limites_1 = np.array([wilson(int(g), int(n)) for g, n in zip(graves_1, n_1)])
    limites_2 = np.array([wilson(int(g), int(n)) for g, n in zip(graves_2, n_2)])
    dif = p_1 - p_2
    margen_inf = np.sqrt((p_1 - limites_1[:, 0]) ** 2 + (limites_2[:, 1] - p_2) ** 2)
    margen_sup = np.sqrt((limites_1[:, 1] - p_1) ** 2 + (p_2 - limites_2[:, 0]) ** 2)
    return dif * 100, (dif - margen_inf) * 100, (dif + margen_sup) * 100


def p_dos_proporciones(graves_1, n_1, graves_2, n_2) -> np.ndarray:
    """Valor p bilateral de la prueba z de dos proporciones (varianza común)."""
    graves_1 = np.atleast_1d(graves_1).astype(float)
    graves_2 = np.atleast_1d(graves_2).astype(float)
    n_1 = np.atleast_1d(n_1).astype(float)
    n_2 = np.atleast_1d(n_2).astype(float)
    comun = (graves_1 + graves_2) / (n_1 + n_2)
    error = np.sqrt(comun * (1 - comun) * (1 / n_1 + 1 / n_2))
    z = np.divide(
        graves_1 / n_1 - graves_2 / n_2,
        error,
        out=np.zeros_like(error),
        where=error > 0,
    )
    return 2 * norm.sf(np.abs(z))


def benjamini_hochberg(p_valores) -> np.ndarray:
    """Valores q de Benjamini-Hochberg (control de la tasa de falsos hallazgos)."""
    p = np.asarray(p_valores, dtype=float)
    orden = np.argsort(p)
    escalado = p[orden] * len(p) / np.arange(1, len(p) + 1)
    monotono = np.minimum.accumulate(escalado[::-1])[::-1]
    q = np.empty_like(p)
    q[orden] = np.minimum(monotono, 1.0)
    return q


def etiquetar_diferencia(
    dif_lo, dif_hi, q_valor, n_1, n_2, texto_mas: str, texto_menos: str
) -> np.ndarray:
    """Etiqueta una comparación: solo lo que se separa con IC y q < 0,05.

    No marca la celda máxima sin más. Con menos de ``MINIMO_ETIQUETA``
    siniestros en alguno de los dos lados dice «pocos datos».
    """
    dif_lo = np.asarray(dif_lo, dtype=float)
    dif_hi = np.asarray(dif_hi, dtype=float)
    q_valor = np.asarray(q_valor, dtype=float)
    poco = (np.asarray(n_1) < MINIMO_ETIQUETA) | (np.asarray(n_2) < MINIMO_ETIQUETA)
    mas = (dif_lo > 0) & (q_valor < ALFA)
    menos = (dif_hi < 0) & (q_valor < ALFA)
    etiqueta = np.where(
        mas, texto_mas, np.where(menos, texto_menos, "sin diferencia clara")
    )
    return np.where(poco, "pocos datos", etiqueta)


# --- Tablas de gravedad ------------------------------------------------------


def contar(base: pd.DataFrame, por) -> pd.DataFrame:
    """Siniestros y graves por grupo (todas las filas de ``base``)."""
    agrupado = base.groupby(por, observed=True)["grave"]
    cuenta = agrupado.agg(n="size", graves="sum").reset_index()
    cuenta["graves"] = cuenta["graves"].astype(int)
    return cuenta


def comparar(
    cuenta_a: pd.DataFrame, cuenta_b: pd.DataFrame, llave, texto_mas, texto_menos
) -> pd.DataFrame:
    """Compara dos tablas ``n``/``graves`` grupo a grupo (A frente a B).

    ``cuenta_b`` es el resto con el que se compara cada grupo de A. Devuelve
    ``llave``, ``pct_resto``, ``dif_pp``, ``dif_lo``, ``dif_hi``, ``q_valor``
    y ``etiqueta``. Los valores q se corrigen sobre todas las filas.
    """
    llave = [llave] if isinstance(llave, str) else list(llave)
    unida = cuenta_a.merge(cuenta_b, on=llave, suffixes=("_a", "_b"), how="left")
    dif, lo, hi = diferencia_newcombe(
        unida["graves_a"], unida["n_a"], unida["graves_b"], unida["n_b"]
    )
    p_valor = p_dos_proporciones(
        unida["graves_a"], unida["n_a"], unida["graves_b"], unida["n_b"]
    )
    q_valor = benjamini_hochberg(p_valor)
    salida = unida[llave].copy()
    salida["pct_resto"] = unida["graves_b"] / unida["n_b"] * 100
    salida["dif_pp"] = dif
    salida["dif_lo"] = lo
    salida["dif_hi"] = hi
    salida["q_valor"] = q_valor
    salida["etiqueta"] = etiquetar_diferencia(
        lo, hi, q_valor, unida["n_a"], unida["n_b"], texto_mas, texto_menos
    )
    return salida


def complemento(cuenta: pd.DataFrame) -> pd.DataFrame:
    """Para cada fila, los siniestros de todas las demás filas (el «resto»)."""
    total_n = cuenta["n"].sum()
    total_graves = cuenta["graves"].sum()
    resto = cuenta.copy()
    resto["n"] = total_n - cuenta["n"]
    resto["graves"] = total_graves - cuenta["graves"]
    return resto


def etiqueta_periodos(
    base: pd.DataFrame, dimension: str, categorias, es_arica: pd.Series
) -> pd.Series:
    """«sí» si Arica y el resto del país difieren en el mismo sentido en ambos periodos.

    Compara, por categoría, el % de graves de Arica con el del resto del país
    en 2020-2022 y en 2023-2024. Solo devuelve «sí» o «no» cuando la celda de
    Arica tiene al menos ``MINIMO_ETIQUETA`` siniestros en los dos periodos;
    si no, «sin dato». No publica ningún conteo.
    """
    signos = {}
    for nombre, (inicio, fin) in PERIODOS.items():
        periodo = base[base["anio"].between(inicio, fin)]
        arica = contar(periodo[es_arica.loc[periodo.index]], dimension)
        resto = contar(periodo[~es_arica.loc[periodo.index]], dimension)
        unida = arica.merge(resto, on=dimension, suffixes=("_a", "_b"))
        diferencia = unida["graves_a"] / unida["n_a"] - unida["graves_b"] / unida["n_b"]
        suficiente = unida["n_a"] >= MINIMO_ETIQUETA
        signos[nombre] = pd.DataFrame(
            {
                dimension: unida[dimension],
                f"signo_{nombre}": np.sign(diferencia).where(suficiente),
            }
        )
    unido = signos["2020-2022"].merge(signos["2023-2024"], on=dimension)
    iguales = unido["signo_2020-2022"] == unido["signo_2023-2024"]
    valido = unido[["signo_2020-2022", "signo_2023-2024"]].notna().all(axis=1)
    resultado = np.where(valido, np.where(iguales, "sí", "no"), "sin dato")
    mapa = dict(zip(unido[dimension], resultado))
    return pd.Series(
        [mapa.get(c, "sin dato") for c in categorias], index=range(len(categorias))
    )


def tabla_dimension(
    base: pd.DataFrame, dimension: str, orden=None, con_periodos: bool = True
) -> pd.DataFrame:
    """Tabla ciudadana de una dimensión para Arica y el país.

    Columnas: ``ambito``, la dimensión, ``n``, ``graves``, ``pct_grave``, IC,
    ``lift`` (% sobre el % del ámbito), la comparación de cada categoría con
    el resto de las categorías **del mismo ámbito** (``*_interno``) y, solo en
    las filas de Arica, la comparación con el resto del país
    (``pct_resto_pais``, ``dif_arica_*``, ``q_arica`` y ``etiqueta_arica``) y
    si esa diferencia se repite en 2020-2022 y 2023-2024.
    """
    es_arica = base["region"] == REGION_ARICA
    ambitos = {AMBITO_ARICA: base[es_arica], AMBITO_PAIS: base}
    bloques = []
    for ambito, datos in ambitos.items():
        cuenta = exigir_celdas_publicables(contar(datos, dimension))
        total = datos["grave"].mean() * 100
        interno = comparar(
            cuenta,
            complemento(cuenta),
            dimension,
            "más grave que el resto",
            "menos grave que el resto",
        )
        interno = interno.rename(
            columns={
                "pct_resto": "pct_complemento",
                "dif_pp": "dif_interna_pp",
                "dif_lo": "dif_interna_lo",
                "dif_hi": "dif_interna_hi",
                "q_valor": "q_interno",
                "etiqueta": "etiqueta_interna",
            }
        )
        bloque = con_wilson(cuenta).merge(interno, on=dimension)
        bloque.insert(0, "ambito", ambito)
        bloque["lift"] = bloque["pct_grave"] / total
        bloques.append(bloque)
    tabla = pd.concat(bloques, ignore_index=True)

    cuenta_arica = contar(base[es_arica], dimension)
    cuenta_resto = contar(base[~es_arica], dimension)
    contraste = comparar(
        cuenta_arica,
        cuenta_resto,
        dimension,
        "más grave que el resto del país",
        "menos grave que el resto del país",
    ).rename(
        columns={
            "pct_resto": "pct_resto_pais",
            "dif_pp": "dif_arica_pp",
            "dif_lo": "dif_arica_lo",
            "dif_hi": "dif_arica_hi",
            "q_valor": "q_arica",
            "etiqueta": "etiqueta_arica",
        }
    )
    if con_periodos:
        contraste["estable_periodos"] = etiqueta_periodos(
            base, dimension, contraste[dimension], es_arica
        ).to_numpy()
    tabla = tabla.merge(
        contraste.assign(ambito=AMBITO_ARICA), on=["ambito", dimension], how="left"
    )
    if orden is not None:
        posicion = {valor: i for i, valor in enumerate(orden)}
        tabla["_orden"] = tabla[dimension].map(posicion)
        tabla = tabla.sort_values(["ambito", "_orden"]).drop(columns="_orden")
    else:
        tabla = tabla.sort_values(["ambito", "pct_grave"], ascending=[True, False])
    return tabla.reset_index(drop=True)


def tabla_region(base: pd.DataFrame) -> pd.DataFrame:
    """Gravedad por región con IC y comparación con el resto del país.

    Cada región se compara con las otras quince. Se agrega una fila para todo
    el país. ``sensibilidad_registro_pct`` dice cuántos siniestros no graves
    que no se registraron (como % de los registrados) harían falta para que la
    región igualara al resto del país; es 0 si la región no está por encima.
    """
    cuenta = exigir_celdas_publicables(contar(base, "region"))
    resto = complemento(cuenta)
    contraste = comparar(
        cuenta,
        resto,
        "region",
        "más grave que el resto del país",
        "menos grave que el resto del país",
    )
    tabla = con_wilson(cuenta).merge(contraste, on="region")
    faltan = tabla["graves"] / (tabla["pct_resto"] / 100) - tabla["n"]
    tabla["sensibilidad_registro_pct"] = (faltan / tabla["n"] * 100).clip(lower=0)
    tabla["es_arica"] = tabla["region"] == REGION_ARICA
    pais = con_wilson(
        pd.DataFrame(
            {
                "region": ["Todo el país"],
                "n": [len(base)],
                "graves": [int(base["grave"].sum())],
            }
        )
    )
    pais["es_arica"] = False
    tabla = pd.concat(
        [tabla.sort_values("pct_grave", ascending=False), pais], ignore_index=True
    )
    return tabla


# --- Hora por día de la semana ----------------------------------------------


def con_franja_3h(base: pd.DataFrame) -> pd.DataFrame:
    """Copia de ``base`` con ``franja`` (ocho franjas de 3 horas)."""
    salida = base.copy()
    indice = (salida["hora"].astype(int) // 3).clip(0, 7)
    salida["franja"] = pd.Categorical(
        [FRANJAS_3H[i] for i in indice], categories=FRANJAS_3H, ordered=True
    )
    return salida


def con_franja_gruesa(base: pd.DataFrame) -> pd.DataFrame:
    """Copia de ``base`` con ``franja_gruesa``: mañana, tarde y noche-madrugada.

    Se definió después de ver que, con 56 celdas por día y franja, ninguna de
    Arica se separa del resto: son tres bloques para ganar potencia, no una
    búsqueda del bloque más peligroso. Se declara en el notebook.
    """
    salida = base.copy()
    hora = salida["hora"].astype(int)
    bloque = np.select(
        [hora.between(6, 11), hora.between(12, 20)],
        [FRANJAS_GRUESAS[0], FRANJAS_GRUESAS[1]],
        default=FRANJAS_GRUESAS[2],
    )
    salida["franja_gruesa"] = pd.Categorical(
        bloque, categories=FRANJAS_GRUESAS, ordered=True
    )
    return salida


def tabla_hora_dia(base: pd.DataFrame) -> pd.DataFrame:
    """Franja de 3 horas por día de la semana, en Arica y en el país.

    En Arica la celda más chica tiene 30 siniestros o más (se comprueba): la
    tabla es una partición completa y nunca hay celdas ocultas. La etiqueta
    compara cada celda con el resto del mismo ámbito (q de Benjamini-Hochberg
    sobre las 56 celdas) y, en Arica, con la misma celda del resto del país.
    """
    base = con_franja_3h(base)
    es_arica = base["region"] == REGION_ARICA
    bloques = []
    for ambito, datos in {AMBITO_ARICA: base[es_arica], AMBITO_PAIS: base}.items():
        cuenta = exigir_celdas_publicables(contar(datos, ["dia_semana", "franja"]))
        total = datos["grave"].mean() * 100
        interno = comparar(
            cuenta,
            complemento(cuenta),
            ["dia_semana", "franja"],
            "más grave que el resto",
            "menos grave que el resto",
        ).rename(
            columns={
                "pct_resto": "pct_complemento",
                "dif_pp": "dif_interna_pp",
                "dif_lo": "dif_interna_lo",
                "dif_hi": "dif_interna_hi",
                "q_valor": "q_interno",
                "etiqueta": "etiqueta_interna",
            }
        )
        bloque = con_wilson(cuenta).merge(interno, on=["dia_semana", "franja"])
        bloque.insert(0, "ambito", ambito)
        bloque["lift"] = bloque["pct_grave"] / total
        bloques.append(bloque)
    tabla = pd.concat(bloques, ignore_index=True)
    contraste = comparar(
        contar(base[es_arica], ["dia_semana", "franja"]),
        contar(base[~es_arica], ["dia_semana", "franja"]),
        ["dia_semana", "franja"],
        "más grave que el resto del país",
        "menos grave que el resto del país",
    ).rename(
        columns={
            "pct_resto": "pct_resto_pais",
            "dif_pp": "dif_arica_pp",
            "dif_lo": "dif_arica_lo",
            "dif_hi": "dif_arica_hi",
            "q_valor": "q_arica",
            "etiqueta": "etiqueta_arica",
        }
    )
    tabla = tabla.merge(
        contraste.assign(ambito=AMBITO_ARICA),
        on=["ambito", "dia_semana", "franja"],
        how="left",
    )
    tabla["dia_semana"] = pd.Categorical(
        tabla["dia_semana"], categories=DIAS_SEMANA, ordered=True
    )
    tabla["franja"] = pd.Categorical(
        tabla["franja"], categories=FRANJAS_3H, ordered=True
    )
    tabla = tabla.sort_values(["ambito", "dia_semana", "franja"])
    tabla["dia_semana"] = tabla["dia_semana"].astype(str)
    tabla["franja"] = tabla["franja"].astype(str)
    return tabla.reset_index(drop=True)


# --- Mezcla de tipos frente a gravedad dentro de cada tipo -------------------


def descomponer(
    cuenta_a: pd.DataFrame, cuenta_b: pd.DataFrame, estratos
) -> dict[str, float]:
    """Descomposición de Kitagawa de la diferencia de % de graves A - B.

    ``diferencia = efecto_mezcla + efecto_gravedad``, con

    - ``efecto_mezcla`` = suma de (peso_A - peso_B) × (tasa_A + tasa_B) / 2:
      lo que se debe a que A tiene otra mezcla de estratos;
    - ``efecto_gravedad`` = suma de (peso_A + peso_B) / 2 × (tasa_A - tasa_B):
      lo que se debe a que cada estrato es más o menos grave en A.

    Los pesos y las tasas salen de ``n`` y ``graves`` por estrato. Todo en pp.
    Además devuelve ``pct_a_con_mezcla_b``: el % de A si tuviera la mezcla de B.
    """
    estratos = [estratos] if isinstance(estratos, str) else list(estratos)
    unida = cuenta_a.merge(cuenta_b, on=estratos, suffixes=("_a", "_b"))
    peso_a = unida["n_a"] / unida["n_a"].sum()
    peso_b = unida["n_b"] / unida["n_b"].sum()
    tasa_a = unida["graves_a"] / unida["n_a"]
    tasa_b = unida["graves_b"] / unida["n_b"]
    mezcla = float(((peso_a - peso_b) * (tasa_a + tasa_b) / 2).sum())
    gravedad = float(((peso_a + peso_b) / 2 * (tasa_a - tasa_b)).sum())
    return {
        "pct_a": float((peso_a * tasa_a).sum() * 100),
        "pct_b": float((peso_b * tasa_b).sum() * 100),
        "pct_a_con_mezcla_b": float((peso_b * tasa_a).sum() * 100),
        "diferencia_pp": (mezcla + gravedad) * 100,
        "efecto_mezcla_pp": mezcla * 100,
        "efecto_gravedad_pp": gravedad * 100,
    }


def descomponer_con_ic(
    cuenta_a: pd.DataFrame,
    cuenta_b: pd.DataFrame,
    estratos,
    replicas: int = 2000,
    semilla: int = 42,
) -> dict[str, float]:
    """``descomponer`` con IC 95 % por remuestreo de los conteos de cada estrato.

    En cada réplica, los siniestros de A se redistribuyen entre estratos con
    una multinomial y los graves de cada estrato con una binomial; lo mismo
    con B. Se usan los percentiles 2,5 y 97,5.
    """
    estratos = [estratos] if isinstance(estratos, str) else list(estratos)
    unida = cuenta_a.merge(cuenta_b, on=estratos, suffixes=("_a", "_b"))
    generador = np.random.default_rng(semilla)

    def remuestrear(n, graves):
        total = int(n.sum())
        nuevos_n = generador.multinomial(total, n / total, size=replicas)
        tasa = (graves / n).to_numpy()
        nuevos_graves = generador.binomial(nuevos_n, tasa)
        return nuevos_n, nuevos_graves

    n_a, g_a = remuestrear(unida["n_a"], unida["graves_a"])
    n_b, g_b = remuestrear(unida["n_b"], unida["graves_b"])
    peso_a = n_a / n_a.sum(axis=1, keepdims=True)
    peso_b = n_b / n_b.sum(axis=1, keepdims=True)
    tasa_a = np.divide(g_a, n_a, out=np.zeros(g_a.shape), where=n_a > 0)
    tasa_b = np.divide(g_b, n_b, out=np.zeros(g_b.shape), where=n_b > 0)
    mezcla = ((peso_a - peso_b) * (tasa_a + tasa_b) / 2).sum(axis=1) * 100
    gravedad = ((peso_a + peso_b) / 2 * (tasa_a - tasa_b)).sum(axis=1) * 100
    estandarizada = (peso_b * tasa_a).sum(axis=1) * 100
    resultado = descomponer(cuenta_a, cuenta_b, estratos)
    for nombre, valores in {
        "diferencia_pp": mezcla + gravedad,
        "efecto_mezcla_pp": mezcla,
        "efecto_gravedad_pp": gravedad,
        "pct_a_con_mezcla_b": estandarizada,
    }.items():
        resultado[f"{nombre}_lo"] = float(np.percentile(valores, 2.5))
        resultado[f"{nombre}_hi"] = float(np.percentile(valores, 97.5))
    return resultado


# --- Serie anual ---------------------------------------------------------------


def tabla_serie_anual(base: pd.DataFrame, tipos: list[str]) -> pd.DataFrame:
    """% de graves por año en Arica y el país, con la mezcla de tipos de cada año.

    Para cada año, ``pct_tipo_<tipo>`` es el % de los siniestros del año que
    son de ese tipo. Exige que cada celda año × tipo tenga ``MINIMO_PUBLICAR``
    siniestros o más, porque con ``n`` y el % de cada año se despejaría el
    conteo del tipo.
    """
    es_arica = base["region"] == REGION_ARICA
    bloques = []
    for ambito, datos in {AMBITO_ARICA: base[es_arica], AMBITO_PAIS: base}.items():
        cuenta = exigir_celdas_publicables(contar(datos, "anio"))
        por_tipo = (
            datos.groupby(["anio", "tipo_grupo"], observed=True)
            .size()
            .unstack(fill_value=0)
        ).reindex(columns=tipos, fill_value=0)
        if (por_tipo[tipos] < MINIMO_PUBLICAR).any().any():
            raise ValueError("hay celdas año × tipo con n < 10")
        mezcla = por_tipo[tipos].div(por_tipo.sum(axis=1), axis=0) * 100
        mezcla.columns = [f"pct_tipo_{t.lower().replace(' ', '_')}" for t in tipos]
        bloque = con_wilson(cuenta).merge(mezcla.reset_index(), on="anio")
        bloque.insert(0, "ambito", ambito)
        bloques.append(bloque)
    tabla = pd.concat(bloques, ignore_index=True)
    contraste = comparar(
        contar(base[es_arica], "anio"),
        contar(base[~es_arica], "anio"),
        "anio",
        "más grave que el resto del país",
        "menos grave que el resto del país",
    ).rename(
        columns={
            "pct_resto": "pct_resto_pais",
            "dif_pp": "dif_arica_pp",
            "dif_lo": "dif_arica_lo",
            "dif_hi": "dif_arica_hi",
            "q_valor": "q_arica",
            "etiqueta": "etiqueta_arica",
        }
    )
    tabla = tabla.merge(
        contraste.assign(ambito=AMBITO_ARICA), on=["ambito", "anio"], how="left"
    )
    return tabla.sort_values(["ambito", "anio"]).reset_index(drop=True)


def tendencia_cochran_armitage(graves, n, puntaje) -> tuple[float, float]:
    """Prueba de tendencia lineal de una proporción entre grupos ordenados.

    Devuelve la pendiente (pp por unidad de ``puntaje``) y el valor p
    bilateral de Cochran-Armitage.
    """
    graves = np.asarray(graves, dtype=float)
    n = np.asarray(n, dtype=float)
    puntaje = np.asarray(puntaje, dtype=float)
    proporcion = graves.sum() / n.sum()
    media = (n * puntaje).sum() / n.sum()
    numerador = (graves - n * proporcion) @ (puntaje - media)
    varianza = proporcion * (1 - proporcion) * (n * (puntaje - media) ** 2).sum()
    z = numerador / np.sqrt(varianza)
    pendiente = ((n * (puntaje - media)) @ (graves / n)) / (
        n * (puntaje - media) ** 2
    ).sum()
    return float(pendiente * 100), float(2 * norm.sf(abs(z)))


# --- Hexágonos ya publicados en la tarea 5 (no se recalcula Gi*) ----------------


def tabla_hexagonos_arica(hex_arica: pd.DataFrame) -> pd.DataFrame:
    """Hexágonos de Arica con n >= 10, tomados de ``e03_hot_spots_hex.csv``.

    No recalcula Gi*: solo reutiliza ``clase`` (por % de graves suavizado) y
    ``clase_conteo`` (por conteo de graves) de la tarea 5 y les agrega el IC
    de Wilson y la comparación con el resto de Arica (q de
    Benjamini-Hochberg sobre todos los hexágonos publicados). No agrega
    ninguna grilla ni ningún hexágono nuevo.
    """
    publicados = hex_arica[hex_arica["n"] >= MINIMO_PUBLICAR].copy()
    publicados = publicados.reset_index(drop=True)
    cuenta = publicados[["hex_id", "n", "graves"]].astype({"graves": int})
    total_n = int(cuenta["n"].sum())
    total_graves = int(cuenta["graves"].sum())
    resto = cuenta.assign(
        n=total_n - cuenta["n"], graves=total_graves - cuenta["graves"]
    )
    contraste = comparar(
        cuenta,
        resto,
        "hex_id",
        "más grave que el resto de los hexágonos",
        "menos grave que el resto de los hexágonos",
    ).rename(columns={"pct_resto": "pct_resto_hexagonos"})
    salida = publicados[["hex_id", "lado_m", "lat_centro", "lon_centro"]].copy()
    salida = salida.merge(con_wilson(cuenta), on="hex_id").merge(contraste, on="hex_id")
    salida["es_caliente_tasa"] = (publicados["clase"] == "caliente").to_numpy()
    salida["es_caliente_conteo"] = (publicados["clase_conteo"] == "caliente").to_numpy()
    salida["es_frio_tasa"] = (publicados["clase"] == "frio").to_numpy()
    return salida.sort_values(
        ["es_caliente_tasa", "pct_grave"], ascending=False
    ).reset_index(drop=True)


def resumen_hexagonos_region(
    hex_pais: pd.DataFrame, region: pd.DataFrame
) -> pd.DataFrame:
    """Cuántos hexágonos calientes tiene cada región del país (sin Arica).

    Usa ``e03_hot_spots_hex_pais.csv`` (1 km) y los siniestros de cada región
    de ``tabla_region``. Son conteos de hexágonos, no de siniestros.
    """
    publicados = hex_pais[hex_pais["n"] >= MINIMO_PUBLICAR]
    por_region = (
        publicados.groupby("region")
        .agg(
            hexagonos_publicados=("hex_id", "size"),
            hex_calientes_tasa=("clase", lambda s: int((s == "caliente").sum())),
            hex_frios_tasa=("clase", lambda s: int((s == "frio").sum())),
            hex_calientes_conteo=(
                "clase_conteo",
                lambda s: int((s == "caliente").sum()),
            ),
        )
        .reset_index()
    )
    n_region = region[["region", "n"]]
    salida = por_region.merge(n_region, on="region", how="left")
    salida["hex_calientes_conteo_por_10k"] = (
        salida["hex_calientes_conteo"] / salida["n"] * 1e4
    )
    return salida.sort_values("hex_calientes_conteo", ascending=False).reset_index(
        drop=True
    )
