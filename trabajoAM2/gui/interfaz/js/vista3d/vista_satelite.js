// SAT VIEW: la camara en la posicion del satelite que da GMAT, mirando al
// nadir (centro de la Tierra), con el norte de la orbita (r x v) hacia arriba.
// El campo de vision se ajusta al disco terrestre visto desde esa altura.

import * as THREE from "three";
import { aEscena, elevacion, ecefDesdeLatLon } from "../marcos/marcos.js";
import { MADRID } from "./tierra.js";

const GRAD = Math.PI / 180;

export class VistaSatelite {
  constructor(escena, hud) {
    this.escena = escena;
    this.hud = hud;
  }

  /** e: estado actual; marco: 'eci' o 'ecef'; R: radio (km); lambda: semiangulo de la huella. */
  actualizar(e, marco, R, lambda, elevMin) {
    const cam = this.escena.camaraSat;
    const r = marco === "eci" ? e.rI : e.rF, v = marco === "eci" ? e.vI : e.vF;
    const p = aEscena(...r);
    const h = new THREE.Vector3().crossVectors(aEscena(...r), aEscena(...v)).normalize();
    cam.position.copy(p);
    cam.up.copy(h);
    cam.lookAt(0, 0, 0);
    const radioAng = Math.asin(Math.min(1, R / e.r));          // semidiametro aparente de la Tierra
    const margen = 1.22;
    const vfov = cam.aspect >= 1 ? 2 * radioAng * margen
      : 2 * Math.atan(Math.tan(radioAng * margen) / cam.aspect);
    cam.fov = vfov / GRAD;
    cam.near = Math.max(0.01, (e.r - R) * 0.0005);
    cam.updateProjectionMatrix();

    // Elevacion geometrica de Madrid (Tierra esferica, estados de GMAT). La
    // visibilidad oficial es la del ContactLocator de GMAT (datos_orbitas/aplicacion/).
    const elMadrid = elevacion(e.rF, ecefDesdeLatLon(MADRID.lat, MADRID.lon, R));
    const visible = elMadrid >= elevMin;
    const lat = e.latGeoc, lon = e.lon;
    this.hud.innerHTML =
      `NADIR · ALT ${Math.round(e.altitud).toLocaleString("es-ES")} km · TIERRA ${(2 * radioAng / GRAD).toFixed(1)}°<br>` +
      `<span class="fila">SUBSAT ${Math.abs(lat).toFixed(2)}°${lat >= 0 ? "N" : "S"} ${Math.abs(lon).toFixed(2)}°${lon >= 0 ? "E" : "W"}` +
      ` · HUELLA (EL ≥ ${elevMin}°) λ = ${lambda?.toFixed(1) ?? "–"}°</span><br>` +
      `<span style="color:${visible ? "#3ddc97" : "#ff8a3d"}">MADRID EL ${elMadrid.toFixed(1)}° · ${visible ? "VISIBLE" : "NO VISIBLE"}</span>` +
      `<span class="fila"> (geométrica)</span>`;
  }
}
