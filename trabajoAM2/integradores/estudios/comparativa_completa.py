"""Comparativa completa: la bateria de 100 casos de comparativa/comparativa.py
sobre el paquete nuevo. 10 dias de ida y vuelta.

Columnas propias: pasos de ida y de vuelta (de un ReportFile por paso; el
tiempo t_integrador_s lo mide la DLL y no incluye esa escritura), error de ida
y vuelta y error frente a Kepler en la ida (los dos calculados por GMAT).
Mide tiempos: por defecto, un caso cada vez.

Uso (desde trabajoAM2):  python integradores\\estudios\\comparativa_completa.py [--paralelo N]
"""
from __future__ import annotations

from itertools import product

import _comun
from gbs_gmat import catalogo as cat, graficas, metricas
from gbs_gmat.estudio import Resultado, carpeta_figuras, ejecutar_estudio

NOMBRE = "comparativa_completa"
ORBITAS = ["LEO", "Molniya_comparativa"]
MODELOS = ["dos_cuerpos", "completo"]
INTEGRADORES = ["GBS", "BulirschStoerGMAT", "BulirschStoerCorregido",
                "RungeKutta89Contado", "PrinceDormand78Contado"]
TOLERANCIAS = [1e-9, 1e-10, 1e-11, 1e-12, 1e-13]
DIAS = 10


def casos() -> list[cat.Caso]:
    mision = cat.MISIONES["ida_vuelta"].con(pasos=True)
    return [cat.Caso(cat.ORBITAS[o], cat.MODELOS[m], cat.INTEGRADORES[i].con(accuracy=t),
                     mision, DIAS)
            for o, m, i, t in product(ORBITAS, MODELOS, INTEGRADORES, TOLERANCIAS)]


def reducir(r: Resultado) -> dict[str, float]:
    ida, vuelta = metricas.pasos_ida_vuelta(r.informes["pasos"]["Sat.A1ModJulian"])
    kepler = metricas.final(r.informes["ida"]["err_kepler_r_km"])
    return {"pasos_ida": ida, "pasos_vuelta": vuelta,
            "err_ida_vuelta_km": metricas.final(r.informes["ida_vuelta"]["err_r_km"]),
            "dt_parada_s": metricas.final(r.informes["ida_vuelta"]["dt_parada_s"]),
            "err_kepler_km": kepler if r.caso.fuerzas.nombre == "dos_cuerpos" else float("nan")}


def figuras(tabla) -> None:
    carpeta = carpeta_figuras(NOMBRE)
    for (orbita, modelo), g in tabla.groupby(["orbita", "modelo"]):
        series = {i: (s.t_integrador_s.values, s.err_ida_vuelta_km.values)
                  for i, s in g.sort_values("accuracy").groupby("integrador")}
        graficas.loglog(series, f"{orbita}, {modelo}: error frente a tiempo",
                        "tiempo del integrador [s]", "error de ida y vuelta [km]",
                        carpeta / f"error_tiempo_{orbita}_{modelo}.png")


if __name__ == "__main__":
    args = _comun.argumentos(__doc__.splitlines()[0], paralelo=1)
    tabla = ejecutar_estudio(NOMBRE, casos(), reducir, args.paralelo, forzar=args.forzar)
    figuras(tabla[tabla.estado == "ok"])
    print(tabla[["caso", "estado", "pasos_ida", "evals", "t_integrador_s",
                 "err_ida_vuelta_km"]].to_string(index=False))
