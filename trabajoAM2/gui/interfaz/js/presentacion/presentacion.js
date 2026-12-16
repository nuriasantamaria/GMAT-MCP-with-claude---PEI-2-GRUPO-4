// Cajon "Presentacion": recorre el guion (guion.js) paso a paso. Al entrar en
// un paso ejecuta su accion (cargar un caso, una comparacion...) y despues
// escribe su contenido con los datos ya cargados.

import { PASOS } from "./guion.js";

export class Presentacion {
  constructor(app) {
    this.app = app;
    this.i = 0;
    this.cuerpo = null;
  }

  /** Lo llama el menu al abrir el cajon. */
  async render(cuerpo) {
    this.cuerpo = cuerpo;
    const p = PASOS[this.i];
    cuerpo.innerHTML = `
      <div class="pres-nav"><button class="boton sec" id="p-ant" ${this.i === 0 ? "disabled" : ""}>‹ Anterior</button>
        <div class="puntos">${PASOS.map((x, k) => `<button class="${k === this.i ? "activo" : ""}" data-p="${k}" title="${x.titulo}">${k + 1}</button>`).join("")}</div>
        <button class="boton sec" id="p-sig" ${this.i === PASOS.length - 1 ? "disabled" : ""}>Siguiente ›</button></div>
      <div class="pres-paso">PASO ${this.i + 1} DE ${PASOS.length}</div>
      <h3 class="pres-titulo">${p.titulo}</h3>
      <p class="pres-idea">${p.idea}</p>
      <div id="p-contenido"></div>`;
    cuerpo.querySelector("#p-ant").onclick = () => this.irA(this.i - 1);
    cuerpo.querySelector("#p-sig").onclick = () => this.irA(this.i + 1);
    cuerpo.querySelectorAll("[data-p]").forEach((b) => b.onclick = () => this.irA(Number(b.dataset.p)));
    await this.contenido();
  }

  async contenido() {
    const caja = this.cuerpo?.querySelector("#p-contenido");
    if (!caja) return;
    try { await PASOS[this.i].contenido(this.app, caja); }
    catch (e) { caja.innerHTML = `<p class="error-txt">${e.message}</p>`; console.error(e); }
  }

  /** Cambia de paso: accion (puede cargar casos) y contenido. */
  async irA(i) {
    this.i = Math.max(0, Math.min(PASOS.length - 1, i));
    if (this.app.menu.abierto !== "presentacion") this.app.menu.abrir("presentacion");
    else await this.render(this.cuerpo);
    await PASOS[this.i].accion(this.app);
    if (this.app.menu.abierto === "presentacion") await this.contenido();
  }
}
