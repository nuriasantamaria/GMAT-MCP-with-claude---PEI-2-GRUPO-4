"""Abre un script en la interfaz grafica de GMAT (GMAT.exe) con nuestra DLL.

Las graficas de GMAT (OrbitView, GroundTrackPlot, XYPlot) solo existen en la
interfaz grafica; los estudios usan GmatConsole y dibujan con matplotlib. Esto
es solo para VER una orbita: los numeros del trabajo salen de los estudios.

Hace lo mismo que ejecutor.py (fichero de arranque propio con la linea PLUGIN
de plugin/bin/libGBS.dll y OUTPUT_PATH en gui/salida/<script>/) y
ademas lanza GMAT DESDE SU CARPETA bin: si no, GMAT no encuentra las
texturas de la Tierra ('../data/graphics/texture/...' es relativa a bin).

Uso (desde trabajoAM2):
  python gui\\abrir_gui.py gui\\traza_molniya.script
  python gui\\abrir_gui.py gui\\traza_molniya.script --sin-ejecutar
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "conexion_gmat"))
from gbs_gmat.configuracion import cargar               # noqa: E402
from gbs_gmat.ejecutor import crear_startup, ruta_corta  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("script", type=Path, help="script de GMAT (.script)")
    p.add_argument("--sin-ejecutar", action="store_true",
                   help="solo cargarlo (sin --run): se ejecuta con el boton Run")
    args = p.parse_args()
    script = args.script.resolve()
    if not script.exists() and not args.script.is_absolute():
        # Lanzado desde otra carpeta: la ruta se toma relativa a trabajoAM2
        script = (AQUI.parent / args.script).resolve()
    if not script.exists():
        raise SystemExit(f"No existe {script}")
    conf = cargar()
    gmat_gui = conf.gmat_bin / "GMAT.exe"
    if not gmat_gui.exists():
        raise SystemExit(f"No encuentro {gmat_gui}")
    salida = AQUI / "salida" / script.stem
    salida.mkdir(parents=True, exist_ok=True)
    startup = crear_startup(salida, conf)
    orden = [str(gmat_gui), "-s", ruta_corta(startup)]
    if not args.sin_ejecutar:
        orden.append("--run")
    orden.append(ruta_corta(script))
    print(" ".join(orden))
    print(f"Las salidas (ReportFile) iran a {salida}")
    subprocess.Popen(orden, cwd=conf.gmat_bin)      # no espera: la ventana queda abierta


if __name__ == "__main__":
    main()
