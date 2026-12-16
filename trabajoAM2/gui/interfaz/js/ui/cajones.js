// Contenido de los cajones del menu: Misiones, Simulaciones y Resultados
// (el Diseñador esta en misiones/disenador.js). Solo presentacion: los datos
// los da la app (casos de resultados/, trayectoria cargada).

import { describir, buscar, ordenes } from "../misiones/casos.js";
import { specs, detalle, GRUPOS } from "../misiones/predefinidas.js";
import { num as n, duracion, html } from "./formato.js";
import { lineas, barras } from "./grafica.js";

const ESTADO = { preparada: "preparada", ejecutandose: "ejecutándose", completada: "completada", error: "error" };

function tarjetaMision(m, i, app) {
  const casos = specs(m).map((s) => buscar(app.casos, s));
  const hechos = casos.filter((c) => c?.estado === "completada").length;
  const listo = hechos === casos.length;
  return `<div class="tarjeta expediente ${app.mision?.id === m.id ? "actual" : ""}">
    <div class="exp-codigo">${html(m.codigo)} · <span class="tenue">${html(m.inspiracion ?? "")}</span>${m.editada ? '<span class="marca-editada">EDITADA</span>' : ""}</div>
    <h3>${html(m.titulo)} <span class="chip ${listo ? "completada" : "preparada"}">${listo ? "lista" : `${hechos}/${casos.length} casos`}</span></h3>
    <div class="det">${html(m.objetivo)}</div><div class="det tenue" style="margin-top:4px">${detalle(m)}</div>
    <div class="acciones">${listo ? `<button class="boton" data-ver="${i}">Visualizar y analizar</button>` : `<button class="boton" data-orden="${i}">Cómo ejecutarla</button>`}
      <button class="boton sec" data-editar="${i}">Editar</button></div>
    <div data-hueco="${i}"></div></div>`;
}

/** Misiones: punto de partida, propuestas inspiradas en misiones espia y propias.
 *  Todas se ven, se editan y se duplican igual. */
export function cajonMisiones(cuerpo, app) {
  const lista = app.misiones;
  const grupos = Object.keys(GRUPOS).filter((g) => lista.some((m) => m.grupo === g));
  cuerpo.innerHTML = `<p>Cada órbita de una misión es un caso <b>trayectoria</b> calculado por GMAT con nuestro GBS. <b>Editar</b> cambia órbitas, simulación y análisis.</p>` +
    grupos.map((g) => `<div class="grupo-misiones">${GRUPOS[g]}</div>` + lista.map((m, i) => (m.grupo === g ? tarjetaMision(m, i, app) : "")).join("")).join("") +
    `<div class="tarjeta" data-disenar="1"><h3>Molniya personalizada</h3><div class="det">Un caso suelto desde el diseñador orbital: elementos o altitudes de perigeo y apogeo.</div></div>`;
  cuerpo.querySelectorAll("[data-ver]").forEach((b) => b.onclick = () => app.cargarMision(lista[b.dataset.ver]));
  cuerpo.querySelectorAll("[data-editar]").forEach((b) => b.onclick = () => app.editarMision(lista[b.dataset.editar]));
  cuerpo.querySelectorAll("[data-orden]").forEach((b) => b.onclick = () => {
    const m = lista[b.dataset.orden];
    const faltan = specs(m).filter((s) => buscar(app.casos, s)?.estado !== "completada");
    cuerpo.querySelector(`[data-hueco="${b.dataset.orden}"]`).innerHTML = `<div class="nota">Lanza estos ${faltan.length} casos con el MCP (o en PowerShell, como en el Diseñador). La misión se carga sola al terminar.</div>` +
      faltan.map((s) => `<pre class="orden">${ordenes(s, app.base[s.base]).mcp}</pre>`).join("");
    app.esperarMision(m);
  });
  cuerpo.querySelector("[data-disenar]").onclick = () => app.menu.abrir("disenador");
}

export function cajonSimulaciones(cuerpo, app) {
  const casos = [...app.casos].sort((a, b) => a.nombre.localeCompare(b.nombre));
  const filtro = (app.filtroSimulaciones ?? "").toLowerCase();
  const vistos = casos.filter((c) => !filtro || `${c.nombre} ${describir(c.caso)}`.toLowerCase().includes(filtro));
  cuerpo.innerHTML = `<p>Casos con trayectoria en <span class="mono">resultados/</span> (${casos.length}). <b>Ver</b> lo carga; <b>Comparar</b> superpone su órbita a la actual.</p>
    <input class="filtro" id="s-filtro" placeholder="Filtrar: GBS, PrinceDormand, J2, Molniya_raan270…" value="${html(app.filtroSimulaciones ?? "")}">` +
    (casos.length ? "" : `<p>Ninguno todavía: prepara uno en el Diseñador.</p>`) +
    casos.map((c, i) => !vistos.includes(c) ? "" : `<div class="tarjeta ${app.actual?.nombre === c.nombre ? "actual" : ""}">
      <h3><span class="chip ${c.estado}">${ESTADO[c.estado]}</span></h3>
      <div class="det">${describir(c.caso)}<br><span class="mono" style="font-size:10.5px">${c.estudio}/${c.nombre}</span></div>
      <div class="acciones">${c.estado === "completada" ? `<button class="boton" data-ver="${i}">Ver</button>
        <button class="boton sec" data-comp="${i}">${app.comparado?.nombre === c.nombre ? "Quitar comparación" : "Comparar"}</button>` : ""}</div></div>`).join("");
  const f = cuerpo.querySelector("#s-filtro");
  f.oninput = () => { app.filtroSimulaciones = f.value; cajonSimulaciones(cuerpo, app); const g = cuerpo.querySelector("#s-filtro"); g.focus(); g.setSelectionRange(g.value.length, g.value.length); };
  cuerpo.querySelectorAll("[data-ver]").forEach((b) => b.onclick = () => app.cargar(casos[b.dataset.ver]));
  cuerpo.querySelectorAll("[data-comp]").forEach((b) => b.onclick = () => {
    const c = casos[b.dataset.comp];
    app.comparar(app.comparado?.nombre === c.nombre ? null : c);
  });
}

export function cajonResultados(cuerpo, app) {
  if (!app.tray) { cuerpo.innerHTML = `<p>Carga una simulación para ver sus resultados.</p>`; return; }
  const { tray, datos, extremos, coherencia: k, interpolacion } = app;
  const cont = datos.contadores, pasos = tray.pasos();
  cuerpo.innerHTML = seccionAnalisis(app) + `
    <p>${describir(app.actual.caso)}</p>
    <table class="mini"><tr><th>Integrador (consola de GMAT)</th><th></th></tr>
      <tr><td>Evaluaciones de F</td><td>${n(cont.evals)}</td></tr>
      <tr><td>Intentos / aceptados / rechazados</td><td>${n(cont.intentos)} / ${n(cont.aceptados)} / ${n(cont.rechazados)}</td></tr>
      <tr><td>Tiempo del integrador</td><td>${n(cont.t_integrador_s, 3)} s</td></tr>
      <tr><td>Tiempo total de GMAT</td><td>${n(datos.tiempoGmat, 3)} s</td></tr>
      <tr><td>Pasos (filas − 1)</td><td>${n(pasos.n)}</td></tr>
      <tr><td>Paso mínimo / máximo</td><td>${n(pasos.min, 1)} / ${n(pasos.max, 1)} s</td></tr></table>
    <table class="mini"><tr><th>Extremo</th><th>T+</th><th>Altitud [km]</th></tr>
      ${extremos.slice(0, 14).map((x) => `<tr><td>${x.tipo}</td><td>${duracion(x.t)}</td><td>${n(x.altitud, 2)}</td></tr>`).join("")}
      ${extremos.length > 14 ? `<tr><td colspan="3" class="tenue">… ${extremos.length - 14} más</td></tr>` : ""}</table>
    <table class="mini"><tr><th>Coherencia de la visualización</th><th>máx.</th></tr>
      <tr><td>|r| ECI − |r| ECEF (filas de GMAT)</td><td>${k.dNorma.toExponential(1)} km</td></tr>
      <tr><td>Curva dibujada − nodos de GMAT</td><td>${k.dNodo.toExponential(1)} km</td></tr>
      <tr><td>Tierra girada θ = RA − lon frente a ECI</td><td>${n(k.dGiro, 2)} km</td></tr>
      ${interpolacion ? `<tr><td>Interpolación frente a GMAT denso (${interpolacion.ref}), en T+ ${duracion(interpolacion.tMax)}</td><td>${n(interpolacion.max, 2)} km</td></tr>` : ""}
    </table>
    <p class="nota">La altitud de los extremos es |r| − R sobre la curva de GMAT. El giro θ desprecia precesión, nutación y movimiento del polo: la fila de arriba dice cuánto se separa por eso la Tierra dibujada (no afecta a la traza, que usa EarthFixed de GMAT). La curva entre pasos es un Hermite cúbico con la posición y la velocidad de GMAT: su error crece en el perigeo, donde los pasos del GBS son largos para lo deprisa que gira el satélite. Para una curva más fiel, lanza el caso con un paso máximo menor (paso_max_s).</p>`;
}

/** Analisis del expediente cargado: objetivo, grafica, datos, ventanas y nota. */
function seccionAnalisis(app) {
  const m = app.mision, a = app.analisis;
  if (!m || !a) return "";
  return `<div class="analisis"><div class="exp-codigo">${html(m.codigo)} · ANÁLISIS</div><h3 class="an-titulo">${html(m.titulo)}</h3>
    <p>${html(m.objetivo)}</p><div class="pres-acciones"><button class="boton sec" id="an-editar">Editar misión</button></div><div class="an-grafica" id="an-grafica"></div>
    ${a.tabla ? `<table class="mini"><tr>${a.tabla.cabecera.map((c) => `<th>${c}</th>`).join("")}</tr>${a.tabla.filas.map((f) => `<tr>${f.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</table>` : ""}
    ${a.datos ? `<table class="mini">${a.datos.map(([k, v]) => `<tr><td>${k}</td><td>${v}</td></tr>`).join("")}</table>` : ""}
    ${a.ventanas?.length ? `<table class="mini"><tr><th>${a.tituloVentanas ?? "Ventana completa"}</th><th>inicio</th><th>duración</th></tr>${a.ventanas.slice(0, 8).map((w, i) =>
      `<tr><td>${i + 1}</td><td>T+ ${duracion(w.ini)}</td><td>${(w.dur / 3600).toFixed(2)} h</td></tr>`).join("")}</table>` : ""}
    <p class="nota">${a.nota}</p></div>`;
}

/** Dibuja la grafica del analisis cuando el cajon ya esta en pantalla. */
export function graficaAnalisis(cuerpo, app) {
  const caja = cuerpo.querySelector("#an-grafica"), a = app.analisis;
  if (!caja || !a) return;
  cuerpo.querySelector("#an-editar")?.addEventListener("click", () => app.editarMision(app.mision));
  if (a.serie) app.graficaMision = lineas(caja, { ...a.serie, alClic: (tDias) => app.barra.ir(tDias * 86400) });
  else if (a.barras) { barras(caja, a.barras, a.etiquetaBarras); app.graficaMision = null; }
  app.graficaMision?.marcar(app.barra.t / 86400);
}
