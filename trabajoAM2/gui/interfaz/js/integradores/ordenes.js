// Orden de cada integrador, tal como esta implementado (plugin/src/integradores
// y docs/fundamento_teorico.tex):
//  - GBS: la fila k de la tabla de extrapolacion (k+1 Gragg con 2, 4, 6, ...
//    subpasos) es un metodo de orden 2k+2. Adaptativo: elige k en cada paso.
//    Con FixedRow = k la fila es siempre la misma (orden 2k+2 fijo).
//  - PrinceDormand78: avanza con orden 8 y estima el error con el 7
//    (par encajado 7(8), 13 etapas; cabecera de GMAT: "eighth order integrator
//    with seventh order error control").
//  - RungeKutta89 (Verner): orden 9 con estimador de orden 8 (16 etapas).
// El "mismo orden" que PD78 es el GBS con FixedRow = 3 (4 filas: orden 8).

export const ETAPAS = { PrinceDormand78Contado: 13, RungeKutta89Contado: 16 };

/** Coste en evaluaciones de F de un intento del GBS que llega a la fila k:
 *  sum_{j<=k} (2(j+1) + 1) = (k+1)(k+3)   (Gragg con n subpasos: n + 1 evals). */
export const costeFila = (k) => (k + 1) * (k + 3);

/** Fila equivalente a un coste medio por intento: invierte costeFila. */
export const filaDeCoste = (evalsPorIntento) => Math.sqrt(1 + evalsPorIntento) - 2;

/** Orden de un caso (caso.json + contadores de la consola de GMAT).
 *  { texto, orden, estimado }: estimado = true si sale de los contadores. */
export function orden(caso, contadores = {}) {
  const i = caso.integrador;
  if (i.tipo === "GBS") {
    if (i.fila_fija >= 0) return { texto: `${2 * i.fila_fija + 2} (fila fija k = ${i.fila_fija})`, orden: 2 * i.fila_fija + 2, estimado: false, fila: i.fila_fija };
    const e = contadores.evals / contadores.intentos;
    if (!Number.isFinite(e)) return { texto: "2k+2, k variable", orden: null, estimado: true };
    const k = filaDeCoste(e);
    return { texto: `2k+2 variable · k̄ ≈ ${k.toFixed(1)} → orden ≈ ${(2 * k + 2).toFixed(0)}`, orden: 2 * k + 2, estimado: true, fila: k };
  }
  if (i.tipo === "PrinceDormand78Contado") return { texto: "8 (estimador 7) · 13 etapas", orden: 8, estimado: false };
  if (i.tipo === "RungeKutta89Contado") return { texto: "9 (estimador 8) · 16 etapas", orden: 9, estimado: false };
  if (i.tipo === "RK4") return { texto: "4 · paso fijo", orden: 4, estimado: false };
  if (i.tipo === "Euler") return { texto: "1 · paso fijo", orden: 1, estimado: false };
  return { texto: "–", orden: null, estimado: false };
}

export const NOTA_ORDEN_GBS = "k̄: fila media equivalente, de evaluaciones de F por intento = (k+1)(k+3) (mezcla intentos aceptados y rechazados; es una estimación, la DLL no cuenta la fila de cada paso).";
