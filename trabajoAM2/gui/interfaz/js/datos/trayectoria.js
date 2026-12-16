// Trayectoria de un caso, construida SOLO con las filas que escribio GMAT
// (mision 'trayectoria': una fila por paso del integrador).
//
// Entre dos pasos del GBS (de 60 a 2700 s) la posicion se interpola con un
// polinomio de Hermite cubico que usa la posicion Y la velocidad de GMAT en
// los dos extremos: pasa exactamente por los nodos de GMAT y solo sirve para
// dibujar una curva continua. Las magnitudes del panel salen de los nodos.

const COL = {
  t: "Sat.ElapsedSecs", mjd: "Sat.UTCModJulian",
  rI: ["Sat.EarthMJ2000Eq.X", "Sat.EarthMJ2000Eq.Y", "Sat.EarthMJ2000Eq.Z"],
  vI: ["Sat.EarthMJ2000Eq.VX", "Sat.EarthMJ2000Eq.VY", "Sat.EarthMJ2000Eq.VZ"],
  rF: ["Sat.EarthFixed.X", "Sat.EarthFixed.Y", "Sat.EarthFixed.Z"],
  vF: ["Sat.EarthFixed.VX", "Sat.EarthFixed.VY", "Sat.EarthFixed.VZ"],
  sol: ["Sun.EarthMJ2000Eq.X", "Sun.EarthMJ2000Eq.Y", "Sun.EarthMJ2000Eq.Z"],
  lat: "Sat.Earth.Latitude", lon: "Sat.Earth.Longitude", alt: "Sat.Earth.Altitude",
  ra: "Sat.EarthMJ2000Eq.RA",
};
const GRAD = Math.PI / 180;

function intercalar(columnas, nombres) {
  const n = columnas[nombres[0]].length;
  const out = new Float64Array(3 * n);
  nombres.forEach((c, k) => { const col = columnas[c]; for (let i = 0; i < n; i++) out[3 * i + k] = col[i]; });
  return out;
}

/** Quita los saltos de 2*pi (como metricas.desenrollar_grados). */
function desenrollar(a) {
  const out = Float64Array.from(a);
  for (let i = 1; i < out.length; i++) {
    let d = out[i] - out[i - 1];
    d -= 2 * Math.PI * Math.round(d / (2 * Math.PI));
    out[i] = out[i - 1] + d;
  }
  return out;
}

/** Hermite cubico entre (p0, v0) y (p1, v1), separados h segundos; s en [0, 1]. */
function hermite(p, v, i, h, s, outP, outV) {
  const s2 = s * s, s3 = s2 * s;
  const h00 = 2 * s3 - 3 * s2 + 1, h10 = s3 - 2 * s2 + s, h01 = -2 * s3 + 3 * s2, h11 = s3 - s2;
  const d00 = (6 * s2 - 6 * s) / h, d10 = 3 * s2 - 4 * s + 1, d01 = (-6 * s2 + 6 * s) / h, d11 = 3 * s2 - 2 * s;
  for (let k = 0; k < 3; k++) {
    const p0 = p[3 * i + k], p1 = p[3 * i + 3 + k], v0 = v[3 * i + k], v1 = v[3 * i + 3 + k];
    outP[k] = h00 * p0 + h10 * h * v0 + h01 * p1 + h11 * h * v1;
    if (outV) outV[k] = d00 * p0 + d10 * v0 + d01 * p1 + d11 * v1;
  }
}

export class Trayectoria {
  /** informe: salida de leerReportFile; caso: caso.json. */
  constructor(informe, caso) {
    const c = informe.columnas;
    for (const k of [COL.t, ...COL.rI, ...COL.vI, ...COL.rF, ...COL.vF]) {
      if (!c[k]) throw new Error(`Falta la columna ${k} en trayectoria.txt`);
    }
    this.caso = caso;
    this.R = caso.constantes.radio;          // km (el de GMAT, en caso.json)
    this.mu = caso.constantes.mu;            // km^3/s^2
    this.t = c[COL.t];
    this.n = this.t.length;
    this.mjd = c[COL.mjd];
    this.rI = intercalar(c, COL.rI); this.vI = intercalar(c, COL.vI);
    this.rF = intercalar(c, COL.rF); this.vF = intercalar(c, COL.vF);
    this.sol = c[COL.sol[0]] ? intercalar(c, COL.sol) : null;
    this.lat = c[COL.lat]; this.lon = c[COL.lon]; this.alt = c[COL.alt];
    // Giro de la Tierra (de EarthFixed a EarthMJ2000Eq alrededor de Z): RA - longitud,
    // ambos de GMAT. Desprecia precesion, nutacion y movimiento del polo (visual).
    this.theta = c[COL.ra] ? desenrollar(Array.from(c[COL.ra], (ra, i) => (ra - c[COL.lon][i]) * GRAD)) : null;
    this.duracion = this.t[this.n - 1];
    this._p = new Float64Array(3); this._v = new Float64Array(3);
  }

  /** Segmento [t_i, t_i+1] que contiene t. */
  segmento(t) {
    let lo = 0, hi = this.n - 1;
    if (t <= this.t[0]) return 0;
    if (t >= this.t[hi]) return hi - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (this.t[m] <= t) lo = m; else hi = m; }
    return lo;
  }

  /** Estado en t (s desde la epoca): inercial y fijo a la Tierra, giro y Sol. */
  estado(t) {
    t = Math.min(Math.max(t, 0), this.duracion);
    const i = this.segmento(t);
    const h = this.t[i + 1] - this.t[i];
    const s = h > 0 ? (t - this.t[i]) / h : 0;
    const e = { t, i, rI: [0, 0, 0], vI: [0, 0, 0], rF: [0, 0, 0], vF: [0, 0, 0], theta: 0, sol: null };
    if (h > 0) {
      hermite(this.rI, this.vI, i, h, s, e.rI, e.vI);
      hermite(this.rF, this.vF, i, h, s, e.rF, e.vF);
    } else {
      for (let k = 0; k < 3; k++) { e.rI[k] = this.rI[3 * i + k]; e.vI[k] = this.vI[3 * i + k];
        e.rF[k] = this.rF[3 * i + k]; e.vF[k] = this.vF[3 * i + k]; }
    }
    if (this.theta) e.theta = this.theta[i] + s * (this.theta[i + 1] - this.theta[i]);
    if (this.sol) e.sol = [0, 1, 2].map((k) => this.sol[3 * i + k] + s * (this.sol[3 * i + 3 + k] - this.sol[3 * i + k]));
    e.r = Math.hypot(...e.rI);
    e.v = Math.hypot(...e.vI);
    e.altitud = e.r - this.R;                // sobre el radio ecuatorial (esfera)
    e.latGeoc = Math.asin(e.rF[2] / Math.hypot(...e.rF)) / GRAD;
    e.lon = Math.atan2(e.rF[1], e.rF[0]) / GRAD;
    e.nodoMasCercano = (s < 0.5 ? i : i + 1);
    return e;
  }

  /** Muestras densas (cada dt s como mucho, y siempre en los nodos de GMAT). */
  muestrear(dt = 60) {
    const tiempos = [];
    for (let i = 0; i < this.n - 1; i++) {
      const h = this.t[i + 1] - this.t[i];
      const k = Math.max(1, Math.ceil(h / dt));
      for (let j = 0; j < k; j++) tiempos.push(this.t[i] + (h * j) / k);
    }
    tiempos.push(this.duracion);
    const m = tiempos.length;
    const rI = new Float64Array(3 * m), rF = new Float64Array(3 * m);
    tiempos.forEach((t, j) => {
      const e = this.estado(t);
      rI.set(e.rI, 3 * j); rF.set(e.rF, 3 * j);
    });
    return { t: Float64Array.from(tiempos), rI, rF, n: m };
  }

  /** Perigeos y apogeos: donde r.v cambia de signo (curva de GMAT), refinados
   *  por biseccion. Su altura es |r| - R en ese instante. */
  extremos(dt = 30) {
    const rdot = (t) => { const e = this.estado(t); return (e.rI[0] * e.vI[0] + e.rI[1] * e.vI[1] + e.rI[2] * e.vI[2]) / e.r; };
    const out = [];
    const escala = 1e-7;                      // km/s: |rdot| menor = esta justo en el extremo
    let t0 = 0, f0 = rdot(0);
    if (Math.abs(f0) < escala) {              // empieza en un extremo (p. ej. TA = 0)
      const f1 = rdot(dt);
      out.push(this._extremo(0, f1 > 0 ? "perigeo" : "apogeo"));
      t0 = dt; f0 = f1;
    }
    for (let t1 = t0 + dt; t1 <= this.duracion; t1 += dt) {
      const f1 = rdot(t1);
      if (f0 !== 0 && Math.sign(f1) !== Math.sign(f0)) {
        let a = t1 - dt, b = t1, fa = f0;
        for (let k = 0; k < 40; k++) {
          const m = 0.5 * (a + b), fm = rdot(m);
          if (Math.sign(fm) === Math.sign(fa)) { a = m; fa = fm; } else b = m;
        }
        out.push(this._extremo(0.5 * (a + b), f0 < 0 ? "perigeo" : "apogeo"));
      }
      t0 = t1; f0 = f1;
    }
    return out;
  }

  _extremo(t, tipo) {
    const e = this.estado(t);
    return { tipo, t, rI: e.rI, rF: e.rF, r: e.r, altitud: e.altitud };
  }

  /** Pasos del integrador (s): los intervalos entre filas de GMAT. */
  pasos() {
    const h = [];
    for (let i = 0; i < this.n - 1; i++) h.push(this.t[i + 1] - this.t[i]);
    return { n: h.length, min: Math.min(...h), max: Math.max(...h) };
  }

  /** Fecha UTC de un instante (UTCModJulian de GMAT: MJD = UTCModJulian + 29999.5). */
  fechaUTC(t) {
    if (!this.mjd) return null;
    const i = this.segmento(t);
    const h = this.t[i + 1] - this.t[i];
    const mjdGmat = h > 0 ? this.mjd[i] + ((t - this.t[i]) / h) * (this.mjd[i + 1] - this.mjd[i]) : this.mjd[i];
    const ms = (mjdGmat + 29999.5 - 40587) * 86400000;      // MJD 40587 = 1970-01-01
    return new Date(ms);
  }
}
