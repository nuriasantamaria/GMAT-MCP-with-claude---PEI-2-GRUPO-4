// Panel derecho: MISSION, ORBIT, SIMULATION y ADVANCED PARAMETERS (plegado).
// Lo estatico se escribe al cargar el caso; lo que cambia con el tiempo se
// actualiza por campo (data-k), unas pocas veces por segundo.

import { tipoOrbita, periodoKepler } from "../orbital/elementos.js";
import { orden } from "../integradores/ordenes.js";

const ESTADOS = { preparada: "Preparada", ejecutandose: "Ejecutándose", completada: "Completada", error: "Error" };
import { num as n, duracion } from "./formato.js";

const dato = (k, etiqueta, v = "–") => `<div class="dato"><span class="k">${etiqueta}</span><span class="v" data-k="${k}">${v}</span></div>`;

export class Panel {
  constructor(el) { this.el = el; }

  vacio(mensaje) {
    this.el.innerHTML = `<div class="seccion"><h4>MISSION</h4><div class="nombre-mision">Sin misión cargada</div>
      <span class="estado preparada">En espera</span></div><p class="nota">${mensaje}</p>`;
  }

  /** Mision preparada en el diseñador (todavia sin datos de GMAT). */
  preparada(spec, estado = "preparada", progreso = 0) {
    const o = spec.orbita;
    this.el.innerHTML = `
      <div class="seccion"><h4>MISSION</h4><div class="nombre-mision">${spec.titulo ?? "Molniya personalizada"}</div>
        <span class="estado ${estado}">${ESTADOS[estado]}</span></div>
      <div class="seccion"><h4>ORBIT</h4>
        ${dato("", "Excentricidad", n(o.ecc, 4))}${dato("", "Inclinación", `${n(o.inc, 3)}<small>°</small>`)}
        ${dato("", "Semieje", `${n(o.sma, 1)}<small>km</small>`)}</div>
      <div class="seccion"><h4>SIMULATION</h4>
        ${dato("", "Integrador", `${spec.integrador} · ${spec.tolerancia.toExponential(0)}`)}${dato("", "Duración", `${spec.dias}<small>d</small>`)}
        <div class="progreso"><div style="width:${(100 * progreso).toFixed(1)}%"></div></div>
        <div class="nota">${estado === "preparada" ? "Esperando a que GMAT empiece (lanza la orden del diseñador)." : `GMAT ha escrito el ${n(100 * progreso, 0)} % de la trayectoria.`}</div></div>`;
  }

  /** Caso de GMAT cargado. */
  cargar({ c, tray, datos, extremos, mu, titulo }) {
    const caso = c.caso, o = caso.orbita, it = caso.integrador, pasos = tray.pasos();
    const cont = datos.contadores, ord = orden(caso, cont);
    this.extremos = extremos;
    this.duracionTotal = caso.dias * 86400;
    this.el.innerHTML = `
      <div class="seccion"><h4>MISSION</h4>
        <div class="nombre-mision">${titulo ?? o.nombre.replaceAll("_", " ")}</div>
        <span class="estado ${c.estado}" data-k="estado">${ESTADOS[c.estado]}</span></div>
      <div class="seccion"><h4>ORBIT</h4>
        ${dato("tipo", "Tipo", tipoOrbita(o, mu))}
        ${dato("ecc", "Excentricidad", n(o.ecc, 4))}
        ${dato("inc", "Inclinación", `${n(o.inc, 3)}<small>°</small>`)}
        ${dato("hp", "Altitud de perigeo")}
        ${dato("ha", "Altitud de apogeo")}</div>
      <div class="seccion"><h4>SIMULATION</h4>
        ${dato("int", "Integrador", `${it.tipo}${it.fila_fija >= 0 ? ` k=${it.fila_fija}` : ""} · ${it.accuracy.toExponential(0)}`)}
        ${dato("ord", "Orden", `<span title="${ord.texto}">${ord.orden ? (ord.estimado ? "≈ " : "") + n(ord.orden) : "–"}</span>`)}
        ${dato("tsim", "Tiempo simulado")}
        <div class="progreso"><div data-k="barra" style="width:100%"></div></div>
        <div class="nota" data-k="prog">Ejecución de GMAT: ${c.estado === "completada" ? "completada" : ESTADOS[c.estado].toLowerCase()}</div></div>
      <details class="avanzado"><summary>ADVANCED PARAMETERS</summary>
        <div style="margin-top:8px">
        ${dato("", "Semieje inicial", `${n(o.sma, 3)}<small>km</small>`)}
        ${dato("", "RAAN inicial", `${n(o.raan, 4)}<small>°</small>`)}
        ${dato("", "Arg. perigeo inicial", `${n(o.aop, 4)}<small>°</small>`)}
        ${dato("", "Anom. verdadera inicial", `${n(o.ta, 4)}<small>°</small>`)}
        ${dato("", "Periodo Kepler", `${n(periodoKepler(o.sma, mu) / 3600, 4)}<small>h</small>`)}
        ${dato("", "Modelo de fuerzas", caso.fuerzas.nombre.replaceAll("_", " "))}
        ${dato("", "Época (UTC)", caso.epoca.slice(0, 20))}
        ${dato("", "Pasos del integrador", n(pasos.n))}
        ${dato("", "Paso mín / máx", `${n(pasos.min, 0)} / ${n(pasos.max, 0)}<small>s</small>`)}
        ${dato("", "Evaluaciones de F", n(cont.evals))}
        ${dato("", "Rechazados", n(cont.rechazados))}
        ${dato("", "Tiempo integrador", `${n(cont.t_integrador_s, 3)}<small>s</small>`)}
        ${dato("r", "|r| actual")}
        ${dato("v", "|v| actual")}
        ${dato("alt", "Altitud geodésica (nodo GMAT)")}
        ${dato("latlon", "Subsatélite")}
        </div>
        <p class="nota">Elementos iniciales: entrada del caso (caso.json). Perigeo y apogeo: los de la vuelta actual, en la curva de GMAT, sobre R = ${n(tray.R, 4)} km. Carpeta: ${c.estudio}/${c.nombre}</p>
      </details>`;
  }

  /** Lo que cambia con el instante seleccionado. */
  actualizar(e, tray) {
    if (!this.extremos) return;
    const q = (k) => this.el.querySelector(`[data-k="${k}"]`);
    const cerca = (tipo) => {
      let mejor = null;
      for (const x of this.extremos) if (x.tipo === tipo && (!mejor || Math.abs(x.t - e.t) < Math.abs(mejor.t - e.t))) mejor = x;
      return mejor;
    };
    const p = cerca("perigeo"), a = cerca("apogeo");
    const set = (k, html) => { const el = q(k); if (el) el.innerHTML = html; };
    set("hp", p ? `${n(p.altitud, 1)}<small>km</small>` : "–");
    set("ha", a ? `${n(a.altitud, 1)}<small>km</small>` : "–");
    set("tsim", `${duracion(e.t)}<small>/ ${n(tray.duracion / 86400, 2)} d</small>`);
    set("r", `${n(e.r, 1)}<small>km</small>`);
    set("v", `${n(e.v, 4)}<small>km/s</small>`);
    set("alt", `${n(tray.alt?.[e.nodoMasCercano], 1)}<small>km</small>`);
    set("latlon", `${n(Math.abs(e.latGeoc), 2)}°${e.latGeoc >= 0 ? "N" : "S"} ${n(Math.abs(e.lon), 2)}°${e.lon >= 0 ? "E" : "W"}`);
  }

  /** Progreso de la ejecucion de GMAT (0-1) mientras escribe la trayectoria. */
  progreso(f, estado) {
    const b = this.el.querySelector('[data-k="barra"]'), t = this.el.querySelector('[data-k="prog"]'), s = this.el.querySelector('[data-k="estado"]');
    if (b) b.style.width = `${(100 * f).toFixed(1)}%`;
    if (t) t.textContent = estado === "completada" ? "Ejecución de GMAT: completada" : `Ejecución de GMAT: ${n(100 * f, 0)} %`;
    if (s) { s.className = `estado ${estado}`; s.textContent = ESTADOS[estado]; }
  }
}
