// Vista "Integradores": los resultados de los estudios (E1-E7, serie/paralelo,
// comparativa, aplicacion) tal como los dejo cada estudio en resultados/:
// figuras, resumen.csv (con filtros y el GBS resaltado) y tabla.md.

import { listarEstudios, leerTextoEstudio } from "../datos/fuente.js";
import { leerCsv, leerMarkdown } from "../datos/tablas.js";
import { celda as formato } from "../ui/formato.js";
import { ESTUDIOS, ORDEN, POR_DEFECTO, OCULTOS, FILTROS, ETIQUETAS } from "./descripciones.js";


export class VistaEstudios {
  constructor(el) {
    this.el = el;
    this.filtros = {};
    el.querySelector("#est-cerrar").onclick = () => this.cerrar();
    this.lista = el.querySelector("#est-lista");
    this.cuerpo = el.querySelector("#est-cuerpo");
    this.zoom = el.querySelector("#est-zoom");
    this.zoom.onclick = () => this.zoom.classList.add("oculto");
  }

  async abrir(nombre) {
    this.el.classList.remove("oculto");
    if (!this.estudios) {
      this.lista.innerHTML = `<div class="tenue">Leyendo resultados/…</div>`;
      const todos = (await listarEstudios()).filter((e) => !OCULTOS.has(e.nombre));
      const pos = (e) => (ORDEN.includes(e.nombre) ? ORDEN.indexOf(e.nombre) : 99);
      this.estudios = todos.sort((a, b) => pos(a) - pos(b) || a.nombre.localeCompare(b.nombre));
      this.lista.innerHTML = this.estudios.map((e, i) => `<button data-i="${i}">${ESTUDIOS[e.nombre]?.titulo ?? e.nombre}</button>`).join("");
      this.lista.querySelectorAll("button").forEach((b) => b.onclick = () => this.mostrar(this.estudios[b.dataset.i]));
    }
    const e = this.estudios.find((x) => x.nombre === nombre) ?? this.actual ?? this.estudios[0];
    if (e) await this.mostrar(e);
  }

  cerrar() { this.el.classList.add("oculto"); }
  get abierto() { return !this.el.classList.contains("oculto"); }

  async mostrar(e) {
    this.actual = e;
    this.filtros = {};
    this.lista.querySelectorAll("button").forEach((b) => b.classList.toggle("activo", this.estudios[b.dataset.i] === e));
    const d = ESTUDIOS[e.nombre] ?? { titulo: e.nombre, que: "" };
    const [csv, md] = await Promise.all([e.resumen ? leerTextoEstudio(e, "resumen.csv") : null, e.tabla ? leerTextoEstudio(e, "tabla.md") : null]);
    this.datos = csv ? leerCsv(csv) : null;
    this.cuerpo.innerHTML = `
      <h3 class="est-titulo">${d.titulo}</h3>
      <p class="est-que">${d.que} <span class="mono tenue">resultados/${e.nombre}/</span></p>
      ${e.figuras.length ? `<div class="est-figuras">${e.figuras.map((f) => `<figure><img src="${f}" loading="lazy" alt="">
        <figcaption>${decodeURIComponent(f.pathname.split("/").pop()).replace(/\.\w+$/, "").replaceAll("_", " ")}</figcaption></figure>`).join("")}</div>` : ""}
      ${md ? this.markdown(md) : ""}
      ${this.datos ? `<div class="est-filtros" id="est-filtros"></div><div class="est-tabla" id="est-tabla"></div>` : ""}`;
    this.cuerpo.querySelectorAll(".est-figuras img").forEach((img) => img.onclick = () => {
      this.zoom.innerHTML = `<img src="${img.src}" alt="">`;
      this.zoom.classList.remove("oculto");
    });
    if (this.datos) { this.pintarFiltros(); this.pintarTabla(); }
    this.cuerpo.scrollTop = 0;
  }

  markdown(md) {
    return leerMarkdown(md).filter((b) => b.tipo !== "titulo").map((b) => b.tipo === "tabla"
      ? `<table class="est-t"><tr>${b.cabecera.map((c) => `<th>${c}</th>`).join("")}</tr>${b.filas.map((f) =>
          `<tr class="${/GBS/.test(f[0]) ? "gbs" : ""}">${f.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</table>`
      : `<p class="est-que">${b.texto}</p>`).join("");
  }

  columnas() {
    const pedidas = ESTUDIOS[this.actual.nombre]?.columnas ?? POR_DEFECTO;
    return pedidas.filter((c) => this.datos.columnas.includes(c));
  }

  pintarFiltros() {
    const caja = this.cuerpo.querySelector("#est-filtros");
    const opciones = FILTROS.map((c) => [c, [...new Set(this.datos.filas.map((f) => f[c]))].filter((v) => v !== "" && v != null)])
      .filter(([, vals]) => vals.length > 1);
    caja.innerHTML = opciones.map(([c, vals]) => `<label>${ETIQUETAS[c] ?? c}<select data-f="${c}"><option value="">todos</option>
      ${vals.map((v) => `<option value="${v}">${formato(v, c)}</option>`).join("")}</select></label>`).join("") +
      `<span class="tenue" id="est-cuenta"></span>`;
    caja.querySelectorAll("select").forEach((s) => s.onchange = () => {
      this.filtros[s.dataset.f] = s.value;
      this.pintarTabla();
    });
  }

  pintarTabla() {
    const cols = this.columnas();
    const filas = this.datos.filas.filter((f) => Object.entries(this.filtros).every(([c, v]) => !v || String(f[c]) === v));
    this.cuerpo.querySelector("#est-cuenta").textContent = `${filas.length} de ${this.datos.filas.length} casos`;
    this.cuerpo.querySelector("#est-tabla").innerHTML = `<table class="est-t"><tr>${cols.map((c) => `<th>${ETIQUETAS[c] ?? c}</th>`).join("")}</tr>
      ${filas.map((f) => `<tr class="${f.integrador === "GBS" || /^GBS/.test(f.variante ?? "") ? "gbs" : ""}">${cols.map((c) => `<td>${formato(f[c], c)}</td>`).join("")}</tr>`).join("")}</table>`;
  }
}
