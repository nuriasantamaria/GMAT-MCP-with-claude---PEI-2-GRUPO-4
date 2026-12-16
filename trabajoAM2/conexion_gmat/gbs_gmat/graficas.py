"""Figuras con estilo comun. Una funcion por tipo de figura; todas reciben
series ya leidas de GMAT y guardan un PNG."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")                  # sin ventanas: solo ficheros
import matplotlib.pyplot as plt        # noqa: E402
import numpy as np                     # noqa: E402

Serie = tuple[Sequence[float], Sequence[float]]

ESTILO = {"figure.figsize": (8.0, 5.0), "figure.dpi": 110, "axes.grid": True,
          "grid.alpha": 0.3, "axes.spines.top": False, "axes.spines.right": False,
          "font.size": 10, "legend.fontsize": 8, "legend.frameon": False}


def _nueva(titulo: str, xlabel: str, ylabel: str):
    plt.rcParams.update(ESTILO)
    fig, ax = plt.subplots()
    ax.set_title(titulo)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    return fig, ax


def _guardar(fig, ax, ruta: Path) -> Path:
    if ax.get_legend_handles_labels()[0]:
        ax.legend()
    fig.tight_layout()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta)
    plt.close(fig)
    return ruta


def lineas(series: Mapping[str, Serie], titulo: str, xlabel: str, ylabel: str,
           ruta: Path, logy: bool = False) -> Path:
    """Evolucion de varias series frente a una variable (tiempo, inclinacion...)."""
    fig, ax = _nueva(titulo, xlabel, ylabel)
    for etiqueta, (x, y) in series.items():
        ax.plot(x, y, lw=1.2, label=etiqueta)
    if logy:
        ax.set_yscale("log")
    return _guardar(fig, ax, ruta)


def loglog(series: Mapping[str, Serie], titulo: str, xlabel: str, ylabel: str,
           ruta: Path, pendientes: Mapping[str, float] | None = None) -> Path:
    """Curvas en log-log con marcadores (trabajo-precision, orden). pendientes
    dibuja, para cada serie, una recta de referencia con esa pendiente que
    pasa por su primer punto."""
    fig, ax = _nueva(titulo, xlabel, ylabel)
    for etiqueta, (x, y) in series.items():
        linea, = ax.loglog(x, y, "o-", ms=4, lw=1.0, label=etiqueta)
        if pendientes and etiqueta in pendientes and len(x):
            x = np.asarray(x, dtype=float)
            ax.loglog(x, y[0] * (x / x[0]) ** pendientes[etiqueta], "--", lw=0.8,
                      color=linea.get_color())
    return _guardar(fig, ax, ruta)


def puntos(series: Mapping[str, Serie], titulo: str, xlabel: str, ylabel: str,
           ruta: Path, logy: bool = False) -> Path:
    """Nube de puntos (p. ej. tamano de paso frente a anomalia verdadera)."""
    fig, ax = _nueva(titulo, xlabel, ylabel)
    for etiqueta, (x, y) in series.items():
        ax.plot(x, y, ".", ms=3, label=etiqueta)
    if logy:
        ax.set_yscale("log")
    return _guardar(fig, ax, ruta)


def medida_frente_teoria(x: Sequence[float], medida: Mapping[str, Sequence[float]],
                         teoria: Mapping[str, Sequence[float]], titulo: str, xlabel: str,
                         ylabel: str, ruta: Path) -> Path:
    """Puntos medidos y linea teorica (las dos de GMAT) frente a un parametro."""
    fig, ax = _nueva(titulo, xlabel, ylabel)
    for etiqueta, y in medida.items():
        ax.plot(x, y, "o", ms=5, label=f"{etiqueta} medida")
    for etiqueta, y in teoria.items():
        ax.plot(x, y, "-", lw=1.0, label=f"{etiqueta} teorica")
    ax.axhline(0.0, color="0.6", lw=0.6)
    return _guardar(fig, ax, ruta)


def puntos_loglog(series: Mapping[str, Serie], titulo: str, xlabel: str, ylabel: str,
                  ruta: Path) -> Path:
    """Nube de puntos en log-log con la diagonal y = x (dos medidas de lo mismo)."""
    fig, ax = _nueva(titulo, xlabel, ylabel)
    todos = []
    for etiqueta, (x, y) in series.items():
        ax.loglog(x, y, "o", ms=4, label=etiqueta)
        todos += [v for v in list(x) + list(y) if np.isfinite(v) and v > 0]
    if todos:
        lim = [min(todos), max(todos)]
        ax.loglog(lim, lim, "-", color="0.6", lw=0.8, label="y = x")
    return _guardar(fig, ax, ruta)


Barra = tuple[int, float, float, str]          # (carril, inicio, fin, etiqueta)


def reparto(paneles: Mapping[str, Sequence[Barra]], titulo: str, xlabel: str,
            ruta: Path) -> Path:
    """Diagrama de Gantt: un panel por configuracion (p. ej. 1 y 4 procesos),
    una fila por proceso y una barra por caso, con el mismo eje de tiempo."""
    plt.rcParams.update(ESTILO)
    fig, ejes = plt.subplots(len(paneles), 1, sharex=True, squeeze=False,
                             figsize=(8.0, 1.2 + 1.1 * sum(max(b[0] for b in v) + 1
                                                           for v in paneles.values()) / 2))
    colores = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    for ax, (nombre, barras) in zip(ejes[:, 0], paneles.items()):
        carriles = max(b[0] for b in barras) + 1
        for i, (carril, a, b, etiqueta) in enumerate(barras):
            ax.broken_barh([(a, b - a)], (carril - 0.4, 0.8), color=colores[i % len(colores)],
                           alpha=0.85)
            ax.text((a + b) / 2, carril, etiqueta, ha="center", va="center", fontsize=7)
        fin = max(b[2] for b in barras)
        ax.axvline(fin, color="0.3", lw=1, ls="--")
        ax.text(fin, carriles - 0.5, f" {fin:.1f} s", va="center", fontsize=8)
        ax.set_yticks(range(carriles), [f"proceso {k + 1}" for k in range(carriles)])
        ax.set_ylim(carriles - 0.5, -0.5)
        ax.set_title(nombre, fontsize=9, loc="left")
        ax.grid(axis="y", visible=False)
    ejes[0, 0].figure.suptitle(titulo)
    ejes[-1, 0].set_xlabel(xlabel)
    fig.tight_layout()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta)
    plt.close(fig)
    return ruta
