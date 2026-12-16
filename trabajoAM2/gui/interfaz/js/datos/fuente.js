// Acceso a resultados/ (la estructura de siempre: resultados/<estudio>/<caso>/),
// servida por `python -m http.server` lanzado desde trabajoAM2. Solo lee.

import { leerReportFile, leerContadores, leerTiempoGmat } from "./reportfile.js";

export const RESULTADOS = new URL("../../../../resultados/", import.meta.url);   // trabajoAM2/resultados/
const MARCA_TRAYECTORIA = "_trayectoria_";     // Caso.nombre incluye la mision

async function texto(url) {
  const r = await fetch(url, { cache: "no-store" });
  if (!r.ok) throw new Error(`${r.status} ${url}`);
  return r.text();
}

async function textoOpcional(url) {
  try { return await texto(url); } catch { return null; }
}

/** Subcarpetas de una carpeta, a partir del listado HTML de http.server. */
async function subcarpetas(url) {
  const html = await texto(url);
  const doc = new DOMParser().parseFromString(html, "text/html");
  return [...doc.querySelectorAll("a[href]")]
    .map((a) => decodeURIComponent(a.getAttribute("href")))
    .filter((h) => h.endsWith("/") && !h.startsWith("..") && !h.startsWith("/"))
    .map((h) => h.slice(0, -1));
}

/** Comprueba que http.server esta sirviendo trabajoAM2. */
export async function comprobarServidor() {
  try { await subcarpetas(RESULTADOS); return true; } catch { return false; }
}

/** Casos con mision 'trayectoria' en cualquier estudio (mcp incluido). */
export async function listarCasos() {
  const casos = [];
  for (const estudio of await subcarpetas(RESULTADOS)) {
    let nombres;
    try { nombres = await subcarpetas(new URL(`${encodeURIComponent(estudio)}/`, RESULTADOS)); } catch { continue; }
    for (const nombre of nombres.filter((n) => n.includes(MARCA_TRAYECTORIA))) {
      casos.push({ estudio, nombre, url: new URL(`${encodeURIComponent(estudio)}/${encodeURIComponent(nombre)}/`, RESULTADOS) });
    }
  }
  const datos = await Promise.all(casos.map(async (c) => ({ ...c, ...(await leerEstado(c)) })));
  return datos.filter((c) => c.caso);
}

/** caso.json y estado. Estados: preparada (hay script, no hay salida),
 *  ejecutandose (GMAT esta escribiendo), completada, error. */
export async function leerEstado(c) {
  const [casoTxt, ejecTxt] = await Promise.all([textoOpcional(new URL("caso.json", c.url)),
    textoOpcional(new URL("ejecucion.json", c.url))]);
  if (!casoTxt) return { caso: null };
  const caso = JSON.parse(casoTxt);
  let estado = "preparada";
  let ejecucion = null;
  if (ejecTxt) {
    ejecucion = JSON.parse(ejecTxt);
    estado = ejecucion.estado === "ok" ? "completada" : "error";
  } else if (await textoOpcional(new URL("consola.txt", c.url)) !== null
             || await textoOpcional(new URL("trayectoria.txt", c.url)) !== null) {
    estado = "ejecutandose";
  }
  return { caso, ejecucion, estado };
}

/** Todo lo que hace falta para dibujar un caso. */
export async function leerCaso(c) {
  const [tray, consola] = await Promise.all([textoOpcional(new URL("trayectoria.txt", c.url)),
    textoOpcional(new URL("consola.txt", c.url))]);
  return {
    informe: tray ? leerReportFile(tray) : null,
    contadores: consola ? leerContadores(consola) : {},
    tiempoGmat: consola ? leerTiempoGmat(consola) : null,
  };
}

/** Ficheros de una carpeta (no subcarpetas), del listado de http.server. */
async function ficheros(url) {
  const html = await texto(url);
  const doc = new DOMParser().parseFromString(html, "text/html");
  return [...doc.querySelectorAll("a[href]")].map((a) => decodeURIComponent(a.getAttribute("href")))
    .filter((h) => !h.endsWith("/") && !h.startsWith("..") && !h.startsWith("/") && !h.startsWith("?"));
}

/** Estudios de resultados/: los que tienen resumen.csv, tabla.md o figuras/. */
export async function listarEstudios() {
  const out = [];
  for (const nombre of await subcarpetas(RESULTADOS)) {
    const url = new URL(`${encodeURIComponent(nombre)}/`, RESULTADOS);
    let lista, subs;
    try { [lista, subs] = await Promise.all([ficheros(url), subcarpetas(url)]); } catch { continue; }
    const figuras = subs.includes("figuras")
      ? (await ficheros(new URL("figuras/", url))).filter((f) => /\.(png|jpg|svg)$/i.test(f)).map((f) => new URL(`figuras/${encodeURIComponent(f)}`, url))
      : [];
    const resumen = lista.includes("resumen.csv"), tabla = lista.includes("tabla.md");
    if (resumen || tabla || figuras.length) out.push({ nombre, url, figuras, resumen, tabla });
  }
  return out;
}

export async function leerTextoEstudio(estudio, fichero) {
  return textoOpcional(new URL(fichero, estudio.url));
}

/** Semieje del paso 1 de la aplicacion (targeter de GMAT), si ya se ejecuto. */
export async function leerDisenoMadrid() {
  const t = await textoOpcional(new URL("scripts/a1_disenar_semieje/diseno.txt", RESULTADOS));
  if (!t) return null;
  const { columnas } = leerReportFile(t);
  return columnas.sma_sol ? { sma: columnas.sma_sol[0], deriva: columnas.deriva?.[0] } : null;
}

/** Texto de un fichero de resultados/ por su ruta relativa (o null). */
export async function leerResultado(ruta) {
  return textoOpcional(new URL(ruta, RESULTADOS));
}
