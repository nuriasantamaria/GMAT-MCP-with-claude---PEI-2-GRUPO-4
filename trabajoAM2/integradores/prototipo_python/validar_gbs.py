"""Validacion del GBS en Python contra la solucion exacta de Kepler.

Tres comprobaciones, una por panel de validacion_gbs.png:
  1. Orden: con k+1 filas fijas el error baja como H^(2k+2).
  2. Eficiencia: error frente a evaluaciones de F, comparado con Euler y RK4.
  3. Paso adaptativo: en una orbita muy excentrica el paso se encoge en el
     perigeo y se alarga en el apogeo.
Es el prototipo: todo se calcula en Python y no alimenta los estudios (los
resultados del trabajo salen de GMAT, ver integradores/estudios/ y datos_orbitas/estudios/).

Uso (desde trabajoAM2):  python integradores\\prototipo_python\\validar_gbs.py
"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from gbs import gbs_fijo, integrar_gbs
from kepler import initial_state, kepler, period, two_body

AQUI = Path(__file__).resolve().parent
DIA = 86400.0


class Counter:
    """Envuelve F para contar cuantas veces se evalua (el coste real)."""
    def __init__(self, f):
        self.f, self.n = f, 0

    def __call__(self, U, t):
        self.n += 1
        return self.f(U, t)


def euler(f, U, dt, t):
    return U + dt * f(U, t)


def rk4(f, U, dt, t):
    k1 = f(U, t)
    k2 = f(U + dt / 2 * k1, t + dt / 2)
    k3 = f(U + dt / 2 * k2, t + dt / 2)
    k4 = f(U + dt * k3, t + dt)
    return U + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def fixed(scheme, U0, T, N):
    """N pasos iguales; devuelve (estado final, evaluaciones de F)."""
    f = Counter(two_body)
    U, dt = U0.copy(), T / N
    for i in range(N):
        U = scheme(f, U, dt, i * dt)
    return U, f.n


def pos_error(U, U_ref):
    return float(np.linalg.norm(U[:3] - U_ref[:3]))


def main():
    U_circ = initial_state(7000.0, 0.0)
    U_exc = initial_state(26600.0, 0.74)        # tipo Molniya
    ref_circ = kepler(U_circ, DIA)

    fig, axs = plt.subplots(1, 3, figsize=(17, 5.2))

    # --- 1. Orden de convergencia con filas fijas ----------------------------
    T = period(7000.0)
    ax = axs[0]
    print("1) Orden observado (1 periodo, orbita circular)")
    for k, Ns in ((0, (100, 200, 400, 800)), (1, (25, 50, 100, 200)),
                  (2, (12, 25, 50, 100)), (3, (8, 12, 16, 25))):
        errs = [pos_error(fixed(lambda f, U, dt, t: gbs_fijo(f, U, dt, t, k), U_circ, T, N)[0],
                          kepler(U_circ, T)) for N in Ns]
        p = -np.polyfit(np.log(Ns), np.log(errs), 1)[0]
        print(f"   {k + 1} filas: teorico {2 * k + 2}, observado {p:.2f}")
        ax.loglog(T / np.array(Ns), errs, "o-", label=f"{k + 1} filas: orden {p:.1f} (teórico {2 * k + 2})")
    ax.set_xlabel("Paso H [s]")
    ax.set_ylabel("Error de posición tras 1 periodo [km]")
    ax.set_title("1. Orden: cada fila gana 2 órdenes")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8)

    # --- 2. Eficiencia frente a Euler y RK4 ---------------------------------
    ax = axs[1]
    print("\n2) Eficiencia (orbita circular, 1 dia)")
    datos = {"Euler": [], "RK4": [], "GBS adaptativo": []}
    for N in (1440, 5760, 23040, 92160):
        U, n = fixed(euler, U_circ, DIA, N)
        datos["Euler"].append((n, pos_error(U, ref_circ)))
    for N in (360, 720, 1440, 2880, 5760, 11520):
        U, n = fixed(rk4, U_circ, DIA, N)
        datos["RK4"].append((n, pos_error(U, ref_circ)))
    print(f"   {'tol':>7} {'error [km]':>10} {'pasos':>6} {'rechaz.':>7} {'eval F':>7} {'tiempo':>7}")
    for tol in (1e-6, 1e-8, 1e-10, 1e-11, 1e-12, 1e-13):
        c = time.perf_counter()
        r = integrar_gbs(two_body, U_circ, 0.0, DIA, tol)
        c = time.perf_counter() - c
        e = pos_error(r.U[-1], ref_circ)
        datos["GBS adaptativo"].append((r.evals_F, e))
        print(f"   {tol:7.0e} {e:10.2e} {r.aceptados:6d} {r.rechazados:7d} {r.evals_F:7d} {c:6.2f}s")
    for nombre, estilo in (("Euler", "s-"), ("RK4", "^-"), ("GBS adaptativo", "o-")):
        n, e = np.array(datos[nombre]).T
        ax.loglog(n, e, estilo, label=nombre)
    ax.set_xlabel("Evaluaciones de F (coste)")
    ax.set_ylabel("Error de posición tras 1 día [km]")
    ax.set_title("2. Eficiencia: precisión por coste")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8)

    # --- 3. Paso adaptativo en orbita excentrica ----------------------------
    ax = axs[2]
    r = integrar_gbs(two_body, U_exc, 0.0, DIA, 1e-11)
    e = pos_error(r.U[-1], kepler(U_exc, DIA))
    print(f"\n3) Orbita e = 0.74, tol 1e-11: error {e:.2e} km, {r.aceptados} pasos, "
          f"{r.rechazados} rechazados, paso de {np.diff(r.t).min():.0f} a {np.diff(r.t).max():.0f} s")
    radio = np.linalg.norm(r.U[:, :3], axis=1)
    ax.plot(r.t[1:] / 3600, np.diff(r.t), "o-", ms=3, color="tab:blue", label="Paso H [s]")
    ax.set_xlabel("Tiempo [h]")
    ax.set_ylabel("Paso H [s]", color="tab:blue")
    ax2 = ax.twinx()
    ax2.plot(r.t / 3600, radio, color="tab:orange", alpha=0.7, label="Radio [km]")
    ax2.set_ylabel("Distancia al centro de la Tierra [km]", color="tab:orange")
    ax.set_title("3. Paso adaptativo (órbita e = 0,74)")
    ax.grid(alpha=0.3)

    fig.suptitle("Validación del GBS en Python contra Kepler (dos cuerpos, Tierra)")
    fig.tight_layout()
    salida = AQUI / "validacion_gbs.png"
    fig.savefig(salida, dpi=130)
    print(f"\nGrafica: {salida}")


if __name__ == "__main__":
    main()
