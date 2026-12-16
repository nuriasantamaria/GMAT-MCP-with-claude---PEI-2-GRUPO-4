"""GBS en serie frente a GBS en paralelo (filas de la tabla a la vez).

Tres medidas, todas con la orbita LEO de 7000 km en dos cuerpos:

1. Igualdad: la version en paralelo debe dar la MISMA trayectoria, bit a bit.
2. Aceleracion ideal segun la tolerancia: evaluaciones de F en serie frente
   al camino critico en paralelo (lo que tardaria con un procesador por fila,
   sin coste de comunicacion). Tambien el trabajo desperdiciado: filas que
   el paralelo calcula y que la serie no habria necesitado.
3. Aceleracion medida (tiempo de reloj) segun lo cara que sea F, con
   CampoCostoso. Muestra a partir de que coste de F compensa repartir.

Uso (desde trabajoAM2):  python integradores\\prototipo_python\\serie_paralelo.py [--rapido]
Guarda integradores/prototipo_python/serie_paralelo.png y escribe las tablas en pantalla.
"""
from __future__ import annotations

import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from gbs import Q_MAX, integrar_gbs
from gbs_paralelo import CampoCostoso, GBSParalelo
from kepler import MU_TIERRA, two_body

AQUI = Path(__file__).resolve().parent
TOLERANCIAS = [1e-9, 1e-10, 1e-11, 1e-12, 1e-13]
COSTES_US = [0, 10, 30, 100, 300, 1000]     # coste simulado de una F, en us
TOL_TIEMPOS = 1e-11
PROCESOS = min(Q_MAX + 1, os.cpu_count() or 1)

# Colores: paleta categorica validada (azul) y tinta secundaria para la
# referencia; el texto va siempre en tintas de texto
AZUL, NARANJA, AGUAMARINA = "#257de0", "#f47230", "#00b894"
GRIS, TEXTO, TEXTO2 = "#666666", "#191919", "#666666"


def estado_leo() -> np.ndarray:
    """LEO circular de 7000 km, i = 51,6 grados (la de la comparativa)."""
    r, i = 7000.0, np.radians(51.6)
    v = np.sqrt(MU_TIERRA / r)
    return np.array([r, 0, 0, 0, v * np.cos(i), v * np.sin(i)])


def main() -> int:
    rapido = "--rapido" in sys.argv
    U0 = estado_leo()
    periodo = 2 * np.pi * np.sqrt(7000.0 ** 3 / MU_TIERRA)
    tf_igualdad = 86400.0
    tf_tiempos = periodo if not rapido else periodo / 4
    costes = COSTES_US if not rapido else [0, 100, 1000]
    fallos = 0

    with ProcessPoolExecutor(PROCESOS) as pool:
        pool.submit(int).result()       # arrancar los procesos fuera de la medida

        # 1. Igualdad bit a bit y 2. aceleracion ideal por tolerancia
        print(f"LEO 7000 km, dos cuerpos, {tf_igualdad / 86400:g} dia; "
              f"{PROCESOS} procesos\n")
        print(f"{'tol':>7} {'pasos':>6} {'F serie':>8} {'F paralelo':>11} "
              f"{'camino':>7} {'desperdicio':>12} {'acel. ideal':>12} {'igual':>6}")
        ideales, cuentas = [], []
        for tol in TOLERANCIAS:
            s = integrar_gbs(two_body, U0, 0.0, tf_igualdad, tol=tol)
            par = GBSParalelo(pool)
            p = integrar_gbs(two_body, U0, 0.0, tf_igualdad, tol=tol, paso=par)
            igual = np.array_equal(s.t, p.t) and np.array_equal(s.U, p.U)
            fallos += not igual
            ideal = s.evals_F / par.camino
            ideales.append(ideal)
            cuentas.append((s.evals_F, par.trabajo, par.camino))
            print(f"{tol:>7.0e} {s.aceptados:>6d} {s.evals_F:>8d} {par.trabajo:>11d} "
                  f"{par.camino:>7d} {par.trabajo / s.evals_F - 1:>11.0%} "
                  f"{ideal:>11.2f}x {'si' if igual else 'NO':>6}")

        # 3. Aceleracion medida segun el coste de F
        print(f"\nTiempo de reloj, tol = {TOL_TIEMPOS:.0e}, {tf_tiempos:.0f} s de orbita")
        print(f"{'coste F [us]':>13} {'serie [s]':>10} {'paralelo [s]':>13} {'aceleracion':>12}")
        medidas = []
        for c in costes:
            f = CampoCostoso(two_body, c)
            t0 = time.perf_counter()
            integrar_gbs(f, U0, 0.0, tf_tiempos, tol=TOL_TIEMPOS)
            t_serie = time.perf_counter() - t0
            par = GBSParalelo(pool)
            t0 = time.perf_counter()
            integrar_gbs(f, U0, 0.0, tf_tiempos, tol=TOL_TIEMPOS, paso=par)
            t_par = time.perf_counter() - t0
            medidas.append(t_serie / t_par)
            print(f"{c:>13g} {t_serie:>10.3f} {t_par:>13.3f} {t_serie / t_par:>11.2f}x")

    ideal_tiempos = ideales[TOLERANCIAS.index(TOL_TIEMPOS)]
    graficar(costes, medidas, ideal_tiempos, ideales, cuentas)
    print("\nTrayectorias identicas en serie y en paralelo" if not fallos
          else f"\n{fallos} tolerancias con trayectorias distintas")
    return 1 if fallos else 0


def graficar(costes, medidas, ideal_tiempos, ideales, cuentas):
    plt.rcParams.update({"axes.edgecolor": GRIS, "axes.labelcolor": TEXTO,
                         "xtick.color": TEXTO2, "ytick.color": TEXTO2,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))

    # Panel 1: aceleracion medida frente al coste de F (eje x simetrico-log
    # para poder poner el coste 0)
    x = np.array(costes, float)
    ax1.plot(x, medidas, color=AZUL, lw=2, marker="o", ms=8,
             markeredgecolor="white", markeredgewidth=2, zorder=3, clip_on=False)
    ax1.axhline(ideal_tiempos, color=GRIS, lw=1, ls="--")
    ax1.axhline(1.0, color=GRIS, lw=1, ls=":")
    ax1.set_xscale("symlog", linthresh=10)
    ax1.set_xlim(0, x[-1] * 1.05)
    ax1.set_xticks([0, 10, 100, 1000], ["0", "10", "100", "1000"])
    ax1.text(1, ideal_tiempos * 1.03, f"ideal (camino crítico): {ideal_tiempos:.2f}x",
             color=TEXTO2, va="bottom", fontsize=9)
    ax1.text(x[-1], 1.03, "igual que en serie", color=TEXTO2, ha="right",
             va="bottom", fontsize=9)
    ax1.annotate(f"medida: {medidas[-1]:.2f}x", (x[-1], medidas[-1]),
                 xytext=(-8, -16), textcoords="offset points", ha="right",
                 color=TEXTO, fontsize=9)
    ax1.set_xlabel("Coste de una evaluación de F [µs]")
    ax1.set_ylabel("Aceleración (tiempo serie / tiempo paralelo)")
    ax1.set_title(f"Medida en Python, tol = {TOL_TIEMPOS:.0e}", color=TEXTO, loc="left")
    ax1.set_ylim(0, max(ideal_tiempos, max(medidas)) * 1.2)
    ax1.grid(axis="y", color="#e6e6e6", lw=0.8)

    # Panel 2: evaluaciones de F por tolerancia (serie, trabajo total en
    # paralelo y camino critico); encima, la aceleracion ideal
    cuentas = np.array(cuentas, float)
    xs = np.arange(len(TOLERANCIAS))
    ancho = 0.26
    series = [("serie", AZUL), ("paralelo: trabajo total", NARANJA),
              ("paralelo: camino crítico", AGUAMARINA)]
    for j, (nombre, color) in enumerate(series):
        ax2.bar(xs + (j - 1) * ancho, cuentas[:, j], width=ancho, color=color,
                edgecolor="white", linewidth=2, label=nombre)
    for i, v in enumerate(ideales):
        ax2.text(xs[i], cuentas[i].max() * 1.03, f"{v:.2f}x", ha="center",
                 va="bottom", color=TEXTO, fontsize=9)
    ax2.set_xticks(xs, [f"{t:.0e}" for t in TOLERANCIAS])
    ax2.set_xlabel("Tolerancia (Accuracy)")
    ax2.set_ylabel("Evaluaciones de F en 1 día")
    ax2.set_title("Coste por tolerancia; encima, aceleración ideal", color=TEXTO, loc="left")
    ax2.set_ylim(0, cuentas.max() * 1.18)
    ax2.legend(frameon=False, labelcolor=TEXTO, loc="upper left", fontsize=9)
    ax2.grid(axis="y", color="#e6e6e6", lw=0.8)
    ax2.set_axisbelow(True)

    fig.suptitle("GBS: filas de la tabla de extrapolación en serie y en paralelo "
                 "(LEO 7000 km, dos cuerpos)", color=TEXTO)
    fig.tight_layout()
    salida = AQUI / "serie_paralelo.png"
    fig.savefig(salida, dpi=130)
    print(f"Gráfica en {salida}")


if __name__ == "__main__":
    sys.exit(main())
