// Traza terrestre (ground track): las posiciones EarthFixed de GMAT,
// proyectadas radialmente sobre la superficie. Cuelga del grupo ECEF de la
// Tierra, asi que gira con ella en la vista inercial. Como se dibuja en 3D
// sobre la esfera, el cruce del meridiano de 180 grados no corta la linea.
// Se distingue de la orbita: cian, discontinua y pegada al suelo.

import * as THREE from "three";
import { aSuperficie, huellaVisibilidad } from "../marcos/marcos.js";

const CIAN = 0x46d9e6;
const SOBRE_SUELO = 12;          // km, para que la linea no se hunda en la esfera

export class Traza {
  constructor(tierra) {
    this.tierra = tierra;
    this.grupo = new THREE.Group();
    tierra.fija.add(this.grupo);
    this.subsat = new THREE.Mesh(new THREE.RingGeometry(0.06, 0.1, 24),
      new THREE.MeshBasicMaterial({ color: CIAN, side: THREE.DoubleSide, transparent: true, opacity: 0.95, depthWrite: false }));
    this.huella = new THREE.Line(new THREE.BufferGeometry().setFromPoints(new Array(129).fill(new THREE.Vector3())),
      new THREE.LineBasicMaterial({ color: CIAN, transparent: true, opacity: 0.5 }));
    this.huella.frustumCulled = false;
    tierra.fija.add(this.subsat, this.huella);
    this.verHuella(false);
  }

  construir(muestras) {
    this.grupo.clear();
    const R = this.tierra.R, n = muestras.n, rF = muestras.rF;
    this.t = muestras.t;
    const pos = new Float32Array(3 * n);
    for (let i = 0; i < n; i++) {
      const p = aSuperficie(rF[3 * i], rF[3 * i + 1], rF[3 * i + 2], R, SOBRE_SUELO);
      pos.set([p.x, p.y, p.z], 3 * i);
    }
    const mk = (opacidad) => {
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
      const l = new THREE.Line(g, new THREE.LineDashedMaterial({ color: CIAN, dashSize: 0.12, gapSize: 0.07, transparent: true, opacity: opacidad }));
      l.computeLineDistances();
      l.frustumCulled = false;
      return l;
    };
    this.completa = mk(0.28);
    this.recorrido = mk(0.95);
    this.grupo.add(this.completa, this.recorrido);
  }

  verHuella(v) { this.huella.visible = v; }

  /** e: estado actual; elevMin: elevacion minima de la huella (grados). */
  actualizar(e, elevMin = 10) {
    if (!this.t) return;
    let lo = 0, hi = this.t.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (this.t[m] <= e.t) lo = m; else hi = m; }
    this.recorrido.geometry.setDrawRange(0, lo + 1);
    const p = aSuperficie(...e.rF, this.tierra.R, SOBRE_SUELO + 2);
    this.subsat.position.copy(p);
    this.subsat.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), p.clone().normalize());
    if (this.huella.visible) {
      const h = huellaVisibilidad(e.rF, this.tierra.R, elevMin);
      const a = this.huella.geometry.attributes.position;
      h.puntos.forEach((q, k) => a.setXYZ(k, q.x, q.y, q.z));
      a.needsUpdate = true;
      this.lambda = h.lambdaGrad;
    }
  }
}
