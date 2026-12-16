// GBS frente a Runge-Kutta del mismo orden, en coste (evaluaciones de F),
// sobre la misma Molniya. Todo sale de casos 'trayectoria' de GMAT:
//   - coste: lineas CONTADOR_INTEGRADOR de la consola (la DLL cuenta);
//   - error: distancia entre la posicion final de cada caso y la de una
//     referencia (PrinceDormand78 a 1e-13 con paso maximo de 60 s), como E3.
//     Una segunda referencia (RungeKutta89, igual) da su incertidumbre.
// La interfaz solo resta las filas finales que escribio GMAT.

import { buscar } from "../misiones/casos.js";
import { leerCaso } from "../datos/fuente.js";
import { orden } from "./ordenes.js";

export const TOLERANCIAS = [1e-9, 1e-10, 1e-11, 1e-12, 1e-13];
export const TOL_TABLA = 1e-11;

/** Integradores comparados: el GBS adaptativo, el GBS con la fila fija del
 *  mismo orden que PD78 (k = 3: orden 8) y los dos RK encajados de GMAT. */
export const SERIES = [
  { id: "gbs", nombre: "GBS adaptativo", integrador: "GBS", color: "#338ced" },
  { id: "gbs_k3", nombre: "GBS fila fija k = 3 (orden 8)", integrador: "GBS", fila_fija: 3, color: "#e76624" },
  { id: "pd78", nombre: "PrinceDormand78", integrador: "PrinceDormand78Contado", color: "#00a888" },
  { id: "rk89", nombre: "RungeKutta89", integrador: "RungeKutta89Contado", color: "#d28e05" },
];

/** Configuracion editable desde la interfaz. */
export const POR_DEFECTO = { base: "Molniya", modelo: "J2", dias: 2 };

function spec(conf, base, extra) {
  return { base: conf.base, orbita: { ...base }, modelo: conf.modelo, dias: conf.dias, tolerancia: 1e-11, integrador: "GBS", ...extra };
}

/** Todas las especificaciones que hacen falta (series x tolerancias + 2 referencias). */
export function especificaciones(conf, base) {
  const out = [];
  for (const s of SERIES) for (const tol of TOLERANCIAS) {
    out.push({ serie: s, tol, spec: spec(conf, base, { integrador: s.integrador, tolerancia: tol, ...(s.fila_fija != null ? { fila_fija: s.fila_fija } : {}) }) });
  }
  const ref = spec(conf, base, { integrador: "PrinceDormand78Contado", tolerancia: 1e-13, paso_max: 60 });
  const ref2 = spec(conf, base, { integrador: "RungeKutta89Contado", tolerancia: 1e-13, paso_max: 60 });
  return { casos: out, ref, ref2 };
}

/** Ultima fila: tiempo, posicion y velocidad inerciales. */
function final(informe) {
  const c = informe.columnas, n = c["Sat.ElapsedSecs"].length - 1;
  const col = (k) => c[`Sat.EarthMJ2000Eq.${k}`][n];
  return { t: c["Sat.ElapsedSecs"][n], r: ["X", "Y", "Z"].map(col), v: ["VX", "VY", "VZ"].map(col) };
}

/** Distancia entre dos estados finales; si la parada difiere en un bit de
 *  tiempo (~1e-7 s), la referencia se lleva a esa epoca con r + v dt (como E3). */
function distancia(a, ref) {
  const dt = a.t - ref.t;
  return Math.hypot(...a.r.map((x, k) => x - (ref.r[k] + ref.v[k] * dt)));
}

/** Lee lo que haya y devuelve filas, faltantes y la incertidumbre de la referencia. */
export async function cargar(casos, conf, base) {
  const { casos: lista, ref, ref2 } = especificaciones(conf, base);
  const buscados = [...lista.map((x) => x.spec), ref, ref2].map((s) => ({ s, c: buscar(casos, s) }));
  const faltan = buscados.filter((x) => x.c?.estado !== "completada").map((x) => x.s);
  const cRef = buscar(casos, ref), cRef2 = buscar(casos, ref2);
  if (cRef?.estado !== "completada") return { filas: [], faltan, incertidumbre: null };
  const fRef = final((await leerCaso(cRef)).informe);
  const incertidumbre = cRef2?.estado === "completada" ? distancia(final((await leerCaso(cRef2)).informe), fRef) : null;
  const filas = [];
  for (const x of lista) {
    const c = buscar(casos, x.spec);
    if (c?.estado !== "completada") continue;
    const d = await leerCaso(c);
    const k = d.contadores;
    filas.push({ serie: x.serie, tol: x.tol, caso: c, evals: k.evals, intentos: k.intentos, aceptados: k.aceptados,
      rechazados: k.rechazados, camino: k.evals_camino_critico, pasos: d.informe.columnas["Sat.ElapsedSecs"].length - 1,
      error: distancia(final(d.informe), fRef), orden: orden(c.caso, k) });
  }
  return { filas, faltan, incertidumbre };
}
