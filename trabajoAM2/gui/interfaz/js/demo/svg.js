// Dos graficas en SVG para las laminas: error frente a coste (log-log) y el
// reparto de casos en procesos (Gantt). Solo dibujan los numeros que reciben.

const NS = "http://www.w3.org/2000/svg";

function el(tag, attrs = {}, texto = null) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (texto !== null) e.textContent = texto;
  return e;
}

const pot10 = (e) => `10${String(e).replace("-", "⁻").replace(/\d/g, (d) => "⁰¹²³⁴⁵⁶⁷⁸⁹"[d])}`;

/** Error frente a evaluaciones, ejes logaritmicos.
 *  series: [{ nombre, color, puntos: [[x, y], ...] }]; banda: y por debajo de la cual no se resuelve. */
export function graficaLogLog({ series, banda, ancho = 640, alto = 380, xEtiqueta, yEtiqueta }) {
  const m = { izq: 62, der: 16, arr: 12, aba: 44 };
  if (!(banda > 0)) banda = null;
  const xs = series.flatMap((s) => s.puntos.map((p) => p[0])), ys = series.flatMap((s) => s.puntos.map((p) => p[1]));
  const x0 = Math.floor(Math.log10(Math.min(...xs)) * 4) / 4, x1 = Math.ceil(Math.log10(Math.max(...xs)) * 4) / 4;
  const y0 = Math.floor(Math.log10(Math.min(...ys, banda ?? Infinity))), y1 = Math.ceil(Math.log10(Math.max(...ys)));
  const W = ancho - m.izq - m.der, H = alto - m.arr - m.aba;
  const X = (x) => m.izq + ((Math.log10(x) - x0) / (x1 - x0)) * W;
  const Y = (y) => m.arr + (1 - (Math.log10(y) - y0) / (y1 - y0)) * H;
  const svg = el("svg", { width: ancho, height: alto, viewBox: `0 0 ${ancho} ${alto}` });

  if (banda) {
    svg.append(el("rect", { class: "svg-banda", x: m.izq, y: Y(banda), width: W, height: m.arr + H - Y(banda) }));
    svg.append(el("text", { class: "svg-txt", x: m.izq + W - 6, y: m.arr + H - 6, "text-anchor": "end" }, "sin resolución"));
  }
  for (let e = y0; e <= y1; e++) {
    svg.append(el("line", { class: "svg-rejilla", x1: m.izq, x2: m.izq + W, y1: Y(10 ** e), y2: Y(10 ** e) }));
    svg.append(el("text", { class: "svg-txt mono", x: m.izq - 8, y: Y(10 ** e) + 4, "text-anchor": "end" }, pot10(e)));
  }
  for (let e = Math.ceil(x0); e <= Math.floor(x1); e++) {
    for (const f of [1, 2, 5]) {
      const v = f * 10 ** e;
      if (Math.log10(v) < x0 || Math.log10(v) > x1) continue;
      svg.append(el("line", { class: "svg-rejilla", x1: X(v), x2: X(v), y1: m.arr, y2: m.arr + H }));
      svg.append(el("text", { class: "svg-txt mono", x: X(v), y: m.arr + H + 16, "text-anchor": "middle" },
        v >= 1e6 ? `${v / 1e6} M` : `${v / 1e3} k`));
    }
  }
  svg.append(el("line", { class: "svg-eje", x1: m.izq, x2: m.izq + W, y1: m.arr + H, y2: m.arr + H }));
  svg.append(el("line", { class: "svg-eje", x1: m.izq, x2: m.izq, y1: m.arr, y2: m.arr + H }));
  svg.append(el("text", { class: "svg-txt", x: m.izq + W / 2, y: alto - 6, "text-anchor": "middle" }, xEtiqueta));
  svg.append(el("text", { class: "svg-txt", x: 14, y: m.arr + H / 2, "text-anchor": "middle",
    transform: `rotate(-90 14 ${m.arr + H / 2})` }, yEtiqueta));

  for (const s of series) {
    const d = s.puntos.map((p, i) => `${i ? "L" : "M"}${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join("");
    svg.append(el("path", { d, fill: "none", stroke: s.color, "stroke-width": 2 }));
    for (const p of s.puntos) svg.append(el("circle", { cx: X(p[0]), cy: Y(p[1]), r: 3.5, fill: s.color }));
  }
  return svg;
}

/** Reparto de casos en procesos. paneles: [{ titulo, barras: [{ carril, a, b, etiqueta, corriendo }], fin }]
 *  tmax: segundos del eje (el mismo para todos los paneles). */
export function graficaReparto({ paneles, tmax, ancho = 720 }) {
  const m = { izq: 78, der: 56 }, altoCarril = 26, sep = 34, arrPanel = 20;
  const alto = paneles.reduce((s, p) => s + arrPanel + altoCarril * Math.max(1, carriles(p)) + sep, 18);
  const W = ancho - m.izq - m.der, X = (t) => m.izq + (t / tmax) * W;
  const svg = el("svg", { width: ancho, height: alto, viewBox: `0 0 ${ancho} ${alto}` });
  const colores = ["#3d8bff", "#46d9e6", "#3ddc97", "#ffb547", "#ff8a3d", "#b48cff", "#ff6fa8", "#8592a8"];
  let y = 4;
  for (const p of paneles) {
    svg.append(el("text", { class: "svg-txt", x: m.izq, y: y + 13 }, p.titulo));
    y += arrPanel;
    const n = Math.max(1, carriles(p));
    for (let k = 0; k < n; k++) {
      svg.append(el("rect", { class: "svg-carril", x: m.izq, y: y + k * altoCarril + 2, width: W, height: altoCarril - 4, rx: 3 }));
      svg.append(el("text", { class: "svg-txt", x: m.izq - 8, y: y + k * altoCarril + altoCarril / 2 + 4, "text-anchor": "end" }, `proceso ${k + 1}`));
    }
    for (const b of p.barras) {
      const yy = y + b.carril * altoCarril + 3;
      svg.append(el("rect", { x: X(b.a), y: yy, width: Math.max(1, X(b.b) - X(b.a) - 1), height: altoCarril - 6, rx: 3,
        fill: colores[b.color % colores.length], opacity: b.corriendo ? 0.45 : 0.9 }));
      if (X(b.b) - X(b.a) > 34) {
        svg.append(el("text", { class: "svg-txt", x: (X(b.a) + X(b.b)) / 2, y: yy + altoCarril / 2 + 1, "text-anchor": "middle",
          fill: "#04080f", style: "fill:#04080f;font-size:10px" }, b.etiqueta));
      }
    }
    if (p.fin) {
      svg.append(el("line", { x1: X(p.fin), x2: X(p.fin), y1: y, y2: y + n * altoCarril, stroke: "#e4e9f3", "stroke-dasharray": "3 3" }));
      svg.append(el("text", { class: "svg-txt mono", x: X(p.fin) + 6, y: y + (n * altoCarril) / 2 + 4, style: "fill:#e4e9f3" },
        `${p.fin.toFixed(1)} s`));
    }
    y += n * altoCarril + sep;
  }
  return svg;
}

function carriles(p) {
  return p.barras.length ? Math.max(...p.barras.map((b) => b.carril)) + 1 : p.procesos ?? 1;
}

/** Asigna cada caso al primer proceso libre (como integradores/estudios/serie_paralelo_procesos.py). */
export function asignarCarriles(casos) {
  const libres = [];
  return [...casos].sort((u, v) => u.a - v.a).map((c) => {
    let k = libres.findIndex((fin) => fin <= c.a + 0.05);
    if (k < 0) { k = libres.length; libres.push(c.b); } else libres[k] = c.b;
    return { ...c, carril: k };
  });
}
