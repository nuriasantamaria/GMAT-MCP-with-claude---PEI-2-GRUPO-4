"""Lee configuracion.json y comprueba la instalacion de GMAT y la DLL.

configuracion.json (en la carpeta del trabajo) guarda la carpeta bin de GMAT,
su version y su fecha de compilacion. Si existe configuracion.local.json al
lado, sus claves sustituyen a las de configuracion.json: ahi va lo propio de
cada ordenador (normalmente solo gmat_bin), y asi configuracion.json se
comparte sin tocarlo.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .rutas import DEPENDENCIAS, TRABAJO

FICHERO = TRABAJO / "configuracion.json"
LOCAL = "configuracion.local.json"      # opcional, al lado de FICHERO


class ErrorConfiguracion(RuntimeError):
    """La instalacion no es la que declara configuracion.json."""


@dataclass(frozen=True)
class Configuracion:
    trabajo: Path
    gmat_bin: Path
    gmat_version: str
    gmat_build_date: str
    dll: Path
    resultados: Path
    timeout_s: float

    @property
    def gmat_console(self) -> Path:
        return self.gmat_bin / "GmatConsole.exe"

    @property
    def cabeceras(self) -> Path:
        return DEPENDENCIAS / f"GMAT-{self.gmat_version}"


def leer(fichero: Path = FICHERO) -> Configuracion:
    """Lee el fichero sin comprobar nada (util en pruebas sin GMAT)."""
    datos = json.loads(fichero.read_text(encoding="utf-8"))
    local = fichero.resolve().parent / LOCAL
    if local.exists():
        datos |= json.loads(local.read_text(encoding="utf-8"))
    trabajo = fichero.resolve().parent
    return Configuracion(
        trabajo=trabajo,
        gmat_bin=Path(datos["gmat_bin"]),
        gmat_version=datos["gmat_version"],
        gmat_build_date=datos["gmat_build_date"],
        dll=trabajo / datos["dll"],
        resultados=trabajo / datos.get("resultados", "resultados"),
        timeout_s=float(datos.get("timeout_s", 1800)),
    )


def fecha_compilacion_gmat(gmat_console: Path) -> str:
    """'Build Date' que imprime GmatConsole --version, p. ej. 'Mar 26 2026'."""
    r = subprocess.run([str(gmat_console), "--version"], cwd=gmat_console.parent,
                       capture_output=True, text=True, encoding="latin-1", timeout=120)
    for linea in (r.stdout + r.stderr).splitlines():
        if linea.strip().startswith("Build Date:"):
            partes = linea.split(":", 1)[1].split()
            return " ".join(partes[:3])
    raise ErrorConfiguracion("GmatConsole --version no da la fecha de compilacion")


def comprobar(conf: Configuracion, version: bool = True) -> None:
    """Aborta si falta GmatConsole, la DLL o las cabeceras, o si la version
    de GMAT instalada no es la declarada."""
    if not conf.gmat_console.exists():
        raise ErrorConfiguracion(f"No existe {conf.gmat_console}: pon tu carpeta bin "
                                 f"de GMAT en gmat_bin de {LOCAL}")
    if not conf.dll.exists():
        raise ErrorConfiguracion(f"No existe {conf.dll}: ejecuta plugin\\compilar.bat")
    if not conf.cabeceras.exists():
        raise ErrorConfiguracion(f"Faltan las cabeceras {conf.cabeceras} de la version "
                                 f"{conf.gmat_version}")
    if version:
        fecha = fecha_compilacion_gmat(conf.gmat_console)
        if fecha != conf.gmat_build_date:
            raise ErrorConfiguracion(
                f"El GMAT de {conf.gmat_bin} esta compilado el {fecha}, pero "
                f"configuracion.json declara {conf.gmat_version} ({conf.gmat_build_date})")


@lru_cache(maxsize=1)
def cargar() -> Configuracion:
    """Configuracion comprobada (una sola vez por proceso)."""
    conf = leer()
    comprobar(conf)
    return conf
