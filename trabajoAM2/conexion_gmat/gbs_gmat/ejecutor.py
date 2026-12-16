"""Lanza GmatConsole con un script, en una carpeta propia para cada caso.

En la carpeta del caso se escriben:
  startup.txt   copia del arranque de GMAT con OUTPUT_PATH = la carpeta del
                caso y la linea PLUGIN de libGBS (la instalacion no se toca)
  consola.txt   todo lo que imprime GmatConsole
  gmat.log      el log de GMAT
y ahi caen los ReportFile con Filename relativo. Como ningun fichero se
comparte entre casos, se pueden lanzar varios a la vez.
"""
from __future__ import annotations

import ctypes
import subprocess
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from .configuracion import Configuracion, cargar


class Estado(str, Enum):
    OK = "ok"
    FALLO_INTERPRETE = "fallo_interprete"   # el script no se pudo interpretar
    FALLO_EJECUCION = "fallo_ejecucion"     # se interpreto pero fallo al correr
    TIMEOUT = "timeout"


@dataclass(frozen=True)
class Ejecucion:
    estado: Estado
    codigo: int | None
    consola: str
    carpeta: Path
    segundos_reloj: float     # tiempo de pared del proceso GmatConsole


def ruta_corta(p: Path) -> str:
    """Ruta 8.3 de Windows (sin tildes ni espacios): GMAT no entiende bien las
    tildes. La ruta tiene que existir."""
    buf = ctypes.create_unicode_buffer(1024)
    ctypes.windll.kernel32.GetShortPathNameW(str(p), buf, 1024)
    return (buf.value or str(p)).replace("\\", "/")


def crear_startup(carpeta: Path, conf: Configuracion) -> Path:
    """startup.txt del caso: el de GMAT con OUTPUT_PATH propio y la DLL."""
    original = (conf.gmat_bin / "gmat_startup_file.txt").read_text(encoding="latin-1")
    lineas = []
    for linea in original.splitlines():
        if linea.split("=")[0].strip() == "OUTPUT_PATH":
            linea = f"OUTPUT_PATH            = {ruta_corta(carpeta)}/"
        lineas.append(linea)
    dll = ruta_corta(conf.dll)[:-len(".dll")]       # GMAT la nombra sin extension
    ultima = max(i for i, l in enumerate(lineas) if l.startswith("PLUGIN"))
    lineas.insert(ultima + 1, f"PLUGIN                  = {dll}")
    startup = carpeta / "startup.txt"
    startup.write_text("\n".join(lineas) + "\n", encoding="latin-1")
    return startup


def clasificar(codigo: int, consola: str) -> Estado:
    if "Errors were found in the script" in consola or "Interpreter Exception" in consola:
        return Estado.FALLO_INTERPRETE
    if codigo != 0 or "Mission run completed" not in consola:
        return Estado.FALLO_EJECUCION
    return Estado.OK


def ejecutar(script: Path, carpeta: Path | None = None, conf: Configuracion | None = None,
             timeout: float | None = None) -> Ejecucion:
    """Ejecuta script con GmatConsole. carpeta = donde van las salidas (por
    defecto, la del script)."""
    conf = conf or cargar()
    carpeta = (carpeta or script.parent).resolve()
    carpeta.mkdir(parents=True, exist_ok=True)
    startup = crear_startup(carpeta, conf)
    log = carpeta / "gmat.log"
    log.touch()
    orden = [str(conf.gmat_console), "--run", ruta_corta(script.resolve()), "--exit",
             "-s", ruta_corta(startup), "-l", ruta_corta(log)]
    t0 = time.perf_counter()
    try:
        r = subprocess.run(orden, cwd=conf.gmat_bin, capture_output=True, text=True,
                           encoding="latin-1", timeout=timeout or conf.timeout_s)
        consola, codigo = r.stdout + r.stderr, r.returncode
        estado = clasificar(codigo, consola)
    except subprocess.TimeoutExpired as e:
        consola = (e.stdout or "") + (e.stderr or "") if isinstance(e.stdout, str) else ""
        codigo, estado = None, Estado.TIMEOUT
    segundos = time.perf_counter() - t0
    (carpeta / "consola.txt").write_text(consola, encoding="utf-8")
    return Ejecucion(estado, codigo, consola, carpeta, segundos)
