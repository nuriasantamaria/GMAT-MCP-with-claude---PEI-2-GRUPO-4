// Menu lateral contraible y cajon de contenido (encima de la vista 3D, a la
// izquierda, para que la Tierra siga siendo la protagonista).

const TITULOS = { presentacion: "PRESENTACIÓN", misiones: "MISIONES", editor: "EDITAR MISIÓN", disenador: "DISEÑADOR ORBITAL",
  simulaciones: "SIMULACIONES", resultados: "RESULTADOS" };
const ANCHOS = ["presentacion", "editor", "resultados"];      // cajones con tablas y graficas

export class Menu {
  /** contenidos: { misiones: (cuerpo) => void, ... } */
  constructor(contenidos, alCambiar = null) {
    this.contenidos = contenidos;
    this.alCambiar = alCambiar;      // (px tapados) => void: la escena se recentra
    this.app = document.getElementById("app");
    this.cajon = document.getElementById("cajon");
    this.titulo = document.getElementById("cajon-titulo");
    this.cuerpo = document.getElementById("cajon-cuerpo");
    this.abierto = null;
    this.botones = [...document.querySelectorAll("[data-cajon]")];
    this.botones.forEach((b) => b.onclick = () => (this.abierto === b.dataset.cajon ? this.cerrar() : this.abrir(b.dataset.cajon)));
    document.getElementById("cajon-cerrar").onclick = () => this.cerrar();
    document.getElementById("contraer").onclick = () => {
      this.app.classList.toggle("menu-contraido");
      window.dispatchEvent(new Event("resize"));
    };
  }

  abrir(nombre) {
    document.getElementById("estudios").classList.add("oculto");     // un panel cada vez
    this.abierto = nombre;
    this.botones.forEach((b) => b.classList.toggle("activo", b.dataset.cajon === (nombre === "editor" ? "misiones" : nombre)));
    this.titulo.textContent = TITULOS[nombre];
    this.cajon.classList.toggle("ancho", ANCHOS.includes(nombre));
    this.cajon.classList.remove("oculto");
    this.cuerpo.scrollTop = 0;
    this.alCambiar?.(this.cajon.getBoundingClientRect().width);
    this.contenidos[nombre](this.cuerpo);
  }

  /** Vuelve a dibujar el cajon abierto (p. ej. al cambiar los casos). */
  refrescar(nombre) {
    if (this.abierto && (!nombre || nombre === this.abierto)) this.contenidos[this.abierto](this.cuerpo);
  }

  cerrar() {
    this.abierto = null;
    this.botones.forEach((b) => b.classList.remove("activo"));
    this.cajon.classList.add("oculto");
    this.alCambiar?.(0);
  }
}
