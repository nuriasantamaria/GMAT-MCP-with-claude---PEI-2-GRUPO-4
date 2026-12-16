// Trayectoria 3D alrededor de la Tierra, construida con las filas de GMAT:
// curva completa (tenue) y recorrido hasta el instante actual (intenso), los
// nodos de GMAT (cada paso del integrador), una marca cada hora (se ve cuanto
// tiempo pasa cerca del apogeo), perigeos y apogeos, el satelite y su
// velocidad. En ECI se dibuja rI; en ECEF, rF (que ya no es una elipse).

import * as THREE from "three";
import { arrayAEscena, aEscena, ESCALA } from "../marcos/marcos.js";

const AZUL = 0x3d8bff, AZUL_TENUE = 0x2a4f8f;

function linea(pos, material) {
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  const l = new THREE.Line(g, material);
  l.frustumCulled = false;
  return l;
}

let disco = null;
function texturaDisco() {
  if (disco) return disco;
  const c = document.createElement("canvas"); c.width = c.height = 32;
  const x = c.getContext("2d");
  const g = x.createRadialGradient(16, 16, 0, 16, 16, 16);
  g.addColorStop(0, "rgba(255,255,255,1)"); g.addColorStop(0.55, "rgba(255,255,255,1)"); g.addColorStop(1, "rgba(255,255,255,0)");
  x.fillStyle = g; x.beginPath(); x.arc(16, 16, 16, 0, 2 * Math.PI); x.fill();
  disco = new THREE.CanvasTexture(c);
  return disco;
}

function puntos(pos, color, tam) {
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  const p = new THREE.Points(g, new THREE.PointsMaterial({ color, size: tam, map: texturaDisco(), sizeAttenuation: false,
    transparent: true, opacity: 0.95, depthWrite: false, alphaTest: 0.05 }));
  p.frustumCulled = false;
  return p;
}

function etiquetaSprite(texto, color) {
  const c = document.createElement("canvas"); c.width = 64; c.height = 64;
  const x = c.getContext("2d");
  x.strokeStyle = color; x.lineWidth = 3; x.beginPath(); x.arc(32, 32, 20, 0, 2 * Math.PI); x.stroke();
  x.fillStyle = color; x.font = "600 24px Segoe UI, sans-serif"; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(texto, 32, 33);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, depthTest: false, transparent: true, sizeAttenuation: false }));
  s.scale.set(0.032, 0.032, 1);
  return s;
}

function modeloSatelite() {
  const g = new THREE.Group();
  const cuerpo = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1.4), new THREE.MeshStandardMaterial({ color: 0xd9dde6, metalness: 0.6, roughness: 0.35 }));
  const matPanel = new THREE.MeshStandardMaterial({ color: 0x1b3d8f, metalness: 0.4, roughness: 0.3, emissive: 0x0a1a40 });
  const panelA = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.06, 1.0), matPanel);
  const panelB = panelA.clone();
  panelA.position.x = 2.2; panelB.position.x = -2.2;
  const brillo = new THREE.Sprite(new THREE.SpriteMaterial({ color: 0x9cc4ff, map: texturaDisco(), transparent: true, opacity: 0.4, depthWrite: false }));
  brillo.scale.set(5, 5, 1);
  g.add(cuerpo, panelA, panelB, brillo);
  return g;
}

export class Orbita {
  constructor(scene) {
    this.grupo = new THREE.Group();
    scene.add(this.grupo);
    this.matCompleta = new THREE.LineBasicMaterial({ color: AZUL_TENUE, transparent: true, opacity: 0.55 });
    this.matRecorrido = new THREE.LineBasicMaterial({ color: AZUL });
    this.satelite = modeloSatelite();
    this.flecha = new THREE.ArrowHelper(new THREE.Vector3(1, 0, 0), new THREE.Vector3(), 1, 0xffffff, 0.35, 0.18);
    this.flecha.line.material.transparent = true; this.flecha.line.material.opacity = 0.7;
    this.nadir = linea(new Float32Array(6), new THREE.LineBasicMaterial({ color: 0x46d9e6, transparent: true, opacity: 0.35 }));
    scene.add(this.satelite, this.flecha, this.nadir);
    this.comparaciones = [];         // [{ linea, marcador, tray, color }]
    this.visible(false);
  }

  visible(v) {
    this.grupo.visible = v; this.satelite.visible = v; this.flecha.visible = v; this.nadir.visible = v;
  }

  /** muestras: Trayectoria.muestrear(); tray: Trayectoria; extremos: tray.extremos(). */
  construir(tray, muestras, extremos, marco) {
    this.grupo.clear();
    const clave = marco === "eci" ? "rI" : "rF";
    this.muestras = muestras;
    const pos = arrayAEscena(muestras[clave], muestras.n);
    this.completa = linea(pos, this.matCompleta);
    this.recorrido = linea(pos.slice(), this.matRecorrido);
    this.grupo.add(this.completa, this.recorrido);

    this.nodos = puntos(arrayAEscena(tray[clave], tray.n), 0xe8eefc, 3.5);          // filas de GMAT
    const horas = [];
    for (let t = 3600; t < tray.duracion; t += 3600) horas.push(...tray.estado(t)[clave]);
    this.horas = puntos(arrayAEscena(Float64Array.from(horas), horas.length / 3), 0x6fb0ff, 6.5);
    this.nodos.visible = tray.n <= 600;          // con paso pequeno los nodos taparian la curva
    this.grupo.add(this.nodos, this.horas);

    for (const ex of extremos) {
      const s = etiquetaSprite(ex.tipo === "perigeo" ? "P" : "A", ex.tipo === "perigeo" ? "#ff8a3d" : "#46d9e6");
      s.position.copy(aEscena(...ex[clave]));
      this.grupo.add(s);
    }
    for (const c of this.comparaciones) this.grupo.add(...c.objetos);
    this.visible(true);
  }

  /** Orbitas de otros casos (lineas discontinuas de color, cada una con su
   *  satelite). lista: [{ muestras, tray, color, nodos }]. */
  ponerComparaciones(lista, marco) {
    for (const c of this.comparaciones) this.grupo.remove(...c.objetos);
    this.comparaciones = lista.map(({ muestras, tray, color, nodos }) => {
      const l = linea(arrayAEscena(muestras[marco === "eci" ? "rI" : "rF"], muestras.n),
        new THREE.LineDashedMaterial({ color, dashSize: 0.8, gapSize: 0.45, transparent: true, opacity: 0.9 }));
      l.computeLineDistances();
      const marcador = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), new THREE.MeshBasicMaterial({ color }));
      const objetos = [l, marcador];
      // nodos: los pasos del integrador de esa orbita (comparar pasos de dos integradores)
      if (nodos) objetos.push(puntos(arrayAEscena(tray[marco === "eci" ? "rI" : "rF"], tray.n), color, 4.5));
      this.grupo.add(...objetos);
      return { linea: l, marcador, tray, objetos };
    });
  }

  /** Coloca el satelite en el estado e (de Trayectoria.estado). */
  actualizar(e, marco, camara) {
    if (!this.muestras) return;
    const r = marco === "eci" ? e.rI : e.rF, v = marco === "eci" ? e.vI : e.vF;
    const p = aEscena(...r);
    // recorrido hasta el instante actual
    const t = this.muestras.t;
    let lo = 0, hi = t.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (t[m] <= e.t) lo = m; else hi = m; }
    const attr = this.recorrido.geometry.attributes.position;
    attr.array.set(this.completa.geometry.attributes.position.array.subarray(0, 3 * (lo + 1)));
    attr.setXYZ(lo + 1, p.x, p.y, p.z);
    attr.needsUpdate = true;
    this.recorrido.geometry.setDrawRange(0, lo + 2);

    // satelite de tamano constante en pantalla, orientado con la velocidad
    const d = camara.position.distanceTo(p);
    const k = d * 0.0045;
    this.satelite.position.copy(p);
    this.satelite.scale.setScalar(k);
    const dirV = aEscena(...v).normalize();
    this.satelite.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), dirV);
    this.flecha.position.copy(p);
    this.flecha.setDirection(dirV);
    this.flecha.setLength(d * 0.06, d * 0.016, d * 0.008);
    // linea al punto subsatelite (proyeccion radial, mismo sistema)
    const sub = p.clone().normalize().multiplyScalar(e.r * ESCALA - e.altitud * ESCALA);
    const a = this.nadir.geometry.attributes.position;
    a.setXYZ(0, p.x, p.y, p.z); a.setXYZ(1, sub.x, sub.y, sub.z); a.needsUpdate = true;
    // satelites de las orbitas secundarias en el mismo instante
    for (const c of this.comparaciones) {
      const s = c.tray.estado(e.t), q = aEscena(...(marco === "eci" ? s.rI : s.rF));
      c.marcador.position.copy(q);
      c.marcador.scale.setScalar(camara.position.distanceTo(q) * 0.0042);
    }
  }
}
