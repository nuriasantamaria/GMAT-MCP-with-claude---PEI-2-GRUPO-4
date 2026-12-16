// Lector de ReportFile de GMAT (WriteHeaders = true). Es la misma regla que
// conexion_gmat/gbs_gmat/lectura.py (leer_reportfile y leer_contadores), en JavaScript porque
// el navegador no puede llamar a Python. Sin calculos: solo separa columnas.

const PALABRAS_GREGORIAN = 4;   // '01 Jan 2000 12:00:00.000'

function palabrasColumna(nombre) {
  return nombre.endsWith("Gregorian") ? PALABRAS_GREGORIAN : 1;
}

/** Columnas por su nombre: Float64Array si son numeros, si no array de texto.
 *  Las cabeceras repetidas (una por Report) se saltan. */
export function leerReportFile(texto) {
  const lineas = texto.split(/\r?\n/).filter((l) => l.trim()).map((l) => l.trim().split(/\s+/));
  if (!lineas.length) return { columnas: {}, filas: 0 };
  const cabecera = lineas[0];
  const firma = cabecera.join(" ");
  const filas = [];
  for (const l of lineas.slice(1)) {
    if (l.join(" ") === firma) continue;
    const valores = [];
    let i = 0;
    for (const nombre of cabecera) {
      const n = palabrasColumna(nombre);
      valores.push(l.slice(i, i + n).join(" "));
      i += n;
    }
    if (i !== l.length) {
      // Ultima fila a medio escribir (GMAT todavia esta escribiendo): se ignora.
      continue;
    }
    filas.push(valores);
  }
  const columnas = {};
  cabecera.forEach((nombre, c) => {
    const col = filas.map((f) => f[c]);
    const num = col.map(Number);
    columnas[nombre] = num.every((x) => Number.isFinite(x)) ? Float64Array.from(num) : col;
  });
  return { columnas, filas: filas.length };
}

const CAMPOS_SUMABLES = ["evals", "intentos", "aceptados", "rechazados", "t_integrador_s", "t_campo_s",
  "evals_trabajo_paralelo", "evals_camino_critico"];

/** Suma de las lineas CONTADOR_INTEGRADOR de la consola (como
 *  metricas.sumar_contadores): 'nd' deja el campo en NaN. */
export function leerContadores(consola) {
  const total = {};
  let tipo = null;
  for (const m of consola.matchAll(/^CONTADOR_INTEGRADOR (.*)$/gm)) {
    for (const [, k, v] of m[1].matchAll(/(\w+)=(\S+)/g)) {
      if (k === "tipo") tipo = v;
      if (!CAMPOS_SUMABLES.includes(k)) continue;
      const x = Number(v);
      total[k] = (total[k] ?? 0) + (Number.isFinite(x) ? x : NaN);
    }
  }
  return { tipo, ...total };
}

/** 'Total Run Time' que imprime GMAT, en segundos (o null). */
export function leerTiempoGmat(consola) {
  const m = consola.match(/Total Run Time:\s*([\d.]+)/);
  return m ? Number(m[1]) : null;
}
