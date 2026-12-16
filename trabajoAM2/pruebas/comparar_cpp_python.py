"""Comprueba que el GBS en C++ (dentro de GMAT) hace lo mismo que el
prototipo integradores/prototipo_python/gbs.py.

Ejecuta con GMAT las dos pruebas de dos cuerpos (LEO circular,
prueba_gbs_ref.script, y e = 0,74, prueba_gbs_exc.script; 1 dia a 1e-11, un
informe por paso), repite la misma propagacion con el prototipo en Python y
compara: instantes de cada paso, posicion en esos instantes y error frente a
Kepler. Es la unica prueba que usa el prototipo: sirve para defender que el
C++ es la traduccion fiel de gbs.py. Los resultados del trabajo salen siempre
de GMAT.

Uso (desde trabajoAM2):  python pruebas\\comparar_cpp_python.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "conexion_gmat"))
from gbs_gmat import rutas                              # noqa: E402
from gbs_gmat.ejecutor import Estado, ejecutar          # noqa: E402

sys.path.insert(0, str(rutas.PROTOTIPO))
from gbs import integrar_gbs                            # noqa: E402
from kepler import initial_state, kepler, two_body       # noqa: E402

SALIDA = AQUI / "salida_cpp_python"
CASOS = (("circular", "prueba_gbs_ref", 7000.0, 0.0),
         ("e = 0.74", "prueba_gbs_exc", 26600.0, 0.74))


def main() -> int:
    for nombre, base, sma, ecc in CASOS:
        carpeta = SALIDA / base
        ej = ejecutar(AQUI / "referencia" / f"{base}.script", carpeta)
        if ej.estado is not Estado.OK:
            print(f"{nombre}: GMAT termino con {ej.estado.value}; ver {carpeta / 'consola.txt'}")
            return 1
        g = np.loadtxt(carpeta / f"{base}.txt", skiprows=1)
        U0 = initial_state(sma, ecc)
        py = integrar_gbs(two_body, U0, 0.0, 86400.0, 1e-11)

        # Pasos identicos al principio: misma posicion en el mismo instante
        n = min(len(g), len(py.t))
        iguales = 0
        while iguales < n and abs(g[iguales, 0] - py.t[iguales]) < 1e-5 and \
                np.linalg.norm(g[iguales, 1:4] - py.U[iguales, :3]) < 1e-9:
            iguales += 1
        # Despues, el error estimado esta al nivel del redondeo y los pasos se
        # separan unos milisegundos: se compara cada uno con Kepler en su instante
        err_g = [np.linalg.norm(fila[1:4] - kepler(U0, fila[0])[:3]) for fila in g]
        err_p = [np.linalg.norm(U[:3] - kepler(U0, t)[:3]) for t, U in zip(py.t, py.U)]
        print(f"{nombre}:")
        print(f"   pasos  C++/GMAT: {len(g) - 1:4d}   Python: {len(py.t) - 1:4d}")
        print(f"   primeros pasos identicos (< 1e-9 km): {iguales - 1}")
        print(f"   mayor error frente a Kepler en el dia  C++/GMAT: {max(err_g):.2e} km"
              f"   Python: {max(err_p):.2e} km")
        print(f"   error final frente a Kepler            C++/GMAT: {err_g[-1]:.2e} km"
              f"   Python: {err_p[-1]:.2e} km")
    return 0


if __name__ == "__main__":
    sys.exit(main())
