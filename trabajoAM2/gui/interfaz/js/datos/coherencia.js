// Comprobaciones de coherencia sobre las filas de GMAT (se ven en Resultados):
//  1. |r| en EarthMJ2000Eq y en EarthFixed tiene que ser igual (mismo origen).
//  2. Girar rF el angulo theta = RA - longitud alrededor de Z tiene que dar rI,
//     salvo precesion, nutacion y movimiento del polo, que la vista desprecia:
//     esta diferencia es el error de colocar la Tierra en la vista inercial.
//  3. La curva dibujada pasa por los nodos de GMAT (Hermite): error 0 en ellos.
//  4. Error de la interpolacion en mitad de los pasos: solo si hay un caso igual
//     con paso maximo pequeno (referencia densa de GMAT).

export function comprobar(tray) {
  let dNorma = 0, dGiro = 0, dNodo = 0;
  for (let i = 0; i < tray.n; i++) {
    const rI = [0, 1, 2].map((k) => tray.rI[3 * i + k]), rF = [0, 1, 2].map((k) => tray.rF[3 * i + k]);
    dNorma = Math.max(dNorma, Math.abs(Math.hypot(...rI) - Math.hypot(...rF)));
    if (tray.theta) {
      const c = Math.cos(tray.theta[i]), s = Math.sin(tray.theta[i]);
      const g = [c * rF[0] - s * rF[1], s * rF[0] + c * rF[1], rF[2]];
      dGiro = Math.max(dGiro, Math.hypot(g[0] - rI[0], g[1] - rI[1], g[2] - rI[2]));
    }
    const e = tray.estado(tray.t[i]);
    if (i < tray.n - 1 && tray.t[i + 1] > tray.t[i]) dNodo = Math.max(dNodo, Math.hypot(e.rI[0] - rI[0], e.rI[1] - rI[1], e.rI[2] - rI[2]));
  }
  return { dNorma, dGiro, dNodo };
}

/** Error de la curva dibujada frente a una referencia densa de GMAT (otro caso
 *  con las mismas condiciones y paso maximo pequeno): en cada fila de la
 *  referencia, distancia entre la interpolacion y la posicion de GMAT. */
export function errorInterpolacion(tray, ref) {
  let max = 0, tMax = 0;
  for (let j = 0; j < ref.n; j++) {
    const t = ref.t[j];
    if (t > tray.duracion) break;
    const e = tray.estado(t);
    const d = Math.hypot(e.rI[0] - ref.rI[3 * j], e.rI[1] - ref.rI[3 * j + 1], e.rI[2] - ref.rI[3 * j + 2]);
    if (d > max) { max = d; tMax = t; }
  }
  return { max, tMax };
}
