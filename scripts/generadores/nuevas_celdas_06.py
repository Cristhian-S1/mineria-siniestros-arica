"""Código nuevo de las celdas c4 a c9 y c13 (ronda de corrección 1)."""

NUEVAS = {}

NUEVAS["c4"] = '''solo_grave = candidatas["consequents"].apply(
    lambda c: set(c) == {"grave=1"}
)
estructura = reglas.hacia_grave(candidatas, min_conf=0.0, min_lift=0.0)
con_confianza = reglas.hacia_grave(candidatas, min_conf=MIN_CONF, min_lift=0.0)
reglas_grave = reglas.hacia_grave(candidatas, min_conf=MIN_CONF, min_lift=MIN_LIFT)

print("Con consecuente grave=1:", int(solo_grave.sum()))
print("Sin 'grave=' ni antecedentes solo desconocidos:", len(estructura))
print("Con confianza >= 0,25:", len(con_confianza))
print("Con lift >= 1,5:", len(reglas_grave))
print(
    "Lift mínimo entre las reglas con confianza >= 0,25:",
    formato_coma(con_confianza["lift"].min(), 2),
)
largo_antecedente = reglas_grave["antecedents"].apply(len)
print(largo_antecedente.value_counts().sort_index().to_string())'''

NUEVAS["c5"] = '''sin_redundantes = reglas.sin_redundancia(reglas_grave)

print("Antes:", len(reglas_grave), "| después:", len(sin_redundantes))
largo_antecedente = sin_redundantes["antecedents"].apply(len)
print(largo_antecedente.value_counts().sort_index().to_string())'''

NUEVAS["c6"] = '''antecedentes = list(sin_redundantes["antecedents"])

metricas_train = pd.DataFrame(
    [reglas.metricas_de_regla(matriz, grave, a) for a in antecedentes]
)
significancia = reglas.fisher_bh(matriz, grave, antecedentes)

tabla = pd.concat([metricas_train, significancia], axis=1)
tabla.insert(0, "antecedente", [reglas.texto_antecedente(a) for a in antecedentes])
tabla["marca_registro_2023"] = [
    reglas.marca_registro_2023(a) for a in antecedentes
]
tabla["items"] = antecedentes

# La confianza recalculada debe coincidir con la de mlxtend
diferencia = (sin_redundantes["confidence"].to_numpy() - tabla["confianza"]).abs()
print("Diferencia máxima de confianza con mlxtend:", float(diferencia.max()))

significativas = tabla[tabla["q_bh"] < Q_MAXIMO].reset_index(drop=True)
print("Reglas evaluadas con Fisher:", len(tabla))
print("Con q de Benjamini-Hochberg < 0,05:", len(significativas))
print("Mayor p de Fisher:", f"{tabla['p_fisher'].max():.2e}")
print("Mayor q de Benjamini-Hochberg:", f"{tabla['q_bh'].max():.2e}")
print("Reglas con ítems de fuga o dos ruedas:", int(tabla["marca_registro_2023"].sum()))

privacidad.anular_si_n_chico(tabla.drop(columns="items")).to_csv(
    CARPETA_REGLAS / "reglas_candidatas.csv", index=False, encoding="utf-8-sig"
)'''

NUEVAS["c7"] = '''matriz_prueba_completa = reglas.a_matriz(prueba["items"])
grave_prueba = matriz_prueba_completa["grave=1"]
matriz_prueba = matriz_prueba_completa.reindex(
    columns=matriz.columns, fill_value=False
)

metricas_prueba = pd.DataFrame(
    [
        reglas.metricas_de_regla(matriz_prueba, grave_prueba, a)
        for a in significativas["items"]
    ]
)
significativas["n_antecedente_prueba"] = metricas_prueba["n_antecedente"]
significativas["confianza_prueba"] = metricas_prueba["confianza"]
significativas["lift_prueba"] = metricas_prueba["lift"]

# La prueba solo se reporta: no descarta ninguna regla
sin_replica = significativas[significativas["lift_prueba"] <= 1]
n_lift_mayor_1 = int((significativas["lift_prueba"] > 1).sum())
n_lift_mayor_15 = int((significativas["lift_prueba"] >= MIN_LIFT).sum())

print("Tasa de graves en prueba:", formato_coma(grave_prueba.mean() * 100, 2), "%")
con_casos = int((metricas_prueba["n_antecedente"] > 0).sum())
print("Reglas con casos en la prueba:", con_casos)
print("Con lift > 1 en la prueba:", n_lift_mayor_1)
print("Con lift >= 1,5 en la prueba:", n_lift_mayor_15)
print("Con lift <= 1 en la prueba:", len(sin_replica))
print(
    "Mediana de la confianza (entrenamiento | prueba):",
    formato_coma(significativas["confianza"].median() * 100, 1),
    "|",
    formato_coma(significativas["confianza_prueba"].median() * 100, 1),
)
columnas_corto = [
    "antecedente",
    "n_antecedente",
    "lift",
    "n_antecedente_prueba",
    "lift_prueba",
]
sin_replica = privacidad.anular_si_n_chico(sin_replica[columnas_corto])
print(sin_replica.round(2).to_string(index=False))'''

NUEVAS["c8"] = '''por_anio = reglas.metricas_por_anio(
    matriz, grave, entrenamiento["anio"], list(significativas["items"])
)

por_anio["lift_mayor_1"] = por_anio["lift"] > 1
conteo_anios = por_anio.groupby("antecedente")["lift_mayor_1"].sum()
significativas["anios_lift_mayor_1"] = conteo_anios.reindex(
    significativas["antecedente"]
).to_numpy()
significativas["se_repite"] = significativas["anios_lift_mayor_1"] >= MIN_ANIOS

print("Reglas según años con lift > 1:")
print(significativas["anios_lift_mayor_1"].value_counts().sort_index().to_string())
n_repiten = int(significativas["se_repite"].sum())
print("Reglas que se repiten:", n_repiten, "de", len(significativas))
mediana_casos = por_anio["n_antecedente"].median()
print("Casos del antecedente por regla y año (mediana):", mediana_casos)
por_anio_pub = privacidad.anular_si_n_chico(por_anio, por="antecedente")
print("Lift mínimo en un año:", formato_coma(por_anio_pub["lift"].min(), 2))'''

NUEVAS["c8b"] = '''repetidas = significativas[significativas["se_repite"]]
ordenadas = repetidas.sort_values("lift", ascending=False).reset_index(drop=True)


def elegir(max_jaccard):
    """Primeras reglas por lift que cubren siniestros distintos."""
    posiciones = reglas.diversificar(
        matriz, list(ordenadas["items"]), max_jaccard, MAX_FINALES
    )
    return ordenadas.iloc[posiciones].reset_index(drop=True)


def resumir(seleccion):
    con_atropello = seleccion["antecedente"].str.contains("tipo=ATROPELLO")
    con_peaton = seleccion["antecedente"].str.contains("IMPRUDENCIA_DEL_PEATON")
    cubiertos = np.zeros(len(matriz), dtype=bool)
    for antecedente in seleccion["items"]:
        cubiertos |= matriz[list(antecedente)].all(axis=1).to_numpy()
    return {
        "reglas": len(seleccion),
        "con tipo=ATROPELLO": int(con_atropello.sum()),
        "atropello o imprudencia peatón": int((con_atropello | con_peaton).sum()),
        "siniestros cubiertos": int(cubiertos.sum()),
    }


referencia = elegir(MAX_JACCARD)
alternativas = {
    "sin diversificar": elegir(1.01),
    "Jaccard < 0,3": elegir(0.3),
    "Jaccard < 0,5 (elegido)": referencia,
    "Jaccard < 0,9": elegir(0.9),
}
filas = []
for nombre, seleccion in alternativas.items():
    fila = {"criterio": nombre, **resumir(seleccion)}
    fila["coinciden con el elegido"] = len(
        set(seleccion["antecedente"]) & set(referencia["antecedente"])
    )
    filas.append(fila)
comparacion = pd.DataFrame(filas)
display(comparacion)'''

NUEVAS["c9"] = '''finales = referencia

COLUMNAS_FINALES = [
    "antecedente",
    "n_antecedente",
    "soporte",
    "confianza",
    "lift",
    "p_fisher",
    "q_bh",
    "n_antecedente_prueba",
    "confianza_prueba",
    "lift_prueba",
    "anios_lift_mayor_1",
    "se_repite",
    "marca_registro_2023",
]
# Con n < 10 no se publican soporte, confianza ni lift (despejan los graves).
# Lo que se imprime y se grafica en adelante usa estas versiones publicables.
finales_pub = privacidad.anular_si_n_chico(finales[COLUMNAS_FINALES])
finales_pub.to_csv(
    CARPETA_REGLAS / "reglas_finales.csv", index=False, encoding="utf-8-sig"
)

por_anio_finales = por_anio[por_anio["antecedente"].isin(finales["antecedente"])]
por_anio_finales = por_anio_finales.drop(columns="lift_mayor_1")
# Si de una regla queda oculto un solo año, sus graves saldrían restando los
# demás años del total de entrenamiento: se oculta también el año siguiente.
por_anio_pub = privacidad.anular_si_n_chico(por_anio_finales, por="antecedente")
por_anio_pub.to_csv(
    CARPETA_REGLAS / "reglas_por_anio.csv", index=False, encoding="utf-8-sig"
)

print("Reglas que se repiten:", len(repetidas))
print("Reglas finales:", len(finales))
n_marcadas = int(finales["marca_registro_2023"].sum())
print("Finales con ítems de fuga o dos ruedas:", n_marcadas)
print("Finales que se repiten:", int(finales["se_repite"].sum()))
print("Filas de reglas_por_anio.csv:", len(por_anio_finales))

peor = por_anio_pub.loc[por_anio_pub["lift"].idxmin()]
print("Lift mínimo anual entre las finales:", formato_coma(peor["lift"], 2))
print("  regla:", peor["antecedente"], "| año:", int(peor["anio"]))
print("  casos del antecedente ese año:", int(peor["n_antecedente"]))
minimo_casos_anio = por_anio_finales["n_antecedente"].min()
print("Casos mínimos del antecedente en un año:", minimo_casos_anio)

columnas_corto = ["antecedente", "n_antecedente", "confianza", "lift", "lift_prueba"]
print("Las tres reglas con menor q:")
menor_q = significativas.sort_values("q_bh").head(3)
menor_q = privacidad.anular_si_n_chico(menor_q[columnas_corto])
print(menor_q.round(3).to_string(index=False))'''

NUEVAS["c13"] = '''resumen = pd.DataFrame(
    [
        ("Conjuntos frecuentes (soporte >= 0,005)", len(frecuentes), "filtro"),
        ("Reglas con confianza >= 0,25", len(candidatas), "filtro"),
        ("Consecuente exactamente grave=1", int(solo_grave.sum()), "filtro"),
        ("Sin 'grave=' ni solo desconocidos", len(estructura), "filtro"),
        ("Confianza >= 0,25", len(con_confianza), "filtro"),
        ("Lift >= 1,5", len(reglas_grave), "filtro"),
        ("Sin redundancia", len(sin_redundantes), "filtro"),
        ("Fisher con q de Benjamini-Hochberg < 0,05", len(significativas), "filtro"),
        ("Se repiten (lift > 1 en 4 de 5 años)", n_repiten, "filtro"),
        ("Finales (cobertura distinta, hasta 15)", len(finales), "filtro"),
        ("Lift > 1 en la prueba", n_lift_mayor_1, "informativo"),
        ("Lift >= 1,5 en la prueba", n_lift_mayor_15, "informativo"),
    ],
    columns=["paso", "reglas", "tipo"],
)
resumen.to_csv(CARPETA_REGLAS / "conteo_filtros.csv", index=False, encoding="utf-8-sig")
display(resumen)'''
