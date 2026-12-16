// Gestion de misiones: describe los casos que hay en resultados/, construye
// la orden para lanzar uno nuevo con la herramienta `propagar` del MCP (la
// misma ejecucion de siempre: gbs_gmat.estudio + ejecutor) y reconoce el caso
// en cuanto aparece su carpeta. No hay catalogo propio: las orbitas base salen
// de los caso.json que ya escribio el paquete.

const ELEMENTOS = ["sma", "ecc", "inc", "raan", "aop", "ta"];
const ARG_MCP = { sma: "sma_km", ecc: "ecc", inc: "inc_deg", raan: "raan_deg", aop: "aop_deg", ta: "ta_deg" };
const MODIFICADA = /_(sma|ecc|inc|raan|aop|ta)-?\d/;      // sufijo que pone propagar al cambiar elementos

// Nombres de MODELOS e INTEGRADORES de conexion_gmat/gbs_gmat/catalogo.py que acepta `propagar`.
export const MODELOS = ["dos_cuerpos", "J2", "J2_sol_luna", "completo"];
export const INTEGRADORES = ["GBS", "PrinceDormand78Contado", "RungeKutta89Contado", "BulirschStoerCorregido"];
export const TOLERANCIA_CATALOGO = 1e-11;

const casi = (a, b, tol) => Math.abs(a - b) <= tol * Math.max(1, Math.abs(b));
const relativo = (a, b) => Math.abs(a - b) <= 1e-6 * Math.abs(b);        // tolerancias: 1e-9 no es 1e-11

/** Texto corto de un caso.json: orbita · modelo · integrador · dias. */
export function describir(caso) {
  const tol = caso.integrador.accuracy.toExponential(0).replace("e-", "e−");
  const k = caso.integrador.fila_fija >= 0 ? ` k=${caso.integrador.fila_fija}` : "";
  return `${caso.orbita.nombre.replaceAll("_", " ")} · ${caso.fuerzas.nombre.replaceAll("_", " ")} · ${caso.integrador.tipo}${k} ${tol} · ${caso.dias} d`;
}

/** Orbitas del catalogo vistas en algun caso.json (sin elementos cambiados). */
export function orbitasBase(casos) {
  const base = {};
  for (const c of casos) {
    const o = c.caso.orbita;
    if (!MODIFICADA.test(o.nombre)) base[o.nombre] = o;
  }
  return base;
}

/** ¿El caso.json corresponde a esta especificacion? */
export function coincide(caso, spec) {
  if (caso.mision.nombre !== "trayectoria" || caso.fuerzas.nombre !== spec.modelo
      || caso.integrador.tipo !== spec.integrador || !relativo(caso.integrador.accuracy, spec.tolerancia)
      || !casi(caso.dias, spec.dias, 1e-9)) return false;
  if (spec.paso_max && !casi(caso.integrador.paso_max, spec.paso_max, 1e-9)) return false;
  if ((spec.fila_fija ?? -1) !== (caso.integrador.fila_fija ?? -1)) return false;
  return ELEMENTOS.every((k) => casi(caso.orbita[k], spec.orbita[k], 1e-7));
}

/** Sin paso_max en la especificacion vale solo el del catalogo: Caso.nombre
 *  lleva el sufijo _max<N> cuando el paso maximo no es el del catalogo. */
export function buscar(casos, spec) {
  return casos.find((c) => coincide(c.caso, spec) && (spec.paso_max || !/_max[\d.]+_/.test(c.nombre))) ?? null;
}

const py = (x) => (typeof x === "string" ? `'${x}'` : String(x));

/** Argumentos de propagar: solo los elementos que cambian respecto a la base. */
function argumentos(spec, base) {
  const a = { integrador: spec.integrador, orbita: spec.base, modelo: spec.modelo, mision: "trayectoria", dias: spec.dias };
  if (spec.tolerancia !== TOLERANCIA_CATALOGO) a.tolerancia = spec.tolerancia;
  if (spec.paso_max) a.paso_max_s = spec.paso_max;
  if (spec.fila_fija != null && spec.fila_fija >= 0) a.fila_fija = spec.fila_fija;
  for (const k of ELEMENTOS) {
    if (!base || !casi(base[k], spec.orbita[k], 1e-12)) a[ARG_MCP[k]] = spec.orbita[k];
  }
  return Object.entries(a).map(([k, v]) => `${k}=${py(v)}`).join(", ");
}

/** Ordenes para lanzar el caso: con el MCP desde Claude Code, o en PowerShell
 *  llamando a la misma funcion del servidor (desde trabajoAM2). */
export function ordenes(spec, base) {
  const args = argumentos(spec, base);
  return {
    mcp: `propagar(${args})`,
    powershell: `python -c "import sys; sys.path[:0]=['servidor_mcp','conexion_gmat']; import servidor_gmat as s; print(s.propagar(${args})['estado'])"`,
  };
}
