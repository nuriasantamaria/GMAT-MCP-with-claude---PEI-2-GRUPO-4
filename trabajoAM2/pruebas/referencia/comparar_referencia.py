"""Comprueba que el GBS de plugin/bin/libGBS.dll da la misma trayectoria que
antes de la reestructuracion.

prueba_gbs_ref.txt se genero en la fase 0 con la DLL original y
prueba_gbs_ref.script (LEO circular, dos cuerpos, 1 dia, tolerancia 1e-11,
Precision 16). Aqui se repite con la DLL actual y se comparan los ficheros
caracter a caracter: cualquier cambio en un paso o en una cifra lo detecta.

Uso (desde trabajoAM2):  python pruebas\\referencia\\comparar_referencia.py
"""
from __future__ import annotations

import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent.parent / "conexion_gmat"))
from gbs_gmat.ejecutor import Estado, ejecutar  # noqa: E402

REFERENCIA = AQUI / "prueba_gbs_ref.txt"
SALIDA = AQUI / "salida"


def main() -> int:
    ej = ejecutar(AQUI / "prueba_gbs_ref.script", SALIDA)
    if ej.estado is not Estado.OK:
        print(f"GMAT termino con estado {ej.estado.value}; consola en {SALIDA / 'consola.txt'}")
        return 1
    nueva = (SALIDA / "prueba_gbs_ref.txt").read_text(encoding="utf-8").splitlines()
    antes = REFERENCIA.read_text(encoding="utf-8").splitlines()
    distintas = [i for i, (a, b) in enumerate(zip(antes, nueva)) if a != b]
    print(f"Lineas: referencia {len(antes)}, ahora {len(nueva)}")
    if len(antes) == len(nueva) and not distintas:
        print("IDENTICA: mismos pasos y mismo estado, cifra a cifra")
        for linea in ej.consola.splitlines():
            if linea.startswith(("CONTADOR_INTEGRADOR", "GBS serie/paralelo")):
                print(linea)
        return 0
    if distintas:
        i = distintas[0]
        print(f"DISTINTA desde la linea {i + 1}:\n  antes: {antes[i]}\n  ahora: {nueva[i]}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
