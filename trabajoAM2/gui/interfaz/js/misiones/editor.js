// Editor de misiones: cualquier mision (las de fabrica y las propias) se edita
// desde la interfaz: titulo y objetivo, simulacion (modelo, integrador,
// tolerancia, dias, paso maximo), cada orbita (elementos o altitudes de
// perigeo/apogeo) y los parametros del analisis. Guarda en el navegador
// (almacen.js); los casos que falten los calcula GMAT con la orden que se da.

import { desdeAltitudes, aAltitudes, periodoKepler, validar, tipoOrbita } from "../orbital/elementos.js";
import { MODELOS, INTEGRADORES, ordenes, buscar } from "./casos.js";
import { TIPOS_ANALISIS, COLOR_PRINCIPAL, COLORES_EXTRA, specs } from "./predefinidas.js";
import { corto, html } from "../ui/formato.js";

const ANGULOS = [["inc", "Inclinación i [°]"], ["raan", "RAAN Ω [°]"], ["aop", "Arg. perigeo ω [°]"], ["ta", "Anomalía verdadera ν [°]"]];
const TOLERANCIAS = ["1e-9", "1e-10", "1e-11", "1e-12", "1e-13"];
const MAX_ORBITAS = 1 + COLORES_EXTRA.length;
const color = (i) => (i === 0 ? COLOR_PRINCIPAL : COLORES_EXTRA[i - 1]);
const opciones = (lista, v) => lista.map((x) => `<option ${String(x) === String(v) ? "selected" : ""}>${x}</option>`).join("");

export class EditorMision {
  /** base: orbitas del catalogo (caso.json); R, mu: constantes; casos: () => casos actuales;
   *  alGuardar(m), alRestaurar(m), alDuplicar(m), alCerrar(): los pone la app. */
  constructor({ base, R, mu, casos, alGuardar, alRestaurar, alDuplicar, alCerrar }) {
    Object.assign(this, { base, R, mu, casos, alGuardar, alRestaurar, alDuplicar, alCerrar });
    this.modo = "elementos";
  }

  abrir(cuerpo, m) {
    this.m = structuredClone(m);
    this.cuerpo = cuerpo;
    this.render();
  }

  render() {
    const m = this.m, s = m.sim, c = this.cuerpo;
    const tipos = Object.entries(TIPOS_ANALISIS).map(([k, t]) => `<option value="${k}" ${k === m.analisis.tipo ? "selected" : ""}>${t.nombre}</option>`).join("");
    c.innerHTML = `<div class="editor">
      <div class="exp-codigo">${html(m.codigo)} · EDITAR ${m.editada ? '<span class="marca-editada">EDITADA</span>' : ""}</div>
      <div class="formulario">
        <label>Título<input id="e-titulo" value="${html(m.titulo)}" style="text-align:left;font-family:var(--sans)"></label>
      </div>
      <textarea id="e-objetivo" rows="2" title="Objetivo de la misión">${html(m.objetivo)}</textarea>

      <div class="formulario"><div class="grupo">SIMULACIÓN (común a todas las órbitas)</div>
        <label>Modelo de fuerzas<select id="e-modelo">${opciones(MODELOS, s.modelo)}</select></label>
        <label>Integrador<select id="e-integrador">${opciones(INTEGRADORES, s.integrador)}</select></label>
        <label>Tolerancia<select id="e-tol">${opciones(TOLERANCIAS, s.tolerancia.toExponential(0))}</select></label>
        <label>Duración [días]<input id="e-dias" type="number" step="0.5" min="0.1" value="${s.dias}"></label>
        <label>Paso máximo [s] (vacío = catálogo)<input id="e-pasomax" type="number" step="10" min="1" value="${s.paso_max ?? ""}"></label>
      </div>

      <div class="formulario"><div class="grupo">ÓRBITAS (${m.orbitas.length}; la primera es la principal)</div></div>
      <div class="conmutador"><button data-modo="elementos" class="${this.modo === "elementos" ? "activo" : ""}">Elementos (a, e)</button>
        <button data-modo="altitudes" class="${this.modo === "altitudes" ? "activo" : ""}">Altitudes (hp, ha)</button></div>
      ${m.orbitas.map((o, i) => this.htmlOrbita(o, i)).join("")}
      ${m.orbitas.length < MAX_ORBITAS ? `<button class="boton sec" id="e-anadir">+ Añadir órbita (copia de la última)</button>` : ""}

      <div class="formulario"><div class="grupo">ANÁLISIS</div>
        <label>Tipo<select id="e-tipo">${tipos}</select></label>
        ${TIPOS_ANALISIS[m.analisis.tipo].parametros.map(([k, t, paso]) => `<label>${t}<input id="e-p-${k}" ${paso === "texto"
          ? `value="${html(m.analisis[k] ?? "")}" style="text-align:left;font-family:var(--sans)"` : `type="number" step="${paso}" value="${m.analisis[k] ?? ""}"`}></label>`).join("")}
      </div>
      <div class="error-txt" id="e-error"></div>
      <div id="e-salida"></div>
      <div class="pie">
        <button class="boton" id="e-guardar">Guardar y visualizar</button>
        <button class="boton sec" id="e-cancelar">Cancelar</button>
        ${m.editada && m.grupo !== "propia" ? `<button class="boton sec" id="e-restaurar">Restaurar original</button>` : ""}
        ${m.grupo === "propia" ? `<button class="boton sec" id="e-borrar">Borrar</button>` : `<button class="boton sec" id="e-duplicar">Duplicar como propia</button>`}
      </div>
      <p class="nota">Los cambios se guardan en este navegador (no en el proyecto). Cada órbita es un caso <b>trayectoria</b> que calcula GMAT con la DLL; si alguno no existe, aquí aparece la orden para lanzarlo y la misión se carga sola al terminar. Altitudes sobre R = ${corto(this.R, 4)} km.</p>
    </div>`;

    c.querySelectorAll("[data-modo]").forEach((b) => b.onclick = () => { this.leer(); this.modo = b.dataset.modo; this.render(); });
    c.querySelector("#e-anadir")?.addEventListener("click", () => { this.leer(); this.m.orbitas.push({ ...structuredClone(this.m.orbitas.at(-1)), nombre: `Órbita ${this.m.orbitas.length + 1}` }); this.render(); });
    c.querySelectorAll("[data-quitar]").forEach((b) => b.onclick = () => { this.leer(); this.m.orbitas.splice(Number(b.dataset.quitar), 1); this.render(); });
    c.querySelector("#e-tipo").onchange = (ev) => { this.leer(); this.m.analisis = { tipo: ev.target.value, ...valoresPorDefecto(ev.target.value) }; this.render(); };
    c.querySelectorAll("input, select:not(#e-tipo), textarea").forEach((el) => el.addEventListener("input", () => this.comprobar()));
    c.querySelector("#e-guardar").onclick = () => this.guardar();
    c.querySelector("#e-cancelar").onclick = () => this.alCerrar();
    c.querySelector("#e-restaurar")?.addEventListener("click", () => this.alRestaurar(this.m));
    c.querySelector("#e-duplicar")?.addEventListener("click", () => this.alDuplicar(this.m));
    c.querySelector("#e-borrar")?.addEventListener("click", () => this.alRestaurar(this.m));
    this.comprobar();
  }

  htmlOrbita(o, i) {
    const e = o.orbita, alt = aAltitudes(e.sma, e.ecc, this.R);
    const min = TIPOS_ANALISIS[this.m.analisis.tipo].orbitasMin ?? 1;
    const bases = Object.keys(this.base);
    return `<div class="orbita-ed" data-o="${i}"><header><i style="background:${color(i)}"></i>
        <input data-campo="nombre" value="${html(o.nombre)}" title="Nombre de la órbita">
        ${i > 0 && this.m.orbitas.length > min ? `<button class="boton sec" data-quitar="${i}" title="Quitar órbita">×</button>` : ""}</header>
      <div class="formulario">
        <label>Órbita base (catálogo)<select data-campo="base">${opciones(bases, o.base)}</select></label>
        ${this.modo === "elementos"
          ? `<label>Semieje a [km]<input data-campo="sma" type="number" step="0.001" value="${+e.sma.toFixed(6)}"></label>
             <label>Excentricidad e<input data-campo="ecc" type="number" step="0.001" min="0" max="0.99" value="${e.ecc}"></label>`
          : `<label>Altitud de perigeo hp [km]<input data-campo="hp" type="number" step="1" value="${+alt.hp.toFixed(3)}"></label>
             <label>Altitud de apogeo ha [km]<input data-campo="ha" type="number" step="1" value="${+alt.ha.toFixed(3)}"></label>`}
        ${ANGULOS.map(([k, t]) => `<label>${t}<input data-campo="${k}" type="number" step="0.0001" value="${e[k]}"></label>`).join("")}
      </div><div class="derivado" data-derivado="${i}"></div></div>`;
  }

  /** Lee el formulario en this.m; devuelve la lista de problemas. */
  leer() {
    const c = this.cuerpo, m = this.m, p = [];
    const v = (id) => c.querySelector(id)?.value;
    m.titulo = v("#e-titulo").trim() || m.titulo;
    m.objetivo = v("#e-objetivo").trim();
    m.sim = { modelo: v("#e-modelo"), integrador: v("#e-integrador"), tolerancia: Number(v("#e-tol")), dias: Number(v("#e-dias")),
      paso_max: v("#e-pasomax") ? Number(v("#e-pasomax")) : null };
    if (m.sim.paso_max != null && !(m.sim.paso_max > 0)) p.push("El paso máximo tiene que ser positivo");
    c.querySelectorAll("[data-o]").forEach((bloque) => {
      const i = Number(bloque.dataset.o), o = m.orbitas[i];
      const f = (k) => bloque.querySelector(`[data-campo="${k}"]`)?.value;
      o.nombre = f("nombre").trim() || `Órbita ${i + 1}`;
      o.base = f("base");
      try {
        if (this.modo === "elementos") { o.orbita.sma = Number(f("sma")); o.orbita.ecc = Number(f("ecc")); }
        else Object.assign(o.orbita, desdeAltitudes(Number(f("hp")), Number(f("ha")), this.R));
      } catch (e) { p.push(`${o.nombre}: ${e.message}`); }
      for (const [k] of ANGULOS) o.orbita[k] = Number(f(k));
      for (const q of validar({ ...o.orbita, dias: m.sim.dias }, this.R)) p.push(`${o.nombre}: ${q}`);
      const alt = aAltitudes(o.orbita.sma, o.orbita.ecc, this.R);
      const d = c.querySelector(`[data-derivado="${i}"]`);
      if (d) d.innerHTML = (this.modo === "elementos" ? `hp = ${corto(alt.hp, 1)} km · ha = ${corto(alt.ha, 1)} km` : `a = ${corto(o.orbita.sma, 3)} km · e = ${corto(o.orbita.ecc, 6)}`)
        + ` · T = ${corto(periodoKepler(o.orbita.sma, this.mu) / 3600, 3)} h · ${tipoOrbita(o.orbita, this.mu)}`;
    });
    const t = TIPOS_ANALISIS[m.analisis.tipo];
    for (const [k, nombre, paso] of t.parametros) {
      const x = v(`#e-p-${k}`);
      m.analisis[k] = paso === "texto" ? x : Number(x);
      if (paso !== "texto" && !Number.isFinite(m.analisis[k])) p.push(`${nombre}: falta el valor`);
    }
    const a = m.analisis;
    if (a.tipo === "region" && !(a.lat0 < a.lat1 && a.lon0 < a.lon1 && a.paso > 0)) p.push("Región: sur < norte, oeste < este y malla > 0");
    if ("lat" in a && Math.abs(a.lat) > 90) p.push("Latitud entre −90° y 90°");
    if (m.orbitas.length < (t.orbitasMin ?? 1)) p.push(`Este análisis necesita ${t.orbitasMin} órbitas`);
    return p;
  }

  comprobar() {
    const p = this.leer();
    this.cuerpo.querySelector("#e-error").textContent = p.join(" · ");
    return p;
  }

  guardar() {
    if (this.comprobar().length) return;
    const faltan = specs(this.m).filter((s) => buscar(this.casos(), s)?.estado !== "completada");
    this.cuerpo.querySelector("#e-salida").innerHTML = faltan.length ? `<p>Faltan ${faltan.length} caso(s). Lánzalos con el MCP (o en PowerShell desde trabajoAM2); la misión se carga sola al terminar.</p>`
      + faltan.map((s) => `<pre class="orden">${ordenes(s, this.base[s.base]).mcp}</pre>`).join("")
      + `<div class="tenue">PowerShell:</div><pre class="orden">${faltan.map((s) => ordenes(s, this.base[s.base]).powershell).join("\n")}</pre>` : "";
    this.alGuardar(this.m, faltan.length);
  }
}

/** Parametros de un tipo de analisis al cambiar de tipo en el editor. */
export function valoresPorDefecto(tipo) {
  return {
    pasos: {}, inspeccion: {},
    estacion: { nombre: "Madrid", lat: 40.4168, lon: -3.7038, elevMin: 10 },
    polar: { latMin: 50, latCasquete: 60, elevMin: 10 },
    region: { nombre: "Europa", lat0: 36, lat1: 60, lon0: -10, lon1: 30, paso: 4, elevMin: 10 },
  }[tipo];
}
