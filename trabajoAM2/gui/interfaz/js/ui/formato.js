// Formato de numeros y tiempos para toda la interfaz (es-ES). Un solo sitio:
// el panel, los cajones, el diseñador, el editor y las tablas lo importan.

/** Numero con d decimales fijos; "–" si no hay valor. */
export const num = (x, d = 0) => (x == null || !Number.isFinite(x) ? "–"
  : Number(x).toLocaleString("es-ES", { maximumFractionDigits: d, minimumFractionDigits: d }));

/** Numero con hasta d decimales (sin ceros de relleno). */
export const corto = (x, d = 3) => Number(x).toLocaleString("es-ES", { maximumFractionDigits: d, minimumFractionDigits: 0 });

/** Notacion cientifica corta con el signo menos tipografico: 2,7e−6. */
export const cientifico = (x, d = 1) => (x == null || !Number.isFinite(x) ? "–"
  : x.toExponential(d).replace(".", ",").replace("e-", "e−").replace("e+", "e"));

/** Duracion en s como "d dd hh:mm:ss". */
export function duracion(s) {
  const d = Math.floor(s / 86400), r = s - 86400 * d;
  const hh = String(Math.floor(r / 3600)).padStart(2, "0"), mm = String(Math.floor((r % 3600) / 60)).padStart(2, "0"),
    ss = String(Math.floor(r % 60)).padStart(2, "0");
  return `${d} d ${hh}:${mm}:${ss}`;
}

/** Celda de una tabla de resultados (resumen.csv): enteros con separador,
 *  muy grandes o muy pequenos en cientifica, el resto con 4 cifras. */
export function celda(v, col) {
  if (typeof v !== "number") return v === "" ? "–" : String(v).replaceAll("_", " ");
  if (col === "accuracy") return v.toExponential(0);
  if (Number.isInteger(v) && Math.abs(v) < 1e7) return v.toLocaleString("es-ES");
  const a = Math.abs(v);
  if (a !== 0 && (a < 1e-3 || a >= 1e6)) return v.toExponential(2);
  return v.toLocaleString("es-ES", { maximumSignificantDigits: 4 });
}

/** Escapa texto para meterlo en HTML (nombres que escribe el usuario). */
export const html = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
