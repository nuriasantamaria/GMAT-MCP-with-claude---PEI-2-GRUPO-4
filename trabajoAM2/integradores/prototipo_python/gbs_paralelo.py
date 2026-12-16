"""GBS en paralelo: las mallas a la vez.

Por que se puede: en un paso GBS cada malla l es un Leap-Frog independiente
con 2 N_l = 2, 4, 6... subintervalos, todos desde el mismo U^n y con el mismo
Dt. Ninguna malla necesita a las demas; solo la extrapolacion (barata) las
mezcla. Asi que se pueden calcular las mallas 0..q_obj+1 a la vez, una por
proceso, y despues extrapolar en serie con exactamente la misma logica que
paso_gbs. Resultado: la MISMA trayectoria, bit a bit, que la version en serie.

Lo que cuesta:
  - Serie: sum(2 N_l + 1) evaluaciones, y se para en cuanto se cumple la
    tolerancia.
  - Paralelo: el camino critico es la malla mas fina, 2 N_max + 1, pero se
    calculan todas las mallas hasta q_obj+1 aunque el paso se acepte antes
    (trabajo desperdiciado), y cada malla hay que enviarla a otro proceso.
  - Las mallas no pesan lo mismo (2, 4, 6... subintervalos): con q+1 mallas
    la aceleracion ideal es sum(2 N_l + 1) / (2 N_q + 1), no q+1.

En Python se usan procesos y no hilos: el GIL no deja que dos hilos
ejecuten codigo Python a la vez. Enviar una fila a otro proceso cuesta del
orden de 0,1 ms, asi que solo compensa si F es cara (en GMAT, la gravedad
20x20 + Sol + Luna lo es; dos cuerpos en numpy no). CampoCostoso simula ese
coste para poder medirlo.
"""
from __future__ import annotations

import time
from concurrent.futures import Executor
from dataclasses import dataclass

import numpy as np

from gbs import N, Q_MAX, Campo, ResultadoPaso, leap_frog_filtrado, paso_gbs


@dataclass
class CampoCostoso:
    """F(U, t) con un coste artificial de coste_us microsegundos de CPU por
    evaluacion (espera activa), para simular un modelo de fuerzas caro.
    Es una clase y no un lambda para que se pueda enviar a otro proceso."""
    f: Campo
    coste_us: float = 0.0

    def __call__(self, U: np.ndarray, t: float) -> np.ndarray:
        if self.coste_us > 0:
            fin = time.perf_counter() + self.coste_us * 1e-6
            while time.perf_counter() < fin:
                pass
        return self.f(U, t)


class GBSParalelo:
    """Intento de paso GBS con las mallas en paralelo. Se usa como paso_gbs:

        with ProcessPoolExecutor(8) as pool:
            r = integrar_gbs(F, U0, 0, tf, paso=GBSParalelo(pool))

    Cuenta, para todo el recorrido:
      trabajo: evaluaciones de F hechas en total (incluye mallas sobrantes)
      camino:  evaluaciones en el camino critico (la malla mas fina de cada
               intento): lo que tardaria con un procesador por malla
    """

    def __init__(self, pool: Executor):
        self.pool = pool
        self.trabajo = 0
        self.camino = 0

    def __call__(self, F: Campo, U_n: np.ndarray, t_n: float, Dt: float, tol: float,
                 q_obj: int) -> ResultadoPaso:
        q_max = min(q_obj + 1, Q_MAX)
        mallas = range(q_max + 1)
        # Las mallas finas primero, para que no queden las ultimas en la cola
        futuros = {l: self.pool.submit(leap_frog_filtrado, F, U_n, t_n, Dt, N[l])
                   for l in reversed(mallas)}
        v_estrellas = [futuros[l].result() for l in mallas]

        self.trabajo += sum(2 * N[l] + 1 for l in mallas)
        self.camino += 2 * N[q_max] + 1
        # Misma extrapolacion y mismo control del paso que la version en serie
        return paso_gbs(F, U_n, t_n, Dt, tol, q_obj, mallas=v_estrellas)
