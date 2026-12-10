"""Pruebas de ``exp.modelos``: algoritmos, tratamientos del desbalance y
corrección de la tasa base."""

import numpy as np
import pandas as pd
import pytest
from imblearn.pipeline import Pipeline as PipelineImblearn

COLUMNAS_CAT = ["tipo", "zona", "dia_semana"]
COLUMNAS_NUM = ["hora", "edad", "motocicleta"]

# Hiperparámetros pequeños para que la prueba de todas las combinaciones sea
# rápida. No son los de los experimentos.
PARAMS_RAPIDOS = {
    "random_forest": {"n_estimators": 15},
    "hgb": {"max_iter": 20},
    "lightgbm": {"n_estimators": 20},
    "catboost": {"iterations": 20},
    "xgboost": {"n_estimators": 20},
    "ebm": {"outer_bags": 1, "max_rounds": 30, "interactions": 0},
    "balanced_rf": {"n_estimators": 15},
    "easy_ensemble": {"max_iter": 20, "n_estimadores": 2},
}

REMUESTREOS = [
    "smotenc_parcial",
    "oversampling",
    "submuestreo_1a1",
    "submuestreo_1a2",
    "submuestreo_1a4",
    "submuestreo_1a8",
    "tomek",
    "enn",
    "one_sided",
    "nearmiss",
    "cluster_centroids",
    "instance_hardness",
    "smote_tomek",
    "smote_enn",
]


def _datos_mixtos(n: int = 600, positivos: int = 60, semilla: int = 0):
    """Filas sintéticas con categóricas, numéricas, una binaria y nulos."""
    generador = np.random.default_rng(semilla)
    y = np.zeros(n, dtype=int)
    y[generador.choice(n, size=positivos, replace=False)] = 1
    tipo = np.where(
        y == 1,
        generador.choice(["ATROPELLO", "VOLCADURA", "COLISION"], size=n),
        generador.choice(["COLISION", "CHOQUE", "OTRO"], size=n),
    )
    edad = generador.normal(40, 12, size=n)
    edad[generador.random(n) < 0.05] = np.nan
    X = pd.DataFrame(
        {
            "tipo": tipo,
            "zona": generador.choice(["URBANA", "RURAL"], size=n),
            "dia_semana": generador.choice(
                ["Lunes", "Martes", "Sábado", "Domingo"], size=n
            ),
            "hora": generador.integers(0, 24, size=n),
            "edad": edad,
            "motocicleta": (generador.random(n) < 0.1).astype(int),
        }
    )
    return X, pd.Series(y, name="grave")


def _params(algoritmo: str) -> dict:
    return dict(PARAMS_RAPIDOS.get(algoritmo, {}))


def test_crear_modelo_todas_las_combinaciones():
    from exp.modelos import ALGORITMOS, TRATAMIENTOS, crear_modelo

    X, y = _datos_mixtos()
    validas = []
    for algoritmo in ALGORITMOS:
        for tratamiento in TRATAMIENTOS:
            try:
                modelo = crear_modelo(
                    algoritmo,
                    tratamiento,
                    COLUMNAS_CAT,
                    COLUMNAS_NUM,
                    _params(algoritmo),
                )
            except ValueError:
                continue
            modelo.fit(X, y)
            prob = modelo.predict_proba(X)[:, 1]
            assert prob.shape == (len(X),), (algoritmo, tratamiento)
            assert np.isfinite(prob).all(), (algoritmo, tratamiento)
            assert ((prob >= 0) & (prob <= 1)).all(), (algoritmo, tratamiento)
            validas.append((algoritmo, tratamiento))

    # HGB admite todos los tratamientos salvo los propios de boosting
    # con pérdida o escala configurable.
    for tratamiento in TRATAMIENTOS:
        if tratamiento in {"focal", "scale_pos_weight"}:
            assert ("hgb", tratamiento) not in validas
        else:
            assert ("hgb", tratamiento) in validas, tratamiento
    assert ("lightgbm", "focal") in validas
    assert ("lightgbm", "scale_pos_weight") in validas
    assert ("easy_ensemble", "sin_corregir") in validas
    assert ("balanced_rf", "sin_corregir") in validas
    for algoritmo in ("logistica", "arbol", "random_forest", "naive_bayes", "ebm"):
        assert (algoritmo, "sin_corregir") in validas
        assert (algoritmo, "submuestreo_1a4") in validas
    assert ("catboost", "pesos_moderados") in validas
    assert len(validas) >= 140


def test_combinaciones_no_validas():
    from exp.modelos import crear_modelo

    no_validas = [
        ("hgb", "focal", {}),
        ("logistica", "scale_pos_weight", {}),
        # LightGBM usa categóricas nativas: sin codificar no hay distancias.
        ("lightgbm", "nearmiss", {}),
        ("catboost", "enn", {}),
        ("naive_bayes", "tomek", {}),
        ("balanced_rf", "submuestreo_1a4", {}),
        ("easy_ensemble", "class_weight", {}),
        ("hgb", "tomek", {"sampling_strategy": 0.5}),
        ("hgb", "no_existe", {}),
        ("no_existe", "sin_corregir", {}),
    ]
    for algoritmo, tratamiento, params in no_validas:
        with pytest.raises(ValueError):
            crear_modelo(algoritmo, tratamiento, COLUMNAS_CAT, COLUMNAS_NUM, params)
    # Con one-hot explícito, LightGBM sí admite los métodos de vecinos.
    crear_modelo(
        "lightgbm", "nearmiss", COLUMNAS_CAT, COLUMNAS_NUM, {"codificacion": "onehot"}
    )


def test_smotenc_no_con_nacional():
    from exp.modelos import crear_modelo

    with pytest.raises(ValueError):
        crear_modelo(
            "hgb",
            "smotenc_parcial",
            COLUMNAS_CAT,
            COLUMNAS_NUM,
            params={"n_filas": 300_000},
        )
    # SMOTENC necesita al menos una variable continua.
    with pytest.raises(ValueError):
        crear_modelo("hgb", "smotenc_parcial", COLUMNAS_CAT, [])


def test_smotenc_candado_por_filas_al_ajustar(monkeypatch):
    """El candado no depende de ``params["n_filas"]``: se revisa al ajustar."""
    import exp.modelos as modelos

    X, y = _datos_mixtos()
    modelo = modelos.crear_modelo("hgb", "smotenc_parcial", COLUMNAS_CAT, COLUMNAS_NUM)
    monkeypatch.setattr(modelos, "LIMITE_FILAS_SMOTENC", len(X) - 1)
    with pytest.raises(ValueError, match="SMOTENC"):
        modelo.fit(X, y)
    # Bajo el límite ajusta normal.
    monkeypatch.setattr(modelos, "LIMITE_FILAS_SMOTENC", len(X))
    modelo.fit(X, y)


def test_remuestreo_dentro_del_pipeline():
    from exp.modelos import crear_modelo

    for tratamiento in REMUESTREOS:
        modelo = crear_modelo("hgb", tratamiento, COLUMNAS_CAT, COLUMNAS_NUM)
        assert isinstance(modelo, PipelineImblearn), tratamiento
        assert "remuestreo" in modelo.named_steps, tratamiento
        assert list(modelo.named_steps)[-1] == "modelo"


def test_submuestreo_razon():
    from exp.modelos import crear_modelo

    X, y = _datos_mixtos(n=1_000, positivos=100, semilla=3)
    modelo = crear_modelo("hgb", "submuestreo_1a4", COLUMNAS_CAT, COLUMNAS_NUM)
    muestreador = modelo.named_steps["remuestreo"]
    _, y_remuestreo = muestreador.fit_resample(X, y)
    assert (y_remuestreo == 1).sum() == 100
    assert (y_remuestreo == 0).sum() == 400


def test_sampling_strategy_sobrescribe_la_razon():
    from exp.modelos import crear_modelo

    X, y = _datos_mixtos(n=1_000, positivos=100, semilla=4)
    modelo = crear_modelo(
        "hgb",
        "oversampling",
        COLUMNAS_CAT,
        COLUMNAS_NUM,
        params={"sampling_strategy": 0.4},
    )
    muestreador = modelo.named_steps["remuestreo"]
    assert muestreador.sampling_strategy == 0.4
    _, y_remuestreo = muestreador.fit_resample(X, y)
    assert (y_remuestreo == 1).sum() == 360
    assert (y_remuestreo == 0).sum() == 900


def test_corregir_tasa_base():
    from exp.modelos import corregir_tasa_base

    prob = np.array([0.01, 0.2, 0.5, 0.9])
    assert np.allclose(corregir_tasa_base(prob, 0.3, 0.3), prob)
    corregida = corregir_tasa_base(np.array([0.5]), 0.118, 0.5)
    assert corregida[0] == pytest.approx(0.118, abs=1e-9)
    # La corrección es monótona: no cambia el orden ni la PR-AUC.
    assert np.all(np.diff(corregir_tasa_base(prob, 0.118, 0.5)) > 0)


def test_perdida_focal_gamma_cero_es_log_loss():
    from exp.modelos import PerdidaFocal

    generador = np.random.default_rng(5)
    y = (generador.random(200) < 0.3).astype(float)
    margen = generador.normal(0, 2, size=200)
    gradiente, hessiano = PerdidaFocal(gamma=0.0)(y, margen)
    prob = 1 / (1 + np.exp(-margen))
    assert np.allclose(gradiente, prob - y)
    assert np.allclose(hessiano, prob * (1 - prob))

    # Con gamma = 1 el gradiente coincide con la derivada numérica.
    def perdida(m):
        p = 1 / (1 + np.exp(-m))
        pt = np.where(y == 1, p, 1 - p)
        return -((1 - pt) ** 1.0) * np.log(pt)

    paso = 1e-5
    numerico = (perdida(margen + paso) - perdida(margen - paso)) / (2 * paso)
    gradiente_focal, _ = PerdidaFocal(gamma=1.0)(y, margen)
    assert np.allclose(gradiente_focal, numerico, atol=1e-5)


def test_modelo_segmentado_solo_ajusta_y_predice_el_segmento():
    from exp.modelos import ModeloSegmentado, crear_modelo

    X, y = _datos_mixtos(semilla=6)
    base = crear_modelo("logistica", "sin_corregir", COLUMNAS_CAT, COLUMNAS_NUM)
    modelo = ModeloSegmentado(base, columna="tipo", valores=("COLISION", "CHOQUE"))
    modelo.fit(X, y)
    prob = modelo.predict_proba(X)[:, 1]
    en_segmento = X["tipo"].isin(["COLISION", "CHOQUE"]).to_numpy()
    assert np.isnan(prob[~en_segmento]).all()
    assert np.isfinite(prob[en_segmento]).all()
    assert modelo.n_filas_ajuste_ == en_segmento.sum()


def test_preparar_variables_hora_e_interacciones():
    from exp.modelos import PrepararVariables

    X, y = _datos_mixtos(semilla=7)
    preparador = PrepararVariables(
        COLUMNAS_CAT,
        COLUMNAS_NUM,
        hora="ciclica_franjas",
        interacciones=(("tipo", "zona"),),
        derivadas=True,
    )
    salida = preparador.fit_transform(X, y)
    assert "hora" not in salida.columns
    assert {"hora_sin", "hora_cos", "franja_horaria"} <= set(salida.columns)
    assert {"tipo_x_zona", "noche", "fin_de_semana"} <= set(salida.columns)
    assert np.allclose(salida["hora_sin"] ** 2 + salida["hora_cos"] ** 2, 1)
    esperado = X["dia_semana"].isin(["Sábado", "Domingo"]).astype(int)
    assert (salida["fin_de_semana"].to_numpy() == esperado.to_numpy()).all()

    imputador = PrepararVariables(COLUMNAS_CAT, COLUMNAS_NUM, imputar=True)
    imputada = imputador.fit_transform(X, y)
    assert not imputada.isna().any().any()
    assert "edad_nulo" in imputada.columns

    # Arica + país concatenados repiten el índice: debe funcionar igual.
    repetido = pd.concat([X, X])
    nativo = PrepararVariables(
        COLUMNAS_CAT, COLUMNAS_NUM, min_casos=20, como_categoria=True, imputar=True
    )
    salida_repetida = nativo.fit_transform(repetido)
    assert len(salida_repetida) == 2 * len(X)
    assert isinstance(salida_repetida["tipo"].dtype, pd.CategoricalDtype)
