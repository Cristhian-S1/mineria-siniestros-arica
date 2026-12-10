// Construye proyecto/presentacion/presentacion_extendida.pptx con pptxgenjs
// (19 diapositivas; respaldo de la presentación final de 7 diapositivas).
// Las cifras vienen de proyecto/informe/informe.md (informe final revisado).
//
// Uso, desde proyecto/ (pptxgenjs no está instalado: ver scripts/README.md):
//   NODE_PATH=<carpeta con node_modules/pptxgenjs> node scripts/construir_presentacion.js [salida.pptx]
// Variable opcional APPLY_THEME_JS: ruta de apply_theme.js (skill pptx) para fijar el tema del
// archivo; si no existe, la presentación se escribe igual, sin ese paso.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const RUTA_APPLY_THEME =
  process.env.APPLY_THEME_JS ||
  "C:/Users/alumnos.LAPTOP-LGABPBVS/.claude/skills/synced/8d0b8a4e-b479-4ef6-8b4f-b28a98341df2_810d9309-7c42-418d-8d6e-c10389c17745/pptx/scripts/apply_theme.js";
const applyTheme = fs.existsSync(RUTA_APPLY_THEME)
  ? require(RUTA_APPLY_THEME).applyTheme
  : null;

// Este archivo está en proyecto/scripts/, así que la raíz es la carpeta superior.
const PROYECTO = path.resolve(__dirname, "..").replace(/\\/g, "/");
const FIG = PROYECTO + "/informe/figuras/";
const CAP = PROYECTO + "/presentacion/capturas_app/";
const SALIDA = process.argv[2] || PROYECTO + "/presentacion/presentacion_extendida.pptx";

const THEME = {
  name: "Siniestros Arica",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2533", // texto
    lt1: "FFFFFF",
    dk2: "0F2A43", // azul noche
    lt2: "EDF1F5", // gris claro de tarjetas
    accent1: "0072B2", // azul
    accent2: "D55E00", // naranjo (grave)
    accent3: "56B4E9", // celeste
    accent4: "5B6B7B", // gris texto secundario
    accent5: "CFD8E1", // bordes
    accent6: "134569", // azul medio sobre fondo oscuro
    hlink: "0072B2",
    folHlink: "5B6B7B",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5,625 pulgadas, igual que la fase 1
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.author = "Cristhian Sánchez, Joshua Jara y Fabian Quezada";
pres.title = "Factores asociados a la gravedad de los siniestros de tránsito en Arica y Parinacota (2020-2024)";
pres.subject = "Presentación final del proyecto de Minería de Datos";
const C = pres.SchemeColor;

const PIE = "Informe final · Siniestros de tránsito en Arica y Parinacota, 2020-2024";

// ---------- utilidades ----------
function tamanoPng(ruta) {
  const b = fs.readFileSync(ruta);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
// Ajusta una imagen dentro de una caja, conservando la proporción.
function imagen(slide, ruta, x, y, maxW, maxH, nombre, alinear = "centro") {
  const t = tamanoPng(ruta);
  let w = maxW;
  let h = (w * t.h) / t.w;
  if (h > maxH) {
    h = maxH;
    w = (h * t.w) / t.h;
  }
  const dx = alinear === "izq" ? 0 : (maxW - w) / 2;
  slide.addImage({ path: ruta, x: x + dx, y, w, h, objectName: nombre, altText: nombre });
  return { x: x + dx, y, w, h };
}
function texto(slide, contenido, opciones) {
  slide.addText(contenido, Object.assign({ isTextBox: true, margin: 0, valign: "top" }, opciones));
}
function hexagono(slide, x, y, d, relleno, etiqueta, nombre, tam = 11) {
  slide.addText(etiqueta || "", {
    shape: pres.shapes.HEXAGON,
    x, y, w: d, h: d * 0.866,
    fill: { color: relleno },
    line: { color: relleno, width: 0 },
    color: C.background1, bold: true, fontSize: tam, align: "center", valign: "middle",
    margin: 0, objectName: nombre,
  });
}
function tarjeta(slide, x, y, w, h, nombre, relleno = C.background2) {
  slide.addShape(pres.shapes.RECTANGLE, {
    x, y, w, h, fill: { color: relleno }, line: { color: relleno, width: 0 }, objectName: nombre,
  });
}
function cifra(slide, valor, etiqueta, x, y, w, color, nombre, tam = 30, altoEtiqueta = 0.6) {
  texto(slide, valor, { x, y, w, h: tam / 60 + 0.05, fontFace: "Cambria", fontSize: tam, color, objectName: nombre + " valor" });
  texto(slide, etiqueta, { x, y: y + tam / 60 + 0.08, w, h: altoEtiqueta, fontSize: 12, color: C.text1, objectName: nombre + " etiqueta" });
}
function fuente(slide, contenido, y = 4.98) {
  texto(slide, contenido, { x: 0.5, y, w: 9, h: 0.2, fontSize: 8, color: C.accent4, objectName: "Fuente" });
}

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "PORTADA",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "titulo", type: "title", x: 0.5, y: 1.25, w: 5.6, h: 1.9, fontFace: "Cambria", fontSize: 26, bold: true, color: C.background1, align: "left", valign: "top", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "subtitulo", type: "body", x: 0.5, y: 3.25, w: 5.6, h: 0.5, fontSize: 13, color: C.accent3, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENIDO",
  background: { color: C.background1 },
  margin: [0.5, 0.5, 0.5, 0.5],
  objects: [
    { placeholder: { options: { name: "seccion", type: "body", x: 0.5, y: 0.28, w: 9, h: 0.22, fontSize: 8, charSpacing: 2, color: C.accent1, valign: "top", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "titulo", type: "title", x: 0.5, y: 0.5, w: 9, h: 0.55, fontFace: "Cambria", fontSize: 22, bold: true, color: C.text2, align: "left", valign: "top", margin: 0 }, text: "" } },
    { text: { text: PIE, options: { x: 0.5, y: 5.27, w: 7.5, h: 0.2, fontSize: 7, color: C.accent4, margin: 0 } } },
  ],
  slideNumber: { x: 9.1, y: 5.27, w: 0.4, h: 0.2, fontSize: 7, color: C.accent4, align: "right", margin: 0 },
});
pres.defineSlideMaster({
  title: "CIERRE",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "seccion", type: "body", x: 0.5, y: 0.28, w: 9, h: 0.22, fontSize: 8, charSpacing: 2, color: C.accent3, valign: "top", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "titulo", type: "title", x: 0.5, y: 0.5, w: 9, h: 0.55, fontFace: "Cambria", fontSize: 22, bold: true, color: C.background1, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 9.1, y: 5.27, w: 0.4, h: 0.2, fontSize: 7, color: C.accent3, align: "right", margin: 0 },
});

function nueva(layout, seccionPpt, kicker, titulo) {
  const s = pres.addSlide({ masterName: layout, sectionTitle: seccionPpt });
  if (kicker) s.addText(kicker.toUpperCase(), { placeholder: "seccion" });
  s.addText(titulo, { placeholder: "titulo" });
  return s;
}

// =====================================================================
// 1. Portada
pres.addSection({ title: "Planteamiento" });
{
  const s = pres.addSlide({ masterName: "PORTADA", sectionTitle: "Planteamiento" });
  s.addText("Factores asociados a la gravedad de los siniestros de tránsito en Arica y Parinacota (2020-2024)", { placeholder: "titulo" });
  s.addText("Clasificación, clustering y reglas de asociación con datos de CONASET y OpenStreetMap", { placeholder: "subtitulo" });
  s.addText("Presentación final", {
    shape: pres.shapes.RECTANGLE, x: 0.5, y: 0.7, w: 1.6, h: 0.3, fill: { color: C.accent2 },
    line: { color: C.accent2, width: 0 }, color: C.background1, fontSize: 10, align: "center", valign: "middle", margin: 0, objectName: "Etiqueta fase",
  });
  texto(s, "Cristhian Sánchez, Joshua Jara y Fabian Quezada", { x: 0.5, y: 4.45, w: 5.6, h: 0.25, fontSize: 11, color: C.background1, objectName: "Autores" });
  texto(s, "Minería de Datos · Universidad de Tarapacá · Noviembre de 2026", { x: 0.5, y: 4.72, w: 5.6, h: 0.25, fontSize: 11, color: C.accent3, objectName: "Curso" });
  // Motivo de hexágonos: los mapas del estudio agregan los siniestros en hexágonos.
  const d = 0.62;
  const colores = [
    [C.accent6, C.accent1, C.accent6, C.accent1, C.accent6],
    [C.accent1, C.accent2, C.accent1, C.accent6, C.accent1],
    [C.accent6, C.accent1, C.accent3, C.accent2, C.accent6],
    [C.accent1, C.accent6, C.accent1, C.accent1, C.accent2],
    [C.accent6, C.accent1, C.accent2, C.accent6, C.accent1],
    [C.accent6, C.accent6, C.accent1, C.accent6, C.accent6],
  ];
  colores.forEach((fila, i) => {
    fila.forEach((col, j) => {
      const x = 6.45 + j * (d * 0.75 + 0.05);
      const y = 0.4 + i * (d * 0.866 + 0.05) + (j % 2 ? (d * 0.866 + 0.05) / 2 : 0);
      hexagono(s, x, y, d, col, "", `Hexágono ${i}-${j}`);
    });
  });
  s.addNotes("Presentamos el proyecto final del curso: qué condiciones se asocian a que un siniestro de tránsito sea grave en Arica y Parinacota entre 2020 y 2024. Integramos dos bases de CONASET con la red vial de OpenStreetMap y aplicamos clasificación, clustering y reglas de asociación. Al final mostramos la aplicación Streamlit.");
}

// 2. Problema y datos
{
  const s = nueva("CONTENIDO", "Planteamiento", "Planteamiento", "Arica tiene más siniestros graves que el resto del país");
  cifra(s, "11,76 %", "de los 6.129 siniestros de 2020-2024 fue grave: 721 con al menos un fallecido o un lesionado grave", 0.5, 1.35, 3.7, C.accent2, "Cifra Arica", 40, 0.65);
  cifra(s, "9,99 %", "en el resto del país en el mismo período (367.527 siniestros en todo Chile)", 0.5, 3.0, 3.7, C.accent1, "Cifra país", 40, 0.65);
  const fuentes = [
    ["Siniestros · CONASET", "Una fila por siniestro: fecha, hora, comuna, zona, tipo, causa y ubicación"],
    ["Personas y vehículos · CONASET", "13.554 filas; se usan solo atributos del conductor, por el sesgo de registro"],
    ["OpenStreetMap", "12.105 vías para vehículos y 177 colegios y centros de salud, unidos por cercanía"],
  ];
  fuentes.forEach(([t, d], i) => {
    const y = 1.35 + i * 1.18;
    tarjeta(s, 4.75, y, 4.75, 1.0, "Tarjeta fuente " + (i + 1));
    hexagono(s, 4.95, y + 0.27, 0.5, i === 2 ? C.accent2 : C.accent1, String(i + 1), "Número fuente " + (i + 1), 12);
    texto(s, t, { x: 5.65, y: y + 0.15, w: 3.7, h: 0.28, fontSize: 13, bold: true, color: C.text2, objectName: "Fuente título " + (i + 1) });
    texto(s, d, { x: 5.65, y: y + 0.45, w: 3.7, h: 0.5, fontSize: 11, color: C.text1, objectName: "Fuente detalle " + (i + 1) });
  });
  fuente(s, "Fuente: CONASET, Base de Siniestros y Base de Personas y Vehículos, a partir de registros de Carabineros (OS2). © OpenStreetMap contributors (ODbL).");
  s.addNotes("Entre 2020 y 2024 hubo 6.129 siniestros en la región; 721 fueron graves, el 11,76 %, frente al 9,99 % del resto del país. Los datos son públicos pero están separados: la base de siniestros, la de personas y vehículos, y no describen la vía. Por eso la integración fue el primer trabajo. De las personas usamos solo al conductor, porque los ilesos casi no se registran y contar pasajeros delataría el resultado.");
}

// 3. Preguntas
{
  const s = nueva("CONTENIDO", "Planteamiento", "Planteamiento", "Tres preguntas guían el estudio");
  const rq = [
    ["RQ1", "Clasificación", "¿Qué atributos del siniestro, del conductor y de la vía se asocian a que un siniestro sea grave, y cuánto mejora la clasificación al sumar la información del parte policial, del conductor y de OSM?"],
    ["RQ2", "Clustering", "¿Qué tipologías de siniestros existen en Arica y Parinacota, dónde se concentran y cómo se distribuye la gravedad en cada una?"],
    ["RQ3", "Reglas de asociación", "¿Qué combinaciones de condiciones (tipo, causa, horario, zona, vía y conductor) se asocian con que un siniestro sea grave, y cuáles de ellas se repiten en los distintos años del período 2020-2024?"],
  ];
  rq.forEach(([id, tec, q], i) => {
    const y = 1.25 + i * 1.08;
    tarjeta(s, 0.5, y, 9, 0.92, "Tarjeta " + id);
    hexagono(s, 0.7, y + 0.2, 0.6, C.accent1, id, "Insignia " + id, 11);
    texto(s, tec, { x: 1.55, y: y + 0.1, w: 7.8, h: 0.25, fontSize: 12, bold: true, color: C.accent1, objectName: "Técnica " + id });
    texto(s, q, { x: 1.55, y: y + 0.36, w: 7.8, h: 0.52, fontSize: 12, color: C.text1, objectName: "Pregunta " + id });
  });
  texto(s, "Son asociaciones entre siniestros registrados: sin datos de población ni de tránsito no se estiman riesgos por habitante ni causas.", { x: 0.5, y: 4.55, w: 9, h: 0.4, fontSize: 12, italic: true, color: C.accent4, objectName: "Alcance" });
  s.addNotes("Cada pregunta se responde con una técnica. RQ1 con clasificación: qué atributos se asocian a la gravedad y cuánto aporta cada fuente. RQ2 con clustering: tipologías y zonas de concentración. RQ3 con reglas de asociación: combinaciones que terminan en grave y si se repiten entre años. Ninguna busca causalidad.");
}

// 4. Método
pres.addSection({ title: "Método" });
{
  const s = nueva("CONTENIDO", "Método", "Método · CRISP-DM", "Siete notebooks llevan de los datos crudos a la aplicación");
  const pasos = [
    ["01", "Integración"], ["02", "Exploración"], ["03", "Preparación"],
  ];
  const y0 = 1.35;
  pasos.forEach(([n, t], i) => {
    const x = 0.5 + i * 1.45;
    s.addText([{ text: n + "\n", options: { fontSize: 9, color: C.accent3 } }, { text: t, options: { fontSize: 11, bold: true } }], {
      shape: pres.shapes.RECTANGLE, x, y: y0 + 0.55, w: 1.25, h: 0.7, fill: { color: C.text2 }, line: { color: C.text2, width: 0 },
      color: C.background1, align: "center", valign: "middle", margin: 0, objectName: "Paso " + n,
    });
    if (i < 2) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 1.27, y: y0 + 0.82, w: 0.16, h: 0.16, fill: { color: C.accent4 }, line: { color: C.accent4, width: 0 }, objectName: "Flecha " + n });
  });
  s.addShape(pres.shapes.RIGHT_ARROW, { x: 4.62, y: y0 + 0.82, w: 0.16, h: 0.16, fill: { color: C.accent4 }, line: { color: C.accent4, width: 0 }, objectName: "Flecha 03" });
  const tecnicas = [["04", "Clasificación · RQ1"], ["05", "Clustering · RQ2"], ["06", "Reglas · RQ3"]];
  tecnicas.forEach(([n, t], i) => {
    s.addText([{ text: n + "  ", options: { fontSize: 9, color: C.accent1 } }, { text: t, options: { fontSize: 11, bold: true } }], {
      shape: pres.shapes.RECTANGLE, x: 4.85, y: y0 + i * 0.62, w: 2.0, h: 0.5, fill: { color: C.background2 }, line: { color: C.accent5, width: 0.75 },
      color: C.text2, align: "center", valign: "middle", margin: 0, objectName: "Técnica " + n,
    });
  });
  s.addShape(pres.shapes.RIGHT_ARROW, { x: 6.93, y: y0 + 0.82, w: 0.16, h: 0.16, fill: { color: C.accent4 }, line: { color: C.accent4, width: 0 }, objectName: "Flecha 06" });
  s.addText([{ text: "07\n", options: { fontSize: 9, color: C.background1 } }, { text: "Contexto nacional", options: { fontSize: 11, bold: true } }], {
    shape: pres.shapes.RECTANGLE, x: 7.15, y: y0 + 0.55, w: 1.1, h: 0.7, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 },
    color: C.background1, align: "center", valign: "middle", margin: 0, objectName: "Paso 07",
  });
  s.addShape(pres.shapes.RIGHT_ARROW, { x: 8.3, y: y0 + 0.82, w: 0.16, h: 0.16, fill: { color: C.accent4 }, line: { color: C.accent4, width: 0 }, objectName: "Flecha 07" });
  s.addText("App\nStreamlit", {
    shape: pres.shapes.RECTANGLE, x: 8.5, y: y0 + 0.55, w: 1.0, h: 0.7, fill: { color: C.accent2 }, line: { color: C.accent2, width: 0 },
    color: C.background1, fontSize: 11, bold: true, align: "center", valign: "middle", margin: 0, objectName: "App",
  });
  const tarjetas = [
    ["Partición", "80 % entrenamiento (4.903 siniestros, 577 graves) y 20 % prueba (1.226, 144 graves), estratificada por año y gravedad."],
    ["Validación", "Modelo, hiperparámetros y umbral se eligen con validación cruzada de 5 pliegues. La prueba se usa una sola vez."],
    ["Sin fuga", "Los conteos de víctimas, los identificadores y las coordenadas nunca son predictores. Tipo y causa se miden aparte."],
  ];
  tarjetas.forEach(([t, d], i) => {
    const x = 0.5 + i * 3.08;
    tarjeta(s, x, 3.3, 2.84, 1.5, "Tarjeta " + t);
    texto(s, t, { x: x + 0.18, y: 3.43, w: 2.5, h: 0.28, fontSize: 13, bold: true, color: C.accent1, objectName: "Título " + t });
    texto(s, d, { x: x + 0.18, y: 3.75, w: 2.5, h: 0.95, fontSize: 11, color: C.text1, objectName: "Detalle " + t });
  });
  s.addNotes("Seguimos CRISP-DM. Cada fase está en un notebook numerado que se ejecuta completo, así toda cifra sale de una celda. La partición es 80/20 estratificada por año y gravedad; dentro del entrenamiento usamos validación cruzada de 5 pliegues, y la prueba se miró una sola vez, al final, con el umbral ya fijado. Además hicimos una comprobación temporal: entrenar con 2020-2023 y evaluar en 2024.");
}

// 5. Punto de partida
{
  const s = nueva("CONTENIDO", "Método", "Exploración", "Atropello, volcadura y zona rural concentran la gravedad");
  imagen(s, FIG + "fig04_tipo_zona_comuna.png", 0.5, 1.2, 9, 2.5, "Figura porcentaje de graves por tipo, zona y comuna");
  const datos = [
    ["35,2 %", "de los atropellos fue grave", C.accent2],
    ["27,6 %", "de las volcaduras fue grave", C.accent2],
    ["4,9 %", "de los choques fue grave", C.accent1],
    ["17,9 %", "en zona rural, frente a 10,5 % en la urbana", C.accent1],
  ];
  datos.forEach(([v, e], i) => cifra(s, v, e, 0.5 + i * 2.3, 3.85, 2.1, datos[i][2], "Cifra " + i, 24, 0.5));
  fuente(s, "Porcentaje de siniestros graves, 2020-2024. Fuente: CONASET, a partir de registros de Carabineros (OS2).");
  s.addNotes("Antes de modelar, la exploración ya muestra el patrón. El atropello y la volcadura tienen tres veces más graves que el promedio; el choque casi no tiene. La zona rural también supera a la urbana. Las técnicas que siguen miden cuánto de esto se sostiene al combinar variables.");
}

// 6. RQ1 aporte de fuentes
pres.addSection({ title: "RQ1 Clasificación" });
{
  const s = nueva("CONTENIDO", "RQ1 Clasificación", "RQ1 · Clasificación", "El parte policial explica casi todo lo que el modelo logra");
  imagen(s, FIG + "fig11_pr_auc_por_conjunto.png", 0.5, 1.2, 5.6, 3.65, "Figura PR-AUC por conjunto de variables", "izq");
  cifra(s, "0,172 → 0,377", "PR-AUC del HGB al sumar el parte policial (tipo, causa y ubicación)", 6.35, 1.3, 3.15, C.accent2, "Cifra parte", 22, 0.5);
  cifra(s, "+0,007", "agrega OSM junto al parte: menos que la variación entre pliegues", 6.35, 2.4, 3.15, C.accent1, "Cifra OSM", 22, 0.5);
  cifra(s, "0,254", "con el conductor y sin el parte; con el parte, el conductor no suma", 6.35, 3.5, 3.15, C.accent1, "Cifra conductor", 22, 0.5);
  fuente(s, "PR-AUC en validación cruzada de 5 pliegues (media ± desviación). La línea punteada es el azar (0,118).");
  s.addNotes("Comparamos cinco clasificadores con tres formas de tratar el desbalance; HGB, Random Forest y la logística quedan casi empatados y corregir el desbalance no ayudó. La pregunta central era cuánto aporta cada fuente. El parte policial duplica la PR-AUC. OSM agrega muy poco porque la vía rápida y la zona rural dicen casi lo mismo. El conductor solo ayuda cuando falta el parte.");
}

// 7. RQ1 prueba
{
  const s = nueva("CONTENIDO", "RQ1 Clasificación", "RQ1 · Clasificación", "El modelo elegido encuentra la mitad de los graves en la prueba");
  const tiles = [
    ["0,375", "PR-AUC en la prueba (azar: 0,118)", C.accent1],
    ["69 de 144", "graves detectados (recall 0,479)", C.accent2],
    ["0,369", "de precisión: dos de cada tres alertas son falsas", C.accent1],
    ["0,353", "PR-AUC al entrenar con 2020-2023 y evaluar en 2024", C.accent1],
  ];
  tiles.forEach(([v, e, col], i) => {
    const x = 0.5 + (i % 2) * 1.95;
    const y = 1.25 + Math.floor(i / 2) * 1.72;
    tarjeta(s, x, y, 1.8, 1.55, "Tarjeta métrica " + i);
    texto(s, v, { x: x + 0.15, y: y + 0.15, w: 1.6, h: 0.45, fontFace: "Cambria", fontSize: 22, color: col, objectName: "Métrica " + i });
    texto(s, e, { x: x + 0.15, y: y + 0.68, w: 1.55, h: 0.8, fontSize: 11, color: C.text1, objectName: "Métrica etiqueta " + i });
  });
  const r = imagen(s, FIG + "fig13_errores_prueba.png", 4.6, 1.25, 4.9, 2.4, "Figura errores en la prueba por tipo");
  texto(s, "Detecta 41 de 54 atropellos graves y 17 de 23 volcaduras graves, pero solo 9 de 47 colisiones graves y ninguno de los 15 choques graves.", { x: 4.6, y: r.y + r.h + 0.15, w: 4.9, h: 0.6, fontSize: 12, color: C.text1, objectName: "Lectura errores" });
  fuente(s, "HGB sin corregir con base + osm + parte (17 variables), umbral 0,213 fijado antes de mirar la prueba.");
  s.addNotes("Elegimos HGB con base más OSM más parte. En la prueba, que se usó una sola vez, la PR-AUC es 0,375, igual que en validación cruzada: no se sobreajustó. Encuentra 69 de los 144 graves, pero con precisión baja. Acierta en atropellos y volcaduras y falla en colisiones y choques graves, que son tipos comunes. En 2024 mantiene su capacidad de ordenar los siniestros.");
}

// 8. RQ1 atributos
{
  const s = nueva("CONTENIDO", "RQ1 Clasificación", "RQ1 · Clasificación", "El tipo de siniestro domina; la vía casi no agrega");
  imagen(s, FIG + "fig12_importancia_y_odds.png", 0.5, 1.2, 6.3, 3.7, "Figura importancia por permutación y razones de odds", "izq");
  texto(s, "Aumentan la chance de grave", { x: 7.05, y: 1.3, w: 2.45, h: 0.25, fontSize: 12, bold: true, color: C.accent2, objectName: "Encabezado aumentan" });
  texto(s, [
    { text: "Atropello: 4,02", options: { bullet: true, breakLine: true } },
    { text: "Imprudencia del peatón: 2,04", options: { bullet: true, breakLine: true } },
    { text: "Curva horizontal: 1,50", options: { bullet: true, breakLine: true } },
    { text: "Velocidad imprudente: 1,42", options: { bullet: true } },
  ], { x: 7.05, y: 1.6, w: 2.45, h: 1.15, fontSize: 11, color: C.text1, paraSpaceAfter: 3, objectName: "Lista aumentan" });
  texto(s, "La disminuyen", { x: 7.05, y: 2.9, w: 2.45, h: 0.25, fontSize: 12, bold: true, color: C.accent1, objectName: "Encabezado disminuyen" });
  texto(s, [
    { text: "Choque: 0,47", options: { bullet: true, breakLine: true } },
    { text: "Distracción del conductor: 0,63", options: { bullet: true } },
  ], { x: 7.05, y: 3.2, w: 2.45, h: 0.6, fontSize: 11, color: C.text1, paraSpaceAfter: 3, objectName: "Lista disminuyen" });
  texto(s, "El sexo y la edad del conductor casi no influyen.", { x: 7.05, y: 4.0, w: 2.45, h: 0.5, fontSize: 11, italic: true, color: C.accent4, objectName: "Nota conductor" });
  fuente(s, "Izquierda: caída de PR-AUC al permutar cada variable (HGB). Derecha: razones de odds de la regresión logística.");
  s.addNotes("Al desordenar el tipo de siniestro la PR-AUC cae 0,195; le siguen la motocicleta, la causa y la hora. Las variables de OSM sobre la vía casi no cambian nada. La logística apunta en la misma dirección: el atropello multiplica por cuatro la chance de grave. Respuesta a RQ1: lo que se asocia a la gravedad es quién recibe el impacto, no tanto la vía.");
}

// 9. RQ2 tipologías
pres.addSection({ title: "RQ2 Clustering" });
{
  const s = nueva("CONTENIDO", "RQ2 Clustering", "RQ2 · Clustering", "Un grupo rural de volcaduras concentra la gravedad");
  imagen(s, FIG + "fig15_perfiles_kmeans.png", 0.5, 1.15, 9, 2.75, "Figura gravedad y composición de los grupos de k-means");
  const grupos = [
    ["Grupo 0 · 9,3 %", "Urbano, colisión, vía secundaria, de mañana", C.accent1],
    ["Grupo 1 · 11,1 %", "Urbano, choque, vía local, de tarde", C.accent1],
    ["Grupo 2 · 11,6 %", "Urbano, colisión, vía secundaria, de tarde", C.accent1],
    ["Grupo 3 · 18,1 %", "Rural, volcadura, vía troncal (lift 1,54)", C.accent2],
  ];
  grupos.forEach(([t, d, col], i) => {
    const x = 0.5 + i * 2.29;
    tarjeta(s, x, 4.0, 2.15, 0.88, "Tarjeta grupo " + i);
    texto(s, t, { x: x + 0.12, y: 4.07, w: 1.95, h: 0.27, fontSize: 12, bold: true, color: col, objectName: "Grupo título " + i });
    texto(s, d, { x: x + 0.12, y: 4.36, w: 1.95, h: 0.48, fontSize: 10.5, color: C.text1, objectName: "Grupo detalle " + i });
  });
  fuente(s, "k-means con k = 4 (silueta 0,153: estructura débil; los tres grupos urbanos no se distinguen por gravedad). % de siniestros graves.");
  s.addNotes("k-means con k igual a 4, elegido por estabilidad. Tres grupos son urbanos y se separan por la vía y la hora; sus porcentajes de graves se solapan. El cuarto es rural, de volcaduras en vías troncales, con 18,1 % de graves. La silueta es baja: son descripciones útiles, no grupos bien separados. La estructura firme son tres grupos.");
}

// 10. RQ2 espacial
{
  const s = nueva("CONTENIDO", "RQ2 Clustering", "RQ2 · Clustering", "Donde hay más siniestros, una menor parte es grave");
  const r = imagen(s, FIG + "fig17_mapa_hexagonos.png", 0.5, 1.2, 6.3, 3.5, "Mapa de hexágonos de 250 m en la ciudad de Arica", "izq");
  cifra(s, "81,6 %", "de los siniestros forma una sola zona con DBSCAN: la ciudad de Arica", 7.05, 1.25, 2.45, C.accent1, "Cifra ciudad", 24, 0.62);
  cifra(s, "20,4 %", "de graves en los siniestros aislados, sobre todo rurales: el doble que en las zonas", 7.05, 2.4, 2.45, C.accent2, "Cifra ruido", 24, 0.62);
  cifra(s, "-0,32", "correlación entre siniestros y % de graves por hexágono (Spearman)", 7.05, 3.55, 2.45, C.accent1, "Cifra Spearman", 24, 0.62);
  fuente(s, "Hexágonos de 250 m con 2 o más siniestros. © OpenStreetMap contributors (ODbL). CONASET, a partir de registros de Carabineros (OS2).");
  s.addNotes("Para la concentración espacial usamos DBSCAN y HDBSCAN. Para no mostrar ubicaciones exactas, el mapa agrega los siniestros en hexágonos de 250 metros y solo muestra los que tienen dos o más. DBSCAN junta la ciudad en una sola zona. Los siniestros aislados del territorio rural tienen el doble de graves. Y dentro de la ciudad, los hexágonos con más siniestros tienen menos graves en proporción: priorizar solo por cantidad deja fuera parte de los graves.");
}

// 11. RQ3 reglas
pres.addSection({ title: "RQ3 Reglas" });
{
  const s = nueva("CONTENIDO", "RQ3 Reglas", "RQ3 · Reglas de asociación", "Los atropellos de noche y en fin de semana dominan las reglas");
  const embudo = [
    ["302.026", "reglas con confianza ≥ 0,25"],
    ["482", "terminan en grave = 1"],
    ["186", "sin redundancia, significativas y repetidas"],
    ["15", "finales, con cobertura distinta"],
  ];
  embudo.forEach(([v, e], i) => {
    const w = 3.2 - i * 0.45;
    const x = 0.5 + (3.2 - w) / 2;
    const y = 1.3 + i * 0.9;
    s.addText(v, {
      shape: pres.shapes.RECTANGLE, x, y, w, h: 0.45, fill: { color: i === 3 ? C.accent2 : C.accent1 }, line: { color: C.background1, width: 0 },
      color: C.background1, fontFace: "Cambria", fontSize: 15, bold: true, align: "center", valign: "middle", margin: 0, objectName: "Embudo " + i,
    });
    texto(s, e, { x: 0.5, y: y + 0.49, w: 3.2, h: 0.3, fontSize: 10.5, color: C.text1, align: "center", objectName: "Embudo etiqueta " + i });
  });
  const cab = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: HEX.dk2 } } });
  const filas = [
    [cab("Si se cumple…"), cab("Conf."), cab("Lift"), cab("Lift prueba")],
    ["madrugada, conductor hombre, atropello", "0,67", "5,73", "3,78"],
    ["imprudencia del peatón, colegio a más de 300 m, atropello", "0,59", "4,99", "5,47"],
    ["imprudencia del peatón, un conductor, tramo recto", "0,57", "4,83", "4,46"],
    ["vía troncal, conductor hombre, atropello", "0,44", "3,76", "4,26"],
    ["domingo, atropello", "0,42", "3,54", "3,97"],
    ["noche, conductor hombre, atropello", "0,41", "3,50", "4,64"],
  ];
  s.addTable(filas, {
    x: 4.0, y: 1.3, w: 5.5, colW: [3.45, 0.6, 0.6, 0.85], fontSize: 10, color: HEX.dk1, fontFace: "Calibri",
    border: { type: "solid", pt: 0.5, color: HEX.accent5 }, rowH: 0.34, valign: "middle", margin: [2, 4, 2, 4], objectName: "Tabla reglas",
  });
  texto(s, "12 de las 15 reglas finales combinan el atropello o la imprudencia del peatón con la noche, la madrugada, el fin de semana, el conductor hombre o la vía troncal. Las otras 3 incluyen motocicletas o vehículos de dos ruedas.", { x: 4.0, y: 4.0, w: 5.5, h: 0.8, fontSize: 11, color: C.text1, objectName: "Lectura reglas" });
  fuente(s, "FP-Growth sobre el entrenamiento; umbrales fijados antes de minar; Fisher con corrección de Benjamini-Hochberg. Lift 1 = sin asociación.");
  s.addNotes("Las reglas se minaron con FP-Growth solo en el entrenamiento, con umbrales fijados antes. De 302 mil reglas, 482 terminan en grave; el filtro de redundancia deja 186, todas significativas y repetidas en al menos 4 de 5 años. Elegimos 15 que cubren siniestros distintos. Por ejemplo, en la madrugada, con conductor hombre y atropello, dos de cada tres siniestros fueron graves: un lift de 5,7. Las reglas son asociaciones, no causas.");
}

// 12. RQ3 estabilidad
{
  const s = nueva("CONTENIDO", "RQ3 Reglas", "RQ3 · Reglas de asociación", "Las 15 reglas se repiten en los cinco años y en la prueba");
  imagen(s, FIG + "fig19_reglas_lift_por_anio.png", 0.5, 1.15, 5.2, 3.8, "Figura lift de cada regla por año", "izq");
  cifra(s, "15 de 15", "reglas finales con lift mayor que 1 en cada año de 2020 a 2024", 5.95, 1.25, 3.55, C.accent1, "Cifra años", 24, 0.45);
  cifra(s, "2,27 a 5,68", "lift de las reglas finales en la prueba, que no se usó para filtrar", 5.95, 2.25, 3.55, C.accent1, "Cifra prueba", 24, 0.45);
  tarjeta(s, 5.95, 3.3, 3.55, 1.55, "Tarjeta cambio 2023");
  texto(s, "Probable cambio de registro en 2023", { x: 6.1, y: 3.4, w: 3.3, h: 0.27, fontSize: 12, bold: true, color: C.accent2, objectName: "Cambio título" });
  texto(s, "Los vehículos de dos ruedas del conductor pasan de 2,75-3,35 % de los siniestros a 6,85 % y 6,16 %, y la fuga de 0,6-1,2 % a 2,7-3,9 %. Las reglas con esos ítems se marcan.", { x: 6.1, y: 3.7, w: 3.3, h: 1.1, fontSize: 11, color: C.text1, objectName: "Cambio detalle" });
  fuente(s, "Lift calculado con el entrenamiento de cada año. * Incluye ítems de fuga o de dos ruedas.");
  s.addNotes("Para RQ3 también preguntamos si las reglas se repiten. Las 15 finales tienen lift mayor que 1 en los cinco años y en la prueba. Los valores varían porque cada regla cubre pocos siniestros por año. Al revisar los conteos por año encontramos un probable cambio en el registro desde 2023: se registran muchos más vehículos de dos ruedas y fugas. Por eso marcamos las tres reglas de dos ruedas.");
}

// 13. Contexto nacional
pres.addSection({ title: "Contexto nacional" });
{
  const s = nueva("CONTENIDO", "Contexto nacional", "Contexto nacional", "La brecha con el resto del país está en la zona urbana");
  imagen(s, FIG + "fig20_porcentaje_grave_por_ambito.png", 0.5, 1.15, 6.4, 2.45, "Figura porcentaje de graves por ámbito", "izq");
  texto(s, "Los patrones se repiten en los cuatro ámbitos: el atropello y la volcadura son los tipos con más graves, el choque el de menos, y la zona rural supera a la urbana.", { x: 7.1, y: 1.3, w: 2.4, h: 2.1, fontSize: 12, color: C.text1, objectName: "Lectura patrones" });
  const datos = [
    ["10,53 % / 7,99 %", "zona urbana: Arica frente al resto del país", C.accent2],
    ["17,92 % / 17,25 %", "zona rural: sin diferencia", C.accent1],
    ["10,91 %", "tendría Arica con los % por tipo del país: la mezcla explica cerca de la mitad", C.accent1],
  ];
  datos.forEach(([v, e, col], i) => cifra(s, v, e, 0.5 + i * 3.05, 3.8, 2.85, col, "Cifra contexto " + i, 18, 0.55));
  fuente(s, "Porcentaje de siniestros graves 2020-2024 con intervalos de Wilson. Fuente: CONASET, a partir de registros de Carabineros (OS2).");
  s.addNotes("Comparamos Arica con el Norte, el Centro-Sur y el país. Arica tiene más graves, 11,76 frente a 9,99 del resto del país, pero la diferencia está en la zona urbana; en la rural no hay. Además Arica tiene más atropellos, y esa mezcla explica cerca de la mitad de la brecha. Ojo: el registro puede diferir entre regiones, así que no decimos que sus calles sean más peligrosas.");
}

// 14. Demo de la app
pres.addSection({ title: "Aplicación" });
{
  const s = nueva("CONTENIDO", "Aplicación", "Demostración", "La aplicación pone los resultados en manos de la ciudadanía");
  const capturas = [
    ["app_01_inicio.png", "Inicio"],
    ["app_07_exploracion_mapa.png", "Exploración"],
    ["app_03_clasificacion.png", "Clasificación"],
    ["app_08_clustering_grupos.png", "Clustering"],
    ["app_09_reglas_tabla.png", "Reglas"],
    ["app_06_conclusiones.png", "Conclusiones"],
  ];
  const cw = 1.8;
  const ch = (cw * 860) / 1440;
  capturas.forEach(([f, t], i) => {
    const x = 0.5 + (i % 3) * 1.93;
    const y = 1.25 + Math.floor(i / 3) * 1.6;
    s.addImage({ path: CAP + f, x, y, w: cw, h: ch, objectName: "Captura " + t, altText: "Captura de la página " + t, line: { color: HEX.accent5, width: 0.75 } });
    s.addShape(pres.shapes.RECTANGLE, { x, y, w: cw, h: ch, fill: { type: "none" }, line: { color: C.accent5, width: 0.75 }, objectName: "Marco " + t });
    texto(s, t, { x, y: y + ch + 0.05, w: cw, h: 0.22, fontSize: 10, bold: true, color: C.text2, objectName: "Rótulo " + t });
  });
  const pasos = [
    "Filtrar por año, comuna, zona y tipo, y ver el mapa de hexágonos",
    "Comparar modelos y el aporte de cada fuente",
    "Elegir un grupo y colorear el mapa por gravedad",
    "Filtrar reglas por lift y por condición",
  ];
  texto(s, "Cómo explorarla", { x: 6.45, y: 1.25, w: 3.05, h: 0.27, fontSize: 12, bold: true, color: C.accent1, objectName: "Título pasos" });
  texto(s, pasos.map((p, i) => ({ text: p, options: { bullet: { type: "number" }, breakLine: i < pasos.length - 1 } })), { x: 6.45, y: 1.55, w: 3.05, h: 1.6, fontSize: 11, color: C.text1, paraSpaceAfter: 4, objectName: "Pasos" });
  tarjeta(s, 6.45, 3.3, 3.05, 1.2, "Tarjeta enlaces");
  texto(s, [
    { text: "Enlace de la app: pendiente de publicación", options: { bold: true, color: C.accent2, breakLine: true } },
    { text: "Código (repositorio privado):", options: { breakLine: true } },
    { text: "github.com/Cristhian-S1/mineria-siniestros-arica", options: { breakLine: true } },
    { text: "Local: streamlit run app/Inicio.py" },
  ], { x: 6.57, y: 3.42, w: 2.85, h: 1.25, fontSize: 10, color: C.text1, paraSpaceAfter: 3, objectName: "Enlaces" });
  fuente(s, "La app solo lee archivos ya calculados por los notebooks; los mapas muestran hexágonos de 250 m con 2 o más siniestros.");
  s.addNotes("Ahora la demostración en vivo. Inicio presenta el problema, las preguntas y las fuentes. En Exploración se filtran los siniestros y todas las cifras se recalculan, con el porcentaje de graves y su intervalo, y el mapa de hexágonos. Clasificación, Clustering y Reglas responden cada pregunta, con controles para elegir métricas, grupos y filtros. Conclusiones resume las respuestas y los límites. La app no entrena modelos: lee los resultados de los notebooks, así que sus cifras son las del informe.");
}

// 15. Cierre
pres.addSection({ title: "Cierre" });
{
  const s = nueva("CIERRE", "Cierre", "Conocimiento descubierto", "Quién recibe el impacto y dónde ocurre pesan más que la vía");
  const resp = [
    ["RQ1", "El tipo de siniestro, la motocicleta y la causa explican casi todo. El parte sube la PR-AUC de 0,172 a 0,377; OSM agrega 0,007."],
    ["RQ2", "Un grupo rural de volcaduras tiene 18,1 % de graves. En la ciudad, más siniestros no significa más gravedad."],
    ["RQ3", "186 reglas estables; 12 de las 15 finales son atropellos o imprudencia del peatón de noche, madrugada o fin de semana."],
  ];
  resp.forEach(([id, t], i) => {
    const x = 0.5 + i * 3.08;
    s.addShape(pres.shapes.RECTANGLE, { x, y: 1.3, w: 2.84, h: 1.75, fill: { color: C.accent6 }, line: { color: C.accent6, width: 0 }, objectName: "Tarjeta " + id });
    hexagono(s, x + 0.15, 1.45, 0.55, C.accent1, id, "Insignia " + id, 10);
    texto(s, t, { x: x + 0.15, y: 2.05, w: 2.55, h: 0.95, fontSize: 11, color: C.background1, objectName: "Respuesta " + id });
  });
  texto(s, "Para qué sirve", { x: 0.5, y: 3.3, w: 4.35, h: 0.27, fontSize: 12, bold: true, color: C.accent3, objectName: "Título uso" });
  texto(s, "Orientar la prevención hacia los atropellos nocturnos y de fin de semana, las motocicletas y la ruta rural, sin priorizar la ciudad solo por cantidad de siniestros.", { x: 0.5, y: 3.6, w: 4.35, h: 1.0, fontSize: 11, color: C.background1, objectName: "Texto uso" });
  texto(s, "Límites", { x: 5.15, y: 3.3, w: 4.35, h: 0.27, fontSize: 12, bold: true, color: C.accent2, objectName: "Título límites" });
  texto(s, "Los modelos describen y no anticipan; los ilesos casi no se registran; el registro probablemente cambió en 2023; sin población ni tránsito no hay tasas de riesgo.", { x: 5.15, y: 3.6, w: 4.35, h: 1.0, fontSize: 11, color: C.background1, objectName: "Texto límites" });
  texto(s, "Cristhian Sánchez, Joshua Jara y Fabian Quezada · Minería de Datos, Universidad de Tarapacá", { x: 0.5, y: 4.95, w: 8.4, h: 0.22, fontSize: 9, color: C.accent3, objectName: "Créditos" });
  s.addNotes("Para cerrar: las tres técnicas llegan a la misma imagen. La gravedad depende sobre todo de quién recibe el impacto, peatones y motociclistas, y de si el siniestro ocurre en la ciudad o en la ruta. La información de la vía agrega poco una vez que se sabe eso. Como trabajo futuro: repetir con años posteriores, sumar denominadores de tránsito y construir un modelo solo con información previa al siniestro.");
}

(async () => {
  await pres.writeFile({ fileName: SALIDA });
  if (applyTheme) {
    await applyTheme(SALIDA, THEME);
  } else {
    console.warn("apply_theme.js no encontrado: se omite el paso de tema (APPLY_THEME_JS)");
  }
  console.log("escrito", SALIDA);
})();
