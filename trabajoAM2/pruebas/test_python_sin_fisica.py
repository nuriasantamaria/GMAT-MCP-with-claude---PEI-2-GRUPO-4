"""Regla 1: el paquete y los estudios no contienen mecanica orbital."""
from __future__ import annotations

import re
from pathlib import Path

from gbs_gmat import rutas

TRABAJO = Path(__file__).resolve().parent.parent
PROHIBIDO = re.compile(r"398600|6378\.1|1\.08262|kepler\(|sqrt\(\s*mu|np\.arctan2|solve_kepler")


def ficheros() -> list[Path]:
    return [p for d in (rutas.CONEXION, *rutas.CARPETAS_ESTUDIOS, rutas.MCP) for p in d.rglob("*.py")]


def test_sin_formulas_orbitales() -> None:
    malos = []
    for p in ficheros():
        texto = p.read_text(encoding="utf-8")
        if p.name == "catalogo.py":           # unico sitio con las constantes de entrada
            continue
        malos += [f"{p.name}: {m.group(0)}" for m in PROHIBIDO.finditer(texto)]
    assert not malos, malos
