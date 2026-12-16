// Barra inferior: reproducir, pausar, reiniciar, deslizador y reloj. El tiempo
// recorre los instantes de la trayectoria de GMAT (de 0 a la ultima fila).

import { duracion } from "./formato.js";

export class BarraTiempo {
  constructor({ alCambiar }) {
    this.alCambiar = alCambiar;
    this.play = document.getElementById("b-play");
    this.slider = document.getElementById("b-tiempo");
    this.elapsed = document.getElementById("b-elapsed");
    this.utc = document.getElementById("b-utc");
    this.velocidad = document.getElementById("b-velocidad");
    this.t = 0; this.total = 0; this.reproduciendo = false;
    this.play.onclick = () => this.alternar();
    document.getElementById("b-reset").onclick = () => this.reiniciar();
    this.slider.oninput = () => this.ir((this.slider.value / 1000) * this.total);
  }

  configurar(total, fecha) {
    this.total = total; this.fecha = fecha; this.ir(0);
  }

  alternar() {
    if (!this.total) return;
    if (!this.reproduciendo && this.t >= this.total) this.t = 0;
    this.reproduciendo = !this.reproduciendo;
    this.play.textContent = this.reproduciendo ? "❚❚" : "▶";
    this.play.title = this.reproduciendo ? "Pausar" : "Reproducir";
  }

  reiniciar() {
    if (this.reproduciendo) this.alternar();
    this.ir(0);
  }

  /** Avanza dtReal segundos de reloj a la velocidad elegida. */
  avanzar(dtReal) {
    if (!this.reproduciendo) return;
    const t = this.t + dtReal * Number(this.velocidad.value);
    if (t >= this.total) { this.ir(this.total); this.alternar(); } else this.ir(t);
  }

  ir(t) {
    this.t = Math.min(Math.max(t, 0), this.total);
    this.slider.value = this.total ? Math.round((1000 * this.t) / this.total) : 0;
    this.elapsed.textContent = `T+ ${duracion(this.t)}`;
    const f = this.fecha?.(this.t);
    this.utc.textContent = f ? `${f.toISOString().replace("T", " ").slice(0, 19)} UTC` : "";
    this.alCambiar(this.t);
  }
}
