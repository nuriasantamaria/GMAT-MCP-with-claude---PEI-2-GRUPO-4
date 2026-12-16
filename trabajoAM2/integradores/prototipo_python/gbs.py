"""GBS (Gragg-Bulirsch-Stoer): esquema unipaso, explicito y multimalla.

Con la notacion de clase, para avanzar el problema de Cauchy dU/dt = F(U, t)
de U^n en t_n a U^{n+1} en t_{n+1} = t_n + Dt:

1. Mallas. El intervalo [t_n, t_{n+1}] se cruza con varias mallas l, cada una
   con 2 N_l subintervalos de tamano h_l = Dt / (2 N_l). Usamos N_l = 1, 2, 3...

2. Leap-Frog en cada malla:
       v_0 = U^n,   v_1 = U^n + h F^n,   v_{j+1} = v_{j-1} + 2 h F_j
   y un filtrado que mata la solucion espuria del Leap-Frog:
       v*_l = 1/4 (v_{2N-1} + 2 v_{2N} + v_{2N+1})

3. Extrapolacion. El error de v*_l solo tiene potencias pares de h:
   U(h) = U_0 + a_1 h^2 + a_2 h^4 + ...  Con x = h^2, por las q+1 mallas pasa
   un polinomio de grado q, y su valor en x = 0 aproxima la solucion exacta:
       U^{n+1} = U(x = 0) = sum_j v*_j l_j(0)   (polinomios de Lagrange)
   Con q+1 mallas el esquema es de orden 2q + 2.

4. Control. El error se estima comparando el resultado con q+1 mallas y con q.
   Con el se elige el siguiente Dt y cuantas mallas usar (q): mas cuanto mas
   rapido cambie la fisica.

Dos detalles de calculo, equivalentes a lo de clase:
  - El filtrado se calcula como 1/2 (v_{2N-1} + v_{2N} + h F_{2N}), que es lo
    mismo porque v_{2N+1} = v_{2N-1} + 2 h F_{2N}, y ahorra calcular v_{2N+1}.
  - El polinomio de Lagrange en x = 0 se evalua con la recurrencia de Neville
    (fila_extrapolacion): da el mismo valor y, de paso, el resultado con una
    malla menos, que es la estimacion del error. extrapolacion_lagrange es la
    formula de clase tal cual; pruebas/test_gbs_clase.py comprueba que
    coinciden.

El error se mide como GMAT (ErrorControl = RSSStep), para que la version C++
(plugin/src/integradores/GBS.cpp, mismos nombres) se comporte igual.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple

import numpy as np

Campo = Callable[[np.ndarray, float], np.ndarray]     # F(U, t)

N = (1, 2, 3, 4, 5, 6, 7, 8)     # N_l de cada malla: 2 N_l subintervalos
Q_MAX = len(N) - 1               # grado maximo del polinomio (8 mallas)

SEGURIDAD = 0.94        # factor de seguridad al cambiar Dt
FRACCION_TOL = 0.65     # se apunta al 65 % de la tolerancia
FACTOR_MIN = 0.2        # Dt no se reduce mas de x5 de una vez
FACTOR_MAX = 4.0        # ni crece mas de x4


# ----------------------------------------------------------------------------
# 1-2. Leap-Frog con filtrado en una malla
# ----------------------------------------------------------------------------
def leap_frog_filtrado(F: Campo, U_n: np.ndarray, t_n: float, Dt: float, N_l: int) -> np.ndarray:
    """v*_l: Leap-Frog con 2 N_l subintervalos sobre [t_n, t_n + Dt] y filtrado."""
    h = Dt / (2 * N_l)
    v_ant = U_n                                  # v_0
    v = U_n + h * F(U_n, t_n)                    # v_1 (Euler para arrancar)
    for j in range(1, 2 * N_l):                  # v_{j+1} = v_{j-1} + 2h F_j
        v_ant, v = v, v_ant + 2 * h * F(v, t_n + j * h)
    return 0.5 * (v + v_ant + h * F(v, t_n + Dt))   # v*: filtrado


# ----------------------------------------------------------------------------
# 3. Extrapolacion a x = h^2 = 0
# ----------------------------------------------------------------------------
def fila_extrapolacion(T_ant: list[np.ndarray], v_estrella: np.ndarray, q: int) -> list[np.ndarray]:
    """Fila q de la tabla de Neville al anadir la malla q (v_estrella).

    T[q][j] es el valor en x = 0 del polinomio de Lagrange por las mallas
    q-j, ..., q. Asi T[q][q] usa las q+1 mallas (orden 2q+2) y T[q][q-1] una
    menos. Con x_l = h_l^2, x_{q-j} / x_q = (N_q / N_{q-j})^2.
    """
    T = [v_estrella]
    for j in range(1, q + 1):
        r = (N[q] / N[q - j]) ** 2
        T.append(T[j - 1] + (T[j - 1] - T_ant[j - 1]) / (r - 1))
    return T


def extrapolacion_lagrange(v_estrellas: list[np.ndarray], N_mallas: list[int]) -> np.ndarray:
    """Formula de clase: U(0) = sum_j v*_j l_j(0), con x_j = h_j^2.

    Solo para comprobar que coincide con fila_extrapolacion; el integrador
    usa Neville porque ademas da la estimacion del error.
    """
    x = [1.0 / (2 * N_j) ** 2 for N_j in N_mallas]     # h_j^2, salvo el factor Dt^2
    U_0 = np.zeros_like(v_estrellas[0])
    for j, v_j in enumerate(v_estrellas):
        l_j = 1.0
        for i, x_i in enumerate(x):
            if i != j:
                l_j *= (0.0 - x_i) / (x[j] - x_i)
        U_0 = U_0 + v_j * l_j
    return U_0


def gbs_fijo(F: Campo, U_n: np.ndarray, Dt: float, t_n: float, q: int = 3) -> np.ndarray:
    """Un paso GBS sin control de error, con q+1 mallas (orden 2q+2).
    Firma de los esquemas del proyecto anterior: esquema(F, U, Dt, t)."""
    T: list[np.ndarray] = []
    for l in range(q + 1):
        T = fila_extrapolacion(T, leap_frog_filtrado(F, U_n, t_n, Dt, N[l]), l)
    return T[-1]


# ----------------------------------------------------------------------------
# 4. Control: error estimado, Dt siguiente y numero de mallas
# ----------------------------------------------------------------------------
def error_rss_step(dif: np.ndarray, U_n: np.ndarray, U_n1: np.ndarray,
                   umbral: float = 0.1) -> float:
    """Error como GMAT (ODEModel::EstimateError, RSSStep): para r y para v,
    |error| / |cambio en el paso|, o el error absoluto si el cambio^2 < umbral."""
    peor = 0.0
    for i in range(0, len(U_n1), 3):
        cambio = float(np.sum((U_n1[i:i + 3] - U_n[i:i + 3]) ** 2))
        err = float(np.sum(dif[i:i + 3] ** 2))
        err = np.sqrt(err / cambio) if cambio > umbral else np.sqrt(err)
        peor = max(peor, err)
    return peor


def factor_paso(err: float, tol: float, q: int) -> float:
    """Factor por el que multiplicar Dt para que el error con q+1 mallas sea el
    65 % de tol. El estimador es de orden 2q+1, de ahi la raiz."""
    fac = SEGURIDAD * (FRACCION_TOL * tol / max(err, 1e-300)) ** (1 / (2 * q + 1))
    return min(FACTOR_MAX, max(FACTOR_MIN, fac))


def grado_inicial(tol: float) -> int:
    """q inicial: mas exigencia, mas mallas. floor(-0.6 log10(tol) + 2)."""
    return int(np.clip(np.floor(-0.6 * np.log10(tol) + 2.0), 1, Q_MAX - 1))


class ResultadoPaso(NamedTuple):
    U: np.ndarray | None     # U^{n+1}, o None si el paso se rechaza
    Dt_sig: float            # Dt propuesto para el siguiente intento
    q_sig: int               # q para el siguiente paso
    q_usado: int             # ultimo q calculado
    evals: int               # evaluaciones de F gastadas


def paso_gbs(F: Campo, U_n: np.ndarray, t_n: float, Dt: float, tol: float,
             q_obj: int, mallas: list[np.ndarray] | None = None) -> ResultadoPaso:
    """Un intento de paso de t_n a t_n + Dt, apuntando a q_obj+1 mallas.

    Se anaden mallas una a una. Se acepta en cuanto el resultado con q+1 mallas
    (q >= q_obj - 1) cumple la tolerancia; si con q_obj + 2 mallas no la
    cumple, se rechaza. Al aceptar, el q del siguiente paso se elige por coste:
    evaluaciones por unidad de tiempo, evals / Dt optimo.

    mallas: los v*_l ya calculados, todos a la vez (gbs_paralelo.py). Si es
    None se calculan aqui, uno detras de otro y solo los que hagan falta.
    """
    T: list[np.ndarray] = []
    evals = 0
    Dt_opt: dict[int, float] = {}     # Dt optimo segun q
    coste: dict[int, float] = {}      # evaluaciones por segundo propagado segun q
    q_max = min(q_obj + 1, Q_MAX)
    for q in range(q_max + 1):
        v_estrella = leap_frog_filtrado(F, U_n, t_n, Dt, N[q]) if mallas is None else mallas[q]
        T = fila_extrapolacion(T, v_estrella, q)
        evals += 2 * N[q] + 1
        if q == 0:
            continue
        err = error_rss_step(T[q] - T[q - 1], U_n, T[q])
        Dt_opt[q] = Dt * factor_paso(err, tol, q)
        coste[q] = evals / Dt_opt[q]
        if q >= q_obj - 1 and err <= tol:
            # Aceptado: el siguiente paso con una malla menos, mas o las mismas
            if q - 1 in coste and coste[q - 1] < 0.8 * coste[q]:
                return ResultadoPaso(T[q], Dt_opt[q - 1], q - 1, q, evals)
            if q < Q_MAX - 1 and (q - 1 not in coste or coste[q] < 0.9 * coste[q - 1]):
                evals_sig = evals + 2 * N[q + 1] + 1
                return ResultadoPaso(T[q], Dt_opt[q] * evals_sig / evals, q + 1, q, evals)
            return ResultadoPaso(T[q], Dt_opt[q], q, q, evals)
    # Rechazado: repetir con el Dt optimo para q_obj
    q_sig = min(q_obj, q_max)
    return ResultadoPaso(None, Dt_opt[q_sig], q_sig, q_max, evals)


# ----------------------------------------------------------------------------
# Integracion completa
# ----------------------------------------------------------------------------
class ResultadoGBS(NamedTuple):
    t: np.ndarray            # instantes aceptados
    U: np.ndarray            # estados, una fila por instante
    aceptados: int           # pasos aceptados
    rechazados: int          # intentos repetidos por no cumplir la tolerancia
    evals_F: int             # evaluaciones de F (el coste de verdad)


def integrar_gbs(F: Campo, U0: np.ndarray, t0: float, tf: float, tol: float = 1e-11,
                 Dt0: float = 60.0, Dt_min: float = 1e-3, Dt_max: float = 2700.0,
                 max_intentos: int = 50, paso: Callable[..., ResultadoPaso] = paso_gbs
                 ) -> ResultadoGBS:
    """Integra de t0 a tf. Parametros como en GMAT: tol = Accuracy,
    Dt0 = InitialStepSize, Dt_min = MinStep, Dt_max = MaxStep,
    max_intentos = MaxStepAttempts. paso: paso_gbs (en serie) o un GBSParalelo."""
    t, U, Dt = t0, np.asarray(U0, float), Dt0
    q = grado_inicial(tol)
    ts, Us = [t], [U]
    aceptados = rechazados = evals = 0
    while t < tf:
        Dt = min(Dt, Dt_max, tf - t)           # el ultimo paso cae justo en tf
        for _ in range(max_intentos):
            r = paso(F, U, t, Dt, tol, q)
            evals += r.evals
            q = r.q_sig
            if r.U is not None:
                break
            rechazados += 1
            Dt = r.Dt_sig
            if Dt < Dt_min:
                raise RuntimeError(f"GBS: paso por debajo de MinStep en t = {t:.3f} s")
        else:
            raise RuntimeError(f"GBS: {max_intentos} intentos sin cumplir la tolerancia")
        t, U, Dt = t + Dt, r.U, r.Dt_sig
        if abs(tf - t) <= 1e-12 * max(1.0, abs(tf)):
            t = tf                              # evita un ultimo paso de 1e-13 s
        ts.append(t)
        Us.append(U)
        aceptados += 1
    return ResultadoGBS(np.array(ts), np.array(Us), aceptados, rechazados, evals)
