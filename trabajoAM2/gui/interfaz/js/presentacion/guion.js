// Guion de la presentacion: los pasos del argumento, en orden. Cada paso tiene
// un titulo, la idea que se defiende, lo que hace en la vista 3D (accion) y
// su contenido, que se escribe con datos de GMAT ya cargados (nada a mano
// salvo el texto). presentacion.js los recorre.
//
//  1. La Molniya es muy excentrica.
//  2. Por eso es un buen punto de partida para el GBS (paso y orden variables).
//  3. Resultados claros: el GBS hace lo que dice la teoria.
//  4. GBS frente a Runge-Kutta del mismo orden, en coste (evaluaciones de F).
//  5. Curiosidad: las Molniya se usaron en misiones espia -> propuestas.

import { leerResultado } from "../datos/fuente.js";
import { leerCsv } from "../datos/tablas.js";
import { lineas, curvas } from "../ui/grafica.js";
import { num, corto, cientifico, html } from "../ui/formato.js";
import { orden, NOTA_ORDEN_GBS } from "../integradores/ordenes.js";
import * as mismoOrden from "../integradores/mismo_orden.js";
import { buscar, ordenes, MODELOS } from "../misiones/casos.js";
import { specs, detalle } from "../misiones/predefinidas.js";

const rango = (xs) => { const a = xs.map((p) => p.altitud); return `${num(Math.min(...a))}–${num(Math.max(...a))} km`; };
const cifra = (valor, texto) => `<div class="cifra"><b>${valor}</b><span>${texto}</span></div>`;

/** Datos de la Molniya clasica cargada (paso 1 y 2). */
function molniya(app) {
  const t = app.tray, k = app.actual.caso, o = k.orbita, cont = app.datos.contadores;
  const per = app.extremos.filter((x) => x.tipo === "perigeo"), apo = app.extremos.filter((x) => x.tipo === "apogeo");
  const h = []; for (let i = 0; i < t.n - 1; i++) h.push(t.t[i + 1] - t.t[i]);
  return { t, k, o, cont, per, apo, h, T: 2 * Math.PI * Math.sqrt(o.sma ** 3 / t.mu) / 3600 };
}

export const PASOS = [
  {
    id: "excentrica", titulo: "La órbita Molniya: muy excéntrica",
    idea: "Perigeo a unos 500 km y apogeo a casi 40 000 km: el satélite cruza el perigeo en minutos y pasa horas cerca del apogeo.",
    accion: (app) => app.cargarMisionId("clasica"),
    contenido(app, caja) {
      if (!app.actual || app.mision?.id !== "clasica") { caja.innerHTML = `<p class="tenue">Cargando la Molniya clásica…</p>`; return; }
      const d = molniya(app), e = d.o.ecc;
      let lejos = 0; for (let s = 0; s <= d.t.duracion; s += 60) if (d.t.estado(s).r > d.o.sma) lejos++;
      caja.innerHTML = `<div class="cifras">
          ${cifra(corto(e, 2), "excentricidad e")}
          ${cifra(rango(d.per), "altitud de perigeo (GMAT, todas las vueltas)")}
          ${cifra(rango(d.apo), "altitud de apogeo (GMAT, todas las vueltas)")}
          ${cifra(`${corto(d.T, 2)} h`, "periodo (medio día sidéreo)")}
          ${cifra(`× ${corto((1 + e) / (1 - e), 1)}`, "velocidad perigeo / apogeo")}
          ${cifra(`${num((100 * lejos) / (d.t.duracion / 60 + 1))} %`, "del tiempo en la mitad lejana (r > a)")}
        </div>
        <p>i = ${corto(d.o.inc, 4)}°: la <b>inclinación crítica</b>, con la que J2 no gira el perigeo (estudio E4). ω = ${corto(d.o.aop, 0)}°: el apogeo queda sobre el hemisferio norte.</p>
        <p class="nota">Las marcas azules de la órbita son una cada hora: se amontonan en el apogeo. Caso ${html(app.actual.nombre)}.</p>`;
    },
  },
  {
    id: "gbs", titulo: "Un buen punto de partida para el GBS",
    idea: "Con tanta excentricidad, un paso fijo desperdicia cálculo en el apogeo o pierde precisión en el perigeo. El GBS adapta el paso y además el orden (2k+2).",
    accion: (app) => app.cargarMisionId("clasica"),
    contenido(app, caja) {
      if (!app.actual || app.mision?.id !== "clasica") { caja.innerHTML = `<p class="tenue">Cargando la Molniya clásica…</p>`; return; }
      const d = molniya(app), o = orden(d.k, d.cont);
      caja.innerHTML = `<div class="cifras">
          ${cifra(num(d.h.length), "pasos del GBS en 2 días")}
          ${cifra(`${corto(Math.min(...d.h), 0)} s`, "paso mínimo (perigeo)")}
          ${cifra(`${corto(Math.max(...d.h), 0)} s`, `paso máximo (tope ${num(d.k.integrador.paso_max)} s)`)}
          ${cifra(num(d.cont.evals), "evaluaciones de F")}
          ${cifra(o.orden ? `≈ ${num(o.orden)}` : "–", "orden efectivo 2k̄+2")}
          ${cifra(cientifico(d.k.integrador.accuracy, 0), "tolerancia")}
        </div><div class="an-grafica" id="p-grafica"></div>
        <p class="nota">Cada punto blanco de la órbita es un paso del GBS (una fila de GMAT). ${NOTA_ORDEN_GBS}</p>`;
      const x = [], y = [];
      for (let i = 0; i < d.h.length; i++) { x.push(d.t.t[i] / 86400); y.push(d.h[i]); }
      app.graficaMision = lineas(caja.querySelector("#p-grafica"), { x, y, etiqueta: "Paso del GBS en cada nodo [s] · clic: ir a ese instante", formato: (v) => `${corto(v, 1)} s`, min: 0, alClic: (td) => app.barra.ir(td * 86400) });
    },
  },
  {
    id: "validacion", titulo: "Resultados claros: el GBS hace lo que dice la teoría",
    idea: "Antes de comparar, se comprueba: orden medido = orden teórico, error real frente a Kepler, y la DLL en C++ hace lo mismo que el prototipo en Python.",
    accion: () => {},
    async contenido(app, caja) {
      const [e2, e1] = await Promise.all([leerResultado("e2_orden/pendientes.csv"), leerResultado("e1_kepler/resumen.csv")]);
      const filas2 = e2 ? leerCsv(e2).filas.filter((f) => f.orbita === "Molniya") : [];
      const filas1 = e1 ? leerCsv(e1).filas.filter((f) => f.orbita === "Molniya") : [];
      caja.innerHTML = `
        ${filas2.length ? `<table class="mini"><tr><th>E2 · Molniya, fila fija k</th><th>orden 2k+2</th><th>medido</th></tr>
          ${filas2.map((f) => `<tr><td>k = ${f.fila}</td><td>${f.orden_teorico}</td><td>${corto(f.pendiente_medida, 1)}</td></tr>`).join("")}</table>` : `<p class="tenue">Falta resultados/e2_orden.</p>`}
        ${filas1.length ? `<table class="mini"><tr><th>E1 · Molniya frente a Kepler, ${filas1[0].dias} d</th><th>evals F</th><th>err. máx. [km]</th></tr>
          ${filas1.map((f) => `<tr class="${f.integrador === "GBS" ? "gbs" : ""}"><td>${f.integrador}</td><td>${num(f.evals)}</td><td>${cientifico(f.err_max_km, 1)}</td></tr>`).join("")}</table>` : ""}
        <p>La DLL (C++) y el prototipo (Python) siguen la misma secuencia: los primeros pasos coinciden a menos de 1e−9 km, dan 135/135 y 49/48 pasos en un día (circular y e = 0,74) y el mismo error frente a Kepler (<span class="mono">pruebas/comparar_cpp_python.py</span>). La DLL repite cifra a cifra la trayectoria de referencia (<span class="mono">comparar_referencia.py</span>: IDENTICA). Y el GBS no tiene el fallo del Bulirsch-Stoer de GMAT (subpasos en el instante equivocado).</p>
        <div class="pres-acciones"><button class="boton sec" data-est="e1_kepler">E1 · Kepler</button><button class="boton sec" data-est="e2_orden">E2 · Orden</button>
          <button class="boton sec" data-est="e7_historia_paso">E7 · Historia del paso</button></div>`;
      caja.querySelectorAll("[data-est]").forEach((b) => b.onclick = () => app.estudios.abrir(b.dataset.est));
    },
  },
  {
    id: "mismo_orden", titulo: "GBS frente a Runge-Kutta del mismo orden",
    idea: "Mismo problema, misma tolerancia, coste en evaluaciones de F. PrinceDormand78 es de orden 8; el GBS con 4 filas fijas (k = 3) también. El GBS adaptativo sube el orden.",
    accion: (app) => app.cargarComparacion(),
    async contenido(app, caja) {
      const conf = app.confComparacion;
      const base = app.base[conf.base];
      if (!base) { caja.innerHTML = `<p class="tenue">Falta un caso trayectoria de la órbita base.</p>`; return; }
      caja.innerHTML = `<p class="tenue">Leyendo los casos de GMAT…</p>`;
      const r = await mismoOrden.cargar(app.casos, conf, base);
      const tabla = r.filas.filter((f) => f.tol === mismoOrden.TOL_TABLA);
      const series = mismoOrden.SERIES.map((s) => ({ nombre: s.nombre, color: s.color, puntos: r.filas.filter((f) => f.serie === s).map((f) => ({
        x: f.evals, y: Math.max(f.error, 1e-9), tol: f.tol, texto: `tol ${cientifico(f.tol, 0)} · ${num(f.evals)} evals · ${num(f.pasos)} pasos<br>error final ${cientifico(f.error, 1)} km` })) }));
      caja.innerHTML = `
        <div class="formulario"><label>Modelo<select id="c-modelo">${MODELOS.map((m) => `<option ${m === conf.modelo ? "selected" : ""}>${m}</option>`).join("")}</select></label>
          <label>Duración [días]<input id="c-dias" type="number" step="0.5" min="0.5" value="${conf.dias}"></label></div>
        <div class="pres-acciones"><button class="boton sec" id="c-aplicar">Aplicar</button></div>
        ${tabla.length ? `<table class="mini"><tr><th>${conf.base} · ${conf.modelo} · ${conf.dias} d · tol ${cientifico(mismoOrden.TOL_TABLA, 0)}</th><th>orden</th><th>pasos</th><th>evals F</th><th>F/paso</th><th>error [km]</th></tr>
          ${tabla.map((f) => `<tr class="${f.serie.integrador === "GBS" ? "gbs" : ""}"><td><i style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${f.serie.color};margin-right:5px"></i>${f.serie.nombre}</td>
            <td>${f.orden.orden ? (f.orden.estimado ? "≈" : "") + num(f.orden.orden) : "–"}</td><td>${num(f.pasos)}</td><td>${num(f.evals)}</td><td>${corto(f.evals / f.intentos, 1)}</td><td>${cientifico(f.error, 1)}</td></tr>`).join("")}</table>` : ""}
        ${(() => { const g = tabla.find((f) => f.serie.id === "gbs"), pd = tabla.find((f) => f.serie.id === "pd78");
          return g?.camino && pd ? `<p>En serie, el coste se parece. Pero las filas del GBS son independientes: calculadas a la vez, su camino crítico sería de <b>${num(g.camino)}</b> evaluaciones frente a las ${num(pd.evals)} de PD78, que no se puede repartir (cota que estima la DLL; estudio Serie/paralelo).</p>` : ""; })()}
        <div class="an-grafica" id="c-grafica"></div>
        ${r.filas.length ? `<p class="nota">Orden de cada uno: ${tabla.map((f) => `<b>${f.serie.nombre}</b>: ${f.orden.texto}`).join(" · ")}. ${NOTA_ORDEN_GBS}
          Error: posición final frente a PrinceDormand78 a 1e−13 con paso máximo de 60 s (incertidumbre ${cientifico(r.incertidumbre, 1)} km, frente a RungeKutta89 igual: por debajo de la franja gris no se distingue). La 3D muestra los pasos del GBS (blanco) y de PD78 (verde).</p>` : ""}
        ${r.faltan.length ? `<p>Faltan ${r.faltan.length} casos de GMAT para esta configuración. Lánzalos (cada uno tarda segundos):</p><pre class="orden">${r.faltan.map((s) => ordenes(s, app.base[s.base]).powershell).join("\n")}</pre>` : ""}`;
      if (r.filas.length) curvas(caja.querySelector("#c-grafica"), { series, etiqueta: "Trabajo-precisión (cada punto, una tolerancia; resaltada 1e−11)", ejeX: "evaluaciones de F", ejeY: "error final [km]", logX: true, logY: true,
        banda: r.incertidumbre ? { y: 3 * r.incertidumbre, texto: "≈ incertidumbre de la referencia" } : null, resaltar: (p) => p.tol === mismoOrden.TOL_TABLA });
      caja.querySelector("#c-aplicar").onclick = () => {
        app.confComparacion = { ...conf, modelo: caja.querySelector("#c-modelo").value, dias: Number(caja.querySelector("#c-dias").value) || conf.dias };
        app.presentacion.irA(3);
      };
      if (r.faltan.length) app.esperarCualquiera(r.faltan, () => app.presentacion.irA(3));
    },
  },
  {
    id: "espias", titulo: "Curiosidad: las Molniya, órbitas de misiones espía",
    idea: "Las Molniya soviéticas se usaron para comunicaciones y alerta temprana (Oko), y hoy se vigilan satélites en órbitas parecidas. De ahí salen nuestras propuestas, todas calculadas con el GBS.",
    accion: () => {},
    contenido(app, caja) {
      const lista = app.misiones.filter((m) => m.grupo === "espia" || m.grupo === "propia");
      caja.innerHTML = lista.map((m) => {
        const listo = specs(m).every((s) => buscar(app.casos, s)?.estado === "completada");
        return `<div class="tarjeta expediente"><div class="exp-codigo">${html(m.codigo)} · <span class="tenue">${html(m.inspiracion ?? "")}</span>${m.editada ? '<span class="marca-editada">EDITADA</span>' : ""}</div>
          <h3>${html(m.titulo)}</h3><div class="det">${html(m.objetivo)}</div><div class="det tenue" style="margin-top:3px">${detalle(m)}</div>
          <div class="acciones"><button class="boton" data-ver="${m.id}">${listo ? "Visualizar y analizar" : "Preparar"}</button><button class="boton sec" data-editar="${m.id}">Editar</button></div></div>`;
      }).join("") + `<p class="nota">Editar cambia órbitas (elementos o altitudes), simulación y parámetros del análisis; se guarda en el navegador y "Restaurar original" lo deshace.</p>`;
      caja.querySelectorAll("[data-ver]").forEach((b) => b.onclick = () => app.cargarMisionId(b.dataset.ver, true));
      caja.querySelectorAll("[data-editar]").forEach((b) => b.onclick = () => app.editarMision(app.misiones.find((m) => m.id === b.dataset.editar)));
    },
  },
];
