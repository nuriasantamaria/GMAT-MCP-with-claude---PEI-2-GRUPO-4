"""Lectura de ReportFile y consola con ficheros de ejemplo (sin GMAT)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from gbs_gmat import lectura

EJEMPLOS = Path(__file__).resolve().parent / "ejemplos"


def test_reportfile_salta_cabeceras_repetidas() -> None:
    d = lectura.leer_reportfile(EJEMPLOS / "por_vuelta.txt")
    assert list(d)[:2] == ["t_dias", "Sat.EarthMJ2000Eq.RAAN"]
    assert len(d["t_dias"]) == 5
    assert d["t_dias"][0] == 0.0
    assert d["Wdot_teo"][0] == pytest.approx(-0.1477183688959339, rel=1e-15)


def test_reportfile_agrupa_gregorian() -> None:
    d = lectura.leer_reportfile(EJEMPLOS / "gregorian.txt")
    assert "Sat.UTCGregorian" in d
    assert d["Sat.UTCGregorian"][0] == "01 Jan 2000 12:00:00.000"
    assert d["Sat.Earth.MA"].dtype == float
    assert d["t0"].dtype == float
    assert len(d["E"]) == 3           # 3 Report: la cabecera repetida se salta


def test_fila_con_palabras_de_mas_falla() -> None:
    with pytest.raises(ValueError):
        lectura.partir_fila(["1", "2", "3"], ["a", "b"])


def test_contadores() -> None:
    consola = (EJEMPLOS / "consola.txt").read_text(encoding="utf-8")
    c = lectura.leer_contadores(consola)
    assert len(c) == 5
    assert c[0]["tipo"] == "GBS"
    assert c[0]["evals"] == 1892.0
    assert c[2]["evals_camino_critico"] == 1881.0


def test_contador_nd() -> None:
    c = lectura.leer_contadores((EJEMPLOS / "consola_rk.txt").read_text(encoding="utf-8"))
    assert c[0]["t_campo_s"] == "nd"
    assert c[0]["evals"] == 3648.0


def test_tiempo() -> None:
    assert lectura.leer_tiempo((EJEMPLOS / "consola.txt").read_text(encoding="utf-8")) == 0.103
    assert lectura.leer_tiempo("nada") is None


def test_convertir_texto() -> None:
    assert lectura.convertir(["a", "1"]).dtype == object
    assert np.array_equal(lectura.convertir(["1", "2.5"]), [1.0, 2.5])
