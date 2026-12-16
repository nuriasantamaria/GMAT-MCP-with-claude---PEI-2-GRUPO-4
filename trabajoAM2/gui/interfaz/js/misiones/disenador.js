// Diseñador de misiones Molniya: entrada por elementos o por altitudes de
// perigeo y apogeo (sobre el radio ecuatorial). Escribe una especificacion de
// caso; la simulacion la hace GMAT cuando se lanza la orden de `propagar`.

import { desdeAltitudes, aAltitudes, periodoKepler, validar, tipoOrbita } from "../orbital/elementos.js";
import { corto as fmt } from "../ui/formato.js";
import { MODELOS, INTEGRADORES, ordenes } from "./casos.js";

const CAMPOS = [["inc", "Inclinación i [°]"], ["raan", "RAAN Ω [°]"], ["aop", "Arg. perigeo ω [°]"], ["ta", "Anomalía verdadera ν [°]"]];

export class Disenador {
  /** base: orbitas base (de caso.json); R, mu: constantes del caso.json;
   *  alPreparar(spec): la app pasa la mision a PREPARADA y espera su carpeta. */
  constructor({ base, R, mu, presets, alPreparar }) {
    Object.assign(this, { base, R, mu, presets, alPreparar });
    this.modo = "elementos";
    this.spec = base.Molniya ? { base: "Molniya", orbita: { ...base.Molniya }, modelo: "J2", integrador: "GBS", tolerancia: 1e-11, dias: 2 } : null;
  }

  render(cuerpo) {
    if (!this.spec) {
      cuerpo.innerHTML = `<p>Todavía no hay ningún caso <b>trayectoria</b> de la Molniya del catálogo, que es la base del diseñador. Lánzalo una vez:</p>
        <pre class="orden">propagar(integrador='GBS', orbita='Molniya', modelo='J2', mision='trayectoria', dias=2)</pre>`;
      return;
    }
    const s = this.spec, o = s.orbita, alt = aAltitudes(o.sma, o.ecc, this.R);
    const opciones = (lista, v) => lista.map((x) => `<option ${x === v ? "selected" : ""}>${x}</option>`).join("");
    const presets = this.presets.map((p, i) => `<option value="${i}">${p.titulo}</option>`).join("");
    cuerpo.innerHTML = `
      <p>Parte de la Molniya clásica del catálogo y cambia lo que quieras. GMAT con nuestro GBS hace el cálculo; aquí solo se prepara la entrada.</p>
      <div class="formulario">
        <label>Configuración<select id="d-preset"><option value="">Molniya personalizada</option>${presets}</select></label>
        <div class="conmutador"><button data-modo="elementos" class="${this.modo === "elementos" ? "activo" : ""}">Elementos (a, e)</button>
          <button data-modo="altitudes" class="${this.modo === "altitudes" ? "activo" : ""}">Altitudes (hp, ha)</button></div>
        ${this.modo === "elementos"
          ? `<label>Semieje a [km]<input id="d-sma" type="number" step="0.001" value="${+o.sma.toFixed(6)}"></label>
             <label>Excentricidad e<input id="d-ecc" type="number" step="0.001" min="0" max="0.99" value="${o.ecc}"></label>`
          : `<label>Altitud de perigeo hp [km]<input id="d-hp" type="number" step="1" value="${+alt.hp.toFixed(3)}"></label>
             <label>Altitud de apogeo ha [km]<input id="d-ha" type="number" step="1" value="${+alt.ha.toFixed(3)}"></label>`}
        ${CAMPOS.map(([k, t]) => `<label>${t}<input id="d-${k}" type="number" step="0.0001" value="${o[k]}"></label>`).join("")}
        <div class="grupo">SIMULACIÓN</div>
        <label>Duración [días]<input id="d-dias" type="number" step="0.5" min="0.1" value="${s.dias}"></label>
        <label>Modelo de fuerzas<select id="d-modelo">${opciones(MODELOS, s.modelo)}</select></label>
        <label>Integrador<select id="d-integrador">${opciones(INTEGRADORES, s.integrador)}</select></label>
        <label>Tolerancia<select id="d-tol">${opciones(["1e-9", "1e-10", "1e-11", "1e-12"], s.tolerancia.toExponential(0))}</select></label>
      </div>
      <div class="derivado" id="d-derivado"></div>
      <div class="error-txt" id="d-error"></div>
      <button class="boton" id="d-preparar">Preparar simulación</button>
      <div id="d-orden"></div>
      <p class="nota">Altitudes sobre el radio ecuatorial R = ${fmt(this.R, 4)} km (caso.json): rp = R + hp, ra = R + ha, a = (rp + ra)/2, e = (ra − rp)/(ra + rp).</p>`;

    cuerpo.querySelectorAll("[data-modo]").forEach((b) => b.onclick = () => { this.leer(cuerpo); this.modo = b.dataset.modo; this.render(cuerpo); });
    cuerpo.querySelector("#d-preset").onchange = (ev) => {
      const p = this.presets[ev.target.value];
      if (p) this.spec = structuredClone(p.spec);
      this.render(cuerpo);
    };
    cuerpo.querySelectorAll("input, select:not(#d-preset)").forEach((el) => el.oninput = () => this.derivar(cuerpo));
    cuerpo.querySelector("#d-preparar").onclick = () => this.preparar(cuerpo);
    this.derivar(cuerpo);
  }

  /** Lee el formulario en this.spec; devuelve la lista de problemas. */
  leer(cuerpo) {
    const v = (id) => Number(cuerpo.querySelector(`#d-${id}`)?.value);
    const o = this.spec.orbita;
    try {
      if (this.modo === "elementos") { o.sma = v("sma"); o.ecc = v("ecc"); }
      else Object.assign(o, desdeAltitudes(v("hp"), v("ha"), this.R));
    } catch (e) { return [e.message]; }
    for (const [k] of CAMPOS) o[k] = v(k);
    this.spec.dias = v("dias");
    this.spec.modelo = cuerpo.querySelector("#d-modelo").value;
    this.spec.integrador = cuerpo.querySelector("#d-integrador").value;
    this.spec.tolerancia = Number(cuerpo.querySelector("#d-tol").value);
    return validar({ ...o, dias: this.spec.dias }, this.R);
  }

  derivar(cuerpo) {
    const problemas = this.leer(cuerpo);
    const o = this.spec.orbita, alt = aAltitudes(o.sma, o.ecc, this.R);
    cuerpo.querySelector("#d-error").textContent = problemas.join(" · ");
    cuerpo.querySelector("#d-derivado").innerHTML = problemas.length ? "" :
      (this.modo === "elementos" ? `hp = ${fmt(alt.hp, 1)} km · ha = ${fmt(alt.ha, 1)} km<br>` : `a = ${fmt(o.sma, 3)} km · e = ${fmt(o.ecc, 6)}<br>`) +
      `T Kepler = ${fmt(periodoKepler(o.sma, this.mu) / 3600, 3)} h · ${tipoOrbita(o, this.mu)}`;
    return problemas;
  }

  preparar(cuerpo) {
    if (this.derivar(cuerpo).length) return;
    const spec = structuredClone(this.spec);
    spec.base = spec.base ?? "Molniya";
    spec.titulo = "Molniya personalizada";
    const ord = ordenes(spec, this.base[spec.base]);
    cuerpo.querySelector("#d-orden").innerHTML = `
      <p>Lanza el caso con <b>una</b> de estas órdenes. La interfaz lo detecta en cuanto aparece su carpeta en <span class="mono">resultados/mcp/</span> y lo carga al terminar.</p>
      <div class="tenue">Claude Code (MCP):</div><pre class="orden">${ord.mcp}</pre>
      <div class="tenue">PowerShell, desde trabajoAM2:</div><pre class="orden">${ord.powershell}</pre>
      <button class="boton sec" data-copiar="mcp">Copiar MCP</button> <button class="boton sec" data-copiar="powershell">Copiar PowerShell</button>`;
    cuerpo.querySelectorAll("[data-copiar]").forEach((b) => b.onclick = () => navigator.clipboard?.writeText(ord[b.dataset.copiar]));
    this.alPreparar(spec);
  }
}
