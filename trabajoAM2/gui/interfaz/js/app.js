// Arranque y coordinacion. No calcula fisica: lee los casos de resultados/,
// construye la Trayectoria con las filas de GMAT y reparte el instante
// seleccionado entre la vista 3D, la traza, la vista del satelite y el panel.
// Lo demas esta en sus modulos (ver LEEME.md): datos/, marcos/, vista3d/,
// traza/, misiones/, integradores/, presentacion/, estudios/ y ui/.

import * as THREE from "three";
import { comprobarServidor, listarCasos, leerCaso, leerDisenoMadrid } from "./datos/fuente.js";
import { Trayectoria } from "./datos/trayectoria.js";
import { comprobar, errorInterpolacion } from "./datos/coherencia.js";
import { Seguimiento } from "./datos/seguimiento.js";
import { aEscena } from "./marcos/marcos.js";
import { orbitasBase, buscar } from "./misiones/casos.js";
import { predefinidas, specs, COLORES_EXTRA } from "./misiones/predefinidas.js";
import * as almacen from "./misiones/almacen.js";
import { EditorMision } from "./misiones/editor.js";
import { analizar } from "./misiones/analisis.js";
import { Disenador } from "./misiones/disenador.js";
import * as mismoOrden from "./integradores/mismo_orden.js";
import { Presentacion } from "./presentacion/presentacion.js";
import { Escena } from "./vista3d/escena.js";
import { Tierra } from "./vista3d/tierra.js";
import { Orbita } from "./vista3d/orbita.js";
import { Traza } from "./traza/traza.js";
import { VistaSatelite } from "./vista3d/vista_satelite.js";
import { Panel } from "./ui/panel.js";
import { BarraTiempo } from "./ui/barra_tiempo.js";
import { Menu } from "./ui/menu.js";
import { cajonMisiones, cajonSimulaciones, cajonResultados, graficaAnalisis } from "./ui/cajones.js";
import { VistaEstudios } from "./estudios/vista_estudios.js";

const ELEV_MIN = 10;                   // grados, como el ContactLocator de datos_orbitas/aplicacion/
const SONDEO_MS = 3000;
const aviso = document.getElementById("aviso-central");

class App {
  constructor() {
    this.casos = []; this.base = {}; this.misiones = []; this.extras = [];
    this.marco = "eci"; this.vista = "orbita";
    this.confComparacion = { ...mismoOrden.POR_DEFECTO };
    this.seguimiento = new Seguimiento();
    this.presentacion = new Presentacion(this);
    this.escena = new Escena(document.getElementById("lienzo"));
    this.panel = new Panel(document.getElementById("panel"));
    this.barra = new BarraTiempo({ alCambiar: (t) => this.alCambiarTiempo(t) });
    this.menu = new Menu({
      presentacion: (c) => this.presentacion.render(c),
      misiones: (c) => cajonMisiones(c, this),
      editor: (c) => this.editor?.abrir(c, this.editando),
      disenador: (c) => this.disenador?.render(c),
      simulaciones: (c) => cajonSimulaciones(c, this),
      resultados: (c) => { cajonResultados(c, this); graficaAnalisis(c, this); },
    }, (px) => this.escena.desplazar(px));
    this.estudios = new VistaEstudios(document.getElementById("estudios"));
    const bInt = document.getElementById("b-integradores");
    bInt.onclick = () => (this.estudios.abierto ? this.estudios.cerrar() : (this.menu.cerrar(), this.estudios.abrir()));
    new MutationObserver(() => bInt.classList.toggle("activo", this.estudios.abierto))
      .observe(document.getElementById("estudios"), { attributes: true, attributeFilter: ["class"] });
    this.hud = document.getElementById("hud-sat");
    this.vistaSat = new VistaSatelite(this.escena, this.hud);
    document.querySelectorAll("[data-vista]").forEach((b) => b.onclick = () => this.ponerVista(b.dataset.vista));
    document.querySelectorAll("[data-marco]").forEach((b) => b.onclick = () => this.ponerMarco(b.dataset.marco));
    this.reloj = performance.now();
    this.ultimoPanel = 0;
    requestAnimationFrame((t) => this.bucle(t));
  }

  async iniciar() {
    if (!(await comprobarServidor())) {
      aviso.innerHTML = `No llego a <span class="mono">resultados/</span>.<br>Lanza el servidor <b>desde trabajoAM2</b>:<br>
        <span class="mono">python -m http.server 8000</span><br>y abre <span class="mono">http://localhost:8000/gui/interfaz/</span>`;
      this.panel.vacio("Sin conexión con resultados/.");
      return;
    }
    await this.recargarCasos();
    const k = this.casos[0]?.caso.constantes, R = k?.radio ?? 6378.1363, mu = k?.mu ?? 398600.4415;
    this.tierra = new Tierra(this.escena.scene, R);
    this.orbita = new Orbita(this.escena.scene);
    this.traza = new Traza(this.tierra);
    this.disenoMadrid = await leerDisenoMadrid();
    this.recargarMisiones();
    this.editor = new EditorMision({ base: this.base, R, mu, casos: () => this.casos,
      alGuardar: (m, faltan) => this.guardarMision(m, faltan),
      alRestaurar: (m) => { almacen.quitar(m.id); this.recargarMisiones(); this.menu.abrir("misiones"); },
      alDuplicar: (m) => { const c = almacen.duplicar(m); this.recargarMisiones(); this.editarMision(this.misiones.find((x) => x.id === c.id)); },
      alCerrar: () => this.menu.abrir("misiones") });
    this.disenador = new Disenador({ base: this.base, R, mu,
      presets: this.misiones.flatMap((m) => specs(m).map((s, i) => ({ titulo: `${m.titulo} · ${m.orbitas[i].nombre}`, spec: s }))),
      alPreparar: (s) => this.esperarCaso(s) });

    const p = new URLSearchParams(location.hash.slice(1));
    const pedido = this.casos.find((x) => x.nombre === p.get("caso"));
    const mision = this.misiones.find((m) => m.id === p.get("mision"));
    if (mision) await this.cargarMision(mision, !p.get("cajon"));
    else if (pedido) await this.cargar(pedido);
    else if (!(await this.cargarMisionId("clasica"))) {
      const c = this.casos.find((x) => x.estado === "completada");
      if (c) await this.cargar(c);
      else {
        aviso.innerHTML = `Todavía no hay ningún caso con trayectoria.<br>Abre <b>Diseñador orbital</b> o lanza con el MCP<br>
          <span class="mono">propagar(orbita='Molniya', modelo='J2', mision='trayectoria', dias=2)</span>`;
        this.panel.vacio("Sin casos con la misión trayectoria en resultados/.");
      }
    }
    this.aplicarEnlace(p);
    setInterval(() => this.sondear(), SONDEO_MS);
  }

  async recargarCasos() {
    this.casos = await listarCasos();
    this.base = orbitasBase(this.casos);
  }

  recargarMisiones() {
    this.misiones = almacen.combinar(predefinidas(this.base, this.disenoMadrid));
    if (this.mision) this.mision = this.misiones.find((m) => m.id === this.mision.id) ?? this.mision;
  }

  // ---------------------------------------------------------------- carga

  /** Carga un caso de GMAT. extras: [{ c, nombre, color, nodos }] (otras
   *  orbitas superpuestas); mision: la mision a la que pertenece (analisis). */
  async cargar(c, { extras = [], titulo = null, mision = null, abrirResultados = false } = {}) {
    if (!c) return false;
    aviso.textContent = "";
    const datos = await leerCaso(c);
    if (!datos.informe?.filas) { aviso.textContent = `El caso ${c.nombre} no tiene trayectoria todavía.`; return false; }
    this.seguimiento.cancelar();
    this.actual = c; this.datos = datos; this.mision = mision; this.analisis = null; this.graficaMision = null;
    this.comparado = null;
    this.extras = await Promise.all(extras.map(async (x) => ({ ...(await this.leerTray(x.c)), nombre: x.nombre, color: x.color, nodos: x.nodos })));
    this.tray = new Trayectoria(datos.informe, c.caso);
    this.muestras = this.tray.muestrear(60);
    this.extremos = this.tray.extremos();
    this.coherencia = comprobar(this.tray);
    this.interpolacion = await this.compararConDenso(c);
    if (mision) this.analisis = analizar(mision, { tray: this.tray, extremos: this.extremos, caso: c.caso, contadores: datos.contadores }, this.extras);
    this.tierra.ponerZonas(this.analisis?.zonas ?? []);
    this.reconstruir();
    this.panel.cargar({ c, tray: this.tray, datos, extremos: this.extremos, mu: c.caso.constantes.mu, titulo });
    this.barra.configurar(this.tray.duracion, (t) => this.tray.fechaUTC(t));
    this.encuadrar();
    if (abrirResultados) this.menu.abrir("resultados");
    else if (this.menu.abierto !== "presentacion") this.menu.refrescar();
    return true;
  }

  async leerTray(c) {
    const d = await leerCaso(c);
    const tray = new Trayectoria(d.informe, c.caso);
    return { c, tray, muestras: tray.muestrear(120) };
  }

  /** Una mision: su orbita principal, las demas superpuestas y su analisis.
   *  Si falta algun caso, se espera a que GMAT lo calcule. */
  async cargarMision(m, abrirResultados = true) {
    const titulo = `${m.codigo} · ${m.titulo}`;
    const casos = specs(m).map((s) => buscar(this.casos, s));
    if (casos.some((c) => c?.estado !== "completada")) { this.esperarMision(m); return false; }
    const extras = casos.slice(1).map((c, i) => ({ c, nombre: m.orbitas[i + 1].nombre, color: COLORES_EXTRA[i] }));
    return this.cargar(casos[0], { extras, titulo, mision: m, abrirResultados });
  }

  cargarMisionId(id, abrirResultados = false) {
    const m = this.misiones.find((x) => x.id === id);
    return m ? this.cargarMision(m, abrirResultados) : false;
  }

  /** Paso 4 de la presentacion: GBS adaptativo y PD78 a la tolerancia de la
   *  tabla, con los nodos (pasos) de los dos a la vista. */
  async cargarComparacion() {
    const base = this.base[this.confComparacion.base];
    if (!base) return false;
    const { casos } = mismoOrden.especificaciones(this.confComparacion, base);
    const de = (id) => buscar(this.casos, casos.find((x) => x.serie.id === id && x.tol === mismoOrden.TOL_TABLA).spec);
    const gbs = de("gbs"), pd = de("pd78");
    if (gbs?.estado !== "completada") return false;
    const extras = pd?.estado === "completada" ? [{ c: pd, nombre: "PrinceDormand78 (pasos en verde)", color: "#00a888", nodos: true }] : [];
    return this.cargar(gbs, { extras, titulo: "GBS frente a PrinceDormand78" });
  }

  // -------------------------------------------------------------- edicion

  editarMision(m) {
    if (!m) return;
    this.editando = m;
    this.menu.abrir("editor");
  }

  async guardarMision(m, faltan) {
    almacen.guardar(m);
    this.recargarMisiones();
    const guardada = this.misiones.find((x) => x.id === m.id);
    this.editando = guardada;
    if (!faltan) await this.cargarMision(guardada);
    else this.esperarMision(guardada);
  }

  // --------------------------------------------------------- seguimiento

  /** Caso preparado en el diseñador: se carga en cuanto GMAT lo termine. */
  esperarCaso(spec) {
    const c = buscar(this.casos, spec);
    if (c?.estado === "completada") { this.cargar(c, { titulo: spec.titulo }); return; }
    this.panel.preparada(spec);
    this.seguimiento.esperar([spec], () => this.cargar(buscar(this.casos, spec), { titulo: spec.titulo }),
      (s, estado, fr) => this.panel.preparada(spec, estado, fr));
  }

  esperarMision(m) {
    const titulo = `${m.codigo} · ${m.titulo}`;
    const ss = specs(m);
    this.panel.preparada({ ...ss[0], titulo });
    this.seguimiento.esperar(ss, () => this.cargarMision(m),
      (s, estado, fr) => this.panel.preparada({ ...s, titulo }, estado, fr));
  }

  /** Espera a una lista de casos sin cargar ninguno (comparacion). */
  esperarCualquiera(ss, alCompletar) {
    this.seguimiento.esperar(ss, alCompletar);
  }

  /** Cada pocos segundos: casos nuevos, estado y progreso de lo que corre. */
  async sondear() {
    if (document.hidden) return;
    const antes = new Set(this.casos.map((c) => `${c.nombre}:${c.estado}`));
    await this.recargarCasos();
    const cambio = this.casos.some((c) => !antes.has(`${c.nombre}:${c.estado}`)) || antes.size !== this.casos.length;
    await this.seguimiento.revisar(this.casos);
    if (cambio) { this.menu.refrescar("simulaciones"); this.menu.refrescar("misiones"); }
  }

  // ------------------------------------------------------------------ 3D

  /** Si hay un caso igual con paso maximo <= 120 s, mide el error de la curva dibujada. */
  async compararConDenso(c) {
    const k = c.caso;
    const ref = this.casos.find((o) => o !== c && o.estado === "completada" && o.caso.integrador.paso_max <= 120
      && k.integrador.paso_max > 120 && o.caso.fuerzas.nombre === k.fuerzas.nombre && o.caso.dias >= k.dias
      && ["sma", "ecc", "inc", "raan", "aop", "ta"].every((e) => Math.abs(o.caso.orbita[e] - k.orbita[e]) < 1e-9));
    if (!ref) return null;
    const d = await leerCaso(ref);
    const e = errorInterpolacion(this.tray, new Trayectoria(d.informe, ref.caso));
    return { ...e, ref: `paso máx. ${ref.caso.integrador.paso_max} s` };
  }

  /** Superpone otro caso (Simulaciones > Comparar), o lo quita con null. */
  async comparar(c) {
    this.comparado = c;
    this.extras = c ? [{ ...(await this.leerTray(c)), nombre: "Comparación", color: COLORES_EXTRA[0] }] : [];
    this.reconstruir(); this.encuadrar(); this.menu.refrescar();
  }

  reconstruir() {
    if (!this.tray) return;
    this.orbita.ponerComparaciones(this.extras, this.marco);
    this.orbita.construir(this.tray, this.muestras, this.extremos, this.marco);
    this.traza.construir(this.muestras);
    this.leyenda();
    this.alCambiarTiempo(this.barra.t);
  }

  /** Leyenda: trayectoria, traza, marcas horarias, pasos y una entrada por orbita secundaria. */
  leyenda() {
    const principal = this.mision ? ` · ${this.mision.orbitas[0].nombre}` : "";
    document.getElementById("leyenda").innerHTML =
      `<span><i class="l-orbita"></i>Trayectoria 3D (GMAT)${principal}</span><span><i class="l-traza"></i>Traza terrestre</span>
       <span><i class="l-hito"></i>Cada hora</span>` + (this.orbita.nodos.visible ? `<span><i class="l-nodo"></i>Paso del integrador</span>` : "") +
      this.extras.map((x) => `<span><i class="l-comp" style="border-color:${x.color} !important"></i>${x.nombre}</span>`).join("") +
      (this.analisis?.zonas?.length ? `<span><i class="l-zona"></i>Zona de la misión</span>` : "");
  }

  /** Camara y centro de giro sobre la caja de la trayectoria (y la Tierra). */
  encuadrar() {
    const caja = new THREE.Box3().setFromBufferAttribute(this.orbita.completa.geometry.attributes.position);
    for (const c of this.orbita.comparaciones) caja.union(new THREE.Box3().setFromBufferAttribute(c.linea.geometry.attributes.position));
    const r = this.tray.R / 1000;
    caja.expandByPoint(new THREE.Vector3(r, r, r)); caja.expandByPoint(new THREE.Vector3(-r, -r, -r));
    const centro = caja.getCenter(new THREE.Vector3()), radio = caja.getSize(new THREE.Vector3()).length() / 2;
    const cam = this.escena.camara;
    const d = radio / Math.sin((cam.fov * Math.PI) / 360) * 1.02;
    const dir = cam.position.clone().sub(this.escena.controles.target).normalize();
    this.escena.controles.target.copy(centro);
    cam.position.copy(centro).addScaledVector(dir, d);
  }

  /** Enlaces directos: #caso=…&mision=…&vista=satelite&marco=ecef&t=0.25&cajon=…&paso=4&estudio=…&comp=… */
  aplicarEnlace(p) {
    if (p.get("marco")) this.ponerMarco(p.get("marco"));
    if (p.get("vista")) this.ponerVista(p.get("vista"));
    if (p.get("t") && this.tray) this.barra.ir(Number(p.get("t")) * this.tray.duracion);
    if (p.get("paso")) this.presentacion.irA(Number(p.get("paso")) - 1);
    else if (p.get("cajon")) this.menu.abrir(p.get("cajon"));
    else if (!p.get("caso") && !p.get("mision") && !p.get("estudio")) this.menu.abrir("presentacion");
    if (p.get("editar")) this.editarMision(this.misiones.find((m) => m.id === p.get("editar")));
    if (p.get("estudio")) this.estudios.abrir(p.get("estudio"));
    const comp = this.casos.find((x) => x.nombre === p.get("comp"));
    if (comp) this.comparar(comp);
  }

  ponerMarco(m) {
    this.marco = m;
    document.querySelectorAll("[data-marco]").forEach((b) => b.classList.toggle("activo", b.dataset.marco === m));
    this.reconstruir();
  }

  ponerVista(v) {
    this.vista = v;
    document.querySelectorAll("[data-vista]").forEach((b) => b.classList.toggle("activa", b.dataset.vista === v));
    const sat = v === "satelite";
    this.escena.activa = sat ? this.escena.camaraSat : this.escena.camara;
    this.hud.classList.toggle("oculto", !sat);
    document.getElementById("leyenda").classList.toggle("oculto", sat);
    this.traza?.verHuella(sat);
    if (this.orbita) { this.orbita.grupo.visible = !sat; this.orbita.satelite.visible = !sat; this.orbita.flecha.visible = !sat; this.orbita.nadir.visible = !sat; }
    this.alCambiarTiempo(this.barra.t);
  }

  alCambiarTiempo(t) {
    if (!this.tray) return;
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
    if (this.vista === "satelite") this.vistaSat.actualizar(e, this.marco, this.tray.R, this.traza.lambda, ELEV_MIN);
    this.tierra.escalarEtiquetas(this.vista === "satelite" ? this.escena.camaraSat.fov : 38);
    this.graficaMision?.marcar(t / 86400);
  }

  bucle(ahora) {
    const dt = Math.min(0.1, (ahora - this.reloj) / 1000);
    this.reloj = ahora;
    this.barra.avanzar(dt);
    if (this.estadoActual && this.orbita) {
      this.orbita.actualizar(this.estadoActual, this.marco, this.escena.camara);
      if (ahora - this.ultimoPanel > 200) { this.panel.actualizar(this.estadoActual, this.tray); this.ultimoPanel = ahora; }
    }
    this.escena.render();
    requestAnimationFrame((t) => this.bucle(t));
  }
}

const app = new App();
window.app = app;                     // para inspeccionar desde la consola del navegador
app.iniciar().catch((e) => { aviso.textContent = `Error: ${e.message}`; console.error(e); });
