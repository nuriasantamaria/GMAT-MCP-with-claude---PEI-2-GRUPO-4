"""El GBS del prototipo (y del C++, que tiene los mismos nombres) es el de clase.

1. El filtrado: 1/2 (v_{2N-1} + v_{2N} + h F_{2N}) es 1/4 (v_{2N-1} + 2 v_{2N} + v_{2N+1}).
2. La extrapolacion: la recurrencia de Neville da el mismo U(x = 0) que los
   polinomios de Lagrange, con todas las mallas y con una menos (el error).
Coinciden hasta el redondeo (no bit a bit: el orden de las operaciones cambia).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

from gbs_gmat import rutas  # noqa: E402  (conftest pone conexion_gmat/ en sys.path)

sys.path.insert(0, str(rutas.PROTOTIPO))
from gbs import N, Q_MAX, extrapolacion_lagrange, fila_extrapolacion, leap_frog_filtrado  # noqa: E402
from kepler import initial_state, two_body  # noqa: E402

U_n = initial_state(26600.0, 0.74)       # Molniya en el perigeo, lo mas exigente
Dt = 300.0


def leap_frog_de_clase(F, U_n, t_n, Dt, N_l):
    """v_0, ..., v_{2N+1} tal cual en las notas."""
    h = Dt / (2 * N_l)
    v = [U_n, U_n + h * F(U_n, t_n)]
    for j in range(1, 2 * N_l + 1):
        v.append(v[j - 1] + 2 * h * F(v[j], t_n + j * h))
    return v


@pytest.mark.parametrize("N_l", N)
def test_filtrado_es_el_de_clase(N_l: int) -> None:
    v = leap_frog_de_clase(two_body, U_n, 0.0, Dt, N_l)
    v_estrella_clase = 0.25 * (v[2 * N_l - 1] + 2 * v[2 * N_l] + v[2 * N_l + 1])
    v_estrella = leap_frog_filtrado(two_body, U_n, 0.0, Dt, N_l)
    assert np.allclose(v_estrella, v_estrella_clase, rtol=1e-13, atol=0.0)


@pytest.mark.parametrize("q", range(1, Q_MAX + 1))
def test_neville_es_lagrange(q: int) -> None:
    v_estrellas = [leap_frog_filtrado(two_body, U_n, 0.0, Dt, N[l]) for l in range(q + 1)]
    T: list[np.ndarray] = []
    for l in range(q + 1):
        T = fila_extrapolacion(T, v_estrellas[l], l)
    # Con las q+1 mallas: el resultado del paso
    assert np.allclose(T[q], extrapolacion_lagrange(v_estrellas, list(N[:q + 1])),
                       rtol=1e-12, atol=0.0)
    # Sin la malla mas gruesa: el valor con el que se estima el error
    assert np.allclose(T[q - 1], extrapolacion_lagrange(v_estrellas[1:], list(N[1:q + 1])),
                       rtol=1e-12, atol=0.0)
