"""Scripts que genera generador.py (sin GMAT)."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from gbs_gmat import catalogo as cat, generador


def caso(mision: str = "ida_vuelta", **cambios) -> cat.Caso:
    c = cat.Caso(cat.ORBITAS["Molniya"], cat.MODELOS["J2"], cat.INTEGRADORES["GBS"],
                 cat.MISIONES[mision], 3)
    return c.con(**cambios)


@pytest.mark.parametrize("mision", list(cat.MISIONES))
@pytest.mark.parametrize("modelo", list(cat.MODELOS))
def test_sin_huecos_y_type_primero(mision: str, modelo: str) -> None:
    texto = generador.componer(caso(mision, fuerzas=cat.MODELOS[modelo]))
    assert "$" not in texto
    prop = [l for l in texto.splitlines() if l.startswith("Prop.")]
    assert prop[0] == "Prop.Type = GBS;"
    assert texto.count("BeginMissionSequence;") == 1


@pytest.mark.parametrize("mision", list(cat.MISIONES))
def test_reportfiles_con_cabecera_y_precision(mision: str) -> None:
    m = cat.MISIONES[mision]
    m = m.con(pasos=True) if mision == "ida_vuelta" else m
    texto = generador.componer(caso().con(mision=m))
    for n in re.findall(r"Create ReportFile (\w+);", texto):
        assert f"{n}.WriteHeaders = true;" in texto
        assert f"{n}.Precision = 16;" in texto
    ficheros = re.findall(r"Filename = '(\w+)\.txt'", texto)
    assert sorted(ficheros) == sorted(m.ficheros)


def test_una_sentencia_por_linea() -> None:
    for linea in generador.componer(caso("kepler")).splitlines():
        if not linea.lstrip().startswith("%"):
            assert linea.count(";") <= 1, linea


def test_elementos_con_todas_las_cifras() -> None:
    texto = generador.componer(caso(orbita=cat.ORBITAS["Molniya"].con(inc=63.43491234567891)))
    assert "Sat.INC = 63.43491234567891;" in texto
    assert "Sat.AOP = 270.0;" in texto


def test_constantes_son_datos_del_catalogo() -> None:
    texto = generador.componer(caso("por_vuelta"))
    assert f"mu = {cat.CONSTANTES['mu']!r};" in texto
    assert f"j2 = {cat.CONSTANTES['j2']!r};" in texto


def test_opciones_gbs() -> None:
    c = caso(integrador=cat.INTEGRADORES["GBS"].con(fila_fija=3, paso_fijo=True))
    texto = generador.componer(c)
    assert "Prop.FixedRow = 3;" in texto and "Prop.FixedStep = true;" in texto
    assert "FixedRow" not in generador.componer(caso())
    with pytest.raises(ValueError):
        generador.componer(caso(integrador=cat.INTEGRADORES["RungeKutta89Contado"].con(fila_fija=3)))


def test_kepler_solo_cuando_hace_falta() -> None:
    assert "SatKepler" in generador.componer(caso("kepler"))
    assert "SatKepler" not in generador.componer(caso("por_vuelta"))


def test_generar_escribe_script_y_json(tmp_path: Path) -> None:
    script = generador.generar(caso(), tmp_path, {"dll_sha1": "abc"})
    assert script.read_text(encoding="utf-8").startswith("%  Generado")
    datos = json.loads((tmp_path / "caso.json").read_text(encoding="utf-8"))
    assert datos["orbita"]["aop"] == 270.0 and datos["dll_sha1"] == "abc"


def test_nombres_distintos() -> None:
    a = caso()
    b = a.con(integrador=a.integrador.con(accuracy=1e-9))
    assert a.nombre != b.nombre
    assert a.con(etiqueta="x").nombre == "x"
