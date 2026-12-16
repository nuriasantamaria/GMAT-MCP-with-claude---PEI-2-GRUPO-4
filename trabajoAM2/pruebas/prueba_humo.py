"""Prueba de humo con GMAT: todo el paquete de punta a punta en casos cortos.

Lanza cada mision y cada modelo una vez (Molniya, 1 dia) con ejecutar_estudio
y paralelo = 4, y comprueba que GMAT termina, que hay contadores y que las
columnas esperadas existen y son finitas. Los resultados quedan en
resultados/prueba_humo/.

Uso (desde trabajoAM2):  python pruebas\\prueba_humo.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "conexion_gmat"))
from gbs_gmat import catalogo as cat  # noqa: E402
from gbs_gmat.estudio import Resultado, ejecutar_estudio  # noqa: E402

# mision -> (fichero, columna que tiene que existir)
COLUMNA = {"ida_vuelta": ("ida_vuelta", "err_r_km"), "kepler": ("kepler", "err_kepler_r_km"),
           "por_vuelta": ("por_vuelta", "Wdot_teo"), "por_apogeo": ("por_apogeo", "Sat.Earth.Longitude"),
           "por_paso": ("por_paso", "Sat.Earth.TA"),
           "trayectoria": ("trayectoria", "Sat.EarthFixed.X")}


def casos() -> list[cat.Caso]:
    base = cat.Caso(cat.ORBITAS["Molniya"], cat.MODELOS["dos_cuerpos"],
                    cat.INTEGRADORES["GBS"], cat.MISIONES["ida_vuelta"], 1)
    lista = [base.con(mision=m) for m in cat.MISIONES.values()]
    lista += [base.con(fuerzas=f) for n, f in cat.MODELOS.items() if n != "dos_cuerpos"]
    lista += [base.con(integrador=i) for n, i in cat.INTEGRADORES.items()
              if n not in ("GBS", "Euler")]
    return lista


def reducir(r: Resultado) -> dict[str, float]:
    fichero, columna = COLUMNA[r.caso.mision.nombre]
    valores = r.informes[fichero][columna]
    return {"columna": columna, "filas": len(valores), "finita": bool(np.all(np.isfinite(valores)))}


def main() -> int:
    tabla = ejecutar_estudio("prueba_humo", casos(), reducir, paralelo=4)
    malos = tabla[(tabla.estado != "ok") | ~tabla.get("finita", False).astype(bool)
                  | ~(tabla.evals > 0) | ~(tabla.filas > 0)]
    print(tabla[["caso", "estado", "evals", "filas", "finita"]].to_string(index=False))
    if len(malos):
        print(f"\nFALLAN {len(malos)} casos: {list(malos.caso)}")
        return 1
    print(f"\nPRUEBA DE HUMO CORRECTA: {len(tabla)} casos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
