// Seguimiento de casos que se estan calculando: la interfaz no lanza GMAT
// (lo hace `propagar`, desde el MCP o PowerShell); solo vuelve a leer
// resultados/ cada pocos segundos y avisa cuando todos los casos esperados
// estan completos. Tambien mide el progreso de uno que corre.

import { leerReportFile } from "./reportfile.js";
import { buscar } from "../misiones/casos.js";

export class Seguimiento {
  constructor() { this.espera = null; }

  /** specs: casos a esperar; alCompletar(): cuando esten todos;
   *  alProgreso(caso, estado, fraccion): mientras el primero no este. */
  esperar(specs, alCompletar, alProgreso = null) {
    this.espera = { specs, alCompletar, alProgreso };
  }

  cancelar() { this.espera = null; }

  /** Llamar tras releer los casos. */
  async revisar(casos) {
    const e = this.espera;
    if (!e) return;
    const pendientes = e.specs.filter((s) => buscar(casos, s)?.estado !== "completada");
    if (!pendientes.length) { this.espera = null; await e.alCompletar(); return; }
    const c = buscar(casos, pendientes[0]);
    e.alProgreso?.(pendientes[0], c?.estado ?? "preparada", c ? await progreso(c) : 0, pendientes.length);
  }
}

/** Fraccion de la trayectoria escrita por GMAT (ultima fila / duracion). */
export async function progreso(c) {
  try {
    const r = await fetch(new URL("trayectoria.txt", c.url), { cache: "no-store" });
    if (!r.ok) return 0;
    const { columnas } = leerReportFile(await r.text());
    const t = columnas["Sat.ElapsedSecs"];
    return t?.length ? Math.min(1, t[t.length - 1] / (c.caso.dias * 86400)) : 0;
  } catch { return 0; }
}
