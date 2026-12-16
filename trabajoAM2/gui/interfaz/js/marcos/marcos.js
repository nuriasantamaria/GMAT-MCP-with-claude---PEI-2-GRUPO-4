// Sistemas de referencia de la escena.
//
// GMAT da cada fila en dos sistemas: EarthMJ2000Eq (inercial, ECI) y EarthFixed
// (fijo a la Tierra, ECEF). Aqui NO se transforma entre ellos: se usa el que
// corresponda. Lo unico que se hace es pasar de ejes de GMAT a ejes de three.js
// (Y hacia arriba) y a unidades de escena (1 unidad = 1000 km):
//     three.x =  X,   three.y = Z,   three.z = -Y
// que es una rotacion (conserva la orientacion de los ejes). Con esta
// correspondencia una esfera de three.js sin girar, con la textura
// equirectangular, queda en ejes ECEF (longitud 0 en +X, 90E en +Y de GMAT).

import * as THREE from "three";

export const ESCALA = 1 / 1000;            // km -> unidades de escena
const GRAD = Math.PI / 180;

/** Vector de GMAT (km) a vector de escena. */
export function aEscena(x, y, z, out = new THREE.Vector3()) {
  return out.set(x * ESCALA, z * ESCALA, -y * ESCALA);
}

/** Array intercalado [x0 y0 z0 x1 ...] (km) a Float32Array de escena. */
export function arrayAEscena(a, n) {
  const out = new Float32Array(3 * n);
  for (let i = 0; i < n; i++) {
    out[3 * i] = a[3 * i] * ESCALA;
    out[3 * i + 1] = a[3 * i + 2] * ESCALA;
    out[3 * i + 2] = -a[3 * i + 1] * ESCALA;
  }
  return out;
}

/** Giro que lleva ECEF a ECI en la escena: rotacion theta alrededor del eje Z
 *  de GMAT (= eje y de la escena). theta = RA - longitud, de GMAT. */
export function giroTierra(theta) {
  return new THREE.Euler(0, theta, 0);
}

/** Punto de la superficie (esfera de radio R) en ECEF de escena, a partir de
 *  latitud y longitud geocentricas en grados. */
export function puntoSuperficie(latGrad, lonGrad, R, sobre = 0) {
  const la = latGrad * GRAD, lo = lonGrad * GRAD, r = R + sobre;
  return aEscena(r * Math.cos(la) * Math.cos(lo), r * Math.cos(la) * Math.sin(lo), r * Math.sin(la));
}

/** Proyeccion radial de un vector ECEF (km) sobre la esfera de radio R. */
export function aSuperficie(x, y, z, R, sobre = 0) {
  const k = (R + sobre) / Math.hypot(x, y, z);
  return aEscena(x * k, y * k, z * k);
}

/** Huella de visibilidad: puntos de la Tierra que ven el satelite por encima
 *  de una elevacion minima. Semiangulo central lambda = acos(R cos(e) / r) - e.
 *  Devuelve el circulo en ECEF de escena alrededor del punto subsatelite. */
export function huellaVisibilidad(rF, R, elevMinGrad, puntos = 128, sobre = 8) {
  const r = Math.hypot(...rF);
  const e = elevMinGrad * GRAD;
  const lambda = Math.acos(Math.min(1, (R * Math.cos(e)) / r)) - e;
  const u = new THREE.Vector3(rF[0], rF[1], rF[2]).normalize();
  const a = Math.abs(u.z) < 0.9 ? new THREE.Vector3(0, 0, 1) : new THREE.Vector3(1, 0, 0);
  const e1 = new THREE.Vector3().crossVectors(u, a).normalize();
  const e2 = new THREE.Vector3().crossVectors(u, e1);
  const out = [];
  for (let k = 0; k <= puntos; k++) {
    const phi = (2 * Math.PI * k) / puntos;
    const d = u.clone().multiplyScalar(Math.cos(lambda))
      .addScaledVector(e1, Math.sin(lambda) * Math.cos(phi))
      .addScaledVector(e2, Math.sin(lambda) * Math.sin(phi));
    out.push(aEscena(d.x * (R + sobre), d.y * (R + sobre), d.z * (R + sobre)));
  }
  return { puntos: out, lambdaGrad: lambda / GRAD };
}

/** Elevacion (grados) del satelite vista desde un punto de la superficie, todo
 *  en ECEF (km). Geometria sobre los estados de GMAT, con la Tierra esferica. */
export function elevacion(rSat, rObs) {
  const d = [rSat[0] - rObs[0], rSat[1] - rObs[1], rSat[2] - rObs[2]];
  const nd = Math.hypot(...d), no = Math.hypot(...rObs);
  const s = (d[0] * rObs[0] + d[1] * rObs[1] + d[2] * rObs[2]) / (nd * no);
  return Math.asin(s) / GRAD;
}

export function ecefDesdeLatLon(latGrad, lonGrad, R) {
  const la = latGrad * GRAD, lo = lonGrad * GRAD;
  return [R * Math.cos(la) * Math.cos(lo), R * Math.cos(la) * Math.sin(lo), R * Math.sin(la)];
}
