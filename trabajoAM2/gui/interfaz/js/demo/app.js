// Interfaz de la demo: cuatro vistas, una por conclusion, y la peticion en
// lenguaje natural. No calcula fisica: dibuja lo que GMAT ha escrito en
// resultados/ y, con servir.py, lanza GMAT desde los botones.
//
//   1 El GBS en la Molniya   GBS y PD78 sobre la misma orbita, con sus pasos
//   2 Frente a GMAT          E8: error frente a evaluaciones y tabla a igual error
//   3 En paralelo            el lote de 8 casos con 1 y 4 procesos (se puede relanzar)
//   4 Madrid                 la orbita de la aplicacion, con SAT VIEW
//   5 Misiones               por que una Molniya y su cobertura del Artico, y las
//                            misiones 001-004 (POLAR WATCH, EAGLE EYE, GHOST ORBIT,
//                            BLACK SHADOW); analisis geometrico sobre GMAT
//   ✦ Mision pedida          lo que haya calculado una peticion en lenguaje natural

import * as THREE from "three";
import { RESULTADOS, leerCaso, leerEstado, leerResultado } from "../datos/fuente.js";
import { leerReportFile } from "../datos/reportfile.js";
import { Trayectoria } from "../datos/trayectoria.js";
import { aEscena } from "../marcos/marcos.js";
import { Escena } from "../vista3d/escena.js";
import { Tierra } from "../vista3d/tierra.js";
import { Orbita } from "../vista3d/orbita.js";
import { Traza } from "../traza/traza.js";
import { VistaSatelite } from "../vista3d/vista_satelite.js";
import { BarraTiempo } from "../ui/barra_tiempo.js";
import { num, cientifico, html } from "../ui/formato.js";
import { graficaLogLog, graficaReparto, asignarCarriles } from "./svg.js";
import { analizar } from "../misiones/analisis.js";

const ELEV_MIN = 10;
const R_TIERRA = 6378.1363;
// Los casos de las vistas 1, 4 y 5 (misma orbita que la aplicacion). PD78 va a 1e-9
// porque asi su error es del mismo orden que el del GBS a 1e-11 (E8): los pasos se
// comparan a igual error, no a igual tolerancia.
const DEMO = [
  { orbita: "Molniya_Madrid", modelo: "completo", integrador: "GBS", tolerancia: 1e-11, dias: 2 },
  { orbita: "Molniya_Madrid", modelo: "completo", integrador: "PrinceDormand78Contado", tolerancia: 1e-9, dias: 2 },
];
const COLOR = { GBS: "#3d8bff", GBS_k3: "#46d9e6", PD78: "#3ddc97", RK89: "#ffb547" };
const MOLNIYA = { orbita: "Molniya", modelo: "J2", integrador: "GBS", tolerancia: 1e-11, dias: 2 };
// Orbita de GHOST ORBIT: a, e, i dados por el grupo; RAAN, AOP y TA los de SJ31 del catalogo.
const GHOST = { ...MOLNIYA, orbita: "SJ31", sma: 27323, ecc: 0.69362, inc: 63.4818 };
const MADRID = { tipo: "estacion", nombre: "Madrid", lat: 40.4168, lon: -3.7038, elevMin: 10 };
// Misiones de la vista 5, con la misma Molniya de Madrid: cada orbita es un caso
// 'trayectoria' de GMAT; el analisis (misiones/analisis.js) es geometrico (Tierra
// esferica) sobre los estados de GMAT.
const MISIONES = {
  porque: { titulo: "¿Por qué una Molniya?", sub: "Frente a un geoestacionario sobre Madrid · modelo completo · 2 días · elevación > 10°",
    analisis: MADRID, orbitas: [
      { nombre: "Molniya de Madrid", spec: DEMO[0] },
      { nombre: "Geoestacionario sobre Madrid", spec: { ...DEMO[0], orbita: "GEO_Madrid" } }] },
  artico: { titulo: "Cobertura del Ártico", sub: "Molniya de Madrid · modelo completo · 2 días",
    analisis: { tipo: "polar", latMin: 50, latCasquete: 60, elevMin: 10 },
    orbitas: [{ nombre: "Molniya de Madrid", spec: DEMO[0] }] },
  // Propuestas inspiradas en misiones espia: las mismas que la interfaz completa
  // (misiones/predefinidas.js), sobre la Molniya del catalogo.
  polar: { grupo: "espia", codigo: "MISIÓN 001", titulo: "POLAR WATCH", inspiracion: "Molniya soviética",
    objetivo: "Cuánto tiempo permanece el satélite sobre las altas latitudes y cómo varía su cobertura del casquete polar. Ideal para empezar.",
    sub: "Molniya del catálogo · J2 · 5 días",
    analisis: { tipo: "polar", latMin: 50, latCasquete: 60, elevMin: 10 },
    orbitas: [{ nombre: "Molniya", spec: { ...MOLNIYA, dias: 5 } }] },
  eagle: { grupo: "espia", codigo: "MISIÓN 002", titulo: "EAGLE EYE", inspiracion: "sistema Oko",
    objetivo: "Misión ficticia de observación de una gran región terrestre (Europa): qué parte se ve y sus ventanas de visibilidad completa.",
    sub: "Molniya con RAAN 270° · J2 + Sol + Luna · 4 días · Europa 36–60° N, 10° W–30° E",
    analisis: { tipo: "region", nombre: "Europa", lat0: 36, lat1: 60, lon0: -10, lon1: 30, paso: 4, elevMin: 10 },
    orbitas: [{ nombre: "Molniya RAAN 270°", spec: { ...MOLNIYA, modelo: "J2_sol_luna", raan: 270, dias: 4 } }] },
  ghost: { grupo: "espia", codigo: "MISIÓN 003", titulo: "GHOST ORBIT", inspiracion: "Shijian-21",
    objetivo: "Evolución natural de una órbita de inspección junto a un objeto espacial ficticio, sin maniobras de aproximación: cómo cambia la distancia entre ambos.",
    sub: "Objeto: a = 27 323 km, e = 0,69362, i = 63,4818° (perigeo 1 993 km, apogeo 39 896 km, 12 h 29 min; Ω, ω y ν de SJ31) · Inspector: a + 0,2 km y ν + 0,01° · J2 · 3 días · paso máximo 60 s · en gris, el cinturón geoestacionario (3 satélites a 120°)",
    analisis: { tipo: "inspeccion" }, cifras: [0, 1, 2, 3, 4],
    orbitas: [{ nombre: "Objeto", spec: { ...GHOST, dias: 3, paso_max: 60 } },
      { nombre: "Inspector", spec: { ...GHOST, dias: 3, paso_max: 60, sma: GHOST.sma + 0.2, ta: 0.01 } },
      // Geoestacionarios de referencia (GEO_Madrid del catalogo, desplazado en
      // anomalia verdadera): solo se dibujan, el analisis usa objeto e inspector.
      { nombre: "GEO 3,7° W", color: "#8a96a8", spec: { ...MOLNIYA, orbita: "GEO_Madrid", dias: 3 } },
      { nombre: "GEO 116,3° E", color: "#8a96a8", spec: { ...MOLNIYA, orbita: "GEO_Madrid", dias: 3, ta: 36.76 } },
      { nombre: "GEO 123,7° W", color: "#8a96a8", spec: { ...MOLNIYA, orbita: "GEO_Madrid", dias: 3, ta: 156.76 } }] },
  shadow: { grupo: "espia", codigo: "MISIÓN 004", titulo: "BLACK SHADOW", inspiracion: "misión ficticia propia",
    objetivo: "Comparar cuatro órbitas elípticas y su capacidad de observación regional sobre Madrid.",
    sub: "Todas con RAAN 270° · J2 · 2 días · elevación > 10°",
    analisis: MADRID,
    orbitas: [
      { nombre: "Molniya", spec: { ...MOLNIYA, raan: 270 } },
      { nombre: "SJ31", spec: { ...MOLNIYA, orbita: "SJ31", raan: 270 } },
      { nombre: "Molniya ω = 0°", spec: { ...MOLNIYA, raan: 270, aop: 0 } },
      { nombre: "Tipo Tundra", spec: { ...MOLNIYA, sma: 42164.17, ecc: 0.27, raan: 270 } }] },
};
const GRUPOS_MISION = { madrid: "MOLNIYA PARA MADRID", espia: "PROPUESTAS INSPIRADAS EN MISIONES ESPÍA" };
const ELEMENTOS = ["sma", "ecc", "inc", "raan", "aop", "ta"];
const COLORES_PEDIDO = ["#ff8a3d", "#b48cff", "#3ddc97"];
const $ = (id) => document.getElementById(id);

/** Nombre de carpeta que da gbs_gmat a un caso (Caso.nombre), con el sufijo que
 *  pone propagar cuando cambian elementos de la orbita ({v:g} de Python). */
function nombreCaso(s) {
  const [m, e] = s.tolerancia.toExponential(0).split("e");          // como f"{tol:.0e}": 1e-09 -> 1em09
  const tol = `${m}e${Number(e) < 0 ? "m" : "+"}${String(Math.abs(Number(e))).padStart(2, "0")}`;
  const g = (v) => String(Number(Number(v).toPrecision(6)));
  const cambios = ELEMENTOS.filter((k) => s[k] != null).map((k) => `${k}${g(s[k])}`);
  const orbita = cambios.length ? `${s.orbita}_${cambios.join("_")}` : s.orbita;
  const max = s.paso_max ? `_max${g(s.paso_max)}` : "";              // Caso._opciones: paso maximo distinto del catalogo
  return `${orbita}_${s.modelo}_${s.integrador}_${tol}${max}_trayectoria_${s.dias}d`;
}

async function caso(nombre, estudio = "mcp") {
  const c = { estudio, nombre, url: new URL(`${estudio}/${encodeURIComponent(nombre)}/`, RESULTADOS) };
  return { ...c, ...(await leerEstado(c)) };
}

async function json(ruta) {
  const t = await leerResultado(ruta);
  return t ? JSON.parse(t) : null;
}

function csv(texto) {
  if (!texto) return [];
  const [cab, ...filas] = texto.trim().split(/\r?\n/).map((l) => l.split(","));
  return filas.map((f) => Object.fromEntries(cab.map((k, i) => [k, isNaN(Number(f[i])) ? f[i] : Number(f[i])])));
}

const mediana = (v) => { const s = [...v].sort((a, b) => a - b), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
const veces = (a, b) => `${num(a / b, 1)}×`;

// ------------------------------------------------------------------ servidor
const api = {
  async estado() {
    try { const r = await fetch("/api/estado", { cache: "no-store" }); return r.ok ? r.json() : null; } catch { return null; }
  },
  async orden(ruta, datos) {
    const r = await fetch(ruta, { method: "POST", headers: { "Content-Type": "application/json", "X-Demo-GBS": "1" },
      body: JSON.stringify(datos) });
    return r.json();
  },
};

class Demo {
  constructor() {
    this.escena = new Escena($("lienzo"));
    this.barra = new BarraTiempo({ alCambiar: (t) => this.alCambiarTiempo(t) });
    this.vistaSat = new VistaSatelite(this.escena, $("hud-sat"));
    this.camara = "orbita"; this.marco = "eci"; this.misionActual = "porque";
    document.querySelectorAll("[data-marco]").forEach((b) => (b.onclick = () => this.ponerMarco(b.dataset.marco)));
    document.querySelectorAll("[data-vista]").forEach((b) => (b.onclick = () => this.ir(b.dataset.vista)));
    document.querySelectorAll("[data-camara]").forEach((b) => (b.onclick = () => this.ponerCamara(b.dataset.camara)));
    $("pedir").onsubmit = (e) => { e.preventDefault(); this.pedir(); };
    this.reloj = performance.now();
    requestAnimationFrame((t) => this.bucle(t));
  }

  async iniciar() {
    this.servidor = await api.estado();          // null: http.server simple, sin ordenes
    if (!this.servidor) {
      $("pedir-texto").disabled = $("pedir-boton").disabled = true;
      $("pedir-texto").placeholder = "Lanza la interfaz con servir.py para poder pedir misiones";
    }
    this.tierra = new Tierra(this.escena.scene, R_TIERRA);
    this.orbita = new Orbita(this.escena.scene);
    this.traza = new Traza(this.tierra);
    await this.ir("molniya");
  }

  // ------------------------------------------------------------- vistas
  async ir(vista) {
    this.vista = vista;
    clearInterval(this.sondeo);
    document.querySelectorAll("[data-vista]").forEach((b) => b.classList.toggle("activo", b.dataset.vista === vista));
    $("aviso").textContent = "";
    const en3d = ["molniya", "madrid", "misiones", "pedida"].includes(vista);
    $("lamina").classList.toggle("oculto", en3d);
    for (const id of ["barra", "leyenda", "pestanas", "selector-marco"]) $(id).classList.toggle("oculto", !en3d);
    this.tierra?.ponerZonas([]);
    if (vista !== "madrid") this.ponerCamara("orbita");        // solo Madrid empieza en SAT VIEW
    await { molniya: () => this.vistaMolniya(), gmat: () => this.vistaGmat(), procesos: () => this.vistaProcesos(),
      madrid: () => this.vistaMadrid(), misiones: () => this.vistaMisiones(), pedida: () => this.vistaPedida() }[vista]();
  }

  async casosDemo() {
    return Promise.all(DEMO.map((s) => caso(nombreCaso(s))));
  }

  /** Si faltan los casos de la demo, ofrece calcularlos en GMAT. */
  async faltanCasos(casos, titulo, specs = DEMO, cabecera = "") {
    if (casos.every((c) => c.estado === "completada")) return false;
    this.orbita.visible(false);
    this.tray = null; this.estadoActual = null; this.cargado = null;
    const faltan = specs.filter((s, i) => casos[i].estado !== "completada");
    this.panel(titulo, "", `${cabecera}<p class="nota">Faltan ${faltan.length} caso${faltan.length > 1 ? "s" : ""} de GMAT de esta vista.</p>
      ${this.servidor ? `<button class="boton accion" id="calcular">Calcular en GMAT</button>`
      : `<p class="nota">Lanza la interfaz con <span class="mono">servir.py</span> para calcularlos desde aquí.</p>`}`);
    const b = $("calcular");
    if (b) b.onclick = async () => {
      const r = await api.orden("/api/caso", { casos: faltan });
      if (r.error) { $("aviso").textContent = r.error; return; }
      b.disabled = true; b.textContent = "GMAT calculando…";
      this.esperar(() => this.ir(this.vista));
    };
    return true;
  }

  async vistaMolniya() {
    const [gbs, pd] = await this.casosDemo();
    if (await this.faltanCasos([gbs, pd], "El GBS en la Molniya")) return;
    const datos = await this.cargar3D(gbs, [{ c: pd, nombre: "PrinceDormand78 (sus pasos en verde)", color: "#3ddc97", nodos: true }]);
    const g = datos.principal.contadores, p = datos.extras[0].contadores;
    const fila = -2 + Math.sqrt(1 + g.evals / g.intentos);
    this.leyenda([["l-nodo", "Pasos del GBS"], ["l-comp", "PrinceDormand78 y sus pasos", "#3ddc97"]]);
    this.panel("El GBS en la Molniya", "Molniya de Madrid · modelo completo · 2 días · GBS a 1e-11 y PD78 a 1e-9, que dan un error del mismo orden (E8)", [
      this.cifra(veces(p.aceptados, g.aceptados), `menos pasos que PrinceDormand78 para un error parecido (${num(g.aceptados)} frente a ${num(p.aceptados)})`, true),
      this.cifra(`≈ ${num(2 * fila + 2)}`, "orden medio del GBS: sube y baja en cada paso"),
      this.cifra(`${num(g.evals)} / ${num(p.evals)}`, "evaluaciones de F: GBS / PrinceDormand78"),
    ].join(""));
  }

  async vistaMadrid() {
    const [gbs] = await this.casosDemo();
    if (await this.faltanCasos([gbs], "Madrid")) return;
    await this.cargar3D(gbs, []);
    const apogeo = this.tray.extremos().find((x) => x.tipo === "apogeo");
    if (apogeo) this.barra.ir(apogeo.t);              // empieza donde Madrid lo ve
    this.ponerCamara("satelite");
    this.leyenda([["l-orbita", "Molniya de Madrid (GMAT, GBS)"], ["l-traza", "Traza terrestre"]]);
    const [diseno, res, tiempos] = await Promise.all([leerResultado("scripts/a1_disenar_semieje/diseno.txt"),
      leerResultado("aplicacion/resumen.csv"), leerResultado("aplicacion_tiempos/tiempos.csv")]);
    const sma = diseno ? leerReportFile(diseno).columnas.sma_sol?.[0] : null;
    const fila = csv(res).find((f) => f.variante === "GBS_1em11");
    const t = csv(tiempos).filter((f) => f.localizador === "True" || f.localizador === true);
    const med = (v) => mediana(t.filter((f) => f.variante === v).map((f) => f.t_gmat_s));
    const cifras = [
      this.cifra(`${num(sma, 1)} km`, "semieje que da el targeter de GMAT para que la traza no derive", true),
      fila ? this.cifra(`${num(fila.horas_dia_media, 1)} h/día`, "de servicio a Madrid durante un año (ContactLocator, > 10°)") : "",
      fila ? this.cifra(`${num(fila.dif_ventanas_mediana_s, 1)} s`, "entre las ventanas del GBS y las de PrinceDormand78 (mediana)") : "",
      t.length ? this.cifra(`${num(med("GBS_1em11"), 1)} / ${num(med("PD78_1em09"), 1)} s`, "un año en GMAT con las ventanas al segundo: GBS a 1e-11 / PrinceDormand78 a 1e-9") : "",
    ];
    this.panel("Madrid", "Un satélite Molniya para Madrid, resuelto en GMAT con nuestro GBS", cifras.join(""));
  }

  async vistaGmat() {
    const d = await json("e8_comparativa/comparativa.json");
    if (!d) { this.lamina("Frente a GMAT", "Falta resultados/e8_comparativa: ejecuta integradores\\estudios\\e8_comparativa.py"); return; }
    const OBJ = 1e-3;
    const claves = Object.keys(d.nombres).filter((k) => COLOR[k]);     // solo nuestro GBS, PD78 y RK89
    const series = claves.map((k) => ({ nombre: d.nombres[k], color: COLOR[k],
      puntos: d.casos.filter((c) => c.clave === k && c.err_real_km > 0).sort((a, b) => b.accuracy - a.accuracy).map((c) => [c.evals, c.err_real_km]) }));
    const igual = Object.fromEntries(d.igual_error.filter((f) => f.error_km === OBJ).map((f) => [f.clave, f]));
    const filas = claves.map((k) => {
      const f = igual[k], llega = f && f.evals;
      return `<tr><td><i style="background:${COLOR[k]}"></i>${d.nombres[k]}</td>
        <td>${llega ? num(f.evals) : "—"}</td><td>${llega ? `${num(f.t_integrador_med_s, 2)} s` : ""}</td>
        <td>${llega ? num(f.aceptados) : ""}</td><td>${llega && f.evals_camino_critico ? num(f.evals_camino_critico) : (llega ? "—" : "")}</td></tr>`;
    }).join("");
    const L = $("lamina");
    L.innerHTML = `<h2>Nuestro GBS frente a los integradores de GMAT</h2>
      <p class="sub">Molniya de Madrid, modelo completo, 30 días. Error real frente a una referencia; cada punto es una tolerancia.</p>
      <div class="fila"><div id="g-error"></div>
      <div><p class="sub" style="margin-bottom:4px">Para un error de 1 m (10⁻³ km):</p>
      <table class="demo"><tr><th>Integrador</th><th>Evaluaciones</th><th>Tiempo</th><th>Pasos</th><th>Camino crítico*</th></tr>${filas}</table>
      <p class="tenue" style="font-size:11px;max-width:420px">* Evaluaciones seguidas si las filas del GBS se calculasen a la vez (estimado).</p></div></div>`;
    $("g-error").append(graficaLogLog({ series, banda: 3 * d.incertidumbre_km, xEtiqueta: "evaluaciones de F",
      yEtiqueta: "error real de posición [km]" }));
    const leyenda = series.map((s) => `<span style="margin-right:14px;white-space:nowrap;display:inline-block"><i style="display:inline-block;width:14px;border-top:2px solid ${s.color};vertical-align:middle;margin-right:6px"></i>${s.nombre}</span>`).join("");
    $("g-error").insertAdjacentHTML("beforeend", `<div class="tenue" style="font-size:11px;margin-top:6px;max-width:640px">${leyenda}</div>`);
    const g = igual.GBS, p = igual.PD78, k3 = igual.GBS_k3;
    this.panel("Frente a GMAT", "Para el mismo error (1 m)", [
      g && p ? this.cifra(veces(g.evals, p.evals), "más evaluaciones que PrinceDormand78: en serie gana el Runge–Kutta") : "",
      g && p ? this.cifra(veces(p.aceptados, g.aceptados), "menos pasos con el GBS", true) : "",
      g && k3 ? this.cifra(veces(k3.evals, g.evals), "más evaluaciones con la fila fija (orden 8): subir de orden compensa") : "",
      g && p && g.evals_camino_critico ? this.cifra(veces(p.evals, g.evals_camino_critico), "más corto que PD78 con las filas en paralelo (estimado)", true) : "",
    ].join(""));
  }

  async vistaProcesos(vivo = null) {
    const d = await json("serie_paralelo_procesos/reparto.json");
    const L = $("lamina");
    if (!vivo) {
      L.innerHTML = `<h2>Varios GMAT a la vez</h2>
        <p class="sub">8 Molniyas que solo cambian de plano, modelo completo, 30 días. Cada caso es un GMAT independiente.</p>
        <div class="acciones">${this.servidor ? `<button class="boton" data-p="1">Ejecutar con 1 proceso</button>
          <button class="boton" data-p="4">Ejecutar con 4 procesos</button><span class="tenue" id="p-estado"></span>`
          : `<span class="tenue">Con servir.py se puede relanzar aquí.</span>`}</div><div id="g-reparto"></div>`;
      L.querySelectorAll("[data-p]").forEach((b) => (b.onclick = () => this.lanzarProcesos(Number(b.dataset.p))));
    }
    if (!d) { $("g-reparto").innerHTML = `<p class="tenue">Falta resultados/serie_paralelo_procesos/reparto.json.</p>`; return; }
    const paneles = ["1", "4"].filter((n) => d.paneles[n]).map((n) => ({
      titulo: `${n} proceso${n === "1" ? "" : "s"} (medido)`, fin: Math.max(...d.paneles[n].map((b) => b.fin_s)),
      barras: d.paneles[n].map((b, i) => ({ carril: b.proceso, a: b.inicio_s, b: b.fin_s, etiqueta: b.caso, color: i })) }));
    if (vivo) paneles.push(vivo);
    $("g-reparto").replaceChildren(graficaReparto({ paneles, tmax: Math.max(15, ...paneles.map((p) => p.fin ?? 0)) }));
    const t1 = mediana(d.tiempos_total_s["1"]), t4 = mediana(d.tiempos_total_s["4"]);
    this.panel("En paralelo", `Mediana de ${d.tiempos_total_s["1"].length} repeticiones`, [
      this.cifra(`${num(t1, 1)} → ${num(t4, 1)} s`, "el lote de 8 casos con 1 y con 4 procesos"),
      this.cifra(veces(t1, t4), "más rápido con 4 procesos (ideal: 4×)", true),
      this.cifra(d.identicos ? "idénticos" : "DISTINTOS", "resultados en serie y en paralelo"),
    ].join(""));
  }

  async lanzarProcesos(n) {
    const r = await api.orden("/api/procesos", { procesos: n });
    if (r.error) { $("p-estado").textContent = r.error; return; }
    document.querySelectorAll("[data-p]").forEach((b) => (b.disabled = true));
    const pintar = (e) => {
      const casos = e.progreso?.casos ?? [];
      const t0 = Math.min(...casos.filter((c) => c.inicio).map((c) => c.inicio), e.ahora ?? Infinity);
      const ahora = e.progreso?.ahora ?? Date.now() / 1000;
      const barras = asignarCarriles(casos.map((c, i) => ({ ...c, i })).filter((c) => c.inicio)
        .map((c) => ({ a: c.inicio - t0, b: (c.fin ?? ahora) - t0, etiqueta: c.caso.replace("Molniya_W", "Ω=") + "°",
          color: c.i, corriendo: c.estado === "corriendo" })));
      const hechos = casos.filter((c) => c.estado === "hecho").length;
      $("p-estado").textContent = e.ocupado ? `GMAT: ${hechos} de ${casos.length} casos` :
        (e.error ? e.error : `Terminado en ${num(e.segundos_total, 1)} s`);
      this.vistaProcesos({ titulo: `${n} proceso${n === 1 ? "" : "s"} (ahora)`, procesos: n, barras,
        fin: e.ocupado ? null : e.segundos_total });
    };
    this.esperar(() => document.querySelectorAll("[data-p]").forEach((b) => (b.disabled = false)),
      (e) => { if (this.vista === "procesos") pintar(e); }, 300);
  }

  async vistaMisiones() {
    const m = MISIONES[this.misionActual];
    const boton = ([id, x]) => `<button class="boton${id === this.misionActual ? "" : " sec"}" data-m="${id}">${x.codigo
      ? `<span class="codigo">${x.codigo}</span> ` : ""}${x.titulo}</button>`;
    const selector = Object.entries(GRUPOS_MISION).map(([g, nombre]) => `<div class="grupo-mision">${nombre}</div>
      <div class="selector">${Object.entries(MISIONES).filter(([, x]) => (x.grupo ?? "madrid") === g).map(boton).join("")}</div>`).join("");
    const ficha = m.objetivo ? `<div class="ficha-mision"><div class="tenue">Inspiración: ${m.inspiracion}</div>
      <p>${m.objetivo}</p></div>` : "";
    const conectar = () => document.querySelectorAll("[data-m]").forEach((b) => (b.onclick = () => { this.misionActual = b.dataset.m; this.ir("misiones"); }));
    const specs = m.orbitas.map((o) => o.spec);
    const casos = await Promise.all(specs.map((s) => caso(nombreCaso(s))));
    if (await this.faltanCasos(casos, "Misiones", specs, selector + ficha)) { conectar(); return; }
    const colorDe = (i) => m.orbitas[i + 1].color ?? COLORES_PEDIDO[i % 3];
    const extras = casos.slice(1).map((c, i) => ({ c, nombre: m.orbitas[i + 1].nombre, color: colorDe(i) }));
    const datos = await this.cargar3D(casos[0], extras);
    const principal = { tray: this.tray, extremos: this.tray.extremos(), caso: casos[0].caso, contadores: datos.principal.contadores };
    const otros = datos.extras.map((x) => ({ nombre: x.nombre, tray: x.tray, color: x.color }));
    const r = analizar({ orbitas: m.orbitas, analisis: m.analisis }, principal, otros);
    this.tierra.ponerZonas(r?.zonas ?? []);
    this.leyenda([["l-orbita", m.orbitas[0].nombre], ...m.orbitas.slice(1).map((o, i) => ["l-comp", o.nombre, colorDe(i)]),
      ...(r?.zonas?.some((z) => z.tipo !== "punto") ? [["l-zona", "Zona de la misión"]] : [])]);
    const cifras = r?.tabla && m.orbitas.length > 1
      ? r.tabla.filas.map((f, i) => this.cifra(`${num(Number(f[1]), 1)} h/día`, `${f[0]} · elevación máxima ${f[2].replace(".", ",")}`, i === 0))
      : (m.cifras ?? [0, 1, 3]).map((j) => r?.datos?.[j]).filter(Boolean).map(([k, v], i) => this.cifra(v.replaceAll(".", ","), k, i === 0));
    const titulo = m.codigo ? `${m.codigo} · ${m.titulo}` : m.titulo;
    this.panel("Misiones", "", `${selector}${ficha}<p class="nota" style="margin:10px 0 4px"><b>${titulo}</b> · ${m.sub}</p>${cifras.join("")}`);
    conectar();
  }

  // --------------------------------------------------- lenguaje natural
  async pedir() {
    const texto = $("pedir-texto").value.trim();
    if (!texto) return;
    const r = await api.orden("/api/pedir", { texto });
    const caja = $("pedir-estado");
    caja.classList.remove("oculto");
    if (r.error) { caja.innerHTML = `<span class="err">${html(r.error)}</span>`; return; }
    $("pedir-boton").disabled = true;
    const pintar = (e) => {
      const pasos = (e.eventos ?? []).filter((x) => x.tipo === "herramienta")
        .map((x) => `<div class="paso">→ ${x.nombre}(${Object.entries(x.entrada).map(([k, v]) => `${k}=${v}`).join(", ")})</div>`).join("");
      caja.innerHTML = `<button class="cerrar" title="Cerrar">×</button><div class="tenue">${html(e.texto ?? texto)}</div>${pasos}
        ${e.ocupado ? `<div class="tenue">${html(e.mensaje ?? "Claude está preparando la misión…")}</div>` : ""}
        ${e.respuesta ? `<div class="resp">${html(e.respuesta)}</div>` : ""}${e.error ? `<div class="err">${html(e.error)}</div>` : ""}`;
      caja.querySelector(".cerrar").onclick = () => caja.classList.add("oculto");
    };
    this.esperar((e) => {
      $("pedir-boton").disabled = false;
      this.pedido = e;
      if (e.casos?.length) { $("m-pedida").classList.remove("oculto"); this.ir("pedida"); }
    }, pintar, 700, "sondeoPedido");
  }

  async vistaPedida() {
    const e = this.pedido;
    if (!e?.casos?.length) return;
    const unicos = [...new Map(e.casos.map((c) => [c.caso, c])).values()];
    const casos = await Promise.all(unicos.map((c) => caso(c.caso)));
    const listos = casos.filter((c) => c.estado === "completada");
    if (!listos.length) { $("aviso").textContent = "Los casos de la petición no tienen trayectoria."; return; }
    const datos = await this.cargar3D(listos[0], listos.slice(1).map((c, i) => ({ c, nombre: c.caso.orbita.nombre.replaceAll("_", " "), color: COLORES_PEDIDO[i % 3] })));
    this.leyenda([["l-orbita", listos[0].caso.orbita.nombre.replaceAll("_", " ")],
      ...listos.slice(1).map((c, i) => ["l-comp", c.caso.orbita.nombre.replaceAll("_", " "), COLORES_PEDIDO[i % 3]])]);
    const todos = [datos.principal, ...datos.extras];
    this.panel("Misión pedida", html(e.texto), `<p class="respuesta">${html(e.respuesta ?? "")}</p>` +
      listos.map((c, i) => this.cifra(`${num(todos[i].contadores.aceptados)} pasos`,
        `${html(c.caso.orbita.nombre.replaceAll("_", " "))} · ${c.caso.fuerzas.nombre} · ${c.caso.integrador.tipo} · ${c.caso.dias} d · ${num(todos[i].contadores.evals)} evaluaciones`)).join(""));
  }

  /** Sondea /api/estado hasta que el trabajo termina. */
  esperar(alTerminar, alAvanzar = null, ms = 1000, clave = "sondeo") {
    clearInterval(this[clave]);
    const vista = this.vista;
    this[clave] = setInterval(async () => {
      const e = await api.estado();
      if (!e) return;
      alAvanzar?.(e);
      if (!e.ocupado) {
        clearInterval(this[clave]);
        if (clave !== "sondeo" || this.vista === vista) alTerminar(e);
      }
    }, ms);
  }

  // ------------------------------------------------------------------ 3D
  async cargar3D(c, extras) {
    const leer = async (x) => { const d = await leerCaso(x); const tray = new Trayectoria(d.informe, x.caso); return { ...d, tray, muestras: tray.muestrear(60) }; };
    const principal = await leer(c);
    const otros = await Promise.all(extras.map(async (x) => ({ ...(await leer(x.c)), nombre: x.nombre, color: x.color, nodos: x.nodos })));
    this.tray = principal.tray;
    this.cargado = { principal, otros };
    this.orbita.ponerComparaciones(otros, this.marco);
    this.orbita.construir(this.tray, principal.muestras, this.tray.extremos(), this.marco);
    this.traza.construir(principal.muestras);
    this.barra.configurar(this.tray.duracion, (t) => this.tray.fechaUTC(t));
    this.encuadrar();
    return { principal, extras: otros };
  }

  encuadrar() {
    const caja = new THREE.Box3().setFromBufferAttribute(this.orbita.completa.geometry.attributes.position);
    for (const c of this.orbita.comparaciones) caja.union(new THREE.Box3().setFromBufferAttribute(c.linea.geometry.attributes.position));
    const r = this.tray.R / 1000;
    caja.expandByPoint(new THREE.Vector3(r, r, r)); caja.expandByPoint(new THREE.Vector3(-r, -r, -r));
    const centro = caja.getCenter(new THREE.Vector3()), radio = caja.getSize(new THREE.Vector3()).length() / 2;
    const cam = this.escena.camara, d = (radio / Math.sin((cam.fov * Math.PI) / 360)) * 1.02;
    const dir = cam.position.clone().sub(this.escena.controles.target).normalize();
    this.escena.controles.target.copy(centro);
    cam.position.copy(centro).addScaledVector(dir, d);
  }

  ponerMarco(m) {
    this.marco = m;
    document.querySelectorAll("[data-marco]").forEach((b) => b.classList.toggle("activo", b.dataset.marco === m));
    if (!this.cargado) return;
    this.orbita.ponerComparaciones(this.cargado.otros, m);
    this.orbita.construir(this.tray, this.cargado.principal.muestras, this.tray.extremos(), m);
    if (this.camara === "satelite") this.ponerCamara("satelite");
    this.alCambiarTiempo(this.barra.t);
  }

  ponerCamara(v) {
    this.camara = v;
    document.querySelectorAll("[data-camara]").forEach((b) => b.classList.toggle("activa", b.dataset.camara === v));
    const sat = v === "satelite";
    this.escena.activa = sat ? this.escena.camaraSat : this.escena.camara;
    $("hud-sat").classList.toggle("oculto", !sat);
    this.traza?.verHuella(sat);
    if (this.orbita) { this.orbita.grupo.visible = !sat; this.orbita.satelite.visible = !sat; this.orbita.flecha.visible = !sat; this.orbita.nadir.visible = !sat; }
    if (this.tray) this.alCambiarTiempo(this.barra.t);
  }

  alCambiarTiempo(t) {
    if (!this.tray || !this.tierra) return;
    const e = this.tray.estado(t);
    this.estadoActual = e;
    const theta = this.marco === "eci" ? e.theta : 0;
    let sol = null;
    if (e.sol) {
      sol = aEscena(...e.sol).normalize();
      if (this.marco === "ecef") sol.applyAxisAngle(new THREE.Vector3(0, 1, 0), -e.theta);
      this.escena.ponerSol(sol);
    }
    this.tierra.actualizar(theta, sol);
    this.traza.actualizar(e, ELEV_MIN);
    if (this.camara === "satelite") this.vistaSat.actualizar(e, this.marco, this.tray.R, this.traza.lambda, ELEV_MIN);
    this.tierra.escalarEtiquetas(this.camara === "satelite" ? this.escena.camaraSat.fov : 38);
  }

  bucle(ahora) {
    const dt = Math.min(0.1, (ahora - this.reloj) / 1000);
    this.reloj = ahora;
    this.barra.avanzar(dt);
    if (this.estadoActual && this.orbita?.muestras) {
      this.orbita.actualizar(this.estadoActual, this.marco, this.escena.camara);
      if (ahora - (this.ultimoAhora ?? 0) > 200) { this.pintarAhora(this.estadoActual); this.ultimoAhora = ahora; }
    }
    this.escena.render();
    requestAnimationFrame((t) => this.bucle(t));
  }

  // --------------------------------------------------------------- panel
  panel(titulo, sub, cuerpo) {
    const en3d = ["molniya", "madrid", "misiones", "pedida"].includes(this.vista);
    $("panel").innerHTML = `<div class="seccion"><h4>${titulo.toUpperCase()}</h4>${sub ? `<div class="nota">${sub}</div>` : ""}</div>${cuerpo}`
      + (en3d && this.tray ? `<div class="ahora" id="ahora"></div>` : "");
  }

  /** Estado del satelite en el instante de la barra (de las filas de GMAT, interpolado). */
  pintarAhora(e) {
    const el = $("ahora");
    if (!el) return;
    el.innerHTML = `<h4>AHORA</h4><div class="fila-ahora"><span>Altitud</span><b>${num(e.altitud, 0)} km</b></div>
      <div class="fila-ahora"><span>Velocidad</span><b>${num(e.v, 2)} km/s</b></div>
      <div class="fila-ahora"><span>Bajo el satélite</span><b>${num(Math.abs(e.latGeoc), 1)}° ${e.latGeoc >= 0 ? "N" : "S"} · ${num(Math.abs(e.lon), 1)}° ${e.lon >= 0 ? "E" : "W"}</b></div>`;
  }

  cifra(valor, texto, clave = false) {
    return `<div class="cifra-g${clave ? " clave" : ""}"><b>${valor}</b><span>${texto}</span></div>`;
  }

  leyenda(items) {
    $("leyenda").innerHTML = items.map(([cls, txt, color]) =>
      `<span><i class="${cls}"${color ? ` style="border-color:${color} !important"` : ""}></i>${txt}</span>`).join("");
  }

  lamina(titulo, mensaje) {
    $("lamina").innerHTML = `<h2>${titulo}</h2><p class="sub">${mensaje}</p>`;
    this.panel(titulo, "", "");
  }
}

const demo = new Demo();
window.demo = demo;
demo.iniciar().catch((e) => { $("aviso").textContent = `Error: ${e.message}`; console.error(e); });
