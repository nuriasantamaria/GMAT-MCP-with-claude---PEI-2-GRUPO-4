"""Reducciones sin fisica: finales, maximos, sumas y ajustes lineales sobre
columnas que ya reporto GMAT."""
from __future__ import annotations

from collections.abc import Iterable

import numpy as np

CAMPOS_SUMABLES = ("evals", "intentos", "aceptados", "rechazados", "t_integrador_s",
                   "t_campo_s", "evals_trabajo_paralelo", "evals_camino_critico")


def final(x: np.ndarray) -> float:
    return float(x[-1]) if len(x) else float("nan")


def maximo(x: np.ndarray) -> float:
    """Maximo del valor absoluto."""
    return float(np.max(np.abs(x))) if len(x) else float("nan")


def sumar_contadores(contadores: Iterable[dict[str, float | str]]) -> dict[str, float]:
    """Suma los campos numericos de todas las lineas CONTADOR_INTEGRADOR. Un
    campo que alguna linea da como 'nd' queda en NaN."""
    total: dict[str, float] = {}
    for linea in contadores:
        for campo in CAMPOS_SUMABLES:
            if campo in linea:
                valor = linea[campo]
                valor = valor if isinstance(valor, float) else float("nan")
                total[campo] = total.get(campo, 0.0) + valor
    return total


def desenrollar_grados(angulo: np.ndarray) -> np.ndarray:
    """Quita los saltos de 360 grados para poder ajustar una recta."""
    return np.rad2deg(np.unwrap(np.deg2rad(np.asarray(angulo, dtype=float))))


def tasa_secular(t: np.ndarray, angulo_grados: np.ndarray) -> float:
    """Pendiente por minimos cuadrados de un angulo (desenrollado) frente a t."""
    pendiente, _ = np.polyfit(np.asarray(t, dtype=float), desenrollar_grados(angulo_grados), 1)
    return float(pendiente)


def pendiente_loglog(x: np.ndarray, y: np.ndarray) -> float:
    """Pendiente de log10(y) frente a log10(x) (orden de convergencia)."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    ok = (x > 0) & (y > 0)
    pendiente, _ = np.polyfit(np.log10(x[ok]), np.log10(y[ok]), 1)
    return float(pendiente)


def pasos_ida_vuelta(t: np.ndarray) -> tuple[int, int]:
    """Pasos hacia delante y hacia atras en una columna de tiempo por paso."""
    d = np.diff(np.asarray(t, dtype=float))
    return int(np.sum(d > 0)), int(np.sum(d < 0))


def envolver_grados(angulo: np.ndarray) -> np.ndarray:
    """Angulo llevado a (-180, 180] grados (para diferencias de longitud)."""
    a = np.mod(np.asarray(angulo, dtype=float) + 180.0, 360.0) - 180.0
    return np.where(a == -180.0, 180.0, a)


def ajuste_en_rango(x: np.ndarray, y: np.ndarray, y_min: float, y_max: float,
                    minimo: int = 3) -> float:
    """Pendiente log-log usando solo los puntos con y_min < y < y_max (la zona
    donde la recta es limpia: sin el suelo del redondeo ni la saturacion).
    NaN si quedan menos de 'minimo' puntos."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    ok = np.isfinite(y) & (y > y_min) & (y < y_max) & (x > 0)
    if ok.sum() < minimo:
        return float("nan")
    return pendiente_loglog(x[ok], y[ok])
