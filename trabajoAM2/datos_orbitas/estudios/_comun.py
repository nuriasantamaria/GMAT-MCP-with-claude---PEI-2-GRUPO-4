"""Arranque de los estudios de esta carpeta: pone conexion_gmat/ en sys.path
y trae lo comun (conexion_gmat/gbs_gmat/comun.py). Cada estudio empieza con 'import _comun'."""
import sys
from pathlib import Path

_CONEXION = Path(__file__).resolve().parents[2] / "conexion_gmat"
if str(_CONEXION) not in sys.path:
    sys.path.insert(0, str(_CONEXION))

from gbs_gmat.comun import argumentos, carpeta_resultados, leer_caso  # noqa: E402,F401
