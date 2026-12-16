// La Tierra: esfera con la textura de GMAT (ModifiedBlueMarble, dia y noche),
// terminador a partir de la direccion del Sol que reporta GMAT, atmosfera
// sutil y Madrid. Todo cuelga de `fija`, el grupo en ejes ECEF: en la vista
// inercial ese grupo gira theta (RA - longitud, de GMAT).

import * as THREE from "three";
import { ESCALA, puntoSuperficie } from "../marcos/marcos.js";

const VERT = /* glsl */ `
  varying vec2 vUv; varying vec3 vNormalMundo;
  #include <common>
  #include <logdepthbuf_pars_vertex>
  void main() {
    vUv = uv;
    vNormalMundo = normalize(mat3(modelMatrix) * normal);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    #include <logdepthbuf_vertex>
  }`;
const FRAG = /* glsl */ `
  uniform sampler2D dia; uniform sampler2D noche; uniform vec3 sol; uniform float conSol;
  varying vec2 vUv; varying vec3 vNormalMundo;
  #include <logdepthbuf_pars_fragment>
  void main() {
    #include <logdepthbuf_fragment>
    vec3 cDia = texture2D(dia, vUv).rgb;
    vec3 cNoche = texture2D(noche, vUv).rgb * vec3(1.0, 0.85, 0.6) * 1.6 + cDia * 0.035;
    float mu = dot(normalize(vNormalMundo), normalize(sol));
    float luz = mix(1.0, smoothstep(-0.10, 0.18, mu), conSol);
    vec3 c = mix(cNoche, cDia * (0.25 + 0.95 * max(mu, 0.0) * conSol + 0.75 * (1.0 - conSol)), luz);
    gl_FragColor = vec4(c, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`;
const ATM_VERT = /* glsl */ `
  varying vec3 vN; varying vec3 vV;
  #include <common>
  #include <logdepthbuf_pars_vertex>
  void main() {
    vN = normalize(normalMatrix * normal);
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    vV = normalize(-mv.xyz);
    gl_Position = projectionMatrix * mv;
    #include <logdepthbuf_vertex>
  }`;
const ATM_FRAG = /* glsl */ `
  varying vec3 vN; varying vec3 vV;
  #include <logdepthbuf_pars_fragment>
  void main() {
    #include <logdepthbuf_fragment>
    float f = pow(1.0 - abs(dot(vN, vV)), 3.0);
    gl_FragColor = vec4(vec3(0.30, 0.58, 1.0), f * 0.55);
  }`;

export const MADRID = { nombre: "Madrid", lat: 40.4168, lon: -3.7038 };   // la estacion de datos_orbitas/aplicacion/

export class Tierra {
  constructor(scene, R) {
    this.R = R;
    this.fija = new THREE.Group();            // ejes ECEF
    scene.add(this.fija);
    const cargador = new THREE.TextureLoader();
    const tex = (f) => { const t = cargador.load(`texturas/${f}`); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
    this.uniforms = { dia: { value: tex("ModifiedBlueMarble.jpg") }, noche: { value: tex("ModifiedBlueMarble_night.jpg") },
      sol: { value: new THREE.Vector3(1, 0, 0) }, conSol: { value: 0 } };
    const r = R * ESCALA;
    this.esfera = new THREE.Mesh(new THREE.SphereGeometry(r, 160, 80),
      new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader: VERT, fragmentShader: FRAG }));
    this.fija.add(this.esfera);
    this.fija.add(new THREE.Mesh(new THREE.SphereGeometry(r * 1.035, 96, 48),
      new THREE.ShaderMaterial({ vertexShader: ATM_VERT, fragmentShader: ATM_FRAG, side: THREE.BackSide,
        transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })));
    this.fija.add(this._ecuador(r));
    this.madrid = this._estacion(MADRID);
    this.fija.add(this.madrid);
  }

  _ecuador(r) {
    const p = [];
    for (let k = 0; k <= 256; k++) { const a = (2 * Math.PI * k) / 256; p.push(new THREE.Vector3(r * 1.001 * Math.cos(a), 0, r * 1.001 * Math.sin(a))); }
    return new THREE.Line(new THREE.BufferGeometry().setFromPoints(p),
      new THREE.LineBasicMaterial({ color: 0x3d8bff, transparent: true, opacity: 0.18 }));
  }

  _estacion(est) {
    const g = new THREE.Group();
    const p = puntoSuperficie(est.lat, est.lon, this.R, 10);
    const punto = new THREE.Mesh(new THREE.SphereGeometry(0.045, 12, 8), new THREE.MeshBasicMaterial({ color: 0xff8a3d }));
    punto.position.copy(p);
    g.add(punto);
    const lienzo = document.createElement("canvas");
    lienzo.width = 256; lienzo.height = 64;
    const ctx = lienzo.getContext("2d");
    ctx.font = "500 30px Segoe UI, sans-serif"; ctx.fillStyle = "#ffb27d"; ctx.fillText(est.nombre.toUpperCase(), 6, 42);
    const tex = new THREE.CanvasTexture(lienzo); tex.colorSpace = THREE.SRGBColorSpace;
    const etiqueta = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthWrite: false, transparent: true, sizeAttenuation: false }));
    etiqueta.scale.set(0.09, 0.0225, 1);
    etiqueta.center.set(-0.08, 0.5);
    etiqueta.position.copy(puntoSuperficie(est.lat, est.lon, this.R, 250));
    etiqueta.material.depthTest = false;
    g.add(etiqueta);
    g.userData = { punto, etiqueta, escala: etiqueta.scale.clone() };
    return g;
  }

  /** theta: giro ECEF -> ECI (rad), 0 en la vista ECEF. solEscena: direccion del
   *  Sol en coordenadas de escena (mundo), o null si el caso no la tiene. */
  /** Zonas de interes de la mision, sobre la superficie: paralelos y cajas lat/lon. */
  ponerZonas(zonas = []) {
    if (this.zonas) this.fija.remove(this.zonas);
    this.zonas = new THREE.Group();
    const mat = new THREE.LineBasicMaterial({ color: 0xff8a3d, transparent: true, opacity: 0.55 });
    const trazo = (pts) => this.zonas.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), mat));
    for (const z of zonas) {
      if (z.tipo === "paralelo") {
        const pts = [];
        for (let lo = -180; lo <= 180; lo += 2) pts.push(puntoSuperficie(z.lat, lo, this.R, 15));
        trazo(pts);
      } else if (z.tipo === "caja") {
        const pts = [];
        for (let lo = z.lon0; lo <= z.lon1; lo += 1) pts.push(puntoSuperficie(z.lat0, lo, this.R, 15));
        for (let la = z.lat0; la <= z.lat1; la += 1) pts.push(puntoSuperficie(la, z.lon1, this.R, 15));
        for (let lo = z.lon1; lo >= z.lon0; lo -= 1) pts.push(puntoSuperficie(z.lat1, lo, this.R, 15));
        for (let la = z.lat1; la >= z.lat0; la -= 1) pts.push(puntoSuperficie(la, z.lon0, this.R, 15));
        trazo(pts);
      } else if (z.tipo === "punto") {
        // circulo de 1,5° alrededor de la estacion (Madrid ya tiene su marca)
        const pts = [];
        for (let a = 0; a <= 360; a += 10) {
          const la = z.lat + 1.5 * Math.sin(a * Math.PI / 180), lo = z.lon + 1.5 * Math.cos(a * Math.PI / 180) / Math.cos(z.lat * Math.PI / 180);
          pts.push(puntoSuperficie(la, lo, this.R, 15));
        }
        trazo(pts);
      }
    }
    this.fija.add(this.zonas);
  }

  /** Las etiquetas no se atenuan con la distancia: con un campo de vision
   *  estrecho (SAT VIEW) se reducen en proporcion. */
  escalarEtiquetas(fovGrad) {
    const { etiqueta, escala } = this.madrid.userData;
    etiqueta.scale.copy(escala).multiplyScalar(Math.min(1, fovGrad / 38));
  }

  actualizar(theta, solEscena) {
    this.fija.rotation.set(0, theta, 0);
    this.uniforms.conSol.value = solEscena ? 1 : 0;
    if (solEscena) this.uniforms.sol.value.copy(solEscena).normalize();
  }
}
