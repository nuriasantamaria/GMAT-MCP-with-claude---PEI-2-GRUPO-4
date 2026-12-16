"""Regla 2: el proyecto es modular, y estas pruebas lo vigilan.

1. Dependencias en un solo sentido. Cada carpeta solo puede importar lo que
   le toca (tabla PERMITIDOS): todo pasa por conexion_gmat/gbs_gmat, el
   paquete no importa nada de fuera, el prototipo no depende de GMAT y un
   estudio no importa otro estudio.
2. Rutas en un solo sitio. Fuera de gbs_gmat/rutas.py nadie construye rutas
   a carpetas del proyecto (TRABAJO / "gui" ...); la unica excepcion es la
   linea de arranque que pone conexion_gmat/ en sys.path.
3. Todo arranca desde cualquier carpeta: cada script con argumentos responde
   a --help lanzado desde una carpeta ajena.
4. Lo que no es Python tambien apunta bien: .mcp.json, la web (que lee
   resultados/ con una ruta relativa) y las carpetas declaradas en rutas.py.
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from gbs_gmat import configuracion, rutas

TRABAJO = rutas.TRABAJO
IGNORAR = ("resultados", "plugin/dependencias")
CARPETAS = {"integradores", "datos_orbitas", "conexion_gmat", "servidor_mcp", "plugin", "gui",
            "docs", "pruebas", "estudios", "aplicacion", "prototipo_python", "interfaz",
            "dependencias"}

# Carpeta -> modulos locales que puede importar ("propios": los de su misma carpeta)
PERMITIDOS = {
    "conexion_gmat/gbs_gmat": {"gbs_gmat"},
    "integradores/prototipo_python": {"propios"},          # independiente de GMAT
    "integradores/estudios": {"_comun", "gbs_gmat"},
    "datos_orbitas/estudios": {"_comun", "gbs_gmat"},
    "datos_orbitas/aplicacion": {"gbs_gmat"},
    "servidor_mcp": {"gbs_gmat"},
    "gui": {"gbs_gmat"},
    "plugin": set(),
}


def ficheros_py() -> list[Path]:
    return [p for p in TRABAJO.rglob("*.py")
            if not p.relative_to(TRABAJO).as_posix().startswith(IGNORAR)]


MODULOS_LOCALES = {p.stem for p in ficheros_py()} | {"gbs_gmat"}


def regla(p: Path) -> tuple[str, set[str]] | None:
    rel = p.relative_to(TRABAJO).as_posix()
    for carpeta, permitidos in PERMITIDOS.items():
        if rel.startswith(carpeta + "/"):
            return carpeta, permitidos
    return None


def importados(p: Path) -> set[str]:
    nombres = set()
    for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            nombres |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            nombres.add(n.module.split(".")[0])
    return nombres & MODULOS_LOCALES


def test_dependencias_en_un_solo_sentido() -> None:
    malos = []
    for p in ficheros_py():
        r = regla(p)
        if r is None:                       # pruebas/ puede usarlo todo
            continue
        carpeta, permitidos = r
        if "propios" in permitidos:
            permitidos = {q.stem for q in (TRABAJO / carpeta).glob("*.py")}
        extra = importados(p) - permitidos - {p.stem}
        if extra:
            malos.append(f"{p.relative_to(TRABAJO).as_posix()} importa {sorted(extra)} "
                         f"(en {carpeta}/ solo se permite {sorted(permitidos)})")
    assert not malos, "\n".join(malos)


def test_todo_fichero_tiene_regla() -> None:
    """Un .py nuevo fuera de pruebas/ tiene que caer en alguna fila de PERMITIDOS."""
    sueltos = [p.relative_to(TRABAJO).as_posix() for p in ficheros_py()
               if regla(p) is None and not p.relative_to(TRABAJO).as_posix().startswith("pruebas/")]
    assert not sueltos, f"Anade su carpeta a PERMITIDOS: {sueltos}"


def es_resultados(nodo: ast.AST) -> bool:
    """conf.resultados / "aplicacion" es una carpeta de resultados, no de codigo."""
    while isinstance(nodo, ast.BinOp):
        nodo = nodo.left
    return isinstance(nodo, ast.Attribute) and nodo.attr == "resultados"


def test_rutas_solo_en_rutas_py() -> None:
    malos = []
    for p in ficheros_py():
        if p == Path(rutas.__file__).resolve():
            continue
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if (isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div)
                    and isinstance(n.right, ast.Constant) and n.right.value in CARPETAS
                    and n.right.value != "conexion_gmat" and not es_resultados(n.left)):
                malos.append(f"{p.relative_to(TRABAJO).as_posix()}:{n.lineno} "
                             f"construye .../{n.right.value}: usa gbs_gmat.rutas")
    assert not malos, "\n".join(malos)


def test_conexion_gmat_solo_en_el_arranque() -> None:
    """La unica ruta escrita a mano es la de sys.path hacia conexion_gmat/."""
    malos = []
    for p in ficheros_py():
        if p in (Path(rutas.__file__).resolve(), Path(__file__).resolve()):
            continue
        for i, linea in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if '"conexion_gmat"' in linea and "sys.path" not in linea and "_CONEXION" not in linea:
                malos.append(f"{p.relative_to(TRABAJO).as_posix()}:{i}")
    assert not malos, malos


def test_carpetas_de_rutas_existen() -> None:
    faltan = [n for n, v in vars(rutas).items()
              if n.isupper() and isinstance(v, Path) and not v.exists()]
    assert not faltan, f"rutas.py declara carpetas que no existen: {faltan}"


def test_arranques_de_estudios_iguales() -> None:
    textos = {(c / "_comun.py").read_text(encoding="utf-8") for c in rutas.CARPETAS_ESTUDIOS}
    assert len(textos) == 1, "Los _comun.py de cada carpeta de estudios deben ser identicos"


def scripts_con_argumentos() -> list[Path]:
    carpetas = [*rutas.CARPETAS_ESTUDIOS, rutas.APLICACION, rutas.GUI, rutas.PRUEBAS]
    return sorted(p for c in carpetas for p in c.rglob("*.py")
                  if not p.name.startswith(("test_", "conftest"))
                  and "argparse" in p.read_text(encoding="utf-8"))


@pytest.mark.parametrize("script", scripts_con_argumentos(),
                         ids=lambda p: p.relative_to(TRABAJO).as_posix())
def test_arranca_desde_cualquier_carpeta(script: Path, tmp_path: Path) -> None:
    r = subprocess.run([sys.executable, str(script), "--help"], cwd=tmp_path,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]


def test_mcp_json_apunta_al_servidor() -> None:
    datos = json.loads((TRABAJO.parent / ".mcp.json").read_text(encoding="utf-8"))
    script = TRABAJO.parent / datos["mcpServers"]["gmat"]["args"][0]
    assert script.resolve() == (rutas.MCP / "servidor_gmat.py").resolve()


def test_la_web_encuentra_resultados() -> None:
    """js/datos/fuente.js lee resultados/ con una ruta relativa a su carpeta."""
    fuente = rutas.INTERFAZ / "js" / "datos" / "fuente.js"
    relativa = re.search(r"[\"']((?:\.\./)+resultados/)[\"']", fuente.read_text(encoding="utf-8"))
    assert relativa, "fuente.js ya no tiene la ruta relativa a resultados/"
    assert (fuente.parent / relativa.group(1)).resolve() == configuracion.leer().resultados.resolve()
