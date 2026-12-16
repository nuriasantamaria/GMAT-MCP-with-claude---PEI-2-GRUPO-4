"""Bucle de estudio, configuracion local y servidor MCP sin GMAT: GmatConsole
se sustituye por una funcion que copia salidas reales de la prueba de humo."""
from __future__ import annotations

import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from gbs_gmat import catalogo as cat, configuracion, estudio, rutas
from gbs_gmat.ejecutor import Ejecucion, Estado

TRABAJO = Path(__file__).resolve().parent.parent
EJEMPLO = configuracion.leer().resultados / "prueba_humo" / "Molniya_dos_cuerpos_GBS_1em11_ida_vuelta_1d"


@pytest.fixture
def falso_gmat(tmp_path, monkeypatch):
    """Configuracion con resultados en tmp_path y un 'GMAT' que copia el ejemplo."""
    conf = replace(configuracion.leer(), resultados=tmp_path / "resultados")
    llamadas = []

    def ejecutar(script, carpeta, conf=None, timeout=None):
        llamadas.append(carpeta)
        for n in ("ida.txt", "ida_vuelta.txt", "consola.txt"):
            shutil.copy(EJEMPLO / n, carpeta / n)
        consola = (carpeta / "consola.txt").read_text(encoding="utf-8")
        return Ejecucion(Estado.OK, 0, consola, carpeta, 0.5)

    monkeypatch.setattr(estudio, "ejecutar", ejecutar)
    monkeypatch.setattr(configuracion, "cargar", lambda: conf)
    return conf, llamadas


def caso() -> cat.Caso:
    return cat.Caso(cat.ORBITAS["Molniya"], cat.MODELOS["dos_cuerpos"], cat.INTEGRADORES["GBS"],
                    cat.MISIONES["ida_vuelta"], 1)


def test_estudio_relee_fuerza_y_mide_tiempo(falso_gmat) -> None:
    conf, llamadas = falso_gmat
    reducir = lambda r: {"err": float(r.informes["ida_vuelta"]["err_r_km"][-1])}  # noqa: E731
    t = estudio.ejecutar_estudio("x", [caso()], reducir, conf=conf)
    assert len(llamadas) == 1 and bool(t.lanzado[0]) and t.err[0] > 0
    t = estudio.ejecutar_estudio("x", [caso()], reducir, conf=conf)
    assert len(llamadas) == 1 and not bool(t.lanzado[0])          # releido
    t = estudio.ejecutar_estudio("x", [caso()], reducir, conf=conf, forzar=True)
    assert len(llamadas) == 2
    datos = json.loads((conf.resultados / "x" / "ejecucion_estudio.json").read_text())
    assert datos["casos"] == 1 and datos["lanzados"] == 1 and datos["segundos_total"] >= 0


def test_configuracion_local_sustituye(tmp_path) -> None:
    (tmp_path / "configuracion.json").write_text(json.dumps(
        {"gmat_bin": "A", "gmat_version": "R2026a", "gmat_build_date": "x", "dll": "d.dll"}))
    (tmp_path / "configuracion.local.json").write_text(json.dumps({"gmat_bin": "B"}))
    assert configuracion.leer(tmp_path / "configuracion.json").gmat_bin == Path("B")


def test_nombre_distingue_opciones_del_integrador() -> None:
    a = caso()
    b = a.con(integrador=a.integrador.con(paso_max=300.0))
    c = a.con(integrador=a.integrador.con(fila_fija=3, paso_fijo=True, paso_inicial=120.0))
    assert a.nombre != b.nombre and "_max300" in b.nombre
    assert "_k3" in c.nombre and "_H120" in c.nombre
    assert "_max" not in caso().con(integrador=cat.INTEGRADORES["Euler"]).nombre


def test_mcp_propagar(falso_gmat) -> None:
    pytest.importorskip("mcp")
    sys.path.insert(0, str(rutas.MCP))
    import servidor_gmat as s
    monkey_conf, _ = falso_gmat
    d = s.propagar(orbita="Molniya", inc_deg=62.0, paso_max_s=300.0)
    assert d["estado"] == "ok" and d["paso_max_s"] == 300.0
    assert "Molniya_inc62" in d["carpeta"] and "_max300" in d["carpeta"]
    assert d["informes"]["ida_vuelta"]["ultima"]["err_r_km"] > 0
    assert d["serie_paralelo"]["aceleracion_ideal"] > 1
    script = (monkey_conf.resultados / "mcp" / Path(d["carpeta"]).name / "caso.script").read_text()
    assert "Sat.INC = 62.0;" in script and "Prop.MaxStep = 300.0;" in script


def test_cambio_de_plantilla_repite_el_caso(falso_gmat) -> None:
    conf, llamadas = falso_gmat
    reducir = lambda r: {}  # noqa: E731
    estudio.ejecutar_estudio("y", [caso()], reducir, conf=conf)
    script = conf.resultados / "y" / caso().nombre / "caso.script"
    script.write_text(script.read_text(encoding="utf-8") + "% cambio\n", encoding="utf-8")
    estudio.ejecutar_estudio("y", [caso()], reducir, conf=conf)
    assert len(llamadas) == 2
