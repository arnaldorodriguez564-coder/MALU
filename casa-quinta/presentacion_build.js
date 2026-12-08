const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/80fa86a3-1bbd-442b-8253-800c46583149_f009d20d-523b-42b2-bc71-e82aa10f5c05/pptx/scripts/apply_theme.js");
const DIR = "/tmp/claude-0/s/082824649848/scratchpad/deck/";
const OUT = process.argv[2];

const THEME = {
  name: "Casa Quinta",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1F2326", lt1: "FFFFFF", dk2: "33424A", lt2: "EEF2F3",
    accent1: "C2562D", accent2: "2F6F73", accent3: "D99A2B", accent4: "7A8B91",
    accent5: "8C3B1F", accent6: "A9C7C9", hlink: "2F6F73", folHlink: "8C3B1F",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Residencia tipo quinta · Defensa del presupuesto";
pres.author = "Grupo 2 · Construcciones II";
const C = pres.SchemeColor;
const W = 13.333;

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "PORTADA",
  background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.55, w: 6.6, h: 1.9, fontSize: 48, bold: true, color: C.background1, valign: "top", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 3.45, w: 6.6, h: 0.7, fontSize: 20, color: C.accent6, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENIDO",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 9.6, h: 0.95, fontSize: 34, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Grupo 2 · Residencia tipo quinta · Presupuesto de obra", options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: C.accent4, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent4, align: "right" },
});

// ---------------------------------------------------------------- helpers
function chip(slide, name, color) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 10.45, y: 0.55, w: 2.3, h: 0.5, rectRadius: 0.25, fill: { color: color || C.accent1 }, line: { type: "none" }, objectName: "Chip expositor" });
  slide.addText("Expone: " + name, { x: 10.45, y: 0.55, w: 2.3, h: 0.5, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "Texto expositor" });
}
function circleNum(slide, x, y, d, label, fill, size) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill || C.accent1 }, line: { type: "none" }, objectName: "Círculo " + label });
  slide.addText(label, { x, y, w: d, h: d, fontSize: size || 16, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: "Número " + label });
}
function card(slide, x, y, w, h, fill, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill || C.background2 }, line: { type: "none" }, objectName: name || "Tarjeta" });
}
function txt(slide, t, o) { slide.addText(t, Object.assign({ isTextBox: true, margin: 0, valign: "top", color: C.text1 }, o)); }
const fmt = (n, d = 0) => n.toLocaleString("es-PY", { minimumFractionDigits: d, maximumFractionDigits: d });

// ================================================================ 1 Portada
pres.addSection({ title: "Portada" });
let s = pres.addSlide({ masterName: "PORTADA", sectionTitle: "Portada" });
txt(s, "CONSTRUCCIONES II · 4.º AÑO INGENIERÍA CIVIL · GRUPO 2", { x: 0.7, y: 0.85, w: 6.6, h: 0.4, fontSize: 14, bold: true, color: C.accent3, charSpacing: 1 });
s.addText("Residencia tipo quinta", { placeholder: "title" });
s.addText("Defensa técnica del presupuesto de obra", { placeholder: "body" });
txt(s, [
  { text: "Integrantes", options: { bold: true, color: C.accent3, breakLine: true } },
  { text: "Arnaldo Rodriguez · Claudio Fernandez", options: { breakLine: true } },
  { text: "Miguel Ramirez · Diego Cabrera" },
], { x: 0.7, y: 4.45, w: 6.6, h: 1.0, fontSize: 16, color: C.background1, paraSpaceAfter: 4 });
txt(s, "584,4 M Gs", { x: 0.7, y: 5.6, w: 6.6, h: 0.85, fontSize: 44, bold: true, color: C.background1, fontFace: "Cambria" });
txt(s, "Costo total de la obra · Km 14 Monday, Minga Guazú, Alto Paraná", { x: 0.7, y: 6.45, w: 6.6, h: 0.4, fontSize: 14, color: C.accent6 });
card(s, 7.75, 1.05, 4.95, 5.4, C.background1, "Marco fachada");
s.addImage({ path: DIR + "c-3.png", x: 7.95, y: 2.25, w: 4.55, h: 4.55 * 1088 / 1509, altText: "Fachada frontal de la residencia", objectName: "Fachada frontal" });
txt(s, "Fachada frontal · esc. 1:50", { x: 7.95, y: 1.3, w: 4.55, h: 0.4, fontSize: 12, color: C.accent4, align: "left" });
s.addNotes("ARNALDO abre la presentación (30 s). Saludar, presentar el grupo y el proyecto: una residencia tipo quinta de dos plantas en Minga Guazú. Adelantar la cifra final: el presupuesto total es de 584.393.205 Gs, con gastos generales y beneficio incluidos y el IVA ya incluido en los precios.");

// ================================================================ 2 Agenda
pres.addSection({ title: "Agenda" });
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "Agenda" });
s.addText("Cómo nos repartimos la defensa", { placeholder: "title" });
const agenda = [
  ["1", "Presentación del proyecto", "Arnaldo", "2 min"],
  ["2", "Cómputo métrico", "Claudio", "3 min"],
  ["3", "Análisis de precios unitarios", "Miguel", "3 min"],
  ["4", "Presupuesto general", "Diego", "3 min"],
  ["5", "Análisis económico", "Diego · Miguel · Claudio", "2 min"],
  ["6", "Conclusión", "Arnaldo", "1 min"],
];
agenda.forEach((a, i) => {
  const x = 0.6 + i * 2.05, y = 1.85;
  card(s, x, y, 1.85, 3.6, C.background2, "Bloque " + a[0]);
  circleNum(s, x + 0.25, y + 0.3, 0.7, a[0], i === 4 ? C.accent2 : C.accent1, 20);
  txt(s, a[1], { x: x + 0.25, y: y + 1.2, w: 1.4, h: 1.0, fontSize: 16, bold: true });
  txt(s, a[2], { x: x + 0.25, y: y + 2.3, w: 1.45, h: 0.75, fontSize: 14, color: C.text2 });
  txt(s, a[3], { x: x + 0.25, y: y + 3.0, w: 1.4, h: 0.4, fontSize: 14, bold: true, color: C.accent1 });
});
txt(s, "≈ 14 minutos de exposición + preguntas del docente. Cada integrante conoce el proyecto completo.", { x: 0.6, y: 5.85, w: 12.1, h: 0.5, fontSize: 16, color: C.text2, italic: true });
s.addNotes("ARNALDO (20 s). Explicar el orden: seis bloques como pide la guía. Cada integrante expone su parte, y en el análisis económico se reparten las cinco preguntas: Diego responde costo total y rubro de mayor incidencia, Miguel los materiales más caros, Claudio los riesgos y la optimización.");

// ================================================================ 3 Proyecto
pres.addSection({ title: "1 · Proyecto" });
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "1 · Proyecto" });
s.addText("Dos plantas y un área recreativa", { placeholder: "title" });
chip(s, "Arnaldo");
const datos = [
  ["504 m²", "Lote de 12,00 × 42,00 m"],
  ["151,20 m²", "Cubierta: 2 plantas de 12,00 × 6,30 m"],
  ["26,15 m²", "Piscina con cascada · 40 m³ de capacidad"],
  ["26,40 m²", "Deck WPC que une accesos peatonal y vehicular"],
  ["1,20 m", "Desnivel hacia el frente que se compensa con relleno"],
  ["Minga Guazú", "Km 14 Monday, Alto Paraná · ex cultivo de mandioca"],
];
datos.forEach((d, i) => {
  const col = i % 2, row = Math.floor(i / 2);
  const x = 0.6 + col * 4.55, y = 1.7 + row * 1.7;
  card(s, x, y, 4.25, 1.45, C.background2, "Dato " + (i + 1));
  txt(s, d[0], { x: x + 0.3, y: y + 0.2, w: 3.7, h: 0.6, fontSize: 28, bold: true, color: i < 2 ? C.accent1 : C.accent2, fontFace: "Cambria" });
  txt(s, d[1], { x: x + 0.3, y: y + 0.82, w: 3.75, h: 0.5, fontSize: 14, color: C.text2 });
});
s.addImage({ path: DIR + "c-1.png", x: 10.35, y: 1.25, h: 5.55, w: 5.55 * 885 / 2339, altText: "Planta del terreno con la casa, el deck y la piscina", objectName: "Planta terreno" });
txt(s, "Planta del terreno", { x: 10.05, y: 6.8, w: 2.7, h: 0.25, fontSize: 11, color: C.accent4, align: "center" });
s.addNotes("ARNALDO (1 min). Tipo de obra: vivienda unifamiliar tipo quinta, estilo minimalista. Lote de 12 x 42 m = 504 m². Dos plantas iguales de 12,00 x 6,30 m = 75,60 m² cada una, 151,20 m² cubiertos en total. Afuera: piscina de 26,15 m² de espejo y 40 m³ (profundidad media ≈ 1,53 m), deck de 26,4 m² y muralla perimetral. El terreno era un cultivo de mandioca con 1,00 a 1,20 m de pendiente hacia el frente: por eso hay relleno y compactación.");

// ================================================================ 4 Planos
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "1 · Proyecto" });
s.addText("Planta baja social, planta alta privada", { placeholder: "title" });
chip(s, "Arnaldo");
s.addImage({ path: DIR + "c-5.png", x: 0.6, y: 1.55, w: 5.9, h: 5.9 * 1063 / 1616, altText: "Planta baja", objectName: "Planta baja" });
s.addImage({ path: DIR + "c-4.png", x: 6.85, y: 1.45, w: 5.6, h: 5.6 * 1026 / 1410, altText: "Planta alta", objectName: "Planta alta" });
txt(s, [{ text: "Planta baja · 75,60 m²  ", options: { bold: true, color: C.accent1 } }, { text: "Estar-comedor, quincho con churrasquera, baños sexados y escalera" }], { x: 0.6, y: 5.6, w: 5.9, h: 0.8, fontSize: 14, color: C.text2 });
txt(s, [{ text: "Planta alta · 75,60 m²  ", options: { bold: true, color: C.accent1 } }, { text: "Sala, mini cocina, dormitorio, suite, baño y dos balcones" }], { x: 6.85, y: 5.6, w: 5.6, h: 0.8, fontSize: 14, color: C.text2 });
s.addNotes("ARNALDO (30 s). Ubicar al oyente en los planos. Planta baja de uso social, abierta al frente entre columnas: estar-comedor, quincho con churrasquera, dos bloques de baños y la escalera. Planta alta privada: sala, mini cocina, dormitorio, suite, baño y dos balcones. Grilla de columnas de 3 x 2 vanos: 12 columnas, que son las 12 zapatas del cómputo. Mencionar que también tenemos los planos en AutoCAD (láminas A-01 y A-02). Pasa la palabra a Claudio.");

// ================================================================ 5 Cómputo método
pres.addSection({ title: "2 · Cómputo métrico" });
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "2 · Cómputo métrico" });
s.addText("Del plano a la cantidad, ítem por ítem", { placeholder: "title" });
chip(s, "Claudio");
const pasos = [
  ["1", "Leer el plano", "Cotas en escala 1:50, a ejes y a paños"],
  ["2", "Medir", "Largo × ancho × alto o factor de cada ítem"],
  ["3", "Elegir la unidad", "La misma unidad del precio en Mandu'a"],
  ["4", "Ajustar", "Merma de cerámica 5 %, esponjamiento 1,08"],
];
pasos.forEach((p, i) => {
  const x = 0.6 + i * 3.1, y = 1.7;
  card(s, x, y, 2.75, 2.35, C.background2, "Paso " + p[0]);
  circleNum(s, x + 0.25, y + 0.25, 0.6, p[0]);
  txt(s, p[1], { x: x + 0.25, y: y + 1.0, w: 2.3, h: 0.45, fontSize: 18, bold: true });
  txt(s, p[2], { x: x + 0.25, y: y + 1.45, w: 2.3, h: 0.8, fontSize: 14, color: C.text2 });
  if (i < 3) s.addShape(pres.shapes.CHEVRON, { x: x + 2.83, y: y + 1.0, w: 0.2, h: 0.35, fill: { color: C.accent4 }, line: { type: "none" }, objectName: "Flecha" });
});
const unidades = [
  ["m²", "Muros, revoques, pisos, losa"], ["m³", "Hormigón, excavación, relleno"], ["ml", "Cañerías, zócalos, alambrado"],
  ["kg", "Hierro, cemento, alambre"], ["un", "Artefactos, aberturas, ladrillos"], ["gl", "Pozo artesiano, equipo de piscina"],
];
txt(s, "Unidades usadas", { x: 0.6, y: 4.35, w: 6, h: 0.4, fontSize: 18, bold: true, color: C.accent1 });
unidades.forEach((u, i) => {
  const col = i % 3, row = Math.floor(i / 3);
  const x = 0.6 + col * 4.1, y = 4.85 + row * 0.95;
  circleNum(s, x, y, 0.7, u[0], C.accent2, 15);
  txt(s, u[1], { x: x + 0.85, y: y + 0.12, w: 3.1, h: 0.5, fontSize: 15, color: C.text1, valign: "middle" });
});
s.addNotes("CLAUDIO (1 min 30 s). Método: recorrimos los planos rubro por rubro, en el orden de la obra. Para cada ítem anotamos largo, ancho y alto o un factor, y la hoja calcula la cantidad. La unidad se eligió igual a la del precio de la revista Mandu'a, para que la cantidad y el precio sean comparables. Ajustes: 5 % de merma en cerámica y 1,08 de esponjamiento en la tierra de relleno. Todo queda en la hoja Cómputo Métrico, con la ubicación de cada medida.");

// ================================================================ 6 Cómputo ejemplos
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "2 · Cómputo métrico" });
s.addText("Cada cantidad sale de una medida del plano", { placeholder: "title" });
chip(s, "Claudio");
const H = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk2 } } });
const rowsC = [
  ["Losa Rap sobre PB", "Planta 12,00 × 6,30 m", "12,00 × 6,30", "75,60 m²"],
  ["Hormigón de zapatas", "12 columnas", "12 × 1,20 × 1,20 × 0,40", "6,91 m³"],
  ["Excavación de zapatas", "Profundidad 1,00 m", "12 × 1,20 × 1,20 × 1,00", "17,28 m³"],
  ["Relleno compactado", "Lote 12 × 42, espesor 0,60 m", "12 × 42 × 0,60", "302,40 m³"],
  ["Tierra gorda a comprar", "Esponjamiento 1,08", "302,40 × 1,08", "326,59 m³"],
  ["Mampostería 0,15 m", "Muros PB 104,7 + PA 207,4 m²", "104,7 + 207,4", "312,10 m²"],
  ["Ladrillo hueco 6 tubos", "20 ladrillos por m²", "312,10 × 20", "6.242 un"],
  ["Piso cerámico 45×45", "144 m² + 5 % de merma", "144 × 1,05", "151,20 m²"],
];
s.addTable([[H("Ítem"), H("Dato del plano"), H("Cálculo"), H("Cantidad")]].concat(rowsC.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: j === 3, color: j === 3 ? HEX.accent1 : HEX.dk1, fill: { color: i % 2 ? HEX.lt1 : HEX.lt2 }, align: j === 3 ? "right" : "left" } })))), {
  x: 0.6, y: 1.6, w: 12.1, colW: [3.1, 3.6, 3.4, 2.0], fontSize: 15, fontFace: "Calibri", rowH: 0.52, margin: [0.05, 0.12, 0.05, 0.12], border: { type: "solid", pt: 0.5, color: "D5DCDE" }, valign: "middle",
});
s.addNotes("CLAUDIO (1 min 30 s). Mostrar el origen de cada cantidad. Losa: 12,00 x 6,30 = 75,60 m², se cotiza por m² como en Mandu'a (antes la medíamos en m³, la corregimos). Zapatas: 12, una por columna, de 1,20 x 1,20 x 0,40 = 6,91 m³ de hormigón; excavación a 1,00 m de profundidad = 17,28 m³. Relleno: todo el lote 12 x 42 por 0,60 m = 302,4 m³ compactados; por el esponjamiento hay que comprar 326,6 m³. Mampostería: 312,1 m² de muro por 20 ladrillos = 6.242 ladrillos. Si preguntan: la profundidad de 1,00 m es supuesta, falta estudio de suelo. Pasa la palabra a Miguel.");

// ================================================================ 7 APU criterio
pres.addSection({ title: "3 · APU" });
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "3 · APU" });
s.addText("Cómo armamos cada precio unitario", { placeholder: "title" });
chip(s, "Miguel");
const formula = [["Materiales", C.accent1], ["Mano de obra", C.accent1], ["Equipos", C.accent1], ["Costo directo", C.text2]];
formula.forEach((f, i) => {
  const x = 0.6 + i * 1.95;
  card(s, x, 1.75, 1.6, 1.0, f[1], f[0]);
  txt(s, f[0], { x, y: 1.75, w: 1.6, h: 1.0, fontSize: 15, bold: true, color: C.background1, align: "center", valign: "middle" });
  if (i < 3) txt(s, i < 2 ? "+" : "=", { x: x + 1.6, y: 1.75, w: 0.35, h: 1.0, fontSize: 24, bold: true, color: C.text2, align: "center", valign: "middle" });
});
const cargas = [["+ 12 %", "Gastos generales sobre el costo directo"], ["+ 15 %", "Beneficio, dentro del 8 % a 15 % de la guía"], ["IVA 10 %", "Ya incluido en los precios de mercado"]];
cargas.forEach((c, i) => {
  const y = 3.15 + i * 1.15;
  txt(s, c[0], { x: 0.6, y, w: 1.9, h: 0.8, fontSize: 28, bold: true, color: C.accent2, fontFace: "Cambria", valign: "middle" });
  txt(s, c[1], { x: 2.55, y, w: 4.9, h: 0.8, fontSize: 16, color: C.text1, valign: "middle" });
});
card(s, 8.1, 1.75, 4.6, 4.85, C.background2, "Fuentes");
txt(s, "Origen de los precios", { x: 8.4, y: 1.95, w: 4.0, h: 0.45, fontSize: 18, bold: true, color: C.accent1 });
txt(s, [
  { text: "Revista Mandu'a N.º 520 (set/2026)", options: { bold: true, breakLine: true } },
  { text: "Fuente principal: costeo de obra, mano de obra y materiales", options: { breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: "costeo.com.py (14/11/2026)", options: { bold: true, breakLine: true } },
  { text: "Retropala, sapito, artefactos Deca y otros que la revista no trae", options: { breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: "DL Construcciones EAS", options: { bold: true, breakLine: true } },
  { text: "Valores del grupo: pozo artesiano, baño químico, equipo de piscina, motor del portón" },
], { x: 8.4, y: 2.5, w: 4.05, h: 4.0, fontSize: 14, color: C.text1 });
s.addNotes("MIGUEL (1 min). Criterio: cada ítem se descompone en materiales, mano de obra y equipos; la suma es el costo directo. Sobre el costo directo se aplica 12 % de gastos generales y 15 % de beneficio. Los precios de mercado ya incluyen el IVA del 10 %, por eso la columna de IVA queda en cero y no se suma dos veces. Fuente principal: revista Mandu'a 520 de setiembre de 2026. Lo que la revista no publica se tomó de costeo.com.py, y algunos valores globales son del grupo, cotizados con DL Construcciones.");

// ================================================================ 8 APU Losa
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "3 · APU" });
s.addText("APU de la losa Rap: 250.741 Gs por m²", { placeholder: "title" });
chip(s, "Miguel");
const losa = [
  ["Vigueta pretensada y ladrillo", "1,00 m²", "91.000", "91.000"],
  ["Cemento Portland", "22,8 kg", "1.230", "28.044"],
  ["Arena lavada", "0,04 m³", "72.000", "2.880"],
  ["Piedra triturada V", "0,09 tn", "140.000", "12.600"],
  ["Varilla de hierro", "1,8 kg", "9.450", "17.010"],
  ["Alambre de atar", "0,06 kg", "15.000", "900"],
  ["Mano de obra: armado y hormigonado", "1,00 m²", "85.000", "85.000"],
];
const tRows = [[H("Insumo"), H("Rendimiento por m²"), H("P.U. (Gs)"), H("Parcial (Gs)")]].concat(
  losa.map((r, i) => r.map((c, j) => ({ text: c, options: { color: i === 6 ? HEX.accent2 : HEX.dk1, bold: i === 6 && j === 0, fill: { color: i % 2 ? HEX.lt1 : HEX.lt2 }, align: j ? "right" : "left" } }))),
  [[{ text: "Costo directo", options: { bold: true, colspan: 3, fill: { color: "DDE4E6" } } }, { text: "197.434", options: { bold: true, align: "right", fill: { color: "DDE4E6" } } }],
   [{ text: "Gastos generales 12 % + beneficio 15 %", options: { colspan: 3, fill: { color: HEX.lt1 } } }, { text: "53.307", options: { align: "right", fill: { color: HEX.lt1 } } }],
   [{ text: "Precio unitario", options: { bold: true, colspan: 3, color: HEX.lt1, fill: { color: HEX.accent1 } } }, { text: "250.741", options: { bold: true, align: "right", color: HEX.lt1, fill: { color: HEX.accent1 } } }]]
);
s.addTable(tRows, { x: 0.6, y: 1.6, w: 8.3, colW: [3.6, 1.8, 1.4, 1.5], fontSize: 14, fontFace: "Calibri", rowH: 0.45, margin: [0.04, 0.1, 0.04, 0.1], border: { type: "solid", pt: 0.5, color: "D5DCDE" }, valign: "middle" });
card(s, 9.3, 1.6, 3.4, 2.2, C.background2, "Total losa");
txt(s, "18,96 M Gs", { x: 9.55, y: 1.85, w: 3.0, h: 0.75, fontSize: 32, bold: true, color: C.accent1, fontFace: "Cambria" });
txt(s, "75,60 m² × 250.741 Gs = costo total de la losa", { x: 9.55, y: 2.65, w: 2.95, h: 0.9, fontSize: 14, color: C.text2 });
card(s, 9.3, 4.05, 3.4, 2.5, C.background2, "Lectura APU");
txt(s, [
  { text: "43 % del costo directo es mano de obra", options: { bold: true, breakLine: true } },
  { text: "La vigueta y el ladrillo son el insumo más caro: 46 % del costo directo" },
], { x: 9.55, y: 4.3, w: 2.95, h: 2.1, fontSize: 15, color: C.text1, paraSpaceAfter: 8 });
s.addNotes("MIGUEL (1 min). Ejemplo desarrollado: losa Rap por m². Rendimientos de Mandu'a: 22,8 kg de cemento, 0,04 m³ de arena, 0,09 tn de piedra, 1,8 kg de hierro y 0,06 kg de alambre por m², más la vigueta y el ladrillo. La mano de obra de armado y hormigonado es 85.000 Gs/m². Costo directo 197.434 Gs/m²; con 12 % + 15 % queda en 250.741 Gs/m². Por 75,60 m² da unos 18,96 millones.");

// ================================================================ 9 APU mampostería + zapata + equipos
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "3 · APU" });
s.addText("Otros APU, equipos y rendimientos", { placeholder: "title" });
chip(s, "Miguel");
function apuCard(x, titulo, filas, directo, precio, unidad) {
  card(s, x, 1.6, 3.85, 5.05, C.background2, titulo);
  txt(s, titulo, { x: x + 0.25, y: 1.8, w: 3.4, h: 0.75, fontSize: 17, bold: true, color: C.accent1 });
  txt(s, filas.map((f, i) => ({ text: f, options: { breakLine: i < filas.length - 1 } })), { x: x + 0.25, y: 2.6, w: 3.4, h: 2.1, fontSize: 14, color: C.text1, paraSpaceAfter: 4 });
  txt(s, "Costo directo: " + directo, { x: x + 0.25, y: 4.75, w: 3.4, h: 0.4, fontSize: 14, color: C.text2 });
  txt(s, precio, { x: x + 0.25, y: 5.2, w: 3.4, h: 0.65, fontSize: 28, bold: true, color: C.accent1, fontFace: "Cambria" });
  txt(s, unidad, { x: x + 0.25, y: 5.85, w: 3.4, h: 0.4, fontSize: 13, color: C.text2 });
}
apuCard(0.6, "Mampostería de ladrillo hueco 0,15 m", ["20 ladrillos × 1.738 = 34.760", "Cemento 1,8 kg = 2.214", "Cal 1,7 kg = 2.083", "Arena 0,013 m³ = 936", "Mano de obra = 26.000"], "65.993 Gs", "83.810 Gs", "por m² de muro, con cargas");
apuCard(4.7, "Zapata de H°A° fck 210", ["Hormigón elaborado = 892.000", "Hierro 65 kg = 614.250", "Alambre y clavos = 13.800", "Mano de obra = 700.000"], "2.220.050 Gs", "2.819.464 Gs", "por m³, con cargas");
card(s, 8.8, 1.6, 3.9, 5.05, C.text2, "Equipos");
txt(s, "Equipos y rendimientos", { x: 9.05, y: 1.8, w: 3.45, h: 0.5, fontSize: 17, bold: true, color: C.background1 });
txt(s, [
  { text: "Retropala: 210.000 Gs/h × 10 h", options: { bold: true, breakLine: true } },
  { text: "Consumo supuesto 8 l de gasoil por hora", options: { breakLine: true } },
  { text: "Sapito: 203.700 Gs/día × 8 días", options: { bold: true, breakLine: true } },
  { text: "Consumo supuesto 8 l de nafta por día", options: { breakLine: true } },
  { text: "Hierro por m³ de H°A°", options: { bold: true, breakLine: true } },
  { text: "Zapatas 65 kg · vigas 90 kg · columnas 95 kg", options: { breakLine: true } },
  { text: "Tierra de relleno", options: { bold: true, breakLine: true } },
  { text: "1,08 m³ comprado por m³ compactado" },
], { x: 9.05, y: 2.4, w: 3.45, h: 4.1, fontSize: 14, color: C.background1, paraSpaceAfter: 4 });
s.addNotes("MIGUEL (1 min). Dos APU más. Mampostería: 20 ladrillos por m² más mortero de asiento y 26.000 Gs de mano de obra; costo directo 65.993 Gs/m², precio 83.810 Gs/m². Zapata: hormigón elaborado fck 210, 65 kg de hierro por m³ y 700.000 Gs de mano de obra; precio 2.819.464 Gs/m³. Equipos: la retropala se alquila por hora (10 h: 2 de limpieza y 8 de nivelación) y el sapito por día (8 días). Los consumos de combustible son supuestos del grupo. Pasa la palabra a Diego.");

// ================================================================ 10 Presupuesto general
pres.addSection({ title: "4 · Presupuesto general" });
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "4 · Presupuesto general" });
s.addText("Doce rubros suman 584,4 M Gs", { placeholder: "title" });
chip(s, "Diego");
const rubros = [
  ["Trabajos previos", 71.48], ["Carpintería", 70.30], ["Piscina", 64.91], ["Estructura H°A°", 60.94], ["Movimiento de suelo", 60.78],
  ["Pisos y zócalos", 58.09], ["Instalaciones", 50.18], ["Mampostería", 34.91], ["Fundaciones", 33.78], ["Revoques", 28.35],
  ["Techos", 26.98], ["Pintura", 23.70],
];
s.addChart(pres.charts.BAR, [{ name: "Total por rubro (M Gs)", labels: rubros.map((r) => r[0]), values: rubros.map((r) => r[1]) }], {
  x: 0.6, y: 1.5, w: 8.4, h: 5.3, barDir: "bar", catAxisOrientation: "maxMin",
  chartColors: rubros.map((r, i) => (i < 5 ? HEX.accent1 : HEX.accent4)), varyColors: false,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 12, dataLabelColor: HEX.dk1, dataLabelFontFace: "+mn-lt",
  catAxisLabelColor: HEX.dk2, catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt",
  valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, barGapWidthPct: 40,
  showTitle: true, title: "Total por rubro, millones de Gs (con gastos generales y beneficio)", titleFontSize: 13, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
});
card(s, 9.4, 1.6, 3.3, 5.1, C.background2, "Resumen total");
txt(s, "584.393.205 Gs", { x: 9.65, y: 1.85, w: 2.9, h: 0.6, fontSize: 24, bold: true, color: C.accent1, fontFace: "Cambria" });
txt(s, "Costo total de la obra", { x: 9.65, y: 2.45, w: 2.9, h: 0.4, fontSize: 14, color: C.text2 });
txt(s, "56 %", { x: 9.65, y: 3.25, w: 2.9, h: 0.75, fontSize: 40, bold: true, color: C.accent1, fontFace: "Cambria" });
txt(s, "del total está en los 5 primeros rubros (en color)", { x: 9.65, y: 4.0, w: 2.85, h: 0.75, fontSize: 14, color: C.text2 });
txt(s, "Cómo se obtuvo el total", { x: 9.65, y: 4.95, w: 2.9, h: 0.4, fontSize: 14, bold: true, color: C.text1 });
txt(s, "Σ (cantidad × P.U.) de cada ítem, por rubro, en la hoja Resumen", { x: 9.65, y: 5.35, w: 2.85, h: 1.1, fontSize: 14, color: C.text2 });
s.addNotes("DIEGO (1 min 30 s). Planilla general: doce rubros. El total sale de multiplicar la cantidad del cómputo por el precio unitario de cada ítem, sumar por rubro y sumar los rubros. Los cinco primeros (Trabajos previos, Carpintería, Piscina, Estructura de H°A° y Movimiento de suelo) concentran el 56 % del presupuesto, entre 60 y 71 millones cada uno.");

// ================================================================ 11 Directos e indirectos
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "4 · Presupuesto general" });
s.addText("Costo directo, gastos generales y beneficio", { placeholder: "title" });
chip(s, "Diego");
const flujo = [
  ["Materiales", "296,93 M", C.accent1], ["Mano de obra", "163,23 M", C.accent1], ["Costo directo", "460,15 M", C.text2],
  ["Gastos grales. 12 %", "55,22 M", C.accent2], ["Beneficio 15 %", "69,02 M", C.accent2], ["Total de la obra", "584,39 M", C.accent5],
];
const ops = ["+", "=", "+", "+", "="];
flujo.forEach((f, i) => {
  const x = 0.6 + i * 2.05;
  card(s, x, 1.7, 1.75, 1.75, f[2], f[0]);
  txt(s, f[1], { x: x + 0.1, y: 1.85, w: 1.55, h: 0.7, fontSize: 22, bold: true, color: C.background1, align: "center", valign: "middle", fontFace: "Cambria" });
  txt(s, f[0], { x: x + 0.1, y: 2.55, w: 1.55, h: 0.75, fontSize: 13, color: C.background1, align: "center", valign: "top" });
  if (i < 5) txt(s, ops[i], { x: x + 1.75, y: 1.7, w: 0.3, h: 1.75, fontSize: 22, bold: true, color: C.text2, align: "center", valign: "middle" });
});
s.addChart(pres.charts.DOUGHNUT, [{ name: "Composición", labels: ["Materiales", "Mano de obra", "Gastos generales", "Beneficio"], values: [296.93, 163.23, 55.22, 69.02] }], {
  x: 0.6, y: 3.75, w: 4.6, h: 3.1, holeSize: 55, chartColors: [HEX.accent1, HEX.accent3, HEX.accent2, HEX.accent6],
  showPercent: true, showValue: false, showLegend: true, legendPos: "r", legendFontSize: 12, legendFontFace: "+mn-lt", legendColor: HEX.dk2,
  dataLabelColor: HEX.lt1, dataLabelFontSize: 11, dataLabelFontFace: "+mn-lt", showTitle: false,
});
txt(s, [
  { text: "Directos: ", options: { bold: true, color: HEX.accent1 } }, { text: "materiales y mano de obra que quedan en la obra (79 % del total).", options: { breakLine: true } },
  { text: "Indirectos: ", options: { bold: true, color: HEX.accent2 } }, { text: "gastos generales de empresa y obra, 12 % del costo directo.", options: { breakLine: true } },
  { text: "Utilidad: ", options: { bold: true, color: HEX.accent2 } }, { text: "15 % del costo directo.", options: { breakLine: true } },
  { text: "Impuestos: ", options: { bold: true, color: HEX.accent5 } }, { text: "IVA 10 % incluido en los precios; no se suma de nuevo." },
], { x: 5.7, y: 4.0, w: 7.0, h: 2.7, fontSize: 15, color: C.text1, paraSpaceAfter: 8 });
s.addNotes("DIEGO (1 min 30 s). Distinguir costos: el costo directo (materiales 296,9 M + mano de obra 163,2 M = 460,2 M) es lo que se gasta en la obra. Sobre él aplicamos 12 % de gastos generales (55,2 M) y 15 % de beneficio (69,0 M). El IVA del 10 % ya viene incluido en los precios de mercado. Materiales son la mitad del total, mano de obra un 28 %.");

// ================================================================ 12 Q1 Q2
pres.addSection({ title: "5 · Análisis económico" });
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "5 · Análisis económico" });
s.addText("Costo total y rubro de mayor incidencia", { placeholder: "title" });
chip(s, "Diego");
card(s, 0.6, 1.6, 5.8, 5.05, C.background2, "Pregunta 1");
circleNum(s, 0.9, 1.85, 0.6, "1", C.accent2);
txt(s, "¿Cuál es el costo total?", { x: 1.65, y: 1.9, w: 4.5, h: 0.5, fontSize: 18, bold: true });
txt(s, "584.393.205 Gs", { x: 0.9, y: 2.75, w: 5.3, h: 0.8, fontSize: 36, bold: true, color: C.accent1, fontFace: "Cambria" });
txt(s, "Con gastos generales, beneficio e IVA incluidos", { x: 0.9, y: 3.55, w: 5.2, h: 0.4, fontSize: 14, color: C.text2 });
txt(s, "≈ 3,87 M Gs/m²", { x: 0.9, y: 4.45, w: 5.3, h: 0.7, fontSize: 28, bold: true, color: C.text1, fontFace: "Cambria" });
txt(s, "Sobre 151,20 m² cubiertos. Incluye piscina, deck, muralla y obras exteriores, por eso es más alto que el de una casa sola.", { x: 0.9, y: 5.15, w: 5.2, h: 1.3, fontSize: 14, color: C.text2 });
card(s, 6.9, 1.6, 5.8, 5.05, C.background2, "Pregunta 2");
circleNum(s, 7.2, 1.85, 0.6, "2", C.accent2);
txt(s, "¿Rubro de mayor incidencia?", { x: 7.95, y: 1.9, w: 4.5, h: 0.5, fontSize: 18, bold: true });
txt(s, "Trabajos previos", { x: 7.2, y: 2.75, w: 5.3, h: 0.7, fontSize: 30, bold: true, color: C.accent1, fontFace: "Cambria" });
txt(s, "71,48 M Gs · 12,2 % del total", { x: 7.2, y: 3.45, w: 5.2, h: 0.4, fontSize: 16, color: C.text2 });
txt(s, [
  { text: "Por qué: ", options: { bold: true } }, { text: "el pozo artesiano (35,56 M) es la mitad del rubro.", options: { breakLine: true } },
  { text: "Sin el pozo, el mayor sería ", options: {} }, { text: "Carpintería (70,30 M)", options: { bold: true } }, { text: ", por el portón de cochera de 44,37 M." },
], { x: 7.2, y: 4.3, w: 5.2, h: 2.1, fontSize: 15, color: C.text1, paraSpaceAfter: 8 });
s.addNotes("DIEGO (1 min). Pregunta 1: el costo total es 584.393.205 Gs; dividido entre los 151,20 m² cubiertos da unos 3,87 millones por m², pero ese número incluye piscina, deck, muralla y relleno, no solo la casa. Pregunta 2: el rubro de mayor incidencia es Trabajos previos, 71,5 M (12,2 %). Llama la atención, y se explica porque incluye la perforación del pozo artesiano para el agua (35,6 M con cargas). Sin el pozo, el rubro mayor sería Carpintería, por el portón de cochera. Pasa la palabra a Miguel.");

// ================================================================ 13 Q3 materiales
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "5 · Análisis económico" });
s.addText("Los materiales que más pesan en el costo", { placeholder: "title" });
chip(s, "Miguel");
const mats = [["Portón de cochera", 34.94], ["Tierra gorda de relleno", 31.57], ["Varilla de hierro", 26.33], ["Hormigón fck 210", 18.56], ["Piso deck WPC", 14.36], ["Ladrillo hueco 6 tubos", 10.85], ["Equipo de filtración", 10.0], ["Chapa termoacústica", 9.07]];
s.addChart(pres.charts.BAR, [{ name: "Costo directo (M Gs)", labels: mats.map((m) => m[0]), values: mats.map((m) => m[1]) }], {
  x: 0.6, y: 1.5, w: 7.9, h: 5.3, barDir: "bar", catAxisOrientation: "maxMin", chartColors: [HEX.accent2],
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 12, dataLabelColor: HEX.dk1, dataLabelFontFace: "+mn-lt",
  catAxisLabelColor: HEX.dk2, catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt",
  valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, barGapWidthPct: 40,
  showTitle: true, title: "Costo directo del material en toda la obra, millones de Gs", titleFontSize: 13, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
});
circleNum(s, 8.95, 1.75, 0.6, "3", C.accent2);
txt(s, "¿Qué materiales cuestan más?", { x: 9.7, y: 1.8, w: 3.0, h: 0.5, fontSize: 17, bold: true });
card(s, 8.95, 2.6, 3.75, 1.85, C.background2, "Hierro y hormigón");
txt(s, "53,5 M Gs", { x: 9.2, y: 2.8, w: 3.3, h: 0.6, fontSize: 28, bold: true, color: C.accent1, fontFace: "Cambria" });
txt(s, "Hierro + hormigón fck 210 y fck 250, sumados en todos los rubros", { x: 9.2, y: 3.45, w: 3.3, h: 0.9, fontSize: 14, color: C.text2 });
card(s, 8.95, 4.7, 3.75, 1.95, C.background2, "Tierra");
txt(s, "326,6 m³", { x: 9.2, y: 4.9, w: 3.3, h: 0.6, fontSize: 28, bold: true, color: C.accent1, fontFace: "Cambria" });
txt(s, "de tierra gorda: el desnivel del terreno se paga como material", { x: 9.2, y: 5.55, w: 3.3, h: 0.9, fontSize: 14, color: C.text2 });
s.addNotes("MIGUEL (40 s). Pregunta 3: los materiales de mayor costo directo son el portón de cochera (34,9 M), la tierra gorda para el relleno (31,6 M) y la varilla de hierro (26,3 M, sumando fundaciones, estructura y piscina). Hierro y hormigón juntos son 53,5 M: por eso el precio del acero es el principal riesgo. Pasa la palabra a Claudio.");

// ================================================================ 14 Q4 Q5
s = pres.addSlide({ masterName: "CONTENIDO", sectionTitle: "5 · Análisis económico" });
s.addText("Qué puede subir el costo y cómo bajarlo", { placeholder: "title" });
chip(s, "Claudio");
function lista(x, num, titulo, items, color) {
  card(s, x, 1.6, 5.85, 5.1, C.background2, titulo);
  circleNum(s, x + 0.3, 1.85, 0.6, num, color);
  txt(s, titulo, { x: x + 1.05, y: 1.9, w: 4.6, h: 0.5, fontSize: 18, bold: true });
  txt(s, items.map((it, i) => ([{ text: it[0] + " ", options: { bold: true } }, { text: it[1], options: { breakLine: i < items.length - 1 } }])).flat(), { x: x + 0.3, y: 2.65, w: 5.3, h: 3.95, fontSize: 14, color: C.text1, paraSpaceAfter: 9 });
}
lista(0.6, "4", "Factores que pueden aumentarlo", [
  ["Precio del acero y del cemento.", "Los precios son de set/2026: un 10 % más en hierro suma 2,6 M de costo directo."],
  ["Suelo sin estudiar.", "Zapatas a 1,00 m es un supuesto; un suelo peor agranda fundaciones."],
  ["Desnivel real del terreno.", "Si el relleno es mayor a 0,60 m, sube la tierra a comprar."],
  ["Lluvias y atrasos.", "Más meses de baño químico (0,9 M por mes) y de alquileres."],
  ["Ítems aún no incluidos.", "Cielorraso, barandas, termocalefón, bomba y desagüe pluvial."],
], C.accent1);
lista(6.85, "5", "Cómo optimizar sin perder calidad", [
  ["Reusar la tierra de la piscina.", "Los 42 m³ excavados van al relleno: menos tierra comprada y menos viajes de retiro (hasta ≈ 6,7 M directo)."],
  ["Compra única de hierro y cemento.", "Precio por volumen y protección contra subas."],
  ["Portón más simple.", "Es el material más caro: comparar con un diseño en chapa y caño."],
  ["Deck alternativo.", "Comparar WPC con madera tratada o piso atérmico."],
  ["Planificar etapas.", "Menos días de alquiler de equipos y de baño químico."],
], C.accent2);
s.addNotes("CLAUDIO (1 min). Pregunta 4, riesgos: la suba del acero y el cemento, porque los precios son de setiembre de 2026 (un 10 % en hierro son 2,6 M); el suelo, porque la profundidad de las zapatas es supuesta; el desnivel real del terreno; las lluvias, que alargan alquileres; y los ítems que todavía no están presupuestados. Pregunta 5, optimización: usar la tierra de la excavación de la piscina como relleno, que ahorra tierra y viajes de retiro; comprar el hierro y el cemento de una vez; simplificar el portón; comparar alternativas al deck WPC; y planificar etapas para alquilar menos días. Pasa la palabra a Arnaldo.");

// ================================================================ 15 Conclusión
pres.addSection({ title: "6 · Conclusión" });
s = pres.addSlide({ masterName: "PORTADA", sectionTitle: "6 · Conclusión" });
txt(s, "CONCLUSIÓN · EXPONE ARNALDO", { x: 0.7, y: 0.6, w: 8, h: 0.4, fontSize: 14, bold: true, color: C.accent3, charSpacing: 1 });
txt(s, "Un presupuesto coherente con los planos", { x: 0.7, y: 1.05, w: 11.9, h: 0.9, fontSize: 36, bold: true, color: C.background1, fontFace: "Cambria" });
const concl = [
  ["Dificultades", ["Precios leídos de una revista escaneada", "Medidas tomadas a escala de los planos", "Mantener planos, cómputo y presupuesto iguales: losa de 9,1 m³ a 75,6 m² y zapatas de 17 a 12"]],
  ["Lo que aprendimos", ["Cada cantidad debe poder rastrearse hasta el plano", "Un APU muestra dónde está el costo: material, mano de obra o equipo", "El presupuesto sirve para decidir: el 56 % está en 5 rubros"]],
];
concl.forEach((c, i) => {
  const x = 0.7 + i * 6.1;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.3, w: 5.75, h: 3.6, rectRadius: 0.12, fill: { color: C.text2 }, line: { type: "none" }, objectName: c[0] });
  txt(s, c[0], { x: x + 0.3, y: 2.5, w: 5.2, h: 0.5, fontSize: 20, bold: true, color: C.accent3 });
  txt(s, c[1].map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < c[1].length - 1 } })), { x: x + 0.3, y: 3.1, w: 5.2, h: 2.7, fontSize: 16, color: C.background1, paraSpaceAfter: 10 });
});
txt(s, "Gracias. ¿Preguntas?", { x: 0.7, y: 6.25, w: 11.9, h: 0.7, fontSize: 28, bold: true, color: C.background1, fontFace: "Cambria" });
s.addNotes("ARNALDO (1 min). Cierre. Dificultades: los precios venían de páginas escaneadas de Mandu'a; varias medidas se tomaron a escala; y lo más importante fue mantener la coherencia entre planos, cómputo y presupuesto (corregimos la losa de m³ a m² y las zapatas de 17 a 12, una por columna). Aprendizajes: cada número debe poder explicarse desde el plano, el APU muestra de qué está hecho cada precio, y el presupuesto sirve para tomar decisiones: más de la mitad del costo está en cinco rubros. Agradecer e invitar a las preguntas.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("ok", OUT);
})();
