"""Cada estudio (integradores/estudios/ y datos_orbitas/estudios/) de punta a
punta sin GMAT: GmatConsole se
sustituye por una funcion que copia salidas reales de la prueba de humo (de la
misma mision). Comprueba que los nombres de caso no chocan, que los scripts se
generan, que la reduccion encuentra sus columnas y que se escriben las figuras.
Los NUMEROS no significan nada: son siempre los del mismo ejemplo."""
from __future__ import annotations

import runpy
import shutil
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from gbs_gmat import configuracion, estudio, rutas
from gbs_gmat.ejecutor import Ejecucion, Estado

TRABAJO = Path(__file__).resolve().parent.parent
HUMO = configuracion.leer().resultados / "prueba_humo"
EJEMPLO = {"ida_vuelta": "Molniya_dos_cuerpos_GBS_1em11_ida_vuelta_1d",
           "kepler": "Molniya_dos_cuerpos_GBS_1em11_kepler_1d",
           "por_vuelta": "Molniya_dos_cuerpos_GBS_1em11_por_vuelta_1d",
           "por_apogeo": "Molniya_dos_cuerpos_GBS_1em11_por_apogeo_1d",
           "por_paso": "Molniya_dos_cuerpos_GBS_1em11_por_paso_1d"}
ESTADO = "    0 0 0 0 0 0"           # X Y Z VX VY VZ que el ejemplo antiguo no tiene
ESTUDIOS = ["e1_kepler", "e2_orden", "e3_trabajo_precision", "e4_inclinacion_critica",
            "e5_lunisolar", "e6_barrido_sj31", "e7_historia_paso", "comparativa_completa",
            "serie_paralelo_gmat", "serie_paralelo_procesos"]


@pytest.fixture
def falso_gmat(tmp_path, monkeypatch):
    conf = replace(configuracion.leer(), resultados=tmp_path / "resultados")

    def ejecutar(script, carpeta, conf=None, timeout=None):
        texto = script.read_text(encoding="utf-8")
        mision = next(m for m in EJEMPLO if f"_{m}_" in carpeta.name or
                      carpeta.name.startswith("ref_") and m == "ida_vuelta")
        origen = HUMO / EJEMPLO[mision]
        for f in origen.glob("*.txt"):
            if f.name in ("startup.txt",):
                continue
            shutil.copy(f, carpeta / f.name)
        if mision == "ida_vuelta":
            ida = (carpeta / "ida.txt").read_text(encoding="latin-1").splitlines()
            ida = [ida[0] + "Sat.EarthMJ2000Eq.X Sat.EarthMJ2000Eq.Y Sat.EarthMJ2000Eq.Z "
                   "Sat.EarthMJ2000Eq.VX Sat.EarthMJ2000Eq.VY Sat.EarthMJ2000Eq.VZ"] + \
                  [l + ESTADO for l in ida[1:]]
            (carpeta / "ida.txt").write_text("\n".join(ida) + "\n", encoding="latin-1")
            if "Sat.EarthMJ2000Eq.X" not in texto:
                raise AssertionError("La plantilla ida_vuelta no reporta el estado final")
        if "Pasos.Filename = 'pasos.txt';" in texto:
            (carpeta / "pasos.txt").write_text(
                "Sat.A1ModJulian\n21545.0\n21545.5\n21546.0\n21545.5\n21545.0\n")
        if mision == "kepler" and "Prop.FixedRow" in texto:
            assert "Prop.FixedStep = true;" in texto
        consola = (carpeta / "consola.txt").read_text(encoding="utf-8")
        return Ejecucion(Estado.OK, 0, consola, carpeta, 0.1)

    monkeypatch.setattr(estudio, "ejecutar", ejecutar)
    monkeypatch.setattr(estudio, "cargar", lambda: conf)
    monkeypatch.setattr(configuracion, "cargar", lambda: conf)
    return conf


@pytest.mark.parametrize("nombre", ESTUDIOS)
def test_estudio_de_punta_a_punta(falso_gmat, nombre, monkeypatch) -> None:
    monkeypatch.syspath_prepend(str(rutas.script_estudio(nombre).parent))
    argv = [nombre, "--paralelo", "2"] if nombre != "serie_paralelo_procesos" else [nombre]
    monkeypatch.setattr(sys, "argv", argv)
    try:
        runpy.run_path(str(rutas.script_estudio(nombre)), run_name="__main__")
    except SystemExit as e:              # los estudios solo salen con codigo 0
        assert not e.code, e.code
    carpeta = falso_gmat.resultados
    assert list(carpeta.rglob("resumen.csv")), "no se escribio resumen.csv"
