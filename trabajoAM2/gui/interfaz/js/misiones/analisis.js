// Analisis de las misiones. Solo geometria sobre los estados que calculo GMAT
// (Trayectoria.estado: nodos de GMAT + Hermite entre ellos), muestreados cada
// 60 s. Tierra esferica de radio R (el de caso.json): latitudes geocentricas y
// elevaciones geometricas. La visibilidad oficial de la aplicacion sigue siendo
// la del ContactLocator de GMAT.

import { elevacion, ecefDesdeLatLon } from "../marcos/marcos.js";
import { orden, NOTA_ORDEN_GBS } from "../integradores/ordenes.js";
import { COLOR_PRINCIPAL } from "./predefinidas.js";

const DT = 60;                       // s entre muestras
const GRAD = Math.PI / 180;
const DIA = 86400;

function muestras(tray, duracion = tray.duracion) {
  const out = [];
  for (let t = 0; t <= duracion + 1e-9; t += DT) out.push(tray.estado(t));
  return out;
}

const latGeoc = (rF) => Math.asin(rF[2] / Math.hypot(...rF)) / GRAD;

function malla(lat0, lat1, lon0, lon1, paso, R) {
  const p = [];
  for (let la = lat0; la <= lat1 + 1e-9; la += paso) for (let lo = lon0; lo <= lon1 + 1e-9; lo += paso) p.push(ecefDesdeLatLon(la, lo, R));
  return p;
}

/** Tramos seguidos en que cumple(i) es cierto: [{ini, fin, dur}] en s. */
function tramos(ms, cumple) {
  const out = [];
  let ini = null;
  ms.forEach((e, i) => {
    const si = cumple(i);
    if (si && ini === null) ini = e.t;
    if ((!si || i === ms.length - 1) && ini !== null) {
      const fin = si ? e.t : ms[i - 1].t;
      out.push({ ini, fin, dur: fin - ini });
      ini = null;
    }
  });
  return out;
}

/** Tiempo sobre latMin (N) y cobertura del casquete polar (>= latCasquete N). */
export function polar(tray, extremos, { latMin = 50, latCasquete = 60, elevMin = 10 } = {}) {
  const ms = muestras(tray);
  const lat = ms.map((e) => latGeoc(e.rF));
  const arriba = lat.filter((l) => l >= latMin).length;
  const perigeos = extremos.filter((x) => x.tipo === "perigeo").map((x) => x.t);
  const vueltas = [];
  for (let k = 0; k + 1 < perigeos.length; k++) {
    const n = ms.filter((e, i) => e.t >= perigeos[k] && e.t < perigeos[k + 1] && lat[i] >= latMin).length;
    vueltas.push((n * DT) / 3600);
  }
  const casquete = malla(latCasquete, 85, -180, 175, 5, tray.R).concat([ecefDesdeLatLon(90, 0, tray.R)]);
  const cob = ms.map((e) => casquete.filter((p) => elevacion(e.rF, p) >= elevMin).length / casquete.length);
  return {
    serie: { x: ms.map((e) => e.t / DIA), y: lat, etiqueta: "Latitud del punto subsatélite [°]", umbral: latMin, formato: (v) => `${v.toFixed(1)}°` },
    datos: [
      ["Tiempo por encima de " + latMin + "° N", `${((100 * arriba) / ms.length).toFixed(1)} %`],
      ["Horas por vuelta sobre " + latMin + "° N", vueltas.length ? `${Math.min(...vueltas).toFixed(2)}–${Math.max(...vueltas).toFixed(2)} h` : "–"],
      ["Vueltas completas", String(vueltas.length)],
      [`Cobertura media del casquete ≥ ${latCasquete}° N`, `${(100 * cob.reduce((a, b) => a + b, 0) / cob.length).toFixed(1)} %`],
      ["Tiempo con todo el casquete visible", `${((100 * cob.filter((c) => c === 1).length) / cob.length).toFixed(1)} %`],
    ],
    nota: `Latitud geocéntrica del punto subsatélite; casquete: malla de ${casquete.length} puntos cada 5° (${latCasquete}–85° N y el polo), elevación geométrica ≥ ${elevMin}°.`,
    zonas: [{ tipo: "paralelo", lat: latMin }, { tipo: "paralelo", lat: latCasquete }],
  };
}

const lonTxt = (l) => `${Math.abs(l)}° ${l < 0 ? "W" : "E"}`;

/** Fraccion visible de una region (caja lat/lon) y ventanas de cobertura completa. */
export function region(tray, { elevMin = 10, ...zona }) {
  const ms = muestras(tray);
  const puntos = malla(zona.lat0, zona.lat1, zona.lon0, zona.lon1, zona.paso, tray.R);
  const cob = ms.map((e) => puntos.filter((p) => elevacion(e.rF, p) >= elevMin).length / puntos.length);
  const completa = tramos(ms, (i) => cob[i] === 1);
  const dias = tray.duracion / DIA;
  const horas = (v) => v.reduce((a, w) => a + w.dur, 0) / 3600;
  return {
    serie: { x: ms.map((e) => e.t / DIA), y: cob.map((c) => 100 * c), etiqueta: `Región visible (${zona.nombre}) [%]`, umbral: 100, formato: (v) => `${v.toFixed(0)} %`, min: 0, max: 100 },
    datos: [
      ["Región completa visible", `${(horas(completa) / dias).toFixed(2)} h/día`],
      ["Al menos la mitad visible", `${(((100 * cob.filter((c) => c >= 0.5).length) / cob.length)).toFixed(1)} % del tiempo`],
      ["Ventanas de cobertura completa", String(completa.length)],
      ["Ventana más larga", completa.length ? `${(Math.max(...completa.map((w) => w.dur)) / 3600).toFixed(2)} h` : "–"],
    ],
    ventanas: completa,
    nota: `${zona.nombre}: ${zona.lat0}–${zona.lat1}° N, ${lonTxt(zona.lon0)}–${lonTxt(zona.lon1)}, malla de ${puntos.length} puntos cada ${zona.paso}°; elevación geométrica ≥ ${elevMin}°, muestras cada ${DT} s.`,
    zonas: [{ tipo: "caja", ...zona }],
  };
}

/** Distancia entre dos satelites (inspector y objeto), sin maniobras. */
export function inspeccion(objeto, inspector, extremosObjeto) {
  const dur = Math.min(objeto.duracion, inspector.duracion);
  const ms = muestras(objeto, dur);
  const d = ms.map((e) => { const q = inspector.estado(e.t).rI; return Math.hypot(q[0] - e.rI[0], q[1] - e.rI[1], q[2] - e.rI[2]); });
  const enExtremo = (tipo) => extremosObjeto.filter((x) => x.tipo === tipo && x.t <= dur).map((x) => {
    const q = inspector.estado(x.t).rI, p = objeto.estado(x.t).rI;
    return Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]);
  });
  const ap = enExtremo("apogeo"), pe = enExtremo("perigeo");
  const iMin = d.indexOf(Math.min(...d)), iMax = d.indexOf(Math.max(...d));
  const f = (v) => `${v.toFixed(2)} km`;
  return {
    serie: { x: ms.map((e) => e.t / DIA), y: d, etiqueta: "Distancia inspector–objeto [km]", formato: (v) => f(v), min: 0 },
    datos: [
      ["Distancia inicial", f(d[0])],
      ["Mínima", `${f(d[iMin])} (T+ ${(ms[iMin].t / DIA).toFixed(2)} d)`],
      ["Máxima", `${f(d[iMax])} (T+ ${(ms[iMax].t / DIA).toFixed(2)} d)`],
      ["En los apogeos", ap.length ? `${f(ap[0])} → ${f(ap[ap.length - 1])}` : "–"],
      ["En los perigeos", pe.length ? `${f(pe[0])} → ${f(pe[pe.length - 1])}` : "–"],
    ],
    nota: "Evolución natural, sin maniobras. La distancia oscila con la vuelta (pequeña en el apogeo, grande en el perigeo, donde todo va más deprisa) y crece si los periodos difieren. Con paso máximo de 60 s el error de interpolación es despreciable frente a distancias de kilómetros.",
  };
}

/** Visibilidad desde una estacion para una o varias orbitas (mismo intervalo). */
export function estacion(orbitas, { nombre = "Madrid", lat, lon, elevMin = 10 }) {
  const dur = Math.min(...orbitas.map((o) => o.tray.duracion));
  const filas = orbitas.map((o) => {
    const ms = muestras(o.tray, dur);
    const obs = ecefDesdeLatLon(lat, lon, o.tray.R);
    const el = ms.map((e) => elevacion(e.rF, obs));
    const v = tramos(ms, (i) => el[i] >= elevMin);
    const horas = v.reduce((a, w) => a + w.dur, 0) / 3600;
    return { nombre: o.nombre, color: o.color, horasDia: horas / (dur / DIA), elevMax: Math.max(...el), ventanas: v, ms, el,
      masLarga: v.length ? Math.max(...v.map((w) => w.dur)) / 3600 : 0 };
  });
  const tabla = { cabecera: ["Órbita", "h/día", "Elev. máx.", "Ventanas", "Más larga"],
    filas: filas.map((f) => [f.nombre, f.horasDia.toFixed(2), `${f.elevMax.toFixed(1)}°`, String(f.ventanas.length), `${f.masLarga.toFixed(2)} h`]) };
  const nota = `Elevación geométrica desde ${nombre} (${lat.toFixed(2)}°, ${lon.toFixed(2)}°) con Tierra esférica, muestras cada ${DT} s, ${(dur / DIA).toFixed(1)} días. La visibilidad oficial de la aplicación es la del ContactLocator de GMAT.`;
  const punto = [{ tipo: "punto", lat, lon, nombre }];
  if (filas.length === 1) {
    const f = filas[0];
    return {
      serie: { x: f.ms.map((e) => e.t / DIA), y: f.el, etiqueta: `Elevación del satélite vista desde ${nombre} [°]`, umbral: elevMin, formato: (v) => `${v.toFixed(1)}°`, min: -90, max: 90 },
      tabla, ventanas: f.ventanas, nota, zonas: punto, tituloVentanas: "Ventana de visibilidad",
    };
  }
  return {
    barras: filas.map((f) => ({ nombre: f.nombre, valor: f.horasDia, color: f.color, texto: `${f.horasDia.toFixed(2)} h/día` })),
    etiquetaBarras: `Horas al día con ${nombre} viendo el satélite (elevación ≥ ${elevMin}°)`,
    tabla, nota, zonas: punto,
  };
}

/** Por que la Molniya es un buen caso para el GBS: altitud y paso de cada
 *  nodo de GMAT frente al tiempo, extremos y coste (contadores de la DLL). */
export function pasos(tray, extremos, caso, contadores) {
  const h = [], x = [], altMedia = [];
  for (let i = 0; i < tray.n - 1; i++) {
    h.push(tray.t[i + 1] - tray.t[i]); x.push(tray.t[i] / DIA);
    altMedia.push(tray.estado(0.5 * (tray.t[i] + tray.t[i + 1])).altitud);
  }
  const per = extremos.filter((e) => e.tipo === "perigeo"), apo = extremos.filter((e) => e.tipo === "apogeo");
  const e = caso.orbita.ecc, a = caso.orbita.sma;
  const iMin = h.indexOf(Math.min(...h)), iMax = h.indexOf(Math.max(...h));
  const ms = muestras(tray);
  const fuera = ms.filter((s) => s.r > a).length / ms.length;
  const o = orden(caso, contadores);
  const f = (v, d = 0) => v.toLocaleString("es-ES", { maximumFractionDigits: d });
  return {
    serie: { x, y: h, etiqueta: "Paso del integrador en cada nodo de GMAT [s]", formato: (v) => `${f(v, 1)} s`, min: 0 },
    datos: [
      ["Excentricidad e", f(e, 4)],
      ["Altitud de perigeo / apogeo (GMAT)", per.length && apo.length ? `${f(Math.min(...per.map((p) => p.altitud)))} / ${f(Math.max(...apo.map((p) => p.altitud)))} km` : "–"],
      ["Velocidad en perigeo / apogeo (Kepler, (1+e)/(1−e))", `× ${f((1 + e) / (1 - e), 2)}`],
      ["Tiempo con r > a (mitad lejana)", `${f(100 * fuera, 1)} % de la vuelta`],
      ["Pasos aceptados / intentos", `${f(h.length)} / ${f(contadores.intentos ?? NaN)}`],
      ["Paso mínimo (altitud media del paso)", `${f(h[iMin], 1)} s (${f(altMedia[iMin])} km)`],
      ["Paso máximo (altitud media del paso)", `${f(h[iMax], 1)} s (${f(altMedia[iMax])} km)`],
      ["Evaluaciones de F", f(contadores.evals ?? NaN)],
      [`Orden (${caso.integrador.tipo})`, o.texto],
    ],
    nota: `El paso lo elige el integrador para cumplir la tolerancia: corto en el perigeo, donde el satélite va deprisa y el campo cambia rápido, y largo en el apogeo (tope: paso máximo de ${f(caso.integrador.paso_max)} s). ${o.estimado ? NOTA_ORDEN_GBS : ""}`,
  };
}

/** Analisis de una mision cargada. principal: { tray, extremos, caso, contadores };
 *  extras: [{ nombre, tray, color }] (orbitas 2..n de la mision). */
export function analizar(m, principal, extras) {
  const p = m.analisis ?? { tipo: "pasos" };
  switch (p.tipo) {
    case "pasos": return pasos(principal.tray, principal.extremos, principal.caso, principal.contadores);
    case "polar": return polar(principal.tray, principal.extremos, p);
    case "region": return region(principal.tray, p);
    case "inspeccion": return extras[0] ? inspeccion(principal.tray, extras[0].tray, principal.extremos) : null;
    case "estacion": return estacion([{ nombre: m.orbitas[0].nombre, tray: principal.tray, color: COLOR_PRINCIPAL }, ...extras], p);
    default: return null;
  }
}
