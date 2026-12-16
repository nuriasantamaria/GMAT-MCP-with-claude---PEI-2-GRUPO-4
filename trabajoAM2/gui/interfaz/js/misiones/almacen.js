// Misiones editadas en la interfaz: se guardan en el navegador (localStorage),
// nunca en resultados/ ni en el proyecto. Una mision editada sustituye a la de
// fabrica con el mismo id; "Restaurar" la borra de aqui. Las copias propias
// (grupo "propia") solo existen aqui.

const CLAVE = "oi007.misiones.v1";

function leer() {
  try { return JSON.parse(localStorage.getItem(CLAVE)) ?? {}; } catch { return {}; }
}

function escribir(todo) {
  try { localStorage.setItem(CLAVE, JSON.stringify(todo)); } catch { /* modo privado: solo en memoria */ }
}

/** Lista final: las de fabrica (editadas si procede) y despues las propias. */
export function combinar(fabrica) {
  const guardadas = leer();
  const ids = new Set(fabrica.map((m) => m.id));
  return [
    ...fabrica.map((m) => (guardadas[m.id] ? { ...guardadas[m.id], editada: true } : m)),
    ...Object.values(guardadas).filter((m) => !ids.has(m.id)),
  ];
}

export function guardar(m) {
  const todo = leer();
  const { editada, ...limpia } = m;
  todo[m.id] = limpia;
  escribir(todo);
}

/** Restaura una de fabrica o borra una propia. */
export function quitar(id) {
  const todo = leer();
  delete todo[id];
  escribir(todo);
}

/** Copia editable de una mision, con id nuevo, en el grupo de las propias. */
export function duplicar(m) {
  const copia = structuredClone(m);
  delete copia.editada;
  copia.id = `propia-${Date.now().toString(36)}`;
  copia.codigo = "PROPIA";
  copia.titulo = `${m.titulo} (copia)`;
  copia.grupo = "propia";
  copia.inspiracion = `copia de ${m.titulo}`;
  guardar(copia);
  return copia;
}
