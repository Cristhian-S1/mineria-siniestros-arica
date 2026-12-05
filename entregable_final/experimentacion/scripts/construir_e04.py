"""Construye ``experimentacion/notebooks/e04_reglas.ipynb`` (prosa y celdas).

Uso, desde ``proyecto/``::

    uv run --no-project --python 3.12 --with-requirements         experimentacion/requirements.txt python experimentacion/scripts/construir_e04.py

Después se ejecuta el notebook una sola vez con ``jupyter nbconvert --execute``.
El texto está en las constantes ``P00`` a ``P16`` y el código en ``C_*``.
"""

from pathlib import Path

import nbformat

RUTA = Path(__file__).resolve().parents[1] / "notebooks" / "e04_reglas.ipynb"

# --- Texto de las celdas de markdown -------------------------------------------

P00 = """# e04. Reglas de asociación: rondas 1 y 2

Este notebook revisa las reglas de asociación hacia `grave=1` (RQ3) con el protocolo de la experimentación (spec, secciones 5 a 5.3). La referencia es la del notebook 06: soporte 0,005, confianza 0,25, lift 1,5, Fisher con Benjamini-Hochberg, repetición en 4 de 5 años y 15 reglas de cobertura distinta. La spec (5.3) pide revisar esos umbrales, que no descartaban nada, usar soporte mínimo en conteo y evaluar las reglas como clasificador.

Todo umbral, filtro y selección usa solo el entrenamiento de Arica (4.903 siniestros) y el país sin Arica, también de entrenamiento. Las reglas como clasificador se minan dentro de cada pliegue de la misma CV de 5 pliegues de `cv_arica`, sin ver la parte de validación, y se comparan con el control C01 de la tarea 3 por bootstrap pareado. Los finalistas (2 como máximo) se escriben en `finalistas.json` antes de abrir la prueba de Arica una sola vez, solo para confirmar confianza y lift.

Los cálculos pesados están en `exp/calculos_reglas.py` y se guardan en `experimentacion/datos/e04_cache/` (fuera de git); `scripts/e04_reglas.py` los precalcula. El objetivo `grave` nunca es un ítem: va aparte y solo como consecuente."""

P01 = """## 1. Datos

Se cargan las filas de entrenamiento de Arica en el orden de `vista_clasificacion.csv`, el mismo de los OOF de la tarea 3, con tres juegos de ítems: los actuales de `transacciones_reglas.csv`, los simples (tipo, causa, zona, vehículo y franja) y los actuales más la composición de los conductores (número de vehículos, servicio, pesado, bus y moto con pesado). La composición viene de la base nacional. La celda también comprueba que los ítems armados desde la base nacional coinciden con los de Arica en los atributos comunes."""

P02 = """## 2. La referencia, replicada

La minería de `exp.reglas_exp` cuenta en bits solo las reglas `X -> grave=1` (Apriori por niveles con mínimo de graves en conteo). La celda verifica que, con los umbrales del notebook 06, reproduce los pasos de `conteo_filtros.csv` y las mismas 15 reglas finales. Así, toda diferencia posterior se debe a los filtros y no a la implementación."""

P03 = """## 3. Ronda 1: los 10 experimentos del plan y dos líneas base triviales

Cada experimento se ajusta dentro de cada pliegue y se evalúa como clasificador: el puntaje de un siniestro es la confianza máxima de las reglas que cumple, o la tasa base si no cumple ninguna. Antes de elegir se agregan dos líneas base sin minería, calculadas igual con el entrenamiento del pliegue: la regla `tipo=ATROPELLO -> grave` (BASE_ATROPELLO) y una regla por tipo de siniestro (BASE_TIPO, la tasa de graves por tipo).

- R01: lift mínimo igual al percentil 90 de las candidatas y confianza 0,35.
- R02: soporte en conteo (30 siniestros y 10 graves) y q < 0,01.
- R03: ítems simples, antecedentes de hasta 2 ítems.
- R04: ítems actuales más composición.
- R05: ítems simples en el país sin Arica; las reglas no ven Arica.
- R06: contraste de lift Arica/país (sección 6).
- R07: subgrupos WRAcc con `pysubgroup` (sección 7).
- R08: subgrupos en colisiones y choques del país (sección 7).
- R09: logística L1 sobre indicadores de las reglas de R02.
- R10: HGB de C01 con las reglas de R04 como variables 0/1.

La tabla reúne las columnas del comparativo. `pct_se_repite` es el porcentaje de reglas del conjunto con lift > 1 en al menos 4 de los 5 años de entrenamiento, y `estabilidad` es el Jaccard medio entre los conjuntos elegidos en cada pliegue."""

P04 = """## 4. Las reglas como clasificador frente a C01 y a las líneas base

Bootstrap pareado (2.000 réplicas) de la diferencia de PR-AUC sobre las mismas predicciones fuera de pliegue. Una diferencia es clara si su IC 95 % excluye 0."""

P05 = """## 5. R09 y R10: las reglas dentro de un modelo

R10 usa los hiperparámetros que C01 eligió en cada pliegue. Antes se comprueba que, sin reglas, ese reajuste reproduce los OOF de C01; así la diferencia se debe solo a las reglas agregadas."""

P06 = """## 6. Registro de la ronda 1

Cada experimento queda en `registro_experimentos.csv` con etapa `reglas`. Las filas ya registradas no se duplican al reejecutar."""

P07 = """## 7. Ronda 2: afinado de los dos mejores conjuntos

Los dos conjuntos de reglas con mayor PR-AUC de CV en la ronda 1 pasan a la ronda 2. Compiten solo los conjuntos de filtros publicables: REF, R01, R02, R03, R04, R05 y R07. R09 y R10 no entran, aunque tengan mayor PR-AUC en la tabla de la sección 3 (R10 0,353 y R09 0,299), porque son clasificadores que usan reglas y no conjuntos de reglas publicables: no tienen filtros que afinar ni reglas que mostrar a la ciudadanía. Además, R10 queda bajo C01 (0,380). Las líneas base, R06 y R08 tampoco entran por la misma razón: no son conjuntos de filtros. En la selección por umbrales se varían el mínimo de siniestros del antecedente (el de la ronda 1 o 50), el orden (lift o límite inferior de Wilson de la confianza), el Jaccard máximo entre coberturas (0,3, 0,5 y 0,8) y el número máximo de reglas (10, 15, 25 y 40). En los subgrupos se varían la profundidad (2 o 3), el soporte mínimo (30, 50 y 100) y el número de subgrupos (10, 15, 25 y 40).

Un finalista tiene que poder publicarse. Por eso cada variante se evalúa dos veces: sin restricción y con la regla de privacidad aplicada dentro de cada pliegue (sección 8) frente a las reglas que el proyecto ya publicó. La elección usa la segunda.

El criterio se fija aquí, antes de abrir la prueba: por origen gana la variante de mayor PR-AUC de CV con privacidad entre las que tienen 25 reglas o menos, porque deben caber en la app ciudadana. Si el IC pareado con la mejor incluye 0, gana la de menos reglas.

Los dos orígenes se eligieron con la ronda 1, que no aplica privacidad, y ese orden no se cambia después. La privacidad puede bajar la PR-AUC de un origen. Si un finalista no supera a la línea base BASE_TIPO con privacidad, se mantiene como finalista, pero la sección 11 lo declara en `supera_base_tipo` y las conclusiones lo dicen."""

P08 = """## 8. Los dos finalistas, ajustados con todo el entrenamiento

Cada finalista se reajusta con las 4.903 filas de entrenamiento. Al elegir las reglas se aplica la regla de privacidad: una regla no se publica si tiene menos de 10 siniestros o si, junto a otra ya publicada que la contiene (o que ella contiene), deja un grupo de 1 a 9 siniestros cuyos graves se deducirían por resta. Las reglas ya publicadas incluyen las candidatas del notebook 06 y, para el segundo finalista, las del primero; por eso la CV del segundo se repite con esas previas. Cada regla lleva su texto en lenguaje ciudadano, con el IC de Wilson de la confianza, su lift frente a la tasa base y los años con lift > 1."""

P09 = """## 9. R06: contraste Arica–país

Para cada regla significativa de R05, minada en el país sin Arica, se calcula su lift en el entrenamiento de Arica y la razón de lifts, con IC por el método delta. El lado de Arica se publica solo si pasa la regla de privacidad."""

P10 = """## 10. R07 y R08: descubrimiento de subgrupos

R07 busca los 15 subgrupos de mayor WRAcc en Arica (ítems actuales más composición, profundidad 2, al menos 50 siniestros y 10 graves). R08 hace lo mismo en las colisiones y choques del país sin Arica, con el detalle del tipo y la composición. Dos descripciones que cubren exactamente los mismos siniestros (por ejemplo `n_vehiculos=1` y `simetria=un_conductor`) cuentan una sola vez.

La salida de R08 dice «con moto». Esa cuenta incluye los ítems de moto, de dos ruedas y la simetría con vulnerable (moto o bicicleta). La sección 15 separa los subgrupos que nombran moto o dos ruedas de los que solo nombran un vulnerable."""

P11 = """## 11. Congelar los finalistas

La celda escribe la sección `reglas` de `finalistas.json` con la configuración, el criterio, las reglas y sus métricas de entrenamiento. Las secciones `clasificacion` y `clustering` no se tocan: se comparan sus huellas sha256 antes y después. Si el notebook se reejecuta, la celda comprueba que la sección es idéntica y no la reescribe.

Una advertencia sobre lo congelado: en `finalistas.json` la clave `pr_auc_cv_sin_privacidad` de cada finalista repite `pr_auc_cv` (la PR-AUC con privacidad dentro del pliegue), porque la variante se tomó de la tabla con privacidad. No es un dato sin privacidad. El archivo no se corrige después de congelado; los valores correctos están en `e04_ronda2.csv`, columna `pr_auc_cv_sin_privacidad`, y la sección 15 los muestra."""

P12 = """## 12. Prueba de Arica (apertura única)

`abrir_prueba("reglas")` se llama una sola vez, después de congelar. La prueba solo confirma: para cada regla se calculan su confianza y su lift en los 1.226 siniestros de prueba, y para cada conjunto su PR-AUC como clasificador con IC por bootstrap. Ningún número de esta sección cambia los finalistas."""

P13 = """## 13. Detalle de la prueba y confirmación de R08 en el país

Las métricas de prueba de una regla se muestran solo si su grupo en la prueba pasa la regla de privacidad. R08 se confirma en la prueba del país (el 20 % del resto del país), que no incluye filas de Arica."""

P14 = """## 14. Tablas publicadas

Se escriben las tablas `e04_*.csv`. La última revisión vuelve a leerlas y comprueba que toda métrica publicada tiene n ≥ 10 y que ningún par de reglas anidadas de Arica, junto con las ya publicadas por el proyecto, difiere en 1 a 9 siniestros."""

P15 = """## 15. Cierre de la ronda 2 y comprobaciones de entrenamiento

La spec (5.2) cierra la etapa con una pregunta: si la ronda 2 mejora de forma clara a la ronda 1, es decir, si el IC 95 % del bootstrap pareado de la diferencia en CV excluye 0. La celda siguiente lee `e04_ronda2_vs_ronda1.csv`, que calcula `scripts/e04_ronda2_vs_ronda1.py` con las predicciones fuera de pliegue del entrenamiento (R03 y R07, ronda 2 frente a ronda 1, con y sin privacidad). No lee la prueba.

También lee `e04_comprobaciones.csv`, con hechos de entrenamiento que se citan en las conclusiones: cuántos subgrupos de R08 nombran moto, y cuántos siniestros de Arica tienen la simetría con vulnerable en zona urbana y rural. Por último muestra la PR-AUC sin privacidad de las variantes finalistas, tomada de `e04_ronda2.csv`.

Además lee `e04_zona_prueba.csv`: un conteo descriptivo de la zona (urbana o rural) en las filas de prueba con la simetría con vulnerable. Es una mirada a la prueba posterior a congelar los finalistas, autorizada por el controlador para explicar una coincidencia. Cuenta filas por zona; no calcula gravedad ni métricas y no cambia los finalistas."""

P16 = """## 16. Conclusiones

**Cierre de la ronda 2 (spec 5.2).** R07 mejora de forma clara respecto de la ronda 1: el finalista F2_R07 (25 reglas, con privacidad) pasa de 0,245 a 0,275, una diferencia de +0,027 (IC 0,012 a 0,042); sin privacidad y con 40 reglas llega a 0,292. Parte de esa mejora viene de permitir más subgrupos (25 en lugar de 15). R03 casi no cambia: sin privacidad pasa de 0,271 a 0,275 (+0,003, IC 0,001 a 0,005, formalmente sobre 0 pero de tres milésimas) y con privacidad baja a 0,233 en F1_R03 (-0,042, IC -0,064 a -0,021). Como R07 sí mejora de forma clara, no se declara «techo de los datos con estas fuentes» para la etapa. Lo que sí se afirma es que, con las dos rondas hechas, ninguna variante alcanza a C01 (siguiente párrafo). Cabe notar que la ronda 1 no aplica privacidad y la ronda 2 sí, así que la comparación con privacidad no es de igual a igual.

**Reglas como clasificador.** Ninguna variante alcanza a C01. Con la misma CV, C01 logra 0,380 de PR-AUC y el mejor finalista, F2_R07, 0,275 (diferencia -0,089, IC -0,119 a -0,060). Agregar las reglas de R04 a HGB (R10) tampoco supera a C01: 0,353, diferencia -0,025 (IC -0,038 a -0,010). Las reglas sirven para describir y no para clasificar mejor.

**Frente a las líneas base.** BASE_TIPO, una regla por tipo de siniestro, logra 0,232 y la referencia del notebook 06 (15 reglas), 0,234. BASE_ATROPELLO queda en 0,181. En la ronda 1, R03 llegaba a 0,271 (+0,044 sobre BASE_TIPO, IC 0,024 a 0,067), pero esa cifra no aplica la privacidad. Con la privacidad dentro del pliegue, F1_R03 baja a 0,233 y no se distingue de BASE_TIPO (+0,003, IC -0,011 a +0,018): se mantiene como finalista y se declara sin ventaja sobre la base. F2_R07 sí supera a BASE_TIPO (+0,031, IC 0,013 a 0,049) y a la referencia (+0,037, IC 0,008 a 0,065). La regla de privacidad excluye las reglas que quedarían anidadas con una ya publicada, y eso pesa más en R03 que en R07.

**Prueba de Arica.** Las reglas se mantienen en el sentido (lift > 1 en 4 de 4 y en 25 de 25), pero su fuerza baja. El lift mediano pasa de 2,64 a 1,92 en F1_R03 y de 2,46 a 1,82 en F2_R07, y la confianza mediana de 0,311 a 0,226 y de 0,289 a 0,214. Solo el 25 % y el 12 % de las confianzas de prueba caen dentro del IC de entrenamiento. Es lo esperable cuando las reglas se eligen en el mismo entrenamiento donde se miden. La excepción es el atropello (44 % de graves en la prueba, frente a 33 %). La PR-AUC de prueba es 0,284 (IC 0,225 a 0,351) en F1_R03 y 0,314 (IC 0,254 a 0,385) en F2_R07; el IC del modelo actual (0,375, IC 0,302 a 0,461) se solapa con ambos, así que en la prueba no hay diferencia que afirmar.

**Arica y el país.** De las 34 reglas significativas de R05, 20 tienen el lado de Arica publicable. En ninguna la razón de lift tiene el IC sobre 1 y en dos lo tiene bajo 1 (atropello en zona rural y atropello por otras causas). La razón mediana es 0,89: las reglas del país no pesan más en Arica. Los 15 subgrupos de R08 se confirman en la prueba del país (razón mediana de lift 0,99), pero como clasificador en las colisiones y choques de Arica R08 queda bajo C01 (0,183 frente a 0,246).

**Límites.** Las cifras de privacidad (n >= 10 y sin diferencias de 1 a 9 por resta) recortan lo que se publica: de las 25 reglas de F2_R07 se muestran 22 en la prueba. Todas las cifras de este notebook son del período 2020-2024.

**Dos aclaraciones.** Primero, de los 15 subgrupos de R08, 8 nombran moto o dos ruedas; la cuenta «con moto: 13» de la sección 10 incluye además los que solo nombran un vulnerable (moto o bicicleta). Segundo, en la prueba las reglas `simetria=multiple_con_vulnerable` y `simetria=multiple_con_vulnerable + zona=URBANA` cubren el mismo grupo (92 siniestros, mismas métricas). No es un error de código: en el entrenamiento los grupos son distintos (360 y 347 siniestros), porque 13 siniestros con esa simetría son rurales, y ambos ámbitos usan la misma función de cobertura. El conteo descriptivo de la prueba, hecho después de congelar los finalistas y solo sobre la zona, lo explica: de las 92 filas de prueba con esa simetría, las 92 son urbanas y ninguna es rural (en toda la prueba hay 196 siniestros rurales de 1.226). Es un hecho de la partición de prueba, no un error. La mirada no cambió ningún finalista ni métrica."""


# --- Código de las celdas ------------------------------------------------------


C_SETUP = r'''import hashlib
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from IPython.display import display
from sklearn.metrics import average_precision_score

RAIZ_PROYECTO = Path("..", "..").resolve()
for carpeta in (RAIZ_PROYECTO, RAIZ_PROYECTO / "experimentacion"):
    if str(carpeta) not in sys.path:
        sys.path.insert(0, str(carpeta))

from exp import calculos_reglas as cr  # noqa: E402
from exp import reglas_exp as rx  # noqa: E402
from exp.agrupamiento import exigir_memoria, nota, registrar_una_vez  # noqa: E402
from exp.protocolo import FINALISTAS, abrir_prueba, bootstrap_pareado  # noqa: E402
from siniestros.config import SEMILLA  # noqa: E402
from siniestros.evaluacion import wilson  # noqa: E402

warnings.filterwarnings("ignore", message="invalid value encountered in divide")
pd.set_option("display.max_columns", 30)
pd.set_option("display.width", 170)
pd.set_option("display.max_colwidth", 70)
RESULTADOS = RAIZ_PROYECTO / "experimentacion" / "resultados"
LEGIBLE = 25  # máximo de reglas de un finalista: deben caber en la app
ANIOS = 5
print(f"Memoria libre al empezar: {exigir_memoria():.1f} GB")
'''

C_DATOS = r'''contexto = cr.Contexto()
arica = contexto.arica
grave = contexto.grave
anios = contexto.anios
TASA = grave.mean()
assert (arica["particion"] == "entrenamiento").all()
print(
    f"Entrenamiento de Arica: {len(arica)} siniestros, {grave.sum()} graves "
    f"({TASA:.2%})"
)

# Formato: los ítems construidos desde la base nacional coinciden con los de
# transacciones_reglas.csv en los atributos comunes.
nacionales = rx.items_arica(arica, rx.ATRIBUTOS_NACIONALES)
comunes = set(rx.ATRIBUTOS_NACIONALES)


def solo_comunes(texto):
    return frozenset(i for i in texto.split(";") if rx.atributo(i) in comunes)


iguales = np.mean(
    [solo_comunes(a) == solo_comunes(b) for a, b in zip(arica["items_actuales"], nacionales)]
)
print(f"Filas con los mismos ítems comunes: {iguales:.2%}")
for columna in ["items_actuales", "items_simples", "items_composicion"]:
    matriz = contexto.matriz(columna)
    print(f"{columna}: {matriz.densa.shape[1]} ítems distintos")
'''

C_REF = r'''ref = cr.ronda1(contexto, "REF")
conteo_ref = pd.read_csv(
    rx.CARPETA_REGLAS_REFERENCIA / "conteo_filtros.csv", encoding="utf-8-sig"
)
finales_ref = pd.read_csv(
    rx.CARPETA_REGLAS_REFERENCIA / "reglas_finales.csv", encoding="utf-8-sig"
)
print("Pasos replicados:", ref["pasos"])
publicados = conteo_ref.set_index("paso")["reglas"]
print(
    "Publicados en conteo_filtros.csv:",
    {p: int(publicados[p]) for p in ["Lift >= 1,5", "Sin redundancia", "Finales (cobertura distinta, hasta 15)"]},
)
mismas = set(ref["finales"]["antecedente"]) == set(finales_ref["antecedente"])
print("Las 15 reglas finales coinciden con reglas_finales.csv:", mismas)
assert mismas
print(
    f"Las 15 reglas como clasificador: PR-AUC CV {ref['pr_auc_cv']:.3f} "
    f"± {ref['sd_cv']:.3f}"
)
'''

C_R1 = r'''r1 = {id_: cr.ronda1(contexto, id_) for id_ in rx.EXPERIMENTOS}
r08 = cr.ronda1_r08(contexto)
oof_c01 = contexto.oof_c01()
pr_c01 = rx.pr_auc_por_pliegue(grave, oof_c01)
MODELOS = {"R09", "R10"}

filas = []
for id_, resultado in r1.items():
    experimento = rx.EXPERIMENTOS[id_]
    resumen = dict(resultado["resumen"])
    if id_ in MODELOS:
        resumen["n_reglas"] = np.nan
    filas.append(
        {
            "id": id_,
            "ronda": 1,
            "datos": experimento["datos"],
            "filtros": experimento["descripcion"],
            **resumen,
            "pr_auc_cv": resultado["pr_auc_cv"],
            "sd_cv": resultado["sd_cv"],
            "pr_auc_oof": resultado["pr_auc_oof"],
            "estabilidad": resultado.get("estabilidad", np.nan),
        }
    )
filas.append(
    {
        "id": "C01",
        "ronda": 1,
        "datos": "Arica",
        "filtros": "Control de clasificación (HGB, base+osm+parte), tarea 3",
        "pr_auc_cv": float(pr_c01.mean()),
        "sd_cv": float(pr_c01.std(ddof=1)),
        "pr_auc_oof": float(average_precision_score(grave, oof_c01)),
    }
)
comparativo = pd.DataFrame(filas)
columnas_vista = [
    "id", "datos", "n_reglas", "lift_mediano", "conf_mediana", "soporte_min_n",
    "pct_se_repite", "pr_auc_cv", "sd_cv", "estabilidad",
]
display(comparativo[columnas_vista].round(3))
'''

C_BOOT = r'''def comparar_todo():
    filas = []
    for id_, resultado in r1.items():
        for contra, oof_contra in [
            ("C01", oof_c01),
            ("BASE_TIPO", r1["BASE_TIPO"]["oof"]),
            ("REF", r1["REF"]["oof"]),
        ]:
            if contra == id_:
                continue
            comparacion = bootstrap_pareado(grave, resultado["oof"], oof_contra)
            filas.append({"id": id_, "contra": contra, **comparacion})
    return {"tabla": pd.DataFrame(filas)}


boot_r1 = cr.cache("bootstrap_r1", comparar_todo)["tabla"]
vista_boot = boot_r1.pivot(index="id", columns="contra", values="diferencia").round(3)
claras = boot_r1.pivot(index="id", columns="contra", values="clara")
vista_boot = vista_boot.astype(str) + np.where(claras.fillna(False), " *", "")
display(vista_boot.reindex(list(r1)))
print("* el IC 95 % del bootstrap pareado excluye 0")
mejor_conjunto = max(rx.CONJUNTOS_DE_REGLAS, key=lambda i: r1[i]["pr_auc_cv"])
fila = boot_r1[(boot_r1["id"] == mejor_conjunto) & (boot_r1["contra"] == "BASE_TIPO")]
print(
    f"Mejor conjunto de reglas: {mejor_conjunto}; frente a BASE_TIPO "
    f"{fila['diferencia'].iloc[0]:+.3f} [{fila['ic_inf'].iloc[0]:+.3f}, "
    f"{fila['ic_sup'].iloc[0]:+.3f}]"
)
'''

C_MODELOS = r'''c01_fijo = cr.c01_reajustado(contexto)
print(
    "C01 reajustado con sus hiperparámetros por pliegue: diferencia máxima con "
    f"e02_oof/C01.npy = {c01_fijo['diferencia_maxima']:.1e}"
)
extra_r09 = pd.DataFrame([p for p in r1["R09"]["por_pliegue"]]).drop(columns="antecedentes")
print("R09 por pliegue (indicadores, coeficientes no nulos, C):")
display(extra_r09)
print("R10: reglas agregadas a HGB por pliegue:", r1["R10"]["n_reglas_pliegue"])
for id_ in ["R09", "R10"]:
    fila = boot_r1[(boot_r1["id"] == id_) & (boot_r1["contra"] == "C01")].iloc[0]
    print(
        f"{id_}: PR-AUC CV {r1[id_]['pr_auc_cv']:.3f} ± {r1[id_]['sd_cv']:.3f}; "
        f"frente a C01 {fila['diferencia']:+.3f} [{fila['ic_inf']:+.3f}, "
        f"{fila['ic_sup']:+.3f}]"
    )
print(
    f"R08 en colisiones y choques de Arica (n = {r08['n_segmento']}): PR-AUC CV "
    f"{r08['pr_auc_segmento']:.3f} frente a C01 en las mismas filas "
    f"{r08['pr_auc_segmento_c01']:.3f}; diferencia con los OOF agrupados "
    f"{r08['bootstrap_vs_c01']['diferencia']:+.3f} "
    f"[{r08['bootstrap_vs_c01']['ic_inf']:+.3f}, {r08['bootstrap_vs_c01']['ic_sup']:+.3f}]"
)
'''

C_REGISTRO_R1 = r'''FUENTES = {
    "items_actuales": "siniestros+personas+osm",
    "items_simples": "siniestros+personas",
    "items_composicion": "siniestros+personas+osm",
}
ALGORITMOS = {
    "seleccion": "apriori_conteo",
    "trivial": "regla_de_un_item",
    "subgrupos": "pysubgroup_wracc",
    "logistica": "logistica_l1_sobre_reglas",
    "hgb": "hgb_con_reglas",
}


def nota_boot(id_):
    fila = boot_r1[(boot_r1["id"] == id_) & (boot_r1["contra"] == "C01")].iloc[0]
    return f"vs_C01={fila['diferencia']:+.3f} [{fila['ic_inf']:+.3f}, {fila['ic_sup']:+.3f}]"


nuevas = 0
for id_, resultado in r1.items():
    experimento = rx.EXPERIMENTOS[id_]
    resumen = resultado["resumen"]
    nuevas += registrar_una_vez(
        {
            "id": id_,
            "etapa": "reglas",
            "ronda": 1,
            "vista": experimento["items"],
            "fuentes": FUENTES[experimento["items"]],
            "datos": experimento["datos"],
            "algoritmo": ALGORITMOS[experimento["metodo"]],
            "tratamiento": experimento["descripcion"],
            "metrica": "pr_auc",
            "valor_cv": round(resultado["pr_auc_cv"], 4),
            "sd_cv": round(resultado["sd_cv"], 4),
            "segundos": round(resultado["segundos"], 1),
            "nota": nota(
                n_reglas=resumen["n_reglas"],
                lift_mediano=resumen["lift_mediano"],
                conf_mediana=resumen["conf_mediana"],
                pct_se_repite=resumen["pct_se_repite"],
                pr_auc_oof=resultado["pr_auc_oof"],
            )
            + "; "
            + nota_boot(id_),
        }
    )
nuevas += registrar_una_vez(
    {
        "id": "R06",
        "etapa": "reglas",
        "ronda": 1,
        "vista": "items_simples",
        "fuentes": "siniestros+personas",
        "datos": "País y Arica",
        "algoritmo": "comparacion",
        "tratamiento": "Razón de lift Arica / país sin Arica para las reglas de R05",
        "metrica": "sin_metrica_cv",
        "valor_cv": np.nan,
        "sd_cv": np.nan,
        "segundos": 0.0,
        "nota": "ver e04_contraste_arica_pais.csv",
    }
)
nuevas += registrar_una_vez(
    {
        "id": "R08",
        "etapa": "reglas",
        "ronda": 1,
        "vista": "colisiones_detalle_composicion",
        "fuentes": "siniestros+personas",
        "datos": "País",
        "algoritmo": "pysubgroup_wracc",
        "tratamiento": "Subgrupos de colisiones y choques graves, país sin Arica",
        "metrica": "pr_auc_segmento",
        "valor_cv": round(r08["pr_auc_segmento"], 4),
        "sd_cv": round(r08["sd_segmento"], 4),
        "segundos": round(r08["segundos"], 1),
        "nota": nota(
            n_subgrupos=len(r08["subgrupos"]),
            pr_auc_segmento_c01=r08["pr_auc_segmento_c01"],
            diferencia=r08["bootstrap_vs_c01"]["diferencia"],
        ),
    }
)
print("Filas nuevas en el registro:", nuevas)
'''

C_R2 = r'''mejores = cr.mejores_ronda1(contexto)
print("Ronda 2 sobre:", mejores)
# Sin privacidad (referencia) y con la regla de privacidad dentro del pliegue
# frente a las reglas ya publicadas por el proyecto: se elige con la segunda,
# porque un finalista debe poder publicarse.
libres_r2 = {id_: cr.ronda2(contexto, id_) for id_ in mejores}
tablas_r2 = {id_: cr.ronda2(contexto, id_, privada=True) for id_ in mejores}
oofs_r2 = {id_: cr.oofs_ronda2(contexto, id_, privada=True) for id_ in mejores}
ronda2 = pd.concat(tablas_r2.values(), ignore_index=True)
libres = pd.concat(libres_r2.values(), ignore_index=True)
ronda2 = ronda2.merge(
    libres[["variante", "pr_auc_cv", "n_reglas"]].rename(
        columns={"pr_auc_cv": "pr_auc_cv_sin_privacidad", "n_reglas": "n_reglas_sin_privacidad"}
    ),
    on="variante",
)


def desempatar():
    """Mejor variante legible por origen; empate si el IC pareado incluye 0."""
    elegidas, filas = {}, []
    for id_, tabla in tablas_r2.items():
        legibles = tabla[tabla["n_reglas"] <= LEGIBLE].sort_values(
            ["pr_auc_cv", "n_reglas", "variante"], ascending=[False, True, True]
        )
        mejor = legibles.iloc[0]
        oof_mejor = oofs_r2[id_][mejor["variante"]]
        empatadas = []
        for _, fila in legibles.iterrows():
            oof = oofs_r2[id_][fila["variante"]]
            if np.array_equal(oof, oof_mejor):
                clara = False
                diferencia = 0.0
            else:
                comparacion = bootstrap_pareado(grave, oof, oof_mejor)
                clara, diferencia = comparacion["clara"], comparacion["diferencia"]
            filas.append(
                {"variante": fila["variante"], "dif_vs_mejor": diferencia, "clara": clara}
            )
            if not clara:
                empatadas.append(fila)
        elegida = min(
            empatadas, key=lambda f: (f["n_reglas"], -f["pr_auc_cv"], f["variante"])
        )
        elegidas[id_] = elegida.to_dict()
    return {"elegidas": elegidas, "desempate": pd.DataFrame(filas)}


desempate = cr.cache("desempate_r2_privada", desempatar)
elegidas = desempate["elegidas"]
ronda2 = ronda2.merge(desempate["desempate"], on="variante", how="left")
for id_, tabla in tablas_r2.items():
    libre = libres_r2[id_].sort_values("pr_auc_cv", ascending=False).iloc[0]
    mejor_total = tabla.sort_values("pr_auc_cv", ascending=False).iloc[0]
    print(
        f"{id_}: ronda 1 {r1[id_]['pr_auc_cv']:.3f}; mejor variante sin privacidad "
        f"{libre['variante']} {libre['pr_auc_cv']:.3f} ({int(libre['n_reglas'])} reglas); "
        f"con privacidad {mejor_total['variante']} {mejor_total['pr_auc_cv']:.3f} "
        f"({int(mejor_total['n_reglas'])} reglas)"
    )
    elegida = elegidas[id_]
    print(
        f"   elegida (<= {LEGIBLE} reglas, empate al más simple): "
        f"{elegida['variante']} {elegida['pr_auc_cv']:.3f} "
        f"({int(elegida['n_reglas'])} reglas, estabilidad {elegida['estabilidad']:.2f})"
    )
display(
    ronda2.sort_values("pr_auc_cv", ascending=False)
    .drop(columns="config")
    .head(12)
    .round(3)
)
'''

C_FINALISTAS = r'''matriz_ambito = contexto.matriz("items_composicion")  # contiene todos los ítems
publicadas_train = rx.previas_publicadas("arica_entrenamiento", matriz_ambito)
previas_anio = {
    anio: rx.previas_publicadas(
        f"arica_entrenamiento_{anio}", matriz_ambito.filas(np.flatnonzero(anios == anio))
    )
    for anio in sorted(set(anios))
}
print("Reglas del proyecto ya publicadas en el entrenamiento:", len(publicadas_train))


def ajustar_finalista(id_, elegida):
    experimento = rx.EXPERIMENTOS[id_]
    config = json.loads(elegida["config"])
    matriz = contexto.matriz(experimento["items"])
    if experimento["metodo"] == "seleccion":
        filtradas = rx.filtrar_reglas(matriz, grave, anios, config)
        libre = rx.elegir_finales(matriz, filtradas["repetidas"], config)
        tabla = rx.elegir_finales(
            matriz, filtradas["repetidas"], config, previas=publicadas_train
        )
    else:
        ranking = rx.subgrupos_wracc(matriz, grave, **{**config, "max_subgrupos": 100})
        ranking = rx.agregar_wilson(ranking)
        libre = ranking.head(config["max_subgrupos"])
        tabla = rx.elegir_publicables(
            matriz, ranking, config["max_subgrupos"], publicadas_train
        )
    descartadas = len(set(libre["antecedente"]) - set(tabla["antecedente"]))
    por_anio = rx.metricas_por_anio(matriz, grave, anios, list(tabla["items"]))
    mayor = por_anio.assign(m=por_anio["lift"] > 1).groupby("antecedente")["m"].sum()
    tabla["anios_lift_mayor_1"] = mayor.reindex(tabla["antecedente"]).to_numpy()
    # Por año solo se publica una regla si sus cinco años pasan la privacidad.
    publicable_anio = []
    for items in tabla["items"]:
        ok = True
        for anio in sorted(set(anios)):
            sub = matriz.filas(np.flatnonzero(anios == anio))
            if not rx.filtrar_publicables([sub.cobertura(items)], previas_anio[anio])[0]:
                ok = False
        if ok:
            for anio in sorted(set(anios)):
                sub = matriz.filas(np.flatnonzero(anios == anio))
                previas_anio[anio].append(sub.cobertura(items))
        publicable_anio.append(ok)
    tabla["por_anio_publicable"] = publicable_anio
    tabla["texto_ciudadano"] = [
        rx.texto_ciudadano(items, g, n, TASA, k, ANIOS)
        for items, g, n, k in zip(
            tabla["items"], tabla["n_graves"], tabla["n_antecedente"],
            tabla["anios_lift_mayor_1"],
        )
    ]
    for items in tabla["items"]:
        publicadas_train.append(matriz.cobertura(items))
    return tabla, por_anio, descartadas


def cv_publicable(id_, elegida, previas):
    """CV del conjunto con la regla de privacidad aplicada dentro del pliegue.

    En cada pliegue, las reglas ya publicadas se restringen a las filas de
    ajuste y la selección salta las que dejarían un grupo chico por resta.
    """
    experimento = rx.EXPERIMENTOS[id_]
    config = json.loads(elegida["config"])
    matriz = contexto.matriz(experimento["items"])
    oof = np.full(grave.size, np.nan)
    for ajuste, validacion in rx.pliegues_arica(grave):
        m_ajuste = matriz.filas(ajuste)
        previas_pliegue = [p[ajuste] for p in previas]
        tasa = float(grave[ajuste].mean())
        if experimento["metodo"] == "seleccion":
            filtradas = rx.filtrar_reglas(m_ajuste, grave[ajuste], anios[ajuste], config)
            tabla = rx.elegir_finales(
                m_ajuste, filtradas["repetidas"], config, previas=previas_pliegue
            )
        else:
            ranking = rx.subgrupos_wracc(
                m_ajuste, grave[ajuste], **{**config, "max_subgrupos": 100}
            )
            tabla = rx.elegir_publicables(
                m_ajuste, ranking, config["max_subgrupos"], previas_pliegue
            )
        oof[validacion] = rx.puntaje_matriz(
            matriz.filas(validacion), tabla["items"], tabla["confianza"], tasa
        )
    return oof


finales_f, por_anio_f, ids_finalistas, oofs_publicables = {}, {}, {}, {}
for numero, (id_, elegida) in enumerate(elegidas.items(), start=1):
    id_final = f"F{numero}_{id_}"
    ids_finalistas[id_] = id_final
    # Las previas incluyen al finalista anterior: el segundo respeta al primero.
    previas = list(publicadas_train)
    oofs_publicables[id_] = cr.cache(
        f"cv_publicable_{id_final}_{elegida['variante']}",
        lambda: {"oof": cv_publicable(id_, elegida, previas)},
    )["oof"]
    tabla, por_anio, descartadas = ajustar_finalista(id_, elegida)
    finales_f[id_final], por_anio_f[id_final] = tabla, por_anio
    print(
        f"{id_final}: {len(tabla)} reglas; descartadas por privacidad: {descartadas}; "
        f"lift mediano {tabla['lift'].median():.2f}; confianza mediana "
        f"{tabla['confianza'].median():.1%}; n mínimo {tabla['n_antecedente'].min()}; "
        f"con lift > 1 en los 5 años: {(tabla['anios_lift_mayor_1'] == 5).sum()}"
    )
    pr_publicable = rx.pr_auc_por_pliegue(grave, oofs_publicables[id_])
    print(
        f"   PR-AUC CV de la variante {elegida['pr_auc_cv']:.3f}; con la privacidad "
        f"dentro del pliegue {pr_publicable.mean():.3f} ± {pr_publicable.std(ddof=1):.3f}"
    )
    for texto in tabla["texto_ciudadano"].head(5):
        print("   ", texto)
'''

C_CONTRASTE = r'''r05 = r1["R05"]
significativas_pais = r05["significativas"]
matriz_simple = contexto.matriz("items_simples")
filas = []
for items in significativas_pais["items"]:
    cubre = matriz_simple.cobertura(items)
    filas.append(
        {
            "antecedente": rx.texto_antecedente(items),
            "n_antecedente": int(cubre.sum()),
            "n_graves": int((cubre & grave).sum()),
        }
    )
lado_arica = pd.DataFrame(filas)
lado_arica.attrs.update(n_total=int(grave.size), tasa_base=float(TASA))
lado_pais = significativas_pais[["antecedente", "n_antecedente", "n_graves"]].copy()
lado_pais.attrs.update(n_total=r05["n_total"], tasa_base=r05["tasa_base"])
contraste = rx.contraste_arica_pais(lado_arica, lado_pais)
contraste["en_finales_r05"] = contraste["antecedente"].isin(r05["finales"]["antecedente"])

# Privacidad: el lado de Arica solo con n >= 10 y sin diferencias chicas
# frente a lo ya publicado (proyecto y finalistas).
coberturas_arica = [matriz_simple.cobertura(rx.items_de_texto(a)) for a in contraste["antecedente"]]
publica_arica = rx.filtrar_publicables(coberturas_arica, publicadas_train)
for cubre, ok in zip(coberturas_arica, publica_arica):
    if ok:
        publicadas_train.append(cubre)
columnas_arica = rx.COLUMNAS_PRIVADAS["n_arica"] + ["n_arica"]
contraste.loc[~publica_arica, columnas_arica] = np.nan
# Lado del país (sin Arica): misma regla entre sus propias reglas.
datos_pais, matriz_pais = contexto.pais(tuple(rx.ATRIBUTOS_SIMPLES))
publica_pais = rx.filtrar_publicables(
    [matriz_pais.cobertura(rx.items_de_texto(a)) for a in contraste["antecedente"]]
)
assert publica_pais.all(), "alguna regla del país no es publicable"
contraste = contraste.sort_values("razon_lift", ascending=False).reset_index(drop=True)
mas_en_arica = contraste["ic_razon_inf"] > 1
menos_en_arica = contraste["ic_razon_sup"] < 1
print(
    f"Reglas de R05: {len(contraste)}; con lado de Arica publicable: "
    f"{int(publica_arica.sum())}; razón de lift con IC sobre 1: "
    f"{int(mas_en_arica.sum())}; bajo 1: {int(menos_en_arica.sum())}"
)
print(f"Tasa base: Arica {TASA:.2%} | país sin Arica {r05['tasa_base']:.2%}")
display(
    contraste[
        ["antecedente", "n_pais", "lift_pais", "n_arica", "lift_arica", "razon_lift",
         "ic_razon_inf", "ic_razon_sup"]
    ].round(2)
)
'''

C_SUBGRUPOS = r'''r07 = r1["R07"]["finales"].copy()
matriz_comp = contexto.matriz("items_composicion")
coberturas_r07 = [matriz_comp.cobertura(i) for i in r07["items"]]
publica_r07 = rx.filtrar_publicables(coberturas_r07, publicadas_train)
for cubre, ok in zip(coberturas_r07, publica_r07):
    if ok:
        publicadas_train.append(cubre)
r07["ambito"] = "arica_entrenamiento"
r07["experimento"] = "R07"
r07.loc[~publica_r07, rx.COLUMNAS_PRIVADAS["n_antecedente"] + ["n_antecedente"]] = np.nan
print(f"R07 (Arica): {len(r07)} subgrupos, publicables {int(publica_r07.sum())}")
display(r07[["antecedente", "n_antecedente", "confianza", "lift", "wracc"]].round(3))

r08_tabla = r08["subgrupos"].copy()
datos_seg, matriz_seg = contexto.pais(tuple(rx.ATRIBUTOS_COLISION), solo_segmento=True)
publica_r08 = rx.filtrar_publicables([matriz_seg.cobertura(i) for i in r08_tabla["items"]])
assert publica_r08.all(), "algún subgrupo del país no es publicable"
r08_tabla["ambito"] = "pais_entrenamiento_colisiones"
r08_tabla["experimento"] = "R08"
print(
    f"R08 (país sin Arica, colisiones y choques, tasa {r08['tasa_base']:.2%}): "
    f"{len(r08_tabla)} subgrupos; con moto: "
    f"{int(r08_tabla['antecedente'].str.contains('moto|vulnerable|dos_ruedas').sum())}"
)
display(r08_tabla[["antecedente", "n_antecedente", "confianza", "lift", "wracc"]].round(3))
'''

C_CONGELAR = r'''def huella(valor):
    texto = json.dumps(valor, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def regla_json(fila):
    return {
        "antecedente": fila["antecedente"],
        "n_antecedente": int(fila["n_antecedente"]),
        "confianza": round(float(fila["confianza"]), 6),
        "ic_inf": round(float(fila["ic_inf"]), 6),
        "ic_sup": round(float(fila["ic_sup"]), 6),
        "lift": round(float(fila["lift"]), 6),
        "anios_lift_mayor_1": int(fila["anios_lift_mayor_1"]),
    }


seccion_reglas = []
for id_, elegida in elegidas.items():
    id_final = ids_finalistas[id_]
    tabla = finales_f[id_final]
    experimento = rx.EXPERIMENTOS[id_]
    oof = oofs_publicables[id_]
    pr_pliegues = rx.pr_auc_por_pliegue(grave, oof)
    contra_c01 = bootstrap_pareado(grave, oof, oof_c01)
    contra_base = bootstrap_pareado(grave, oof, r1["BASE_TIPO"]["oof"])
    contra_ref = bootstrap_pareado(grave, oof, r1["REF"]["oof"])
    supera_base = bool(contra_base["clara"] and contra_base["diferencia"] > 0)
    print(
        f"{id_final} frente a BASE_TIPO ({r1['BASE_TIPO']['pr_auc_cv']:.3f}) con la "
        f"privacidad dentro del pliegue: {contra_base['diferencia']:+.3f} "
        f"[{contra_base['ic_inf']:+.3f}, {contra_base['ic_sup']:+.3f}]; "
        + ("supera a la base." if supera_base else "sin diferencia clara con la base.")
    )
    seccion_reglas.append(
        {
            "id": id_final,
            "origen": id_,
            "variante": elegida["variante"],
            "datos": experimento["datos"],
            "items": experimento["items"],
            "metodo": experimento["metodo"],
            "filtros": json.loads(elegida["config"]),
            "criterio": (
                "mayor PR-AUC de CV como clasificador entre las variantes con "
                f"<= {LEGIBLE} reglas; empate (IC pareado con 0) al de menos reglas; "
                "reglas publicables (n >= 10 y sin grupos de 1 a 9 por resta)"
            ),
            "tasa_base_entrenamiento": round(float(TASA), 6),
            "entrenamiento": {
                "n_reglas": int(len(tabla)),
                "lift_mediano": round(float(tabla["lift"].median()), 6),
                "conf_mediana": round(float(tabla["confianza"].median()), 6),
                "soporte_min_n": int(tabla["n_antecedente"].min()),
                "pct_se_repite": round(
                    float((tabla["anios_lift_mayor_1"] >= 4).mean() * 100), 4
                ),
                "pr_auc_cv": round(float(pr_pliegues.mean()), 6),
                "sd_cv": round(float(pr_pliegues.std(ddof=1)), 6),
                # Ojo: ``elegida`` sale de la tabla con privacidad, así que este
                # valor repite ``pr_auc_cv``. La CV sin privacidad de cada variante
                # está en e04_ronda2.csv (columna pr_auc_cv_sin_privacidad).
                "pr_auc_cv_sin_privacidad": round(float(elegida["pr_auc_cv"]), 6),
                "estabilidad": round(float(elegida["estabilidad"]), 6),
                "dif_pr_auc_vs_c01": round(contra_c01["diferencia"], 6),
                "ic_dif_vs_c01": [
                    round(contra_c01["ic_inf"], 6), round(contra_c01["ic_sup"], 6)
                ],
                "supera_base_tipo": supera_base,
                "dif_pr_auc_vs_base_tipo": round(contra_base["diferencia"], 6),
                "ic_dif_vs_base_tipo": [
                    round(contra_base["ic_inf"], 6), round(contra_base["ic_sup"], 6)
                ],
                "dif_pr_auc_vs_ref": round(contra_ref["diferencia"], 6),
                "ic_dif_vs_ref": [
                    round(contra_ref["ic_inf"], 6), round(contra_ref["ic_sup"], 6)
                ],
            },
            "reglas": [regla_json(f) for _, f in tabla.iterrows()],
        }
    )
seccion_reglas = json.loads(json.dumps(seccion_reglas, ensure_ascii=False))

bytes_antes = FINALISTAS.read_bytes()
secciones = json.loads(bytes_antes.decode("utf-8"))
huellas_antes = {k: huella(v) for k, v in secciones.items() if k != "reglas"}
if "reglas" in secciones:
    # Reejecución: la sección ya estaba congelada y debe ser idéntica.
    assert huella(secciones["reglas"]) == huella(seccion_reglas), "finalistas distintos"
    print("La sección reglas ya existía y es idéntica: no se reescribe.")
else:
    secciones["reglas"] = seccion_reglas
    FINALISTAS.write_text(
        json.dumps(secciones, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("Sección reglas escrita en finalistas.json.")
secciones = json.loads(FINALISTAS.read_text(encoding="utf-8"))
for nombre, valor in huellas_antes.items():
    assert huella(secciones[nombre]) == valor, nombre
print("Huellas de las secciones previas (sin cambios):", {k: v[:12] for k, v in huellas_antes.items()})
print("sha256 de finalistas.json:", hashlib.sha256(FINALISTAS.read_bytes()).hexdigest()[:16])
for finalista in secciones["reglas"]:
    print(finalista["id"], finalista["variante"], finalista["entrenamiento"])
'''

C_PRUEBA = r'''# Apertura única de la prueba de Arica para las reglas (declarada: 1).
seccion = abrir_prueba("reglas")
prueba = rx.cargar_arica("prueba", seccion)
assert (prueba["particion"] == "prueba").all()
grave_prueba = prueba["grave"].to_numpy().astype(bool)
TASA_PRUEBA = grave_prueba.mean()
print(f"Prueba de Arica: {len(prueba)} siniestros, {grave_prueba.sum()} graves ({TASA_PRUEBA:.2%})")

matriz_prueba_comp = rx.MatrizItems.desde_items(prueba["items_composicion"])
publicadas_prueba = rx.previas_publicadas("arica_prueba", matriz_prueba_comp)
resumen_prueba, pruebas_reglas, puntajes_prueba = [], {}, {}
for finalista in seccion:
    matriz_p = rx.MatrizItems.desde_items(prueba[finalista["items"]])
    filas = []
    for regla in finalista["reglas"]:
        cubre = matriz_p.cobertura(rx.items_de_texto(regla["antecedente"]))
        n, g = int(cubre.sum()), int((cubre & grave_prueba).sum())
        inf, sup = wilson(g, n)
        ok = rx.filtrar_publicables([cubre], publicadas_prueba)[0]
        if ok:
            publicadas_prueba.append(cubre)
        filas.append(
            {
                "antecedente": regla["antecedente"],
                "publicable": ok,
                "n_prueba": n,
                "confianza_prueba": g / n if n else np.nan,
                "ic_inf_prueba": inf,
                "ic_sup_prueba": sup,
                "lift_prueba": (g / n) / TASA_PRUEBA if n else np.nan,
                "dentro_ic_entrenamiento": (
                    regla["ic_inf"] <= g / n <= regla["ic_sup"] if n else False
                ),
            }
        )
    tabla = pd.DataFrame(filas)
    pruebas_reglas[finalista["id"]] = tabla
    reglas_tabla = pd.DataFrame(finalista["reglas"])
    puntaje = rx.reglas_como_clasificador(
        reglas_tabla, prueba[finalista["items"]], finalista["tasa_base_entrenamiento"]
    )
    puntajes_prueba[finalista["id"]] = puntaje
    pr_auc = average_precision_score(grave_prueba, puntaje)
    generador = np.random.default_rng(SEMILLA)
    replicas = []
    for _ in range(2000):
        indices = generador.integers(0, grave_prueba.size, grave_prueba.size)
        if grave_prueba[indices].any():
            replicas.append(average_precision_score(grave_prueba[indices], puntaje[indices]))
    ic = np.percentile(replicas, [2.5, 97.5])
    resumen_prueba.append(
        {
            "id": finalista["id"],
            "n_reglas": len(tabla),
            "lift_mediano_entrenamiento": finalista["entrenamiento"]["lift_mediano"],
            "lift_mediano_prueba": float(tabla["lift_prueba"].median()),
            "conf_mediana_entrenamiento": finalista["entrenamiento"]["conf_mediana"],
            "conf_mediana_prueba": float(tabla["confianza_prueba"].median()),
            "pct_lift_mayor_1_prueba": float((tabla["lift_prueba"] > 1).mean() * 100),
            "pct_conf_dentro_ic": float(tabla["dentro_ic_entrenamiento"].mean() * 100),
            "pr_auc_cv": finalista["entrenamiento"]["pr_auc_cv"],
            "pr_auc_prueba": float(pr_auc),
            "ic_pr_auc_inf": float(ic[0]),
            "ic_pr_auc_sup": float(ic[1]),
        }
    )
resumen_prueba = pd.DataFrame(resumen_prueba)
display(resumen_prueba.round(3))
clasificacion_prueba = pd.read_csv(RESULTADOS / "e02_prueba_arica.csv", encoding="utf-8-sig")
clasificacion_prueba = clasificacion_prueba.set_index("id")
for id_modelo in ["ACTUAL", "R2_C14"]:
    fila = clasificacion_prueba.loc[id_modelo]
    print(
        f"Clasificación {id_modelo} ({fila['algoritmo']}) en la misma prueba: PR-AUC "
        f"{fila['pr_auc']:.3f} [{fila['pr_auc_ic_inf']:.3f}, {fila['pr_auc_ic_sup']:.3f}]"
    )
print(
    "Lift mediano en prueba de las 15 reglas de referencia (ya publicado):",
    round(float(finales_ref["lift_prueba"].median()), 2),
)
'''

C_PRUEBA_DETALLE = r'''for id_final, tabla in pruebas_reglas.items():
    publicable = tabla["publicable"]
    print(
        f"{id_final}: reglas con n de prueba publicable {int(publicable.sum())} de "
        f"{len(tabla)}; lift > 1 en prueba: {int((tabla['lift_prueba'] > 1).sum())}"
    )
    vista = finales_f[id_final][["antecedente", "n_antecedente", "confianza", "lift"]].merge(
        tabla, on="antecedente"
    )
    columnas_p = ["n_prueba", "confianza_prueba", "lift_prueba"]
    vista.loc[~vista["publicable"], columnas_p] = np.nan
    display(vista[["antecedente", "n_antecedente", "confianza", "lift"] + columnas_p].round(3))

# Confirmación de R08 en la prueba del país (20 % del resto del país).
exigir_memoria(1.5)
prueba_pais = rx.cargar_pais("prueba", rx.ATRIBUTOS_COLISION, solo_segmento=True)
grave_pp = prueba_pais["grave"].to_numpy()
matriz_pp = rx.MatrizItems.desde_items(prueba_pais["items"])
tasa_pp = grave_pp.mean()
coberturas_pp = [matriz_pp.cobertura(i) for i in r08_tabla["items"]]
publica_pp = rx.filtrar_publicables(coberturas_pp)
r08_tabla["n_pais_prueba"] = [int(c.sum()) for c in coberturas_pp]
r08_tabla["conf_pais_prueba"] = [(c & grave_pp).sum() / c.sum() for c in coberturas_pp]
r08_tabla["lift_pais_prueba"] = r08_tabla["conf_pais_prueba"] / tasa_pp
r08_tabla.loc[~publica_pp, rx.COLUMNAS_PRIVADAS["n_pais_prueba"] + ["n_pais_prueba"]] = np.nan
print(
    f"R08 en la prueba del país: {len(prueba_pais)} colisiones y choques "
    f"({tasa_pp:.2%} graves); subgrupos con lift > 1: "
    f"{int((r08_tabla['lift_pais_prueba'] > 1).sum())} de {len(r08_tabla)}; "
    f"razón mediana lift prueba / entrenamiento "
    f"{(r08_tabla['lift_pais_prueba'] / r08_tabla['lift']).median():.2f}"
)
'''

C_PUBLICAR = r'''def guardar(tabla, nombre):
    tabla.to_csv(RESULTADOS / nombre, index=False, encoding="utf-8-sig")
    print(f"Guardada: {nombre} ({len(tabla)} filas)")


# Comparativo: ronda 1, R06, R08 y los finalistas de la ronda 2.
filas_extra = [
    {
        "id": "R06",
        "ronda": 1,
        "datos": "País y Arica",
        "filtros": rx.EXPERIMENTOS["R05"]["descripcion"] + "; razón de lift Arica/país",
        "n_reglas": len(contraste),
        "pct_se_repite": np.nan,
    },
    {
        "id": "R08",
        "ronda": 1,
        "datos": "País",
        "filtros": "pysubgroup WRAcc en colisiones y choques, profundidad 2, n >= 50",
        **rx.resumen_conjunto(r08["subgrupos"], r08["pct_se_repite"]),
        "pr_auc_segmento": r08["pr_auc_segmento"],
        "pr_auc_segmento_c01": r08["pr_auc_segmento_c01"],
    },
]
for finalista in seccion_reglas:
    filas_extra.append(
        {
            "id": finalista["id"],
            "ronda": 2,
            "datos": finalista["datos"],
            "filtros": finalista["variante"],
            **{k: finalista["entrenamiento"][k] for k in [
                "n_reglas", "lift_mediano", "conf_mediana", "soporte_min_n",
                "pct_se_repite", "pr_auc_cv", "sd_cv", "estabilidad"]},
        }
    )
tabla_comparativo = pd.concat([comparativo, pd.DataFrame(filas_extra)], ignore_index=True)
contra_c01 = boot_r1[boot_r1["contra"] == "C01"].set_index("id")
tabla_comparativo["dif_vs_c01"] = tabla_comparativo["id"].map(contra_c01["diferencia"])
tabla_comparativo["ic_dif_inf"] = tabla_comparativo["id"].map(contra_c01["ic_inf"])
tabla_comparativo["ic_dif_sup"] = tabla_comparativo["id"].map(contra_c01["ic_sup"])
for finalista in seccion_reglas:
    fila = tabla_comparativo["id"] == finalista["id"]
    tabla_comparativo.loc[fila, "dif_vs_c01"] = finalista["entrenamiento"]["dif_pr_auc_vs_c01"]
    tabla_comparativo.loc[fila, "ic_dif_inf"] = finalista["entrenamiento"]["ic_dif_vs_c01"][0]
    tabla_comparativo.loc[fila, "ic_dif_sup"] = finalista["entrenamiento"]["ic_dif_vs_c01"][1]
guardar(tabla_comparativo, "e04_comparativo.csv")
guardar(ronda2.drop(columns="config"), "e04_ronda2.csv")
guardar(boot_r1, "e04_clasificador.csv")
guardar(resumen_prueba, "e04_prueba_arica.csv")

# Reglas finales de cada finalista (entrenamiento y prueba).
filas_anio = []
for id_final, tabla in finales_f.items():
    prueba_tabla = pruebas_reglas[id_final]
    salida = tabla[
        ["antecedente", "n_antecedente", "confianza", "ic_inf", "ic_sup", "lift",
         "anios_lift_mayor_1", "texto_ciudadano"]
    ].merge(prueba_tabla, on="antecedente", how="left")
    no_publicable = ~salida["publicable"].astype(bool)
    salida.loc[no_publicable, ["n_prueba"] + rx.COLUMNAS_PRIVADAS["n_prueba"]] = np.nan
    salida.insert(0, "ambito", "arica_entrenamiento")
    salida = salida.drop(columns=["publicable", "dentro_ic_entrenamiento"])
    guardar(salida, f"e04_reglas_finales_{id_final}.csv")
    publicables = tabla.loc[tabla["por_anio_publicable"], "antecedente"]
    por_anio = por_anio_f[id_final]
    por_anio = por_anio[por_anio["antecedente"].isin(publicables)]
    filas_anio.append(
        pd.DataFrame(
            {
                "finalista": id_final,
                "ambito": "arica_entrenamiento",
                "antecedente": por_anio["antecedente"],
                "anio": por_anio["anio"],
                "n_anio": por_anio["n_antecedente"],
                "confianza_anio": por_anio["confianza"],
                "lift_anio": por_anio["lift"],
            }
        )
    )
guardar(pd.concat(filas_anio, ignore_index=True), "e04_reglas_por_anio.csv")

columnas_sub = ["experimento", "ambito", "antecedente", "n_antecedente", "confianza",
                "ic_inf", "ic_sup", "lift", "wracc"]
subgrupos = pd.concat(
    [
        r07[columnas_sub],
        r08_tabla[columnas_sub + ["n_pais_prueba", "conf_pais_prueba", "lift_pais_prueba"]],
    ],
    ignore_index=True,
)
guardar(subgrupos, "e04_subgrupos.csv")
guardar(contraste, "e04_contraste_arica_pais.csv")

# Revisión de privacidad sobre lo escrito: n >= 10 y sin diferencias chicas.
tablas = {r.name: pd.read_csv(r, encoding="utf-8-sig") for r in RESULTADOS.glob("e04_*.csv")}
for nombre, tabla in tablas.items():
    for columna_n in rx.COLUMNAS_PRIVADAS:
        if columna_n in tabla.columns:
            assert (tabla[columna_n].dropna() >= rx.N_MINIMO_PUBLICAR).all(), nombre
pares = rx.pares_con_diferencia_chica(rx.reglas_publicadas(tablas))
print("Pares anidados con diferencia de 1 a 9 siniestros:", len(pares))
assert not pares, pares[:5]
'''


C_CIERRE = r'''cierre = pd.read_csv(RESULTADOS / "e04_ronda2_vs_ronda1.csv", encoding="utf-8-sig")
print("Ronda 2 frente a ronda 1 (bootstrap pareado, entrenamiento de Arica):")
display(cierre.drop(columns="variante").round(3))
print(
    "Orígenes con mejora clara (IC sobre 0) en alguna variante:",
    sorted(cierre.loc[cierre["mejora_clara"], "origen"].unique()),
)
finalistas_cierre = cierre[cierre["comparacion"].str.startswith("finalista")]
print("Finalistas:")
display(finalistas_cierre[["origen", "variante", "diferencia", "ic_inf", "ic_sup", "mejora_clara"]])

comprobaciones = pd.read_csv(RESULTADOS / "e04_comprobaciones.csv", encoding="utf-8-sig")
display(comprobaciones)
zona_prueba = pd.read_csv(RESULTADOS / "e04_zona_prueba.csv", encoding="utf-8-sig")
print("Mirada descriptiva a la prueba (solo zona, sin gravedad), posterior a congelar:")
display(zona_prueba)

ronda2_csv = pd.read_csv(RESULTADOS / "e04_ronda2.csv", encoding="utf-8-sig")
congelados = json.loads(FINALISTAS.read_text(encoding="utf-8"))["reglas"]
elegidas_csv = ronda2_csv[ronda2_csv["variante"].isin([f["variante"] for f in congelados])]
print("PR-AUC sin privacidad de las variantes finalistas (e04_ronda2.csv):")
display(elegidas_csv[["variante", "pr_auc_cv", "pr_auc_cv_sin_privacidad"]].round(4))
print("Lo que dice finalistas.json en pr_auc_cv_sin_privacidad:")
for finalista in congelados:
    entrenamiento = finalista["entrenamiento"]
    print(
        finalista["id"], entrenamiento["pr_auc_cv_sin_privacidad"], "=", entrenamiento["pr_auc_cv"]
    )
'''


# --- Armado del cuaderno -------------------------------------------------------

SECUENCIA = [
    ("md", P00), ("code", C_SETUP),
    ("md", P01), ("code", C_DATOS),
    ("md", P02), ("code", C_REF),
    ("md", P03), ("code", C_R1),
    ("md", P04), ("code", C_BOOT),
    ("md", P05), ("code", C_MODELOS),
    ("md", P06), ("code", C_REGISTRO_R1),
    ("md", P07), ("code", C_R2),
    ("md", P08), ("code", C_FINALISTAS),
    ("md", P09), ("code", C_CONTRASTE),
    ("md", P10), ("code", C_SUBGRUPOS),
    ("md", P11), ("code", C_CONGELAR),
    ("md", P12), ("code", C_PRUEBA),
    ("md", P13), ("code", C_PRUEBA_DETALLE),
    ("md", P14), ("code", C_PUBLICAR),
    ("md", P15), ("code", C_CIERRE),
    ("md", P16),
]


def main():
    nuevas = nbformat.v4.new_markdown_cell, nbformat.v4.new_code_cell
    fabrica = {"md": nuevas[0], "code": nuevas[1]}
    cuaderno = nbformat.v4.new_notebook()
    cuaderno.cells = [fabrica[tipo](texto) for tipo, texto in SECUENCIA]
    cuaderno.metadata = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
    }
    nbformat.write(cuaderno, str(RUTA))
    print("celdas:", len(SECUENCIA))


if __name__ == "__main__":
    main()
