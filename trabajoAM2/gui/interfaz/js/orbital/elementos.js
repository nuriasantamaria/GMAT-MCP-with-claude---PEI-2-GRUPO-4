// Configuracion orbital: relaciones exactas entre elementos y altitudes.
// Las altitudes de perigeo y apogeo se miden sobre el radio ecuatorial R
// (esfera), no sobre el elipsoide: rp = R + hp, ra = R + ha.
// Esto solo sirve para escribir la entrada del caso; la fisica la hace GMAT.

/** De altitudes (km) a semieje (km) y excentricidad. */
export function desdeAltitudes(hp, ha, R) {
  const rp = R + hp, ra = R + ha;
  if (!(hp > 0)) throw new Error("La altitud de perigeo tiene que ser positiva");
  if (!(ra >= rp)) throw new Error("El apogeo tiene que estar por encima del perigeo");
  return { sma: (rp + ra) / 2, ecc: (ra - rp) / (ra + rp) };
}

/** De semieje y excentricidad a altitudes (km). */
export function aAltitudes(sma, ecc, R) {
  return { hp: sma * (1 - ecc) - R, ha: sma * (1 + ecc) - R };
}

/** Periodo kepleriano (s), solo como referencia. */
export function periodoKepler(sma, mu) {
  return 2 * Math.PI * Math.sqrt((sma ** 3) / mu);
}

/** Comprueba una entrada de orbita; devuelve la lista de problemas. */
export function validar(o, R) {
  const p = [];
  if (!(o.sma > R)) p.push("El semieje tiene que ser mayor que el radio de la Tierra");
  if (!(o.ecc >= 0 && o.ecc < 1)) p.push("La excentricidad tiene que estar en [0, 1)");
  if (!(o.inc >= 0 && o.inc <= 180)) p.push("La inclinacion tiene que estar en [0, 180] grados");
  if (o.sma * (1 - o.ecc) <= R) p.push("El perigeo queda por debajo de la superficie");
  if (!(o.dias > 0)) p.push("La duracion tiene que ser positiva");
  return p;
}

/** Tipo de orbita por sus elementos (etiqueta para el panel). */
export function tipoOrbita(o, mu) {
  const T = periodoKepler(o.sma, mu) / 3600;
  if (o.ecc > 0.5 && Math.abs(T - 11.967) < 0.6 && Math.abs(o.inc - 63.4) < 3) return "Molniya · HEO 12 h";
  if (o.ecc > 0.5 && Math.abs(T - 23.93) < 1.5) return "Tundra / HEO 24 h";
  if (o.ecc > 0.25) return `HEO · ${T.toFixed(1)} h`;
  const h = o.sma - 6378.1363;
  if (h < 2000) return "LEO";
  if (Math.abs(T - 23.93) < 0.5) return o.inc < 1 ? "GEO" : "GSO";
  return "MEO";
}
