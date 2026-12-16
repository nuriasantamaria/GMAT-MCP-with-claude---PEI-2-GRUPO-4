"""pytest: pone conexion_gmat/ en sys.path para importar gbs_gmat."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "conexion_gmat"))
