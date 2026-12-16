"""Problema de dos cuerpos: campo de fuerzas y solucion exacta (Kepler).

Es la "fisica" de la validacion. En GMAT esta parte la pone el ODEModel; aqui
la escribimos nosotros para poder comparar el GBS con la solucion exacta.

Estado U = [x, y, z, vx, vy, vz] en km y km/s, tiempo en segundos.
"""
from __future__ import annotations

import numpy as np

MU_TIERRA = 398600.4415   # km^3/s^2, el mismo valor que usa GMAT
R_TIERRA = 6378.1363      # km


def two_body(U: np.ndarray, t: float, mu: float = MU_TIERRA) -> np.ndarray:
    """F(U, t) del problema de dos cuerpos: r' = v, v' = -mu r / |r|^3."""
    r, v = U[:3], U[3:]
    return np.concatenate((v, -mu * r / np.linalg.norm(r) ** 3))


def kepler(U0: np.ndarray, dt: float, mu: float = MU_TIERRA) -> np.ndarray:
    """Estado exacto tras dt segundos (orbita eliptica), con las funciones f y g.

    Se resuelve por Newton la ecuacion de Kepler en la anomalia excentrica
    recorrida, dE:  n dt = dE - (1 - r0/a) sin dE + sigma0/sqrt(a) (1 - cos dE)
    """
    r0v, v0v = np.asarray(U0[:3], float), np.asarray(U0[3:], float)
    r0, v0 = np.linalg.norm(r0v), np.linalg.norm(v0v)
    a = 1.0 / (2.0 / r0 - v0 ** 2 / mu)
    if a <= 0:
        raise ValueError("kepler() solo vale para orbitas elipticas")
    n = np.sqrt(mu / a ** 3)
    sigma0 = np.dot(r0v, v0v) / np.sqrt(mu)

    M = n * dt
    dE = M                                      # semilla de Newton
    for _ in range(50):
        g = dE - (1 - r0 / a) * np.sin(dE) + sigma0 / np.sqrt(a) * (1 - np.cos(dE)) - M
        dg = 1 - (1 - r0 / a) * np.cos(dE) + sigma0 / np.sqrt(a) * np.sin(dE)
        paso = g / dg
        dE -= paso
        if abs(paso) < 1e-15 * max(1.0, abs(dE)):
            break

    r = a + (r0 - a) * np.cos(dE) + sigma0 * np.sqrt(a) * np.sin(dE)
    f = 1 - a / r0 * (1 - np.cos(dE))
    g = dt + np.sqrt(a ** 3 / mu) * (np.sin(dE) - dE)
    fdot = -np.sqrt(mu * a) / (r * r0) * np.sin(dE)
    gdot = 1 - a / r * (1 - np.cos(dE))
    return np.concatenate((f * r0v + g * v0v, fdot * r0v + gdot * v0v))


def initial_state(sma: float, ecc: float, mu: float = MU_TIERRA) -> np.ndarray:
    """Estado en el perigeo de una orbita ecuatorial de semieje sma y excentricidad ecc."""
    rp = sma * (1 - ecc)
    vp = np.sqrt(mu * (1 + ecc) / rp)
    return np.array([rp, 0.0, 0.0, 0.0, vp, 0.0])


def period(sma: float, mu: float = MU_TIERRA) -> float:
    """Periodo orbital en segundos."""
    return 2 * np.pi * np.sqrt(sma ** 3 / mu)
