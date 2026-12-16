// Graficas pequenas en SVG para el analisis de mision: una serie frente al
// tiempo (cruz y tooltip al pasar el raton; clic = ir a ese instante) y barras
// horizontales con etiqueta directa. Marcas finas y ejes discretos.

const NS = "http://www.w3.org/2000/svg";
const el = (tag, attrs = {}, padre) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  padre?.appendChild(e);
  return e;
};

function marcasEje(min, max, n = 4) {
  const paso0 = (max - min) / n || 1, mag = 10 ** Math.floor(Math.log10(paso0));
  const paso = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((p) => p >= paso0);
  const out = [];
  for (let v = Math.ceil(min / paso) * paso; v <= max + 1e-9; v += paso) out.push(+v.toFixed(10));
  return out;
}

/** Serie frente al tiempo (dias). Devuelve { marcar(tDias) } para la linea del instante actual. */
export function lineas(contenedor, { x, y, etiqueta, umbral, formato = (v) => v.toFixed(2), min, max, alClic }) {
  contenedor.innerHTML = `<div class="g-titulo">${etiqueta}</div>`;
  const W = contenedor.clientWidth || 320, H = 150, m = { l: 40, r: 8, t: 8, b: 22 };
  const svg = el("svg", { width: W, height: H, class: "grafica" }, contenedor);
  const x0 = x[0], x1 = x[x.length - 1];
  let y0 = min ?? Math.min(...y), y1 = max ?? Math.max(...y);
  if (umbral != null) { y0 = Math.min(y0, umbral); y1 = Math.max(y1, umbral); }
  if (y1 === y0) y1 = y0 + 1;
  const pad = (y1 - y0) * 0.05; if (min == null) y0 -= pad; if (max == null) y1 += pad;
  const sx = (v) => m.l + ((v - x0) / (x1 - x0)) * (W - m.l - m.r);
  const sy = (v) => H - m.b - ((v - y0) / (y1 - y0)) * (H - m.t - m.b);
  for (const v of marcasEje(y0, y1)) {
    el("line", { x1: m.l, x2: W - m.r, y1: sy(v), y2: sy(v), class: "g-rejilla" }, svg);
    el("text", { x: m.l - 5, y: sy(v) + 3, class: "g-eje", "text-anchor": "end" }, svg).textContent = +v.toPrecision(4);
  }
  for (const v of marcasEje(x0, x1, 5)) el("text", { x: sx(v), y: H - 6, class: "g-eje", "text-anchor": "middle" }, svg).textContent = `${v} d`;
  if (umbral != null) el("line", { x1: m.l, x2: W - m.r, y1: sy(umbral), y2: sy(umbral), class: "g-umbral" }, svg);
  const paso = Math.max(1, Math.floor(x.length / (2 * W)));
  let d = "";
  for (let i = 0; i < x.length; i += paso) d += `${i ? "L" : "M"}${sx(x[i]).toFixed(1)},${sy(y[i]).toFixed(1)}`;
  el("path", { d, class: "g-linea" }, svg);
  const ahora = el("line", { y1: m.t, y2: H - m.b, class: "g-ahora" }, svg);
  const cruz = el("line", { y1: m.t, y2: H - m.b, class: "g-cruz", visibility: "hidden" }, svg);
  const punto = el("circle", { r: 4, class: "g-punto", visibility: "hidden" }, svg);
  const tip = document.createElement("div"); tip.className = "g-tip oculto"; contenedor.appendChild(tip);
  const zona = el("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent", style: "cursor:crosshair" }, svg);
  const indice = (ev) => {
    const r = svg.getBoundingClientRect();
    const xv = x0 + ((ev.clientX - r.left - m.l) / (W - m.l - m.r)) * (x1 - x0);
    let lo = 0, hi = x.length - 1;
    while (hi - lo > 1) { const k = (lo + hi) >> 1; if (x[k] <= xv) lo = k; else hi = k; }
    return Math.abs(x[hi] - xv) < Math.abs(x[lo] - xv) ? hi : lo;
  };
  zona.onmousemove = (ev) => {
    const i = indice(ev), px = sx(x[i]), py = sy(y[i]);
    for (const e of [cruz]) { e.setAttribute("x1", px); e.setAttribute("x2", px); e.setAttribute("visibility", "visible"); }
    punto.setAttribute("cx", px); punto.setAttribute("cy", py); punto.setAttribute("visibility", "visible");
    tip.textContent = `T+ ${x[i].toFixed(3)} d · ${formato(y[i])}`;
    tip.classList.remove("oculto");
    tip.style.left = `${Math.min(px + 8, W - 150)}px`; tip.style.top = `${Math.max(py - 30, 18)}px`;
  };
  zona.onmouseleave = () => { cruz.setAttribute("visibility", "hidden"); punto.setAttribute("visibility", "hidden"); tip.classList.add("oculto"); };
  zona.onclick = (ev) => alClic?.(x[indice(ev)]);
  return {
    marcar(t) { const px = sx(Math.min(Math.max(t, x0), x1)); ahora.setAttribute("x1", px); ahora.setAttribute("x2", px); },
  };
}

/** Barras horizontales: [{ nombre, valor, color, texto }], con nombre y valor escritos. */
export function barras(contenedor, items, etiqueta) {
  const maxV = Math.max(...items.map((i) => i.valor), 1e-9);
  contenedor.innerHTML = `<div class="g-titulo">${etiqueta}</div>` + items.map((i) => `
    <div class="g-barra"><span class="g-nombre"><i style="background:${i.color}"></i>${i.nombre}</span>
      <span class="g-pista"><span style="width:${(100 * i.valor) / maxV}%;background:${i.color}"></span></span>
      <span class="g-valor">${i.texto}</span></div>`).join("");
}

/** Varias series de puntos unidos (p. ej. trabajo-precision), con ejes
 *  logaritmicos opcionales. series: [{ nombre, color, puntos: [{ x, y, texto }] }].
 *  banda: { y, texto } dibuja una franja por debajo de y (zona no resoluble).
 *  Leyenda encima; tooltip al pasar por cada punto. */
export function curvas(contenedor, { series, etiqueta, ejeX, ejeY, logX = false, logY = false, banda, resaltar }) {
  contenedor.innerHTML = `<div class="g-titulo">${etiqueta}</div><div class="g-leyenda">${series.map((s) =>
    `<span><i style="background:${s.color}"></i>${s.nombre}</span>`).join("")}</div>`;
  const W = contenedor.clientWidth || 320, H = 210, m = { l: 46, r: 10, t: 8, b: 34 };
  const svg = el("svg", { width: W, height: H, class: "grafica" }, contenedor);
  const fx = logX ? Math.log10 : (v) => v, fy = logY ? Math.log10 : (v) => v;
  const todos = series.flatMap((s) => s.puntos);
  if (!todos.length) return;
  let x0 = Math.min(...todos.map((p) => fx(p.x))), x1 = Math.max(...todos.map((p) => fx(p.x)));
  let y0 = Math.min(...todos.map((p) => fy(p.y))), y1 = Math.max(...todos.map((p) => fy(p.y)));
  if (banda) y0 = Math.min(y0, fy(banda.y) - 0.3);
  const px = (x1 - x0) * 0.06 || 1, py = (y1 - y0) * 0.08 || 1;
  x0 -= px; x1 += px; y0 -= py; y1 += py;
  const sx = (v) => m.l + ((fx(v) - x0) / (x1 - x0)) * (W - m.l - m.r);
  const sy = (v) => H - m.b - ((fy(v) - y0) / (y1 - y0)) * (H - m.t - m.b);
  // Log: decadas; si hay menos de tres, tambien 2 y 5 de cada decada.
  const marcas = (a, b, log) => {
    if (!log) return marcasEje(a, b);
    const dec = [];
    for (let d = Math.floor(a); d <= Math.ceil(b); d++) for (const k of (b - a < 3 ? [1, 2, 5] : [1])) dec.push(k * 10 ** d);
    return dec.filter((v) => Math.log10(v) >= a && Math.log10(v) <= b);
  };
  const txt = (v, log) => (!log ? (+v.toPrecision(3)).toLocaleString("es-ES")
    : Math.abs(Math.log10(v) % 1) < 1e-9 && (v < 1e-2 || v >= 1e5) ? `1e${Math.round(Math.log10(v))}`.replace("-", "−") : (+v.toPrecision(2)).toLocaleString("es-ES"));
  for (const v of marcas(y0, y1, logY)) {
    el("line", { x1: m.l, x2: W - m.r, y1: sy(v), y2: sy(v), class: "g-rejilla" }, svg);
    el("text", { x: m.l - 5, y: sy(v) + 3, class: "g-eje", "text-anchor": "end" }, svg).textContent = txt(v, logY);
  }
  for (const v of marcas(x0, x1, logX)) el("text", { x: sx(v), y: H - m.b + 13, class: "g-eje", "text-anchor": "middle" }, svg).textContent = txt(v, logX);
  el("text", { x: (m.l + W - m.r) / 2, y: H - 4, class: "g-eje", "text-anchor": "middle" }, svg).textContent = ejeX;
  el("text", { x: 10, y: (m.t + H - m.b) / 2, class: "g-eje", "text-anchor": "middle", transform: `rotate(-90 10 ${(m.t + H - m.b) / 2})` }, svg).textContent = ejeY;
  if (banda) {
    const yb = Math.min(sy(banda.y), H - m.b);
    el("rect", { x: m.l, y: yb, width: W - m.l - m.r, height: H - m.b - yb, class: "g-banda" }, svg);
    el("text", { x: W - m.r - 4, y: H - m.b - 4, class: "g-eje", "text-anchor": "end" }, svg).textContent = banda.texto;
  }
  const tip = document.createElement("div"); tip.className = "g-tip oculto"; contenedor.appendChild(tip);
  for (const s of series) {
    const pts = [...s.puntos].sort((a, b) => a.x - b.x);
    el("path", { d: pts.map((p, i) => `${i ? "L" : "M"}${sx(p.x).toFixed(1)},${sy(p.y).toFixed(1)}`).join(""), class: "g-serie", stroke: s.color }, svg);
    for (const p of pts) {
      const r = resaltar?.(p) ? 5.5 : 4;
      el("circle", { cx: sx(p.x), cy: sy(p.y), r, fill: s.color, class: "g-marca" }, svg);
      const zona = el("circle", { cx: sx(p.x), cy: sy(p.y), r: 10, fill: "transparent" }, svg);
      zona.onmouseenter = () => {
        tip.innerHTML = `<b>${s.nombre}</b><br>${p.texto}`; tip.classList.remove("oculto");
        tip.style.left = `${Math.min(sx(p.x) + 10, W - 190)}px`; tip.style.top = `${Math.max(sy(p.y) - 20, 30)}px`;
      };
      zona.onmouseleave = () => tip.classList.add("oculto");
    }
  }
}

