// Misiones de la interfaz, todas con el MISMO modelo de datos (lo editan
// misiones/editor.js y lo guarda misiones/almacen.js):
//
//   { id, codigo, titulo, grupo, inspiracion, objetivo,
//     sim:     { modelo, integrador, tolerancia, dias, paso_max },  // comun a sus orbitas
//     orbitas: [{ nombre, base, orbita: { sma, ecc, inc, raan, aop, ta } }],   // [0] = principal
//     analisis:{ tipo, ...parametros } }                             // misiones/analisis.js
//
// Cada orbita es un caso 'trayectoria' que calcula GMAT con nuestro GBS; las
// orbitas parten de las del catalogo (caso.json), cambiando elementos como hace
// `propagar`. No hay datos orbitales inventados: si falta un caso, la interfaz
// da la orden para lanzarlo.

// Colores de las orbitas: ranuras 1-4 de la paleta categorica validada (modo
// oscuro). La principal es el azul de la interfaz.
export const COLOR_PRINCIPAL = "#338ced";
export const COLORES_EXTRA = ["#e76624", "#00a888", "#d28e05"];

export const GRUPOS = {
  base: "PUNTO DE PARTIDA · MOLNIYA",
  espia: "CURIOSIDAD · PROPUESTAS INSPIRADAS EN MISIONES ESPÍA",
  propia: "MISIONES PROPIAS (copias editadas)",
};

/** Tipos de analisis y sus parametros editables (etiqueta, unidad, paso). */
export const TIPOS_ANALISIS = {
  pasos: { nombre: "Excentricidad y paso del integrador", parametros: [] },
  estacion: { nombre: "Visibilidad desde una estación", parametros: [["nombre", "Estación", "texto"], ["lat", "Latitud [°]", 0.0001], ["lon", "Longitud [°] (E +)", 0.0001], ["elevMin", "Elevación mínima [°]", 1]] },
  polar: { nombre: "Altas latitudes y casquete polar", parametros: [["latMin", "Latitud umbral [° N]", 1], ["latCasquete", "Borde del casquete [° N]", 1], ["elevMin", "Elevación mínima [°]", 1]] },
  region: { nombre: "Cobertura de una región", parametros: [["nombre", "Región", "texto"], ["lat0", "Latitud sur [°]", 1], ["lat1", "Latitud norte [°]", 1], ["lon0", "Longitud oeste [°] (E +)", 1], ["lon1", "Longitud este [°] (E +)", 1], ["paso", "Malla cada [°]", 1], ["elevMin", "Elevación mínima [°]", 1]] },
  inspeccion: { nombre: "Distancia entre dos satélites (órbitas 1 y 2)", parametros: [], orbitasMin: 2 },
};

const r6 = (x) => Number(x.toFixed(6));
const elementos = (o) => ({ sma: o.sma, ecc: o.ecc, inc: o.inc, raan: o.raan, aop: o.aop, ta: o.ta });
const GBS = { integrador: "GBS", tolerancia: 1e-11, paso_max: null };

/** Especificaciones de caso de una mision (una por orbita), como las usa casos.js. */
export function specs(m) {
  return m.orbitas.map((o) => ({ base: o.base, orbita: { ...o.orbita }, modelo: m.sim.modelo, integrador: m.sim.integrador,
    tolerancia: m.sim.tolerancia, dias: m.sim.dias, ...(m.sim.paso_max ? { paso_max: m.sim.paso_max } : {}) }));
}

/** Resumen de las orbitas y la simulacion, escrito a partir de los datos (no a mano). */
export function detalle(m) {
  const f = (x, d) => Number(x).toLocaleString("es-ES", { maximumFractionDigits: d });
  const orb = m.orbitas.map((o) => `${o.nombre}: a = ${f(o.orbita.sma, 3)} km, e = ${f(o.orbita.ecc, 4)}, i = ${f(o.orbita.inc, 4)}°, Ω = ${f(o.orbita.raan, 2)}°, ω = ${f(o.orbita.aop, 2)}°${o.orbita.ta ? `, ν = ${f(o.orbita.ta, 4)}°` : ""}`);
  const s = m.sim;
  return `${orb.join(" · ")}. ${s.modelo.replaceAll("_", " ")}, ${s.integrador} ${s.tolerancia.toExponential(0)}, ${f(s.dias, 2)} días${s.paso_max ? `, paso máx. ${s.paso_max} s` : ""}.`;
}

/** Misiones por defecto, construidas sobre las orbitas base que existen. */
export function predefinidas(base, disenoMadrid) {
  const mol = base.Molniya, sj = base.SJ31;
  if (!mol) return [];
  const M = elementos(mol);
  const lista = [
    {
      id: "clasica", codigo: "PUNTO DE PARTIDA", titulo: "Molniya clásica", grupo: "base", inspiracion: "órbita del catálogo",
      objetivo: "Por qué la Molniya es un buen caso para el GBS: perigeo bajo y rápido, apogeo alto y lento. El paso del integrador sigue a la excentricidad.",
      sim: { modelo: "J2", ...GBS, dias: 2 }, orbitas: [{ nombre: "Molniya", base: "Molniya", orbita: { ...M } }],
      analisis: { tipo: "pasos" },
    },
  ];
  if (disenoMadrid) lista.push({
    id: "madrid", codigo: "APLICACIÓN", titulo: "Observación regional · Madrid", grupo: "base", inspiracion: "aplicación del trabajo",
    objetivo: "Molniya con el semieje que calcula el targeter de GMAT (aplicación, paso 1) para que el apogeo no derive sobre el suelo, vista desde Madrid.",
    sim: { modelo: "completo", ...GBS, dias: 3 }, orbitas: [{ nombre: "Molniya Madrid", base: "Molniya", orbita: { ...M, sma: disenoMadrid.sma, raan: 270 } }],
    analisis: { tipo: "estacion", nombre: "Madrid", lat: 40.4168, lon: -3.7038, elevMin: 10 },
  });
  lista.push(
    {
      id: "polar", codigo: "MISIÓN 001", titulo: "POLAR WATCH", grupo: "espia", inspiracion: "Molniya soviética",
      objetivo: "Cuánto tiempo permanece el satélite sobre las altas latitudes y cómo varía su cobertura del casquete polar.",
      sim: { modelo: "J2", ...GBS, dias: 5 }, orbitas: [{ nombre: "Molniya", base: "Molniya", orbita: { ...M } }],
      analisis: { tipo: "polar", latMin: 50, latCasquete: 60, elevMin: 10 },
    },
    {
      id: "eagle", codigo: "MISIÓN 002", titulo: "EAGLE EYE", grupo: "espia", inspiracion: "sistema Oko",
      objetivo: "Observación de una gran región terrestre: fracción visible y ventanas de cobertura completa.",
      sim: { modelo: "J2_sol_luna", ...GBS, dias: 4 }, orbitas: [{ nombre: "Molniya RAAN 270°", base: "Molniya", orbita: { ...M, raan: 270 } }],
      analisis: { tipo: "region", nombre: "Europa", lat0: 36, lat1: 60, lon0: -10, lon1: 30, paso: 4, elevMin: 10 },
    },
    {
      id: "ghost", codigo: "MISIÓN 003", titulo: "GHOST ORBIT", grupo: "espia", inspiracion: "Shijian-21",
      objetivo: "Evolución natural de una órbita de inspección junto a un objeto ficticio, sin maniobras: cómo cambia la distancia entre ambos.",
      sim: { modelo: "J2", ...GBS, dias: 3, paso_max: 60 },
      orbitas: [{ nombre: "Objeto ficticio", base: "Molniya", orbita: { ...M } },
        { nombre: "Inspector", base: "Molniya", orbita: { ...M, sma: r6(M.sma + 0.2), ta: r6(M.ta + 0.01) } }],
      analisis: { tipo: "inspeccion" },
    },
  );
  if (sj) lista.push({
    id: "shadow", codigo: "MISIÓN 004", titulo: "BLACK SHADOW", grupo: "espia", inspiracion: "misión ficticia propia",
    objetivo: "Comparar cuatro órbitas elípticas y su capacidad de observación regional sobre Madrid.",
    sim: { modelo: "J2", ...GBS, dias: 2 },
    orbitas: [
      { nombre: "Molniya", base: "Molniya", orbita: { ...M, raan: 270 } },
      { nombre: "SJ31", base: "SJ31", orbita: { ...elementos(sj), raan: 270 } },
      { nombre: "Molniya ω = 0°", base: "Molniya", orbita: { ...M, raan: 270, aop: 0 } },
      { nombre: "Tipo Tundra", base: "Molniya", orbita: { ...M, raan: 270, sma: 42164.17, ecc: 0.27 } },
    ],
    analisis: { tipo: "estacion", nombre: "Madrid", lat: 40.4168, lon: -3.7038, elevMin: 10 },
  });
  return lista;
}
