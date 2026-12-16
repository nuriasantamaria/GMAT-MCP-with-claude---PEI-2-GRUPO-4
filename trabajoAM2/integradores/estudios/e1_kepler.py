"""E1. Validacion en dos cuerpos: error real de cada integrador frente a Kepler.

En dos cuerpos hay solucion exacta. El script de GMAT la calcula el mismo
(mision 'kepler': M = M0 + n t, Newton para la ecuacion de Kepler y una
segunda nave SatKepler con esa anomalia) y reporta cada 6 horas la distancia
entre las dos naves. Ademas SMA, ECC y AOP deberian ser constantes: su deriva
es error del integrador.

Configuracion: LEO, Molniya y SJ31, 30 dias, todos los integradores a 1e-11.
Cada muestra es un Propagate nuevo (el integrador arranca con InitialStepSize),
asi que el coste de este estudio no es el de una propagacion seguida: el coste
se compara en E3.

Nota: en dos cuerpos BulirschStoerGMAT y BulirschStoerCorregido tienen que
dar exactamente lo mismo (F no depende de t; ver el fundamento teorico, 7).
Con varios procesos a la vez se ha visto dos veces que no coinciden (guia,
problemas conocidos): por eso este estudio usa un proceso por defecto.

Uso (desde trabajoAM2):  python integradores\\estudios\\e1_kepler.py [--paralelo N] [--dias D]
"""
from __future__ import annotations

from itertools import product

import numpy as np

import _comun
from gbs_gmat import catalogo as cat, graficas, metricas
from gbs_gmat.estudio import Resultado, carpeta_figuras, ejecutar_estudio

NOMBRE = "e1_kepler"
ORBITAS = ["LEO", "Molniya", "SJ31"]
INTEGRADORES = ["GBS", "BulirschStoerGMAT", "BulirschStoerCorregido",
                "RungeKutta89Contado", "PrinceDormand78Contado"]


def casos(dias: float) -> list[cat.Caso]:
    return [cat.Caso(cat.ORBITAS[o], cat.MODELOS["dos_cuerpos"],
                     cat.INTEGRADORES[i].con(accuracy=1e-11), cat.MISIONES["kepler"], dias)
            for o, i in product(ORBITAS, INTEGRADORES)]


def reducir(r: Resultado) -> dict[str, float]:
    k = r.informes["kepler"]
    return {"err_final_km": metricas.final(k["err_kepler_r_km"]),
            "err_max_km": metricas.maximo(k["err_kepler_r_km"]),
            "deriva_sma_km": metricas.maximo(k["Sat.Earth.SMA"] - k["Sat.Earth.SMA"][0]),
            "deriva_ecc": metricas.maximo(k["Sat.Earth.ECC"] - k["Sat.Earth.ECC"][0]),
            "deriva_aop_deg": metricas.maximo(
                metricas.envolver_grados(k["Sat.EarthMJ2000Eq.AOP"] - k["Sat.EarthMJ2000Eq.AOP"][0]))}


def figuras(lista: list[cat.Caso]) -> None:
    carpeta = carpeta_figuras(NOMBRE)
    for orbita in ORBITAS:
        series = {}
        for c in (c for c in lista if c.orbita.nombre == orbita):
            r = _comun.leer_caso(NOMBRE, c)
            if r.ok:
                k = r.informes["kepler"]
                series[c.integrador.tipo] = (k["t_dias"], np.maximum(k["err_kepler_r_km"], 1e-16))
        graficas.lineas(series, f"E1 · {orbita}, dos cuerpos, tolerancia 1e-11",
                        "tiempo [días]", "error de posición frente a Kepler [km]",
                        carpeta / f"error_{orbita}.png", logy=True)


if __name__ == "__main__":
    args = _comun.argumentos(__doc__.splitlines()[0], paralelo=1, dias=30)
    lista = casos(args.dias)
    tabla = ejecutar_estudio(NOMBRE, lista, reducir, args.paralelo, forzar=args.forzar)
    figuras(lista)
    print(tabla[["caso", "estado", "evals", "err_final_km", "err_max_km", "deriva_sma_km"]]
          .to_string(index=False))
