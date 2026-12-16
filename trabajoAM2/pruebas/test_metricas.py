"""Reducciones de metricas.py (sin GMAT)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from gbs_gmat import lectura, metricas

EJEMPLOS = Path(__file__).resolve().parent / "ejemplos"


def test_sumar_contadores() -> None:
    c = lectura.leer_contadores((EJEMPLOS / "consola.txt").read_text(encoding="utf-8"))
    total = metricas.sumar_contadores(c)
    assert total["evals"] == 1892 + 1808 + 6285 + 6189 + 1808
    assert total["aceptados"] + total["rechazados"] == total["intentos"]


def test_sumar_contadores_nd_da_nan() -> None:
    c = lectura.leer_contadores((EJEMPLOS / "consola_rk.txt").read_text(encoding="utf-8"))
    total = metricas.sumar_contadores(c)
    assert np.isnan(total["t_campo_s"])
    assert total["evals"] == 3648


def test_tasa_secular_desenrolla() -> None:
    t = np.linspace(0.0, 10.0, 50)
    angulo = np.mod(350.0 - 3.0 * t, 360.0)          # cruza 0 grados
    assert metricas.tasa_secular(t, angulo) == pytest.approx(-3.0)


def test_pendiente_loglog() -> None:
    x = np.array([60.0, 120.0, 240.0, 480.0])
    assert metricas.pendiente_loglog(x, 1e-3 * x ** 6) == pytest.approx(6.0)


def test_final_maximo_pasos() -> None:
    x = np.array([1.0, -5.0, 2.0])
    assert metricas.final(x) == 2.0
    assert metricas.maximo(x) == 5.0
    assert metricas.pasos_ida_vuelta(np.array([0, 1, 2, 3, 2, 1, 0.0])) == (3, 3)
