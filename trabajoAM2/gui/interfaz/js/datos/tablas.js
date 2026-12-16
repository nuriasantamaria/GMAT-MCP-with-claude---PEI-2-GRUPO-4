// Lectores de las tablas que dejan los estudios: resumen.csv (pandas, sin
// comillas) y tabla.md (tabla Markdown). Sin calculos.

/** CSV de pandas -> { columnas: [...], filas: [{col: valor}] } (numeros como Number). */
export function leerCsv(texto) {
  const lineas = texto.split(/\r?\n/).filter((l) => l.trim());
  if (!lineas.length) return { columnas: [], filas: [] };
  const columnas = lineas[0].split(",");
  const filas = lineas.slice(1).map((l) => {
    const v = l.split(",");
    const fila = {};
    columnas.forEach((c, i) => {
      const x = v[i] ?? "";
      fila[c] = x !== "" && Number.isFinite(Number(x)) ? Number(x) : x;
    });
    return fila;
  });
  return { columnas, filas };
}

/** Markdown con tablas -> bloques { tipo: 'texto'|'tabla', ... }. */
export function leerMarkdown(texto) {
  const bloques = [];
  let tabla = null;
  for (const l of texto.split(/\r?\n/)) {
    if (/^\s*\|/.test(l)) {
      const celdas = l.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      if (celdas.every((c) => /^:?-+:?$/.test(c))) continue;          // separador
      if (!tabla) { tabla = { tipo: "tabla", cabecera: celdas, filas: [] }; bloques.push(tabla); }
      else tabla.filas.push(celdas);
    } else {
      tabla = null;
      if (l.trim()) bloques.push({ tipo: l.startsWith("#") ? "titulo" : "texto", texto: l.replace(/^#+\s*/, "") });
    }
  }
  return bloques;
}
