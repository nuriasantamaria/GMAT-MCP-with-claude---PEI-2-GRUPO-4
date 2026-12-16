"""Unico sitio con la organizacion de carpetas de trabajoAM2.

Si se mueve una carpeta, se cambia aqui. Fuera de este fichero, cada script
solo sabe donde esta conexion_gmat/ (para poder importar gbs_gmat); todo lo
demas lo pide a este modulo.

  integradores/     el metodo GBS: prototipo en Python, paralelizacion y
                    estudios que comparan integradores
  datos_orbitas/    estudios de la orbita Molniya y la aplicacion (Madrid)
  conexion_gmat/    este paquete: Python <-> GMAT
  servidor_mcp/     servidor MCP para controlar GMAT desde Claude
  plugin/           el GBS en C++ (libGBS.dll) y sus dependencias
  gui/              GUI de GMAT e interfaz web 3D
  docs/             memoria, guias, mapa del codigo y cambios
  pruebas/, resultados/   transversales: comprueban y guardan todo lo anterior
"""
from __future__ import annotations

from pathlib import Path

TRABAJO = Path(__file__).resolve().parents[2]

INTEGRADORES = TRABAJO / "integradores"
PROTOTIPO = INTEGRADORES / "prototipo_python"
ESTUDIOS_INTEGRADORES = INTEGRADORES / "estudios"

ORBITAS = TRABAJO / "datos_orbitas"
ESTUDIOS_ORBITAS = ORBITAS / "estudios"
APLICACION = ORBITAS / "aplicacion"

CONEXION = TRABAJO / "conexion_gmat"
MCP = TRABAJO / "servidor_mcp"
PLUGIN = TRABAJO / "plugin"
DEPENDENCIAS = PLUGIN / "dependencias"
GUI = TRABAJO / "gui"
INTERFAZ = GUI / "interfaz"
DOCS = TRABAJO / "docs"
PRUEBAS = TRABAJO / "pruebas"

CARPETAS_ESTUDIOS = (ESTUDIOS_INTEGRADORES, ESTUDIOS_ORBITAS)


def script_estudio(nombre: str) -> Path:
    """Ruta del script de un estudio (e1_kepler, e4_inclinacion_critica...)."""
    for carpeta in CARPETAS_ESTUDIOS:
        if (carpeta / f"{nombre}.py").exists():
            return carpeta / f"{nombre}.py"
    raise FileNotFoundError(f"No hay estudio {nombre} en {', '.join(map(str, CARPETAS_ESTUDIOS))}")
