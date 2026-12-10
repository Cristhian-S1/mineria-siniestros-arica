"""Pruebas de la base nacional, las vistas y el protocolo de evaluación."""

import json

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

from siniestros.config import PROHIBIDAS

REGION_ARICA = "Arica y Parinacota"

# Columnas que la base nacional debe reproducir de vista_clasificacion.csv.
# Quedan fuera las de OpenStreetMap (solo existen en Arica), dist_via_cat
# (también de OSM), particion (la asigna asignar_particion) y comuna_grupo:
# junta Putre y General Lagos en "Parinacota", una regla propia de Arica que
# en lo nacional se reemplaza por region y comuna.
COLUMNAS_REPRODUCIDAS = [
    "grave",
    "anio",
    "hora",
    "mes",
    "dia_semana",
    "zona",
    "en_ruta",
    "periodo_covid",
    "tipo_grupo",
    "causa_grupo",
    "ubicacion_grupo",
    "bicicleta",
    "motocicleta",
    "con_conductor",
    "sexo_conductor",
    "edad_conductor",
    "edad_desconocida",
    "vehiculo_grupo",
    "simetria_vehicular",
]

VARIABLES_EXTRA = [
    "tipo_detalle",
    "causa_detalle",
    "ubicacion_detalle",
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

PREFIJOS_PROHIBIDOS = ("n_personas", "n_pasajeros", "fallec", "lesion", "grave")


def _es_arica(base: pd.DataFrame) -> pd.Series:
    return base["region"] == REGION_ARICA


def test_arica_reproduce_vista(base_nacional, vista_arica):
    """Las filas de Arica de la base nacional reproducen la vista actual.

    Se compara por ``id_siniestro`` cada columna de ``COLUMNAS_REPRODUCIDAS``
    (ver arriba qué columnas quedan fuera y por qué). Cada una debe coincidir
    en al menos el 99 % de las filas; si no, el mensaje nombra la columna.
    """
    arica = base_nacional[_es_arica(base_nacional)]
    unidas = arica.merge(
        vista_arica,
        on="id_siniestro",
        how="inner",
        suffixes=("_nac", "_vista"),
        validate="one_to_one",
    )
    assert len(unidas) == len(vista_arica) == 6129

    tasas = {}
    for columna in COLUMNAS_REPRODUCIDAS:
        nacional = unidas[f"{columna}_nac"]
        actual = unidas[f"{columna}_vista"]
        if pd.api.types.is_numeric_dtype(actual):
            iguales = np.isclose(
                nacional.astype(float), actual.astype(float), equal_nan=True
            )
        else:
            iguales = nacional.astype(str).to_numpy() == actual.astype(str).to_numpy()
        tasas[columna] = float(np.mean(iguales))

    bajo_99 = {columna: tasa for columna, tasa in tasas.items() if tasa < 0.99}
    assert not bajo_99, f"columnas que no reproducen la vista: {bajo_99}"


def test_totales_nacionales(base_nacional):
    assert len(base_nacional) == 367_527
    assert base_nacional["id_siniestro"].is_unique
    assert base_nacional["anio"].between(2020, 2024).all()
    arica = base_nacional[_es_arica(base_nacional)]
    assert len(arica) == 6_129
    assert arica["grave"].mean() == pytest.approx(0.1176, abs=0.001)


def test_prueba_arica_fuera_de_entrenamiento(base_con_particion, vista_arica):
    base = base_con_particion.set_index("id_siniestro")
    ids_prueba = vista_arica.loc[vista_arica["particion"] == "prueba", "id_siniestro"]
    assert len(ids_prueba) == 1_226
    assert (base.loc[ids_prueba, "particion"] == "prueba").all()

    ids_entrenamiento = vista_arica.loc[
        vista_arica["particion"] == "entrenamiento", "id_siniestro"
    ]
    assert (base.loc[ids_entrenamiento, "particion"] == "entrenamiento").all()
    assert set(base["particion"]) == {"entrenamiento", "prueba"}

    resto = base[base["region"] != REGION_ARICA]
    pct_prueba = (resto["particion"] == "prueba").groupby(resto["anio"]).mean()
    assert ((pct_prueba - 0.20).abs() <= 0.005).all(), pct_prueba.to_dict()


def test_vistas_sin_prohibidas():
    from exp.vistas import VISTAS

    nombres_minimos = {
        "base",
        "base+parte",
        "base+osm+parte",
        "base+conductor+osm+parte",
        "antes_del_hecho",
        "minima_parte",
        "solo_conductor",
        "solo_osm",
        "nacional_base+parte",
    }
    assert nombres_minimos <= set(VISTAS)
    assert len(VISTAS["minima_parte"]) <= 6

    for nombre, columnas in VISTAS.items():
        assert len(columnas) == len(set(columnas)), f"{nombre} repite columnas"
        prohibidas = set(columnas) & PROHIBIDAS
        assert not prohibidas, f"{nombre} usa {prohibidas}"
        con_prefijo = [c for c in columnas if c.startswith(PREFIJOS_PROHIBIDOS)]
        assert not con_prefijo, f"{nombre} usa {con_prefijo}"

    # Las variables extra de la base nacional entran en alguna vista y, por lo
    # tanto, pasan por los controles anteriores.
    usadas = {columna for columnas in VISTAS.values() for columna in columnas}
    assert set(VARIABLES_EXTRA) <= usadas

    antes = set(VISTAS["antes_del_hecho"])
    assert not antes & {"tipo_grupo", "causa_grupo", "tipo_detalle", "causa_detalle"}


def test_vistas_existen_en_los_datos(base_nacional, vista_arica):
    from exp.vistas import VISTAS, VISTAS_NACIONALES

    columnas_disponibles = set(base_nacional.columns) | set(vista_arica.columns)
    for nombre, columnas in VISTAS.items():
        faltan = set(columnas) - columnas_disponibles
        assert not faltan, f"{nombre}: faltan {faltan}"
    for nombre in VISTAS_NACIONALES:
        faltan = set(VISTAS[nombre]) - set(base_nacional.columns)
        assert not faltan, f"{nombre} no se puede armar con lo nacional: {faltan}"


class _Espia:
    """Estimador que anota los ids con que se ajusta y con que predice."""

    def __init__(self, ajustes: list, predicciones: list):
        self.ajustes = ajustes
        self.predicciones = predicciones

    def fit(self, X, y):
        self.ajustes.append(set(X.index))
        self.tasa_ = float(np.mean(y))
        return self

    def predict_proba(self, X):
        self.predicciones.append(set(X.index))
        prob = np.full(len(X), self.tasa_)
        return np.column_stack([1 - prob, prob])


def test_cv_arica_no_usa_prueba(base_con_particion):
    from exp.protocolo import cv_arica, validacion_temporal
    from exp.vistas import VISTAS

    columnas = VISTAS["nacional_base+parte"]
    base = base_con_particion.set_index("id_siniestro")
    es_arica = base["region"] == REGION_ARICA
    es_entrenamiento = base["particion"] == "entrenamiento"
    ids_prueba_arica = set(base.index[es_arica & ~es_entrenamiento])

    arica = base[es_arica & es_entrenamiento]
    extra = base[~es_arica & es_entrenamiento].sample(3_000, random_state=42)

    ajustes, predicciones = [], []
    prob = cv_arica(
        lambda: _Espia(ajustes, predicciones),
        arica[columnas],
        arica["grave"],
        extra[columnas],
        extra["grave"],
    )
    assert prob.shape == (len(arica),)
    assert len(ajustes) == 5
    for ids_ajuste, ids_prediccion in zip(ajustes, predicciones):
        assert not ids_ajuste & ids_prueba_arica
        assert not ids_ajuste & ids_prediccion
        assert set(extra.index) <= ids_ajuste
        assert not ids_prediccion & set(extra.index)
    assert set().union(*predicciones) == set(arica.index)

    ajustes, predicciones = [], []
    prob_2024 = validacion_temporal(
        lambda: _Espia(ajustes, predicciones),
        arica[columnas],
        arica["grave"],
        arica["anio"],
        extra[columnas],
        extra["grave"],
        extra["anio"],
    )
    assert prob_2024.shape == ((arica["anio"] == 2024).sum(),)
    assert len(ajustes) == 1
    assert not ajustes[0] & ids_prueba_arica
    anios_ajuste = pd.concat([arica["anio"], extra["anio"]]).loc[list(ajustes[0])]
    assert anios_ajuste.max() <= 2023
    assert predicciones[0] == set(arica.index[arica["anio"] == 2024])


def test_bootstrap_pareado():
    from exp.protocolo import bootstrap_pareado

    generador = np.random.default_rng(0)
    y = (generador.random(600) < 0.15).astype(int)
    prob = generador.random(600)

    igual = bootstrap_pareado(y, prob, prob, n=300)
    assert igual["diferencia"] == 0
    assert igual["clara"] is False
    assert set(igual) >= {"diferencia", "ic_inf", "ic_sup", "clara"}

    distinto = bootstrap_pareado(y, y.astype(float), prob, n=300)
    assert distinto["diferencia"] > 0
    assert distinto["clara"] is True
    assert distinto["ic_inf"] > 0


def test_precision_a_recall():
    from exp.protocolo import precision_a_recall

    y = np.array([0, 0, 1, 1, 0, 1, 0, 0, 0, 1])
    assert precision_a_recall(y, y.astype(float)) == pytest.approx(1.0)
    # Con una probabilidad constante la precisión es la tasa base.
    assert precision_a_recall(y, np.full(10, 0.3)) == pytest.approx(0.4)


def test_candado_prueba(tmp_path):
    from exp.protocolo import abrir_prueba

    with pytest.raises(RuntimeError):
        abrir_prueba("clasificacion", tmp_path / "no_existe.json")

    ruta = tmp_path / "finalistas.json"
    ruta.write_text(json.dumps({"clustering": [{"k": 4}]}), encoding="utf-8")
    with pytest.raises(RuntimeError):
        abrir_prueba("clasificacion", ruta)
    assert abrir_prueba("clustering", ruta) == [{"k": 4}]


def test_modelo_nacional_predice_arica(base_con_particion):
    from exp.vistas import VISTAS

    columnas = VISTAS["nacional_base+parte"]
    base = base_con_particion
    es_arica = base["region"] == REGION_ARICA
    nacional = base[~es_arica & (base["particion"] == "entrenamiento")]
    muestra = nacional.sample(5_000, random_state=42)

    modelo = make_pipeline(
        OneHotEncoder(handle_unknown="ignore"),
        LogisticRegression(max_iter=1_000),
    )
    modelo.fit(muestra[columnas].astype(str), muestra["grave"])
    prob = modelo.predict_proba(base.loc[es_arica, columnas].astype(str))[:, 1]
    assert prob.shape == (6_129,)
    assert np.isfinite(prob).all()
    assert ((prob >= 0) & (prob <= 1)).all()


def test_registrar_valida_columnas(tmp_path):
    from exp.registro import COLUMNAS_REGISTRO, registrar

    ruta = tmp_path / "registro.csv"
    fila = {columna: "x" for columna in COLUMNAS_REGISTRO}
    fila.update({"valor_cv": 0.38, "sd_cv": 0.02, "segundos": 1.5})
    registrar(fila, ruta)
    registrar({**fila, "id": "y"}, ruta)
    registro = pd.read_csv(ruta, encoding="utf-8-sig")
    assert list(registro.columns) == list(COLUMNAS_REGISTRO)
    assert len(registro) == 2

    incompleta = dict(fila)
    del incompleta["metrica"]
    with pytest.raises(ValueError):
        registrar(incompleta, ruta)


def _personas_sinteticas() -> pd.DataFrame:
    """Accidente 1: conductor en sedán, pasajero en camión y un peatón.

    Accidente 2: solo un pasajero en bus y un peatón (sin conductor).
    """
    filas = [
        (2021, 1, 10, "CONDUCTOR", "MASCULINO", 40, "Automóvil", "PARTICULAR"),
        (2021, 1, 11, "PASAJERO", "FEMENINO", 30, "Camión", "CARGA NORMAL"),
        (2021, 1, 12, "PEATON", "MASCULINO", 70, "Peatón", np.nan),
        (2021, 2, 20, "PASAJERO", "FEMENINO", 25, "Bus/Taxibus", "SERV.INTERURBANO"),
        (2021, 2, 21, "PEATON", "MASCULINO", 999, "Peatón", np.nan),
    ]
    columnas = [
        "Año",
        "Idaccidente",
        "ObjectId",
        "Calidad",
        "Sexo",
        "Edad",
        "Categoria_CONASET",
        "Servicio",
    ]
    return pd.DataFrame(filas, columns=columnas)


def test_variables_extra_solo_conductores(base_nacional):
    from exp.base_nacional import resumir_conductores

    resumen = resumir_conductores(_personas_sinteticas()).set_index("id_siniestro")
    accidente = resumen.loc[1]
    assert accidente["n_vehiculos"] == 1
    assert accidente["hay_pesado"] == 0
    assert accidente["hay_bus"] == 0
    assert accidente["servicio_grupo"] == "particular"
    assert accidente["edad_conductor_min"] == accidente["edad_conductor_max"] == 40
    assert accidente["n_conductores_hombres"] == 1
    assert accidente["simetria_vehicular"] == "un_conductor"
    # El accidente sin conductor no aporta fila: pasajeros y peatones no
    # cuentan como vehículos.
    assert 2 not in resumen.index

    sin_conductor = base_nacional[base_nacional["con_conductor"] == 0]
    assert (sin_conductor["n_vehiculos"] == 0).all()
    for columna in ["hay_pesado", "hay_bus", "hay_moto", "hay_bici"]:
        assert (sin_conductor[columna] == 0).all()
    assert (sin_conductor["servicio_grupo"] == "sin_conductor").all()
    con_conductor = base_nacional[base_nacional["con_conductor"] == 1]
    assert (con_conductor["n_vehiculos"] >= 1).all()
    assert (
        con_conductor["n_conductores_hombres"] <= con_conductor["n_vehiculos"]
    ).all()


def _personas_masa() -> pd.DataFrame:
    """Accidentes para la asimetría de masa (solo cuentan los conductores).

    1: auto y moto conductores, más un pasajero de camión (no cuenta).
    2: un solo conductor en camión.
    3: camión y camioneta conductores, más un peatón.
    4: auto y camioneta conductores.
    5: bicicleta y bus conductores.
    6: auto y un vehículo dado a la fuga.
    """
    filas = [
        (2022, 1, 10, "CONDUCTOR", "MASCULINO", 40, "Automóvil", "PARTICULAR"),
        (2022, 1, 11, "CONDUCTOR", "MASCULINO", 22, "Motocicleta", "PARTICULAR"),
        (2022, 1, 12, "PASAJERO", "FEMENINO", 30, "Camión", "CARGA NORMAL"),
        (2022, 2, 20, "CONDUCTOR", "MASCULINO", 50, "Camión", "CARGA NORMAL"),
        (2022, 3, 30, "CONDUCTOR", "MASCULINO", 45, "Camión", "CARGA NORMAL"),
        (2022, 3, 31, "CONDUCTOR", "FEMENINO", 35, "Camioneta", "PARTICULAR"),
        (2022, 3, 32, "PEATON", "MASCULINO", 70, "Peatón", np.nan),
        (2022, 4, 40, "CONDUCTOR", "FEMENINO", 28, "Automóvil", "PARTICULAR"),
        (2022, 4, 41, "CONDUCTOR", "MASCULINO", 33, "Camioneta", "PARTICULAR"),
        (2022, 5, 50, "CONDUCTOR", "MASCULINO", 19, "Bicicleta", "PARTICULAR"),
        (2022, 5, 51, "CONDUCTOR", "MASCULINO", 52, "Bus/Taxibus", "SERV.INTERURBANO"),
        (2022, 6, 60, "CONDUCTOR", "MASCULINO", 60, "Automóvil", "PARTICULAR"),
        (
            2022,
            6,
            61,
            "CONDUCTOR",
            "MASCULINO",
            999,
            "Dado a la fuga",
            "DADO A LA FUGA",
        ),
    ]
    columnas = [
        "Año",
        "Idaccidente",
        "ObjectId",
        "Calidad",
        "Sexo",
        "Edad",
        "Categoria_CONASET",
        "Servicio",
    ]
    return pd.DataFrame(filas, columns=columnas)


def test_asimetria_y_categoria_solo_conductores(base_nacional):
    from exp.base_nacional import resumir_conductores

    resumen = resumir_conductores(_personas_masa()).set_index("id_siniestro")
    asimetria = resumen["asimetria_masa"].to_dict()
    assert asimetria == {
        1: "dos_ruedas_con_liviano",  # el pasajero del camión no cuenta
        2: "un_vehiculo",
        3: "liviano_con_pesado",
        4: "solo_livianos",
        5: "dos_ruedas_con_pesado",
        6: "otra_combinacion",
    }
    categoria = resumen["categoria_detalle"].to_dict()
    assert categoria[1] == "AUTOMOVIL+MOTOCICLETA"
    assert categoria[2] == "CAMION"
    assert categoria[3] == "CAMION+CAMIONETA"
    assert categoria[5] == "BICICLETA+BUS/TAXIBUS"
    assert categoria[6] == "AUTOMOVIL+DADO A LA FUGA"

    sin_conductor = base_nacional["con_conductor"] == 0
    assert (base_nacional.loc[sin_conductor, "asimetria_masa"] == "sin_conductor").all()
    assert (
        base_nacional.loc[sin_conductor, "categoria_detalle"] == "sin_conductor"
    ).all()
    un_vehiculo = base_nacional["n_vehiculos"] == 1
    assert (base_nacional.loc[un_vehiculo, "asimetria_masa"] == "un_vehiculo").all()
    assert base_nacional["asimetria_masa"].notna().all()
    assert base_nacional["categoria_detalle"].notna().all()


def test_n_vehiculos_igual_a_conductores_registrados(base_nacional, ruta_personas):
    """``n_vehiculos`` es exactamente el número de filas CONDUCTOR del crudo."""

    personas = pd.read_csv(
        ruta_personas,
        encoding="utf-8-sig",
        usecols=["Año", "Idaccidente", "Calidad"],
    )
    conductores = personas[personas["Calidad"] == "CONDUCTOR"]
    conteo = conductores.groupby(["Año", "Idaccidente"]).size()
    conteo.index = conteo.index.set_names(["anio", "id_siniestro"])
    esperado = (
        base_nacional.set_index(["anio", "id_siniestro"])
        .index.to_frame(index=False)
        .merge(conteo.rename("esperado").reset_index(), how="left")
        .fillna({"esperado": 0})
    )
    obtenido = base_nacional["n_vehiculos"].to_numpy()
    assert (obtenido == esperado["esperado"].to_numpy()).all()


def test_metrica_subgrupo():
    from exp.protocolo import metricas_subgrupo

    generador = np.random.default_rng(1)
    tipos = np.array(["COLISION", "CHOQUE", "ATROPELLO", "VOLCADURA"])
    tipo = pd.Series(generador.choice(tipos, size=400))
    y = (generador.random(400) < 0.2).astype(int)
    prob = np.clip(y * 0.3 + generador.random(400) * 0.7, 0, 1)

    resultado = metricas_subgrupo(y, prob, tipo, ("COLISION", "CHOQUE"), umbral=0.5)
    mascara = tipo.isin(["COLISION", "CHOQUE"]).to_numpy()
    assert resultado["n"] == mascara.sum()
    assert resultado["graves"] == y[mascara].sum()
    esperado = average_precision_score(y[mascara], prob[mascara])
    assert resultado["pr_auc"] == pytest.approx(esperado)
    detectados = ((prob >= 0.5) & (y == 1) & mascara).sum()
    assert resultado["recall"] == pytest.approx(detectados / y[mascara].sum())
    assert "precision" in resultado

    sin_umbral = metricas_subgrupo(y, prob, tipo, ("COLISION", "CHOQUE"))
    assert "recall" not in sin_umbral


def test_auditar_coordenadas(base_nacional):
    from exp.base_nacional import auditar_coordenadas

    auditoria = auditar_coordenadas(base_nacional)
    assert {"anio", "region", "n"} <= set(auditoria.columns)
    assert auditoria["n"].sum() == len(base_nacional)
    assert auditoria.attrs["par_elegido"] in {"Latitud/longitud", "lat/lon"}


def test_interacciones_y_segmento_usan_columnas_de_las_vistas():
    from exp.vistas import INTERACCIONES, SEGMENTO_COLISIONES_CHOQUES, VISTAS

    columnas = set(VISTAS["arica_detalle+composicion"])
    for nombre, par in INTERACCIONES.items():
        assert set(par) <= columnas, f"{nombre} usa columnas fuera de la vista"
        assert not set(par) & PROHIBIDAS, nombre
    assert set(SEGMENTO_COLISIONES_CHOQUES) == {"COLISION", "CHOQUE"}
