"""Modelos y tratamientos del desbalance de la experimentación (tarea 3).

``crear_modelo(algoritmo, tratamiento, columnas_cat, columnas_num, params)``
devuelve un ``imblearn.pipeline.Pipeline`` sin ajustar, con estos pasos:

1. ``variables``: ``PrepararVariables`` elige las columnas, codifica la hora
   (entera, cíclica o cíclica con franjas), agrega interacciones y variables
   derivadas (``noche``, ``fin_de_semana``) y, si hace falta, imputa nulos.
2. ``remuestreo`` (solo SMOTENC): va antes de codificar, porque SMOTENC
   trabaja con las categóricas sin codificar.
3. ``codificacion``: one-hot (con ``min_frequency``: las categorías con menos
   de ``min_casos`` filas del pliegue se juntan), ordinal con discretización
   (Naive Bayes) o nada (categóricas nativas de LightGBM, CatBoost, EBM, HGB).
4. ``remuestreo`` (el resto de los remuestreos): sobre las variables ya
   codificadas, para que los métodos de vecinos tengan distancias numéricas.
5. ``modelo``: el clasificador, envuelto si el tratamiento lo pide (pesos,
   pérdida focal o ensamble balanceado).

Como todo va en un pipeline, el remuestreo y la agrupación de categorías raras
ocurren dentro de cada pliegue, solo con las filas de ajuste.

Las claves especiales de ``params`` (``sampling_strategy``, ``n_filas``,
``codificacion``, ``hora``, ``interacciones``, ``derivadas``, ``min_casos``,
``max_categorias``, ``peso_positivo``, ``costo_fn``, ``costo_fp``, ``gamma``,
``hilos`` y ``n_estimadores``) configuran el pipeline; el resto son
hiperparámetros del clasificador. Las combinaciones no válidas lanzan
``ValueError``.
"""

import unicodedata

import numpy as np
import pandas as pd
from imblearn.combine import SMOTEENN, SMOTETomek
from imblearn.ensemble import (
    BalancedBaggingClassifier,
    BalancedRandomForestClassifier,
    EasyEnsembleClassifier,
    RUSBoostClassifier,
)
from imblearn.over_sampling import SMOTENC, RandomOverSampler
from imblearn.pipeline import Pipeline
from imblearn.under_sampling import (
    ClusterCentroids,
    EditedNearestNeighbours,
    InstanceHardnessThreshold,
    NearMiss,
    OneSidedSelection,
    RandomUnderSampler,
    TomekLinks,
)
from scipy.special import expit
from scipy.stats import loguniform, randint, uniform
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin, clone
from sklearn.compose import ColumnTransformer, make_column_selector
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold
from sklearn.naive_bayes import CategoricalNB
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import (
    FunctionTransformer,
    KBinsDiscretizer,
    OneHotEncoder,
    OrdinalEncoder,
    StandardScaler,
)
from sklearn.tree import DecisionTreeClassifier

from siniestros.config import SEMILLA

ALGORITMOS = (
    "logistica",
    "arbol",
    "random_forest",
    "hgb",
    "lightgbm",
    "catboost",
    "xgboost",
    "ebm",
    "naive_bayes",
    "balanced_rf",
    "easy_ensemble",
)

TRATAMIENTOS = (
    "sin_corregir",
    "pesos_moderados",
    "class_weight",
    "costo",
    "focal",
    "scale_pos_weight",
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
    "balanced_bagging",
    "rusboost",
)

PESOS = ("pesos_moderados", "class_weight", "costo", "scale_pos_weight")
# Razón por defecto de cada remuestreo (minoría / mayoría después de remuestrear).
RAZONES = {
    "smotenc_parcial": 0.3,
    "oversampling": 0.3,
    "submuestreo_1a1": 1.0,
    "submuestreo_1a2": 0.5,
    "submuestreo_1a4": 0.25,
    "submuestreo_1a8": 0.125,
    "nearmiss": "auto",
    "cluster_centroids": "auto",
    "instance_hardness": "auto",
    "smote_tomek": 0.3,
    "smote_enn": 0.3,
}
# Limpieza de frontera: no tienen una razón que fijar.
SIN_RAZON = ("tomek", "enn", "one_sided")
REMUESTREOS = tuple(RAZONES) + SIN_RAZON
# Métodos que miden distancias entre filas: necesitan variables codificadas.
DE_VECINOS = (
    "tomek",
    "enn",
    "one_sided",
    "nearmiss",
    "cluster_centroids",
    "instance_hardness",
    "smote_tomek",
    "smote_enn",
)
ENSAMBLES = ("balanced_bagging", "rusboost")
BASES_DE_ENSAMBLE = ("logistica", "arbol", "random_forest", "hgb", "xgboost")
CON_SCALE_POS_WEIGHT = ("lightgbm", "xgboost", "catboost")
YA_BALANCEADOS = ("balanced_rf", "easy_ensemble")

CODIFICACION_POR_DEFECTO = {
    "logistica": "onehot",
    "arbol": "onehot",
    "random_forest": "onehot",
    "hgb": "onehot",
    "xgboost": "onehot",
    "balanced_rf": "onehot",
    "easy_ensemble": "onehot",
    "lightgbm": "nativa",
    "catboost": "nativa",
    "ebm": "nativa",
    "naive_bayes": "ordinal",
}
CON_NATIVA = ("hgb", "lightgbm", "catboost", "xgboost", "ebm")
# Algoritmos que reciben las categóricas como dtype ``category`` (los otros
# nativos, CatBoost y EBM, las reciben como texto).
COMO_CATEGORIA = ("hgb", "lightgbm", "xgboost")

# SMOTENC busca vecinos entre todas las filas: con datos nacionales no cabe en
# memoria ni en tiempo (spec 4, «Cómputo»).
LIMITE_FILAS_SMOTENC = 50_000
MIN_CASOS = 20
MAX_CATEGORIAS = 250  # HGB admite hasta 255 categorías por variable
SIN_DATO = "sin_dato"
OTRA = "OTRA"
DIAS_FIN_DE_SEMANA = {"sabado", "domingo"}

CLAVES_ESPECIALES = (
    "sampling_strategy",
    "n_filas",
    "codificacion",
    "hora",
    "interacciones",
    "derivadas",
    "min_casos",
    "max_categorias",
    "peso_positivo",
    "costo_fn",
    "costo_fp",
    "gamma",
    "hilos",
    "n_estimadores",
)


def corregir_tasa_base(
    prob: np.ndarray, tasa_original: float, tasa_entrenamiento: float
) -> np.ndarray:
    """Corrige la probabilidad de un modelo ajustado con otra tasa de graves.

    Tras submuestrear, el modelo aprende la tasa ``tasa_entrenamiento``
    (π_s). La corrección de prior lleva la probabilidad a la tasa original π:
    ``p' = p·r / (p·r + (1 − p))`` con ``r = (π/(1−π)) / (π_s/(1−π_s))``. Es
    monótona, así que no cambia el orden ni la PR-AUC; sí cambia el Brier y el
    umbral.
    """
    prob = np.asarray(prob, dtype=float)
    razon = (tasa_original / (1 - tasa_original)) / (
        tasa_entrenamiento / (1 - tasa_entrenamiento)
    )
    return prob * razon / (prob * razon + (1 - prob))


def _sin_tildes(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def _franja_horaria(hora: pd.Series) -> pd.Series:
    franjas = pd.cut(
        hora,
        bins=[-1, 5, 11, 17, 23],
        labels=["madrugada", "manana", "tarde", "noche"],
    )
    return franjas.astype(object).where(franjas.notna(), SIN_DATO)


class PrepararVariables(TransformerMixin, BaseEstimator):
    """Elige y deriva las variables de entrada del modelo.

    - ``hora``: ``"entera"`` (sin cambio), ``"ciclica"`` (seno y coseno) o
      ``"ciclica_franjas"`` (seno, coseno y franja horaria).
    - ``interacciones``: pares de columnas categóricas o binarias; cada par se
      vuelve una categórica ``a_x_b`` con los dos valores unidos.
    - ``derivadas``: agrega ``noche`` (20 a 6 h) y ``fin_de_semana``.
    - ``imputar``: llena los nulos numéricos con la mediana del ajuste y
      agrega una indicadora ``<columna>_nulo`` por cada columna con nulos.
    - ``min_casos`` y ``max_categorias``: si se dan, las categorías con menos
      filas que ``min_casos`` en el ajuste (o fuera de las ``max_categorias``
      más frecuentes) pasan a ``OTRA``, igual que las desconocidas.
    - ``como_categoria``: devuelve las categóricas con dtype ``category`` y
      categorías fijas (para LightGBM, XGBoost y HGB nativos).

    Las categóricas salen como texto (``object``) y las numéricas como
    números: los pasos siguientes las distinguen por el dtype.
    """

    def __init__(
        self,
        columnas_cat,
        columnas_num,
        hora="entera",
        interacciones=(),
        derivadas=False,
        imputar=False,
        min_casos=None,
        max_categorias=None,
        como_categoria=False,
    ):
        self.columnas_cat = columnas_cat
        self.columnas_num = columnas_num
        self.hora = hora
        self.interacciones = interacciones
        self.derivadas = derivadas
        self.imputar = imputar
        self.min_casos = min_casos
        self.max_categorias = max_categorias
        self.como_categoria = como_categoria

    def _derivar(self, X: pd.DataFrame) -> pd.DataFrame:
        if self.hora not in ("entera", "ciclica", "ciclica_franjas"):
            raise ValueError(f"hora desconocida: {self.hora!r}")
        # Se trabaja por posición: el índice puede venir repetido cuando se
        # concatenan filas de Arica y del país.
        indice = X.index
        X = X.reset_index(drop=True)
        salida = {}
        for columna in self.columnas_cat:
            valores = X[columna].astype(object)
            salida[columna] = valores.where(valores.notna(), SIN_DATO).map(str)
        for columna in self.columnas_num:
            if columna == "hora" and self.hora != "entera":
                angulo = 2 * np.pi * X["hora"].astype(float) / 24
                salida["hora_sin"] = np.sin(angulo)
                salida["hora_cos"] = np.cos(angulo)
                if self.hora == "ciclica_franjas":
                    salida["franja_horaria"] = _franja_horaria(X["hora"])
            else:
                salida[columna] = pd.to_numeric(X[columna])
        for primera, segunda in self.interacciones:
            unida = X[primera].astype(str) + "|" + X[segunda].astype(str)
            salida[f"{primera}_x_{segunda}"] = unida.astype(object)
        if self.derivadas:
            if "hora" in X.columns:
                hora = X["hora"]
                salida["noche"] = ((hora >= 20) | (hora < 7)).astype(int)
            if "dia_semana" in X.columns:
                dia = X["dia_semana"].map(lambda d: _sin_tildes(d).lower())
                salida["fin_de_semana"] = dia.isin(DIAS_FIN_DE_SEMANA).astype(int)
        derivadas = pd.DataFrame(salida)
        derivadas.index = indice
        return derivadas

    def fit(self, X, y=None):
        derivadas = self._derivar(pd.DataFrame(X))
        es_numerica = derivadas.apply(pd.api.types.is_numeric_dtype)
        self.categoricas_ = list(derivadas.columns[~es_numerica])
        self.numericas_ = list(derivadas.columns[es_numerica])
        self.medianas_ = {}
        self.con_nulos_ = []
        if self.imputar:
            for columna in self.numericas_:
                mediana = derivadas[columna].median()
                self.medianas_[columna] = 0.0 if pd.isna(mediana) else float(mediana)
                if derivadas[columna].isna().any():
                    self.con_nulos_.append(columna)
        self.categorias_ = {}
        for columna in self.categoricas_:
            conteo = derivadas[columna].value_counts()
            if self.min_casos is not None:
                conteo = conteo[conteo >= self.min_casos]
            if self.max_categorias is not None:
                conteo = conteo.iloc[: self.max_categorias]
            self.categorias_[columna] = sorted(conteo.index)
        return self

    def transform(self, X):
        derivadas = self._derivar(pd.DataFrame(X))
        agrupar = self.min_casos is not None or self.max_categorias is not None
        for columna in self.categoricas_:
            valores = derivadas[columna]
            conocidas = self.categorias_[columna]
            if agrupar:
                valores = valores.where(valores.isin(conocidas), OTRA)
            if self.como_categoria:
                categorias = sorted(set(conocidas) | {OTRA, SIN_DATO})
                valores = pd.Categorical(valores, categories=categorias)
            else:
                valores = valores.to_numpy()
            derivadas[columna] = valores
        if self.imputar:
            for columna in self.con_nulos_:
                nulos = derivadas[columna].isna().astype(int).to_numpy()
                derivadas[f"{columna}_nulo"] = nulos
            for columna, mediana in self.medianas_.items():
                derivadas[columna] = derivadas[columna].fillna(mediana).to_numpy()
        return derivadas


class SMOTENCBinarias(SMOTENC):
    """SMOTENC que trata como categóricas el texto y las binarias 0/1.

    Las binarias van como categóricas para no crear valores como 0,4 (igual
    que en el notebook 04). Las columnas se eligen al ajustar.

    Candado: con más de ``LIMITE_FILAS_SMOTENC`` filas (datos nacionales)
    lanza ``ValueError`` al ajustar, aunque quien creó el modelo no haya
    pasado ``params["n_filas"]`` a ``crear_modelo``.
    """

    def __init__(self, *, sampling_strategy="auto", random_state=None, k_neighbors=5):
        super().__init__(
            categorical_features="auto",
            sampling_strategy=sampling_strategy,
            random_state=random_state,
            k_neighbors=k_neighbors,
        )

    def fit_resample(self, X, y, **params):
        X = pd.DataFrame(X)
        if len(X) > LIMITE_FILAS_SMOTENC:
            raise ValueError(
                f"SMOTENC con {len(X)} filas: no se usa con datos nacionales "
                f"(límite {LIMITE_FILAS_SMOTENC}); usa pesos o submuestreo"
            )
        discretas = []
        for columna in X.columns:
            valores = X[columna]
            if not pd.api.types.is_numeric_dtype(valores):
                discretas.append(columna)
            elif set(valores.dropna().unique()) <= {0, 1}:
                discretas.append(columna)
        if len(discretas) == X.shape[1]:
            raise ValueError("SMOTENC necesita al menos una variable continua")
        self.categorical_features = discretas
        return super().fit_resample(X, y, **params)


class PerdidaFocal:
    """Pérdida focal binaria para LightGBM: devuelve gradiente y hessiano.

    Con ``z = s·x`` (``s = ±1`` según la clase) y ``p_t = σ(z)``, la pérdida es
    ``−(1 − p_t)^γ · log p_t``. Con ``γ = 0`` es la log-loss.
    """

    def __init__(self, gamma: float = 1.0):
        self.gamma = gamma

    def __call__(self, y_true, y_pred):
        signo = 2 * np.asarray(y_true, dtype=float) - 1
        p_t = np.clip(expit(signo * np.asarray(y_pred, dtype=float)), 1e-12, 1 - 1e-12)
        q = 1 - p_t
        log_p = np.log(p_t)
        gamma = self.gamma
        interior = gamma * p_t * log_p - q
        gradiente = signo * q**gamma * interior
        hessiano = (
            p_t * q**gamma * (-gamma * interior + q * (gamma * log_p + gamma + 1))
        )
        return gradiente, np.maximum(hessiano, 1e-6)


class ProbabilidadSigmoide(ClassifierMixin, BaseEstimator):
    """Convierte en probabilidad el margen de un booster con pérdida propia."""

    def __init__(self, estimator):
        self.estimator = estimator

    def fit(self, X, y, sample_weight=None):
        self.estimator_ = clone(self.estimator)
        self.estimator_.fit(X, y, sample_weight=sample_weight)
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X):
        prob = expit(self.estimator_.predict(X, raw_score=True))
        return np.column_stack([1 - prob, prob])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


class PesoPorClase(ClassifierMixin, BaseEstimator):
    """Ajusta ``estimator`` con pesos por clase.

    - ``modo="fijo"``: peso ``peso_positivo`` a los graves y ``peso_negativo``
      a los no graves (pesos moderados o matriz de costos FN:FP).
    - ``modo="balanced"``: ``n / (2·n_clase)``, como ``class_weight``.
    - ``modo="scale_pos_weight"``: fija ese hiperparámetro del booster en
      ``n_no_graves / n_graves`` (o en ``peso_positivo``, si se da).
    """

    def __init__(self, estimator, modo="fijo", peso_positivo=3.0, peso_negativo=1.0):
        self.estimator = estimator
        self.modo = modo
        self.peso_positivo = peso_positivo
        self.peso_negativo = peso_negativo

    def fit(self, X, y):
        y = np.asarray(y).astype(int)
        graves = int(y.sum())
        no_graves = len(y) - graves
        self.estimator_ = clone(self.estimator)
        if self.modo == "scale_pos_weight":
            escala = self.peso_positivo or no_graves / graves
            self.estimator_.set_params(scale_pos_weight=escala)
            self.estimator_.fit(X, y)
        else:
            if self.modo == "balanced":
                peso_grave = len(y) / (2 * graves)
                peso_no_grave = len(y) / (2 * no_graves)
            elif self.modo == "fijo":
                peso_grave = self.peso_positivo
                peso_no_grave = self.peso_negativo
            else:
                raise ValueError(f"modo de pesos desconocido: {self.modo!r}")
            pesos = np.where(y == 1, peso_grave, peso_no_grave)
            self.estimator_.fit(X, y, sample_weight=pesos)
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X):
        return self.estimator_.predict_proba(X)

    def predict(self, X):
        return self.estimator_.predict(X)


class ModeloCatBoost(ClassifierMixin, BaseEstimator):
    """CatBoost que detecta al ajustar las columnas categóricas (texto)."""

    def __init__(
        self,
        depth=6,
        learning_rate=0.05,
        iterations=500,
        l2_leaf_reg=3.0,
        scale_pos_weight=None,
        random_seed=SEMILLA,
        thread_count=1,
    ):
        self.depth = depth
        self.learning_rate = learning_rate
        self.iterations = iterations
        self.l2_leaf_reg = l2_leaf_reg
        self.scale_pos_weight = scale_pos_weight
        self.random_seed = random_seed
        self.thread_count = thread_count

    def fit(self, X, y, sample_weight=None):
        from catboost import CatBoostClassifier

        X = pd.DataFrame(X)
        es_numerica = X.apply(pd.api.types.is_numeric_dtype)
        self.categoricas_ = list(X.columns[~es_numerica])
        opciones = {}
        if self.scale_pos_weight is not None:
            opciones["scale_pos_weight"] = self.scale_pos_weight
        self.modelo_ = CatBoostClassifier(
            depth=self.depth,
            learning_rate=self.learning_rate,
            iterations=self.iterations,
            l2_leaf_reg=self.l2_leaf_reg,
            random_seed=self.random_seed,
            thread_count=self.thread_count,
            cat_features=self.categoricas_,
            verbose=0,
            allow_writing_files=False,
            **opciones,
        )
        self.modelo_.fit(self._texto(X), np.asarray(y), sample_weight=sample_weight)
        self.classes_ = np.array([0, 1])
        return self

    def _texto(self, X: pd.DataFrame) -> pd.DataFrame:
        X = X.copy()
        for columna in self.categoricas_:
            X[columna] = X[columna].astype(str)
        return X

    def predict_proba(self, X):
        return self.modelo_.predict_proba(self._texto(pd.DataFrame(X)))

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


class ModeloSegmentado(ClassifierMixin, BaseEstimator):
    """Modelo propio de un segmento (por ejemplo, colisiones y choques).

    Se ajusta solo con las filas cuyo ``columna`` está en ``valores`` y deja
    ``nan`` en la probabilidad de las demás filas. El segmento se define con
    una variable del parte, nunca con ``grave``.
    """

    def __init__(self, estimator, columna="tipo_grupo", valores=("COLISION", "CHOQUE")):
        self.estimator = estimator
        self.columna = columna
        self.valores = valores

    def _mascara(self, X) -> np.ndarray:
        return pd.DataFrame(X)[self.columna].isin(self.valores).to_numpy()

    def fit(self, X, y):
        mascara = self._mascara(X)
        X = pd.DataFrame(X)
        y = np.asarray(y)
        self.estimator_ = clone(self.estimator)
        self.estimator_.fit(X[mascara], y[mascara])
        self.n_filas_ajuste_ = int(mascara.sum())
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X):
        mascara = self._mascara(X)
        prob = np.full((len(mascara), 2), np.nan)
        if mascara.any():
            prob[mascara] = self.estimator_.predict_proba(pd.DataFrame(X)[mascara])
        return prob


def calibrar(modelo, metodo: str = "sigmoid"):
    """Calibración dentro del ajuste, sin cambiar el orden de las filas.

    Con ``ensemble=False`` el calibrador se ajusta con predicciones de 3
    pliegues internos y el modelo final se reajusta con todo: la calibración
    es monótona sobre ese modelo, así que la PR-AUC queda igual.
    """
    from sklearn.calibration import CalibratedClassifierCV

    return CalibratedClassifierCV(modelo, method=metodo, cv=3, ensemble=False)


def _desplazar_uno(X):
    """Corre los códigos ordinales en 1: el 0 queda para lo desconocido."""
    return np.asarray(X) + 1


def _codificacion(algoritmo, codificacion, tratamiento, min_casos):
    """Paso de codificación (o ``None`` si el modelo usa categóricas nativas)."""
    categoricas = make_column_selector(dtype_exclude="number")
    numericas = make_column_selector(dtype_include="number")
    if codificacion == "nativa":
        return None
    if codificacion == "ordinal":
        ordinal = OrdinalEncoder(
            handle_unknown="use_encoded_value",
            unknown_value=-1,
            encoded_missing_value=-1,
            min_frequency=min_casos,
        )
        discretizar = make_pipeline(
            SimpleImputer(strategy="median"),
            KBinsDiscretizer(
                n_bins=5,
                encode="ordinal",
                strategy="quantile",
                quantile_method="averaged_inverted_cdf",
            ),
            FunctionTransformer(_desplazar_uno),
        )
        ordinal = make_pipeline(ordinal, FunctionTransformer(_desplazar_uno))
        return ColumnTransformer(
            [
                ("categoricas", ordinal, categoricas),
                ("numericas", discretizar, numericas),
            ]
        )
    one_hot = OneHotEncoder(
        handle_unknown="infrequent_if_exist",
        min_frequency=min_casos,
        sparse_output=False,
    )
    if algoritmo == "logistica":
        numerico = make_pipeline(
            SimpleImputer(strategy="median", add_indicator=True), StandardScaler()
        )
    elif tratamiento in DE_VECINOS:
        # Escaladas para que la edad no domine las distancias.
        numerico = StandardScaler()
    else:
        numerico = "passthrough"
    return ColumnTransformer(
        [("categoricas", one_hot, categoricas), ("numericas", numerico, numericas)]
    )


def _clasificador(algoritmo, codificacion, hilos, n_estimadores, params):
    """Clasificador base sin tratamiento."""
    if algoritmo == "logistica":
        return LogisticRegression(max_iter=2_000, **params)
    if algoritmo == "arbol":
        opciones = {"min_samples_leaf": 20, **params}
        return DecisionTreeClassifier(random_state=SEMILLA, **opciones)
    if algoritmo == "random_forest":
        opciones = {"n_estimators": 300, "min_samples_leaf": 5, **params}
        return RandomForestClassifier(random_state=SEMILLA, n_jobs=hilos, **opciones)
    if algoritmo == "hgb":
        return HistGradientBoostingClassifier(
            random_state=SEMILLA, categorical_features="from_dtype", **params
        )
    if algoritmo == "lightgbm":
        from lightgbm import LGBMClassifier

        opciones = {
            "n_estimators": 300,
            "learning_rate": 0.05,
            "num_leaves": 15,
            "min_child_samples": 20,
            "subsample": 0.8,
            "subsample_freq": 1,
            "colsample_bytree": 0.8,
            **params,
        }
        return LGBMClassifier(
            random_state=SEMILLA, n_jobs=hilos, verbose=-1, **opciones
        )
    if algoritmo == "catboost":
        return ModeloCatBoost(thread_count=hilos, **params)
    if algoritmo == "xgboost":
        from xgboost import XGBClassifier

        opciones = {
            "n_estimators": 300,
            "learning_rate": 0.05,
            "max_depth": 4,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            **params,
        }
        return XGBClassifier(
            tree_method="hist",
            enable_categorical=codificacion == "nativa",
            eval_metric="logloss",
            random_state=SEMILLA,
            n_jobs=hilos,
            **opciones,
        )
    if algoritmo == "ebm":
        from interpret.glassbox import ExplainableBoostingClassifier

        opciones = {"interactions": 5, **params}
        return ExplainableBoostingClassifier(
            random_state=SEMILLA, n_jobs=hilos, **opciones
        )
    if algoritmo == "naive_bayes":
        return CategoricalNB(**params)
    if algoritmo == "balanced_rf":
        opciones = {"n_estimators": 300, "min_samples_leaf": 5, **params}
        return BalancedRandomForestClassifier(
            sampling_strategy="all",
            replacement=True,
            bootstrap=False,
            random_state=SEMILLA,
            n_jobs=hilos,
            **opciones,
        )
    if algoritmo == "easy_ensemble":
        base = HistGradientBoostingClassifier(random_state=SEMILLA, **params)
        return EasyEnsembleClassifier(
            estimator=base,
            n_estimators=n_estimadores,
            random_state=SEMILLA,
            n_jobs=1,
        )
    raise ValueError(f"algoritmo desconocido: {algoritmo!r}")


def _remuestreador(tratamiento, razon):
    """Paso de remuestreo del tratamiento."""
    if tratamiento == "smotenc_parcial":
        return SMOTENCBinarias(sampling_strategy=razon, random_state=SEMILLA)
    if tratamiento == "oversampling":
        return RandomOverSampler(sampling_strategy=razon, random_state=SEMILLA)
    if tratamiento.startswith("submuestreo_"):
        return RandomUnderSampler(sampling_strategy=razon, random_state=SEMILLA)
    if tratamiento == "tomek":
        return TomekLinks()
    if tratamiento == "enn":
        return EditedNearestNeighbours()
    if tratamiento == "one_sided":
        return OneSidedSelection(random_state=SEMILLA)
    if tratamiento == "nearmiss":
        return NearMiss(version=1, sampling_strategy=razon)
    if tratamiento == "cluster_centroids":
        return ClusterCentroids(sampling_strategy=razon, random_state=SEMILLA)
    if tratamiento == "instance_hardness":
        return InstanceHardnessThreshold(
            estimator=LogisticRegression(max_iter=1_000),
            sampling_strategy=razon,
            cv=5,
            random_state=SEMILLA,
        )
    if tratamiento == "smote_tomek":
        return SMOTETomek(sampling_strategy=razon, random_state=SEMILLA)
    if tratamiento == "smote_enn":
        return SMOTEENN(sampling_strategy=razon, random_state=SEMILLA)
    raise ValueError(f"tratamiento sin remuestreo: {tratamiento!r}")


def _validar(algoritmo, tratamiento, codificacion, columnas_num, especiales):
    """Lanza ``ValueError`` si la combinación no tiene sentido."""
    if algoritmo not in ALGORITMOS:
        raise ValueError(f"algoritmo desconocido: {algoritmo!r}")
    if tratamiento not in TRATAMIENTOS:
        raise ValueError(f"tratamiento desconocido: {tratamiento!r}")
    if algoritmo == "naive_bayes":
        permitidas = ("ordinal",)
    elif algoritmo in CON_NATIVA:
        permitidas = ("onehot", "nativa")
    else:
        permitidas = ("onehot",)
    if codificacion not in permitidas:
        raise ValueError(f"{algoritmo} no admite la codificación {codificacion!r}")
    if algoritmo in YA_BALANCEADOS and tratamiento != "sin_corregir":
        raise ValueError(f"{algoritmo} ya balancea por dentro: solo sin_corregir")
    if tratamiento == "focal" and algoritmo != "lightgbm":
        raise ValueError("la pérdida focal solo está implementada para LightGBM")
    if tratamiento == "scale_pos_weight" and algoritmo not in CON_SCALE_POS_WEIGHT:
        raise ValueError(f"{algoritmo} no tiene scale_pos_weight")
    if tratamiento in DE_VECINOS and codificacion != "onehot":
        raise ValueError(
            f"{tratamiento} mide distancias: necesita categóricas codificadas "
            "(codificacion='onehot')"
        )
    if tratamiento in ENSAMBLES:
        if algoritmo not in BASES_DE_ENSAMBLE or codificacion != "onehot":
            raise ValueError(f"{tratamiento} no admite {algoritmo} como base")
    if "sampling_strategy" in especiales and tratamiento not in RAZONES:
        raise ValueError(f"{tratamiento} no tiene una razón que fijar")
    if tratamiento == "smotenc_parcial":
        if especiales.get("n_filas", 0) > LIMITE_FILAS_SMOTENC:
            raise ValueError(
                "SMOTENC no se usa con datos nacionales (memoria y tiempo): "
                "usa pesos o submuestreo"
            )
        if not columnas_num:
            raise ValueError("SMOTENC necesita al menos una variable continua")


def crear_modelo(
    algoritmo: str,
    tratamiento: str,
    columnas_cat: list[str],
    columnas_num: list[str],
    params: dict | None = None,
):
    """Pipeline sin ajustar del ``algoritmo`` con el ``tratamiento`` dado.

    Ver la descripción del módulo para los pasos y las claves especiales de
    ``params``. Las combinaciones no válidas lanzan ``ValueError`` (por
    ejemplo, NearMiss sobre categóricas sin codificar o la pérdida focal en un
    modelo que no la admite).
    """
    params = dict(params or {})
    especiales = {
        clave: params.pop(clave) for clave in CLAVES_ESPECIALES if clave in params
    }
    codificacion = especiales.get(
        "codificacion", CODIFICACION_POR_DEFECTO.get(algoritmo)
    )
    _validar(algoritmo, tratamiento, codificacion, columnas_num, especiales)

    min_casos = especiales.get("min_casos", MIN_CASOS)
    hilos = especiales.get("hilos", 1)
    n_estimadores = especiales.get("n_estimadores", 10)
    necesita_imputar = (
        tratamiento in DE_VECINOS
        or tratamiento == "smotenc_parcial"
        or tratamiento in ENSAMBLES
        or algoritmo in YA_BALANCEADOS
    )
    nativa = codificacion == "nativa"
    variables = PrepararVariables(
        list(columnas_cat),
        list(columnas_num),
        hora=especiales.get("hora", "entera"),
        interacciones=tuple(especiales.get("interacciones", ())),
        derivadas=especiales.get("derivadas", False),
        imputar=necesita_imputar,
        min_casos=min_casos if nativa else None,
        max_categorias=especiales.get("max_categorias", MAX_CATEGORIAS)
        if nativa
        else None,
        como_categoria=nativa and algoritmo in COMO_CATEGORIA,
    )
    pasos = [("variables", variables)]
    razon = especiales.get("sampling_strategy", RAZONES.get(tratamiento))
    if tratamiento == "smotenc_parcial":
        pasos.append(("remuestreo", _remuestreador(tratamiento, razon)))
    codificar = _codificacion(algoritmo, codificacion, tratamiento, min_casos)
    if codificar is not None:
        pasos.append(("codificacion", codificar))
    if tratamiento in REMUESTREOS and tratamiento != "smotenc_parcial":
        pasos.append(("remuestreo", _remuestreador(tratamiento, razon)))

    clasificador = _clasificador(algoritmo, codificacion, hilos, n_estimadores, params)
    if tratamiento == "focal":
        clasificador.set_params(objective=PerdidaFocal(especiales.get("gamma", 1.0)))
        clasificador = ProbabilidadSigmoide(clasificador)
    elif tratamiento == "pesos_moderados":
        peso = especiales.get("peso_positivo", 3.0)
        clasificador = PesoPorClase(clasificador, "fijo", peso_positivo=peso)
    elif tratamiento == "costo":
        clasificador = PesoPorClase(
            clasificador,
            "fijo",
            peso_positivo=especiales.get("costo_fn", 3.0),
            peso_negativo=especiales.get("costo_fp", 1.0),
        )
    elif tratamiento == "class_weight":
        clasificador = PesoPorClase(clasificador, "balanced")
    elif tratamiento == "scale_pos_weight":
        clasificador = PesoPorClase(
            clasificador,
            "scale_pos_weight",
            peso_positivo=params.get("scale_pos_weight"),
        )
    elif tratamiento == "balanced_bagging":
        clasificador = BalancedBaggingClassifier(
            estimator=clasificador,
            n_estimators=n_estimadores,
            random_state=SEMILLA,
            n_jobs=1,
        )
    elif tratamiento == "rusboost":
        clasificador = RUSBoostClassifier(
            estimator=clasificador,
            n_estimators=n_estimadores,
            random_state=SEMILLA,
        )
    pasos.append(("modelo", clasificador))
    return Pipeline(pasos)


# Espacios de búsqueda aleatoria por algoritmo (claves del paso ``modelo``).
ESPACIOS = {
    "logistica": {"modelo__C": loguniform(1e-3, 1e2)},
    "hgb": {
        "modelo__learning_rate": loguniform(0.01, 0.3),
        "modelo__max_leaf_nodes": randint(4, 48),
        "modelo__min_samples_leaf": randint(10, 150),
        "modelo__l2_regularization": loguniform(1e-3, 10),
        "modelo__max_iter": randint(50, 400),
    },
    "lightgbm": {
        "modelo__n_estimators": randint(100, 600),
        "modelo__learning_rate": loguniform(0.01, 0.2),
        "modelo__num_leaves": randint(4, 48),
        "modelo__min_child_samples": randint(10, 150),
        "modelo__cat_smooth": loguniform(1, 50),
        "modelo__reg_lambda": loguniform(1e-3, 10),
        "modelo__colsample_bytree": uniform(0.5, 0.5),
    },
    "catboost": {
        "modelo__depth": randint(3, 7),
        "modelo__learning_rate": loguniform(0.02, 0.2),
        "modelo__iterations": randint(200, 800),
        "modelo__l2_leaf_reg": loguniform(1, 20),
    },
    "ebm": {
        "modelo__learning_rate": loguniform(0.005, 0.05),
        "modelo__min_samples_leaf": randint(2, 50),
        "modelo__max_bins": [64, 128, 256],
    },
    "naive_bayes": {"modelo__alpha": loguniform(0.01, 10)},
    "random_forest": {
        "modelo__max_depth": [4, 6, 8, 12, 16, None],
        "modelo__min_samples_leaf": randint(1, 40),
        "modelo__max_features": ["sqrt", 0.2, 0.35, 0.5],
    },
}


def crear_busqueda(
    algoritmo: str,
    tratamiento: str,
    columnas_cat: list[str],
    columnas_num: list[str],
    params: dict | None = None,
    n_iter: int = 20,
    pliegues_internos: int = 3,
    n_jobs: int = -1,
):
    """Búsqueda aleatoria anidada: se ajusta solo con las filas que recibe.

    Dentro de ``cv_arica`` recibe el lado de ajuste de cada pliegue, así que la
    elección de hiperparámetros nunca ve el pliegue de validación. Usa
    ``n_iter`` combinaciones, PR-AUC (``average_precision``) y
    ``pliegues_internos`` pliegues estratificados.
    """
    if algoritmo not in ESPACIOS:
        raise ValueError(f"sin espacio de búsqueda para {algoritmo!r}")
    modelo = crear_modelo(algoritmo, tratamiento, columnas_cat, columnas_num, params)
    envueltos = (PesoPorClase, ProbabilidadSigmoide, BalancedBaggingClassifier)
    if isinstance(modelo.named_steps["modelo"], envueltos):
        raise ValueError("la búsqueda solo se arma sobre modelos sin envolver")
    return RandomizedSearchCV(
        modelo,
        ESPACIOS[algoritmo],
        n_iter=n_iter,
        scoring="average_precision",
        cv=StratifiedKFold(pliegues_internos, shuffle=True, random_state=SEMILLA),
        n_jobs=n_jobs,
        random_state=SEMILLA,
        refit=True,
        error_score="raise",
    )
