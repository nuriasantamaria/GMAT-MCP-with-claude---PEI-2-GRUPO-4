// Renderizador, camaras y controles. Sin datos orbitales.

import * as THREE from "three";
import { OrbitControls } from "three/addons/OrbitControls.js";

export class Escena {
  constructor(contenedor) {
    this.contenedor = contenedor;
    this.renderer = new THREE.WebGLRenderer({ antialias: true, logarithmicDepthBuffer: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.setClearColor(0x000000, 0);
    contenedor.appendChild(this.renderer.domElement);

    this.scene = new THREE.Scene();
    this.camara = new THREE.PerspectiveCamera(38, 1, 0.01, 20000);
    this.camara.position.set(70, 45, 95);
    this.controles = new OrbitControls(this.camara, this.renderer.domElement);
    this.controles.enableDamping = true;
    this.controles.dampingFactor = 0.08;
    this.controles.minDistance = 9;
    this.controles.maxDistance = 600;
    this.controles.rotateSpeed = 0.6;

    this.camaraSat = new THREE.PerspectiveCamera(30, 1, 0.01, 20000);
    this.desplazamiento = 0;         // px que tapa un cajon a la izquierda
    this.activa = this.camara;

    this.luz = new THREE.DirectionalLight(0xffffff, 2.2);
    this.luz.position.set(100, 0, 0);
    this.scene.add(this.luz, new THREE.AmbientLight(0x6f7f99, 0.55));
    this.scene.add(this._estrellas());

    new ResizeObserver(() => this.redimensionar()).observe(contenedor);
    this.redimensionar();
  }

  /** Fondo de estrellas: solo decorativo (no son datos). */
  _estrellas() {
    const n = 2600, pos = new Float32Array(3 * n);
    let semilla = 7;
    const azar = () => ((semilla = (semilla * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < n; i++) {
      const u = 2 * azar() - 1, phi = 2 * Math.PI * azar(), s = Math.sqrt(1 - u * u);
      pos.set([8000 * s * Math.cos(phi), 8000 * u, 8000 * s * Math.sin(phi)], 3 * i);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    return new THREE.Points(g, new THREE.PointsMaterial({ color: 0x9aaccc, size: 1.1, sizeAttenuation: false,
      transparent: true, opacity: 0.55, depthWrite: false }));
  }

  /** Centra la imagen en la parte visible cuando un cajon tapa px a la izquierda. */
  desplazar(px) {
    this.desplazamiento = Math.max(0, px);
    this.redimensionar();
  }

  redimensionar() {
    const w = this.contenedor.clientWidth || 1, h = this.contenedor.clientHeight || 1, d = Math.min(this.desplazamiento, 0.7 * w);
    this.renderer.setSize(w, h);
    for (const c of [this.camara, this.camaraSat]) {
      c.aspect = (w + d) / h;
      if (d > 0) c.setViewOffset(w + d, h, 0, 0, w, h); else c.clearViewOffset();
      c.updateProjectionMatrix();
    }
  }

  /** Direccion del Sol en la escena (vector unitario), para la luz. */
  ponerSol(dir) {
    this.luz.position.copy(dir).multiplyScalar(1000);
  }

  render() {
    if (this.activa === this.camara) this.controles.update();
    this.renderer.render(this.scene, this.activa);
  }
}
