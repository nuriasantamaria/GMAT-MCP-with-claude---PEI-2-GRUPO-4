"""Replica en Python del BulirschStoer de GMAT (plugin ExtraPropagators, R2025a).

Traduccion linea a linea de SetMaximumDepth, MidpointMethod, PolyExtrapolate,
Step y AdaptStep de BulirschStoer.cpp, para compararlo con nuestro gbs.py en
igualdad de condiciones. Parametros por defecto de GMAT: depth 8,
bs_safety1 0.25, bs_safety2 0.70, MinimumReduction 0.7, MaximumReduction 1e-5,
scale_dt 0.1.
"""
from __future__ import annotations

from typing import NamedTuple

import numpy as np

from gbs import error_rss_step


class BSResult(NamedTuple):
    t: np.ndarray
    U: np.ndarray
    accepted: int
    rejected: int
    f_evals: int
    k_used: np.ndarray       # fila con la que se acepto cada paso
    err_ratio: np.ndarray    # error estimado / tolerancia al aceptar


def gmat_bs_integrate(f, U0, t0, tf, tol=1e-11, H0=60.0, Hmin=1e-3, Hmax=2700.0,
                      max_attempts=50, depth=8, time_bug=True):
    """time_bug=True reproduce el desfase de tiempo de MidpointMethod de GMAT
    (evalua z_i en t + (i-1)h en vez de t + ih); en dos cuerpos no influye."""
    s1, s2, min_red, max_red, scale_dt = 0.25, 0.70, 0.7, 1.0e-5, 0.1

    # --- SetMaximumDepth -----------------------------------------------------
    sub = [2 * i for i in range(depth + 2)]          # 0, 2, 4, 6, ...
    ai = [0.0] * (depth + 2)
    ai[0] = sub[0] + 1
    for i in range(depth):
        ai[i + 1] = ai[i] + sub[i + 1]
    ai[depth + 1] = ai[depth] + sub[depth + 1]       # en GMAT queda sin rellenar
    alpha = np.ones((depth + 1, depth + 1))
    for i in range(1, depth):
        for j in range(i):
            alpha[j][i] = (tol * s1) ** ((ai[j + 2] - ai[i + 2]) /
                                         ((ai[i + 2] - ai[1] + 1.0) * (2.0 * j + 3.0)))
    kopt = 1
    while kopt < depth and not ai[kopt + 1] > ai[kopt] * alpha[kopt - 1][kopt]:
        kopt += 1
    kmax = kopt

    evals = 0

    def midpoint(U, t, H, n):
        nonlocal evals
        h = H / n
        m = U.copy()
        nn = m + h * f(m, t)
        for i in range(1, n):
            ti = t + h * ((i - 1) if time_bug else i)
            d = f(nn, ti)
            m, nn = nn, m + 2 * h * d
        evals += n + 1
        return 0.5 * (m + nn + h * f(nn, t + H))

    def bs_step(U, t, H):
        """Step() de GMAT: devuelve (estado, error de cada nivel, kused)."""
        intervals, inter = [], []
        level_err = []
        for kused in range(kmax):
            est = midpoint(U, t, H, sub[kused + 1])
            intervals.append(H * H / sub[kused + 1] ** 2)
            # PolyExtrapolate (Neville en h^2, como Numerical Recipes)
            err_vec = est.copy()
            state = est.copy()
            if kused == 0:
                inter.append(est.copy())
            else:
                c = est.copy()
                for i in range(kused):
                    delta = 1.0 / (intervals[kused - 1 - i] - intervals[kused])
                    f1, f2 = intervals[kused] * delta, intervals[kused - 1 - i] * delta
                    q = inter[i].copy()
                    inter[i] = err_vec.copy()
                    dd = c - q
                    err_vec = f1 * dd
                    c = f2 * dd
                    state = state + err_vec
                inter.append(err_vec.copy())
            e = error_rss_step(err_vec, U, state)
            level_err.append(e)
            if kused > 1 and e < tol:
                return state, level_err, kused, True
        return state, level_err, kmax, False

    t, U, H = t0, np.asarray(U0, float), H0
    ts, Us, ks, ratios = [t], [U], [], []
    accepted = rejected = 0
    while t < tf:
        H = min(H, Hmax, tf - t)
        for _attempt in range(max_attempts):
            state, level_err, kused, ok = bs_step(U, t, H)
            if ok:
                break
            # AdaptStep, rama de rechazo
            rejected += 1
            e = level_err[-1]
            errkm = (e / (s1 * tol)) ** (1.0 / (2 * kused + 1))
            factor = 1.0
            if kused == kmax or kused == kopt + 1:
                factor = s2 / errkm
            elif kused == kopt and alpha[kopt - 1][kopt] < errkm:
                factor = 1.0 / errkm
            elif kopt == kmax and alpha[kused][kmax - 1] < errkm:
                factor = alpha[kused][kmax - 1] * s2 / errkm
            elif alpha[kused][kopt - 1] < errkm:
                factor = alpha[kused][kopt - 1] / errkm
            factor = min(factor, min_red)
            factor = max(factor, max_red)
            H *= factor
        else:
            raise RuntimeError("BS de GMAT: demasiados intentos")
        # AdaptStep, rama de exito
        taken = H
        working_min, scale = 1.0e35, 1.0
        for i in range(kused + 1):
            ratio = level_err[i] / tol
            fac = max(ratio, scale_dt)
            work = fac * ai[i + 2]
            if work < working_min:
                scale, working_min = fac, work
                kopt = min(i + 1, kmax)
        H_next = taken / scale
        if kopt >= kused and kopt < kmax:
            fac = min(scale, scale_dt)
            if ai[kopt + 1] * fac < working_min:
                kopt += 1
                H_next = taken / fac
        H_next = min(max(H_next, Hmin), Hmax)
        t, U = t + taken, state
        if abs(tf - t) <= 1e-12 * max(1.0, abs(tf)):
            t = tf
        ts.append(t)
        Us.append(U)
        ks.append(kused)
        ratios.append(level_err[kused] / tol)
        accepted += 1
        H = H_next
    return BSResult(np.array(ts), np.array(Us), accepted, rejected, evals,
                    np.array(ks), np.array(ratios))
