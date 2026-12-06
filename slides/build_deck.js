// Builds FinalProject_presentation_Group9.pptx (8 slides, rubric order). Numbers: docs/fact_sheet.md.
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(__dirname, "FinalProject_presentation_Group9.pptx");

const THEME = {
  name: "AmaziWatch",
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  colors: {
    dk1: "141518", lt1: "FFFFFF", dk2: "1E2A5A", lt2: "F2F3F7",
    accent1: "3D5AFE", accent2: "1F9D63", accent3: "E5484D", accent4: "8A8C92", accent5: "C9D2FF", accent6: "B9BBC0",
    hlink: "3D5AFE", folHlink: "1E2A5A",
  },
};
const HEX = THEME.colors;
const SERIF = "Cambria";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "AmaziWatch: AI-based pipe burst detection for Kigali's water network";
pres.author = "Group 9, 04-655 AI for Engineers";
const C = pres.SchemeColor;
const W = 13.333;

// ---------- layouts
pres.defineSlideMaster({
  title: "DARK",
  background: { color: HEX.dk1 },
  objects: [],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  margin: [0.5, 0.6, 0.5, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.38, w: 12.1, h: 0.85, fontSize: 36, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "AmaziWatch · Group 9 · 04-655 AI for Engineers", options: { x: 0.6, y: 7.02, w: 8, h: 0.3, fontSize: 10, color: C.accent4, margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 7.02, w: 0.45, h: 0.3, fontSize: 10, color: C.accent4, align: "right" },
});

// ---------- helpers
const title = (s, before, accent, after = "") =>
  s.addText(
    [
      { text: before },
      { text: accent, options: { fontFace: SERIF, italic: true, bold: false, color: C.accent1 } },
      ...(after ? [{ text: after }] : []),
    ],
    { placeholder: "title" }
  );
const shadow = () => ({ type: "outer", color: "141518", opacity: 0.12, blur: 10, offset: 3, angle: 90 });
const card = (s, x, y, w, h, opts = {}) =>
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: opts.fill || C.background2 }, line: { color: opts.fill || C.background2, width: 0.5 }, shadow: opts.shadow ? shadow() : undefined, objectName: opts.name });
const txt = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: "top", ...o });
const bullets = (s, items, o) =>
  s.addText(
    items.map((t, i) => ({ text: t, options: { bullet: { indent: 14 }, breakLine: i < items.length - 1 } })),
    { isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: "top", paraSpaceAfter: 6, ...o }
  );
const num = (s, n, x, y, d = 0.44, fill = C.accent1) => {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill } });
  s.addText(String(n), { isTextBox: true, x, y, w: d, h: d, margin: 0, align: "center", valign: "middle", fontSize: 14, bold: true, color: C.background1 });
};
const stat = (s, big, label, x, y, w, color = C.accent1) => {
  txt(s, big, { x, y, w, h: 0.9, fontSize: 54, bold: true, color, valign: "bottom" });
  txt(s, label, { x, y: y + 0.95, w, h: 0.7, fontSize: 14, color: C.text2 });
};
const arrow = (s, x1, y1, x2, y2) => s.addShape(pres.shapes.LINE, { x: x1, y: y1, w: x2 - x1, h: y2 - y1, line: { color: HEX.accent4, width: 1.5, endArrowType: "triangle" } });

// =========================================================== 1. Title
pres.addSection({ title: "Introduction" });
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Introduction" });
  s.addShape(pres.shapes.OVAL, { x: 0.8, y: 1.15, w: 0.62, h: 0.62, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "Logo dot" });
  txt(s, "AmaziWatch", { x: 1.6, y: 1.05, w: 6.4, h: 0.85, fontSize: 48, bold: true, color: C.background1, valign: "middle" });
  s.addText(
    [{ text: "AI-based pipe burst detection for " }, { text: "Kigali's", options: { fontFace: SERIF, italic: true, color: C.accent5 } }, { text: " water network" }],
    { isTextBox: true, x: 0.8, y: 2.15, w: 6.6, h: 1.3, margin: 0, fontSize: 30, color: C.background1, valign: "top" }
  );
  txt(s, "04-655 AI for Engineers · Group 9 · Water systems", { x: 0.8, y: 3.75, w: 6.6, h: 0.35, fontSize: 16, color: C.accent6 });
  txt(s, "Carlos Ngoga · Amos Akogbe · Abdulmujeeb Tiamiyu · Jok Akech Atem Mabior · George Ocran", { x: 0.8, y: 4.25, w: 6.4, h: 0.75, fontSize: 16, color: C.background1 });
  txt(s, "Carnegie Mellon University Africa, Kigali · December 2026", { x: 0.8, y: 5.25, w: 6.6, h: 0.35, fontSize: 16, color: C.accent6 });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.75, y: 1.0, w: 4.95, h: 4.95 * 0.7 + 0.3, rectRadius: 0.15, fill: { color: C.background1 }, line: { color: C.background1 } });
  s.addImage({ path: path.join(ROOT, "docs/kigali_network.png"), x: 7.9, y: 1.15, w: 4.65, h: 4.65 * 0.7, altText: "Schematic of the Ntora–Remera water network rebuilt from JICA's survey" });
  txt(s, "North-Central Kigali network, rebuilt from JICA's 2022 survey", { x: 7.75, y: 4.85, w: 4.95, h: 0.3, fontSize: 11, color: C.accent6, align: "center" });
  s.addNotes("Good morning. We are Group 9. Our project is AmaziWatch: an AI model that reads the flow and pressure meters in Kigali's water network, flags a likely pipe burst and names the zone it is in. (about 20 s)");
}

// =========================================================== 2. Problem
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction" });
  title(s, "Is it ", "rationing", ", or a burst?");
  card(s, 0.6, 1.55, 3.85, 2.35, { name: "Stat water lost" });
  stat(s, "37.8%", "of WASAC's treated water is lost [1]", 0.85, 1.65, 3.4, C.accent3);
  card(s, 0.6, 4.15, 3.85, 2.35, { name: "Stat repair time" });
  stat(s, "6.2 h", "median from leak report to repair [5]", 0.85, 4.25, 3.4, C.text1);
  card(s, 4.95, 1.55, 7.75, 4.95, { fill: C.text1, name: "Problem statement" });
  txt(s, "The problem", { x: 5.35, y: 1.95, w: 7, h: 0.4, fontSize: 20, bold: true, color: C.accent5 });
  txt(s, "When a tap runs dry, nobody can tell rationing from a burst.", { x: 5.35, y: 2.55, w: 6.95, h: 1.6, fontSize: 30, bold: true, color: C.background1 });
  bullets(s, [
    "A simple alarm mistakes every on/off switch for a burst",
    "A burst in a dry zone leaves no signal at all",
  ], { x: 5.35, y: 4.6, w: 6.95, h: 1.5, fontSize: 17, color: C.accent6, paraSpaceAfter: 10 });
  s.addNotes("Background: in FY2025 WASAC produced 85.75 million cubic metres but billed 53.33 million, so 37.8% was lost to leaks, illegal connections and metering errors. Rwanda's NST2 target is 25% by 2029. Leaks are still found from customer reports, inspections and acoustic surveys, and WASAC's records show a median 6.2 hours from report to repair, with a third waiting over two days. Kigali also rations water: whole zones are switched off for days. So when your tap runs dry, is it rationing or a burst? A simple alarm treats every on/off switch as a burst, and a burst in a dry zone gives no signal at all. (about 50 s)");
}

// =========================================================== 3. Objectives & RQs
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction" });
  title(s, "What we set out to ", "answer");
  const objs = [
    ["Detect", "a burst within about an hour"],
    ["Locate", "name the zone for the crew"],
    ["Be trusted", "few false alarms"],
  ];
  objs.forEach(([h, b], i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.55, 3.85, 1.6, { name: `Objective ${i + 1}` });
    num(s, i + 1, x + 0.25, 1.78);
    txt(s, h, { x: x + 0.85, y: 1.8, w: 2.8, h: 0.4, fontSize: 22, bold: true });
    txt(s, b, { x: x + 0.25, y: 2.45, w: 3.35, h: 0.5, fontSize: 16, color: C.text2 });
  });
  txt(s, "Research questions", { x: 0.6, y: 3.6, w: 7.2, h: 0.4, fontSize: 20, bold: true });
  const rqs = [
    ["RQ1", "Can a model detect and locate a burst from hourly readings?"],
    ["RQ2", "Does it still work under rationing?"],
    ["RQ3", "Is it better than a fixed-threshold alarm?"],
  ];
  rqs.forEach(([k, q], i) => {
    txt(s, k, { x: 0.6, y: 4.2 + i * 0.75, w: 0.8, h: 0.5, fontSize: 18, bold: true, color: C.accent1, valign: "middle" });
    txt(s, q, { x: 1.45, y: 4.2 + i * 0.75, w: 6.5, h: 0.5, fontSize: 18, valign: "middle" });
  });
  card(s, 8.35, 3.6, 4.35, 2.95, { fill: C.text1, name: "Contribution" });
  txt(s, "Contribution", { x: 8.65, y: 3.85, w: 3.8, h: 0.4, fontSize: 18, bold: true, color: C.accent5 });
  txt(s, "First test of burst detection under rationing, on Kigali's real network", { x: 8.65, y: 4.4, w: 3.8, h: 1.9, fontSize: 20, bold: true, color: C.background1 });
  s.addNotes("Three objectives: detect a likely burst from flow and pressure meters within about an hour; name the zone so a crew knows where to go; and keep false alarms low enough that engineers act on alerts. Research questions: can a model detect a burst and name its zone from hourly flow and pressure readings; does it still work when zones switch on and off under rationing; and how much better is it than the simple fixed-threshold alarm used today. Our contribution: the first test of burst detection under intermittent supply, on a network rebuilt from Kigali's own survey, and an honest measure of how many bursts rationing hides. (about 40 s)");
}

// =========================================================== 4. Related work
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction" });
  title(s, "What exists, and the ", "gap");
  const cols = [
    ["Rule-based IoT", "Fixed limit on one pipe, Remera [3]", "Can't locate leaks"],
    ["Benchmarks", "LeakDB, BattLeDIM [6–8]", "Assume water is always on"],
    ["Sensor datasets", "Lab testbeds [9]", "Need a sensor on every pipe"],
  ];
  cols.forEach(([h, what, lim], i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.55, 3.85, 2.9, { name: `Related work ${i + 1}` });
    txt(s, h, { x: x + 0.3, y: 1.8, w: 3.3, h: 0.45, fontSize: 22, bold: true });
    txt(s, what, { x: x + 0.3, y: 2.4, w: 3.3, h: 0.8, fontSize: 16, color: C.text2 });
    txt(s, "Limit", { x: x + 0.3, y: 3.3, w: 3.3, h: 0.3, fontSize: 12, bold: true, color: C.accent3 });
    txt(s, lim, { x: x + 0.3, y: 3.6, w: 3.3, h: 0.6, fontSize: 18, bold: true });
  });
  card(s, 0.6, 4.85, 12.1, 1.7, { fill: C.text1, name: "Gap and justification" });
  s.addText(
    [
      { text: "Gap: ", options: { color: C.accent5 } },
      { text: "no one has tested burst detection under rationing.", options: { color: C.background1 } },
    ],
    { isTextBox: true, x: 0.95, y: 4.95, w: 11.4, h: 1.5, margin: 0, fontSize: 26, bold: true, valign: "middle" }
  );
  s.addNotes("Prior work falls in three groups. Rumanzi and Nteziriza's Remera IoT prototype closes a valve when one pipe crosses a fixed limit; it watches one pipe, cannot locate leaks elsewhere, and the authors name machine learning as the next step. Benchmarks like LeakDB and BattLeDIM, and the review by Romero-Ben et al., split methods into model-based and data-driven, but all assume continuous supply. Lab testbed datasets need dedicated sensors near every pipe, which WASAC does not have. So the gap: nobody has tested detection under rationing. Our approach: data-driven models (a Random Forest) on the zone meters WASAC already has, tested on a network rebuilt from Kigali's own survey and schedules. (about 45 s)");
}

// =========================================================== 5. Method part 1
pres.addSection({ title: "Method" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
  title(s, "Built on Kigali's ", "real", " network");
  const rows = [
    ["Pipe network: 24 blocks, 22 meters", "Real · JICA survey [14]"],
    ["Rationing schedules", "Real · WASAC [5]"],
    ["Leak and repair records", "Real · WASAC [5]"],
    ["Sensor readings and bursts", "Generated [10, 11]"],
  ];
  const hdr = { bold: true, color: HEX.lt1, fill: { color: HEX.dk1 }, fontSize: 15 };
  s.addTable(
    [[{ text: "Data", options: hdr }, { text: "Source", options: hdr }], ...rows.map(([a, b], i) => [
      { text: a, options: { fontSize: 16, color: HEX.dk1, fill: { color: i % 2 ? "FFFFFF" : HEX.lt2 } } },
      { text: b, options: { fontSize: 16, bold: true, color: b.startsWith("Real") ? HEX.accent2 : HEX.accent1, fill: { color: i % 2 ? "FFFFFF" : HEX.lt2 } } },
    ])],
    { x: 0.6, y: 1.55, w: 7.4, colW: [4.3, 3.1], rowH: 0.62, border: { type: "none" }, margin: [0.08, 0.15, 0.08, 0.15], valign: "middle" }
  );
  s.addImage({ path: path.join(ROOT, "docs/kigali_network.png"), x: 8.35, y: 1.45, w: 4.35, h: 4.35 * 0.7, altText: "Network schematic rebuilt from JICA" });
  txt(s, "Matches JICA's pressures within 0.2–0.8 bar", { x: 8.35, y: 4.6, w: 4.35, h: 0.35, fontSize: 13, color: C.text2, align: "center" });
  const steps = [
    ["JICA + WASAC", "inputs"],
    ["Hydraulic model", "WNTR / EPANET"],
    ["Sensor readings", "every 15 min"],
    ["Hourly features", "vs normal"],
    ["4 models", "scikit-learn [13]"],
    ["Alert", "zone + confidence"],
  ];
  const bw = 1.78, gap = 0.284, y = 5.35;
  steps.forEach(([h, sub], i) => {
    const x = 0.6 + i * (bw + gap);
    card(s, x, y, bw, 1.2, { fill: i === 5 ? C.accent1 : C.background2, name: `Pipeline ${i + 1}` });
    txt(s, h, { x: x + 0.1, y: y + 0.2, w: bw - 0.2, h: 0.4, fontSize: 15, bold: true, color: i === 5 ? C.background1 : C.text1, align: "center", valign: "middle" });
    txt(s, sub, { x: x + 0.1, y: y + 0.65, w: bw - 0.2, h: 0.35, fontSize: 12, color: i === 5 ? C.background1 : C.text2, align: "center" });
    if (i < steps.length - 1) arrow(s, x + bw + 0.03, y + 0.6, x + bw + gap - 0.03, y + 0.6);
  });
  s.addNotes("Our midterm got one key question: how close is this to Kigali? So we rebuilt North-Central Kigali's real network from JICA's 2022 survey: the Ntora–Remera system, reservoirs, trunk mains, 24 blocks and 22 flow-meter spots. It matches JICA's published pressures within 0.2 to 0.8 bar, median 9%. We run it with WASAC's real rationing schedules, and use WASAC's leak counts and repair times (totals only). Kigali has no public burst-sensor data, so the 15-minute readings and the bursts are generated on that network with EPANET/WNTR. Burst sizes and rate, sensor noise and which WASAC area drives which zone are our assumptions. Preprocessing: readings become one-hour windows, gaps are filled from the past only, and each reading is compared with its normal for that hour and supply state, learned from training days. A window gets a burst's zone as its label if the burst is active for at least 30 of its 60 minutes. Tools: Python, WNTR/EPANET, pandas, scikit-learn. (about 60 s)");
}

// =========================================================== 6. Method part 2
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
  title(s, "How AmaziWatch ", "decides");
  const flow = ["Flow + pressure meters", "Hourly features", "Random Forest → zone", "Alert if ≥ 50% sure", "Dashboard", "Engineer confirms → crew"];
  txt(s, "System design", { x: 0.6, y: 1.45, w: 4.6, h: 0.35, fontSize: 20, bold: true });
  flow.forEach((t, i) => {
    const y = 1.95 + i * 0.82;
    card(s, 0.6, y, 4.6, 0.6, { fill: i === 2 ? C.accent1 : i === 5 ? C.text1 : C.background2, name: `Flow ${i + 1}` });
    txt(s, t, { x: 0.8, y, w: 4.2, h: 0.6, fontSize: 16, bold: i === 2, color: i === 2 || i === 5 ? C.background1 : C.text1, valign: "middle", align: "center" });
    if (i < flow.length - 1) arrow(s, 2.9, y + 0.6, 2.9, y + 0.82);
  });
  txt(s, "Four models", { x: 5.65, y: 1.45, w: 7, h: 0.35, fontSize: 20, bold: true });
  const models = [["Fixed threshold", "today's alarm", C.accent4], ["Logistic regression", "", C.accent5], ["Decision tree", "", C.accent5], ["Random Forest [12]", "", C.accent1]];
  models.forEach(([m, sub, col], i) => {
    const x = 5.65 + (i % 2) * 3.55, y = 1.95 + Math.floor(i / 2) * 0.9;
    card(s, x, y, 3.4, 0.72, { name: `Model ${i + 1}` });
    s.addShape(pres.shapes.OVAL, { x: x + 0.22, y: y + 0.26, w: 0.2, h: 0.2, fill: { color: col }, line: { color: col } });
    s.addText([{ text: m, options: { bold: true } }, ...(sub ? [{ text: "  " + sub, options: { color: C.text2, fontSize: 12 } }] : [])], { isTextBox: true, x: x + 0.55, y, w: 2.8, h: 0.72, margin: 0, fontSize: 15, color: C.text1, valign: "middle" });
  });
  txt(s, "Experimental setup", { x: 5.65, y: 4.15, w: 7, h: 0.35, fontSize: 20, bold: true });
  const total = 350, bx = 5.65, bwid = 7.05;
  [["Train 120 days", 120, C.accent4], ["Val 30", 30, C.accent5], ["Test 200 days", 200, C.accent1]].reduce((x, [lab, n, col]) => {
    const w = (bwid * n) / total;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 4.65, w: w - 0.05, h: 0.55, rectRadius: 0.08, fill: { color: col }, line: { color: col } });
    txt(s, lab, { x, y: 4.65, w: w - 0.05, h: 0.55, fontSize: 14, bold: true, color: col === C.accent5 ? C.text1 : C.background1, align: "center", valign: "middle" });
    return x + w;
  }, bx);
  txt(s, "Steady supply vs rationing · 155 test bursts", { x: 5.65, y: 5.4, w: 7.05, h: 0.4, fontSize: 16, color: C.text2 });
  s.addNotes("Every hour the meters give a window of readings. The features compare each reading with its normal for that hour and supply state, with the previous hour, with neighbouring meters and with the zone average, plus the hour and the rationing schedule. We compare four models: today's fixed pressure-drop threshold, logistic regression, a depth-5 decision tree, and a Random Forest (200 trees, min_samples_leaf 10, balanced classes) that outputs 'no burst' or one of four zones in a single model. If it is at least 50% sure, the dashboard raises an alert with a map, the confidence and reading-vs-normal charts, and an engineer confirms or dismisses it. Days are split in time order: 120 train, 30 validation, 200 test; settings are chosen on validation only and the test days are used once. We test three conditions: steady supply, rationing with all bursts, and rationing counting only bursts while the zone had water; 155 test bursts. We also test on a second WASAC rationing week never seen in training (dataset B). (about 55 s)");
}

// =========================================================== 7. Results
pres.addSection({ title: "Results" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  title(s, "Fewer false alarms, the ", "right", " zone");
  // F1 bar chart drawn from shapes so it renders the same in PowerPoint, Keynote, Google Slides and PDF
  {
    const groups = ["Steady supply", "Rationing, all bursts", "Rationing, zone had water"];
    const series = [
      ["Fixed threshold", HEX.accent6, [0.33, 0.35, 0.23]],
      ["Logistic regression", HEX.accent5, [0.6, 0.48, 0.53]],
      ["Decision tree", "7F93FF", [0.68, 0.52, 0.66]],
      ["Random Forest", HEX.accent1, [0.79, 0.48, 0.73]],
    ];
    const X0 = 1.0, X1 = 7.5, BASE = 5.55, H = 3.5; // value 1.0 = H inches
    txt(s, "F1 on 200 unseen test days", { x: 0.6, y: 1.4, w: 6.9, h: 0.35, fontSize: 15, bold: true, color: C.text1 });
    [0, 0.25, 0.5, 0.75, 1].forEach((v) => {
      const y = BASE - v * H;
      s.addShape(pres.shapes.LINE, { x: X0, y, w: X1 - X0, h: 0, line: { color: v === 0 ? "B8BBC4" : "E6E7EB", width: v === 0 ? 1 : 0.5 } });
      txt(s, v.toFixed(2), { x: 0.5, y: y - 0.12, w: 0.42, h: 0.24, fontSize: 10, color: C.text2, align: "right" });
    });
    const gw = (X1 - X0) / groups.length, bw = 0.42, gap = 0.05, inner = series.length * bw + (series.length - 1) * gap;
    groups.forEach((g, gi) => {
      const gx = X0 + gi * gw + (gw - inner) / 2;
      series.forEach(([name, col, vals], si) => {
        const v = vals[gi], h = v * H, x = gx + si * (bw + gap);
        s.addShape(pres.shapes.RECTANGLE, { x, y: BASE - h, w: bw, h, fill: { color: col }, line: { color: col, width: 0 }, objectName: `bar ${name} ${g}` });
        txt(s, v.toFixed(2), { x: x - 0.1, y: BASE - h - 0.26, w: bw + 0.2, h: 0.24, fontSize: 10.5, bold: si === 3, color: C.text1, align: "center" });
      });
      txt(s, g, { x: X0 + gi * gw, y: BASE + 0.07, w: gw, h: 0.3, fontSize: 12, color: C.text1, align: "center" });
    });
    let lx = 1.0;
    series.forEach(([name, col]) => {
      s.addShape(pres.shapes.RECTANGLE, { x: lx, y: 6.13, w: 0.16, h: 0.16, fill: { color: col }, line: { color: col, width: 0 } });
      const w = 0.15 + name.length * 0.075;
      txt(s, name, { x: lx + 0.22, y: 6.07, w, h: 0.28, fontSize: 11, color: C.text1, valign: "middle" });
      lx += 0.22 + w + 0.12;
    });
  }
  const st = [
    ["0.79", "vs 0.33", "F1, steady supply", C.accent1],
    ["0.6", "vs 7.3", "false-alarm hours/day, rationing", C.accent2],
    ["91.5%", "", "alerts in the right zone", C.text1],
    ["37%", "", "of rationing bursts hidden in dry zones", C.accent3],
  ];
  st.forEach(([big, small, lab, col], i) => {
    const y = 1.4 + i * 1.12;
    s.addText([{ text: big, options: { fontSize: 38, bold: true, color: col } }, ...(small ? [{ text: "  " + small, options: { fontSize: 18, color: C.text2 } }] : [])], { isTextBox: true, x: 8.1, y, w: 4.6, h: 0.65, margin: 0, valign: "bottom" });
    txt(s, lab, { x: 8.1, y: y + 0.66, w: 4.6, h: 0.35, fontSize: 14, color: C.text2 });
  });
  card(s, 8.1, 5.95, 4.6, 0.6, { name: "Limit" });
  s.addText([{ text: "Limit: ", options: { bold: true, color: C.accent3 } }, { text: "readings generated, not live sensors" }], { isTextBox: true, x: 8.3, y: 5.95, w: 4.3, h: 0.6, margin: 0, fontSize: 14, color: C.text1, valign: "middle" });
  s.addNotes("We score with F1 per hour because a detector fails two ways: false alarms send crews for nothing, missed bursts keep leaking; F1 is high only when both are good, and accuracy would mislead because most hours have no burst. With steady supply the Random Forest reaches 0.79 against 0.33 for the simple alarm (85% precision, 74% recall), and alerts name the right zone 91.5% of the time. Under rationing the simple alarm fires 7.3 hours a day for nothing; ours 0.6. Under rationing F1 is 0.48 on all bursts but 0.73 when the zone had water: 37% of rationing bursts (57 of 155) happen while the zone is dry, so no sensor can see them; the model catches them about an hour after water returns. It finds 93% of bursts at pipe locations it never saw in training. On a rationing week never seen (dataset B): 0.76 steady, 0.46 rationing. Limits: readings are generated, not live sensors; blocks are simplified; area-to-zone mapping and burst sizes are our assumptions; under rationing it catches 59% of bursts. Now the demo. [play video, 1:29]");
}

// =========================================================== 8. Conclusion
pres.addSection({ title: "Conclusion" });
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Conclusion" });
  s.addText([{ text: "What we found, and " }, { text: "what's next", options: { fontFace: SERIF, italic: true, color: C.accent5 } }], { isTextBox: true, x: 0.6, y: 0.38, w: 12.1, h: 0.85, margin: 0, fontSize: 36, bold: true, color: C.background1, valign: "middle" });
  const cols = [
    ["Key findings", ["Beats the simple alarm", "Right zone 9 times in 10", "Rationing is the main limit"]],
    ["Recommendations", ["Alerts on zone inlet meters", "Feed in the rationing schedule", "Check zones when water returns"]],
    ["Future work", ["Pilot on live WASAC meters", "Hourly rationing data", "More meters per block"]],
  ];
  cols.forEach(([h, items], i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.45, w: 3.85, h: 2.75, rectRadius: 0.12, fill: { color: "23252B" }, line: { color: "23252B" } });
    txt(s, h, { x: x + 0.3, y: 1.65, w: 3.3, h: 0.4, fontSize: 20, bold: true, color: C.accent5 });
    bullets(s, items, { x: x + 0.3, y: 2.25, w: 3.3, h: 1.8, fontSize: 16, color: C.background1, paraSpaceAfter: 10 });
  });
  const refs = [
    "[1] KT Press, Kigali central sewer system on hold, 2026.",
    "[2] The New Times, Major water projects to double supply by 2029, 2026.",
    "[3] Rumanzi & Nteziriza, Automated shut-off to reduce water loss in Rwanda, J. Fin. Mgmt. Sci., 2026.",
    "[4] JICA, NRW control in Kigali city water network: completion report, 2022.",
    "[5] WASAC Remera Branch, leak repair records and rationing schedules (unpublished), 2026.",
    "[6] Vrachimis et al., LeakDB benchmark dataset, WDSA/CCWI, 2018.",
    "[7] Vrachimis et al., Battle of the leakage detection and isolation methods, J. Water Resour. Plan. Manag., 2022.",
    "[8] Romero-Ben et al., Leak detection and localization in WDNs: review, Annu. Rev. Control, 2023.",
    "[9] Aghashahi, Sela & Banks, Leak detection benchmarking dataset, Data in Brief, 2023.",
    "[10] U.S. EPA, EPANET, 2026.",
    "[11] Klise et al., WNTR software framework, Environ. Model. Softw., 2017.",
    "[12] L. Breiman, Random forests, Machine Learning, 2001.",
    "[13] Pedregosa et al., Scikit-learn, JMLR, 2011.",
    "[14] JICA, Preparatory survey on water supply in North-Central Kigali, Final Report, Oct. 2022.",
  ];
  txt(s, "References (IEEE)", { x: 0.6, y: 4.45, w: 6, h: 0.3, fontSize: 12, bold: true, color: C.accent6 });
  [refs.slice(0, 7), refs.slice(7)].forEach((col, i) =>
    s.addText(col.map((r, j) => ({ text: r, options: { breakLine: j < col.length - 1 } })), { isTextBox: true, x: 0.6 + i * 6.15, y: 4.8, w: 5.95, h: 2.4, margin: 0, fontSize: 10, color: C.accent6, valign: "top", paraSpaceAfter: 2 })
  );
  s.addNotes("To sum up: with the meters WASAC already has, a Random Forest finds bursts with far fewer false alarms than a simple alarm and names the right zone nine times in ten. Rationing is the main limit, because a dry pipe gives no signal. We recommend running alerts on the zone inlet meters with the schedule as an input, and the next step is a pilot on WASAC's live data. Thank you; we welcome your questions. (about 40 s)");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
