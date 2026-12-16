"""Fase 4: compara resultados/comparativa_completa/resumen.csv con la bateria
antigua (pruebas/referencia/comparativa_antigua/resultados.csv, copia de
comparativa/resultados/resultados.csv).

Los pasos tienen que coincidir. El error de ida y vuelta puede diferir un poco
porque ahora la epoca de parada la corrige GMAT (r0 + v0 dt dentro del script)
y la vuelta se detiene en Sat.UTCModJulian = t0 (antes, = 21545): se listan
las diferencias mayores que 1e-9 km.

Uso (desde trabajoAM2):  python pruebas\\equivalencia_comparativa.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "conexion_gmat"))
from gbs_gmat import configuracion  # noqa: E402

ANTIGUO = AQUI / "referencia" / "comparativa_antigua" / "resultados.csv"
NUEVO = configuracion.leer().resultados / "comparativa_completa" / "resumen.csv"
NOMBRES = {"orbita": {"Molniya": "Molniya_comparativa"},
           "modelo": {"dos cuerpos": "dos_cuerpos"},
           "integrador": {"BulirschStoer": "BulirschStoerGMAT",
                          "RungeKutta89": "RungeKutta89Contado",
                          "PrinceDormand78": "PrinceDormand78Contado"}}
CLAVE = ["orbita", "modelo", "integrador", "accuracy"]


def antiguo() -> pd.DataFrame:
    t = pd.read_csv(ANTIGUO).rename(columns={"tol": "accuracy"})
    for col, cambio in NOMBRES.items():
        t[col] = t[col].replace(cambio)
    return t


def main() -> int:
    a, n = antiguo(), pd.read_csv(NUEVO)
    m = a.merge(n, on=CLAVE, suffixes=("_antes", "_ahora"))
    print(f"Casos emparejados: {len(m)} de {len(a)}")
    distintos = m[(m.pasos_ida_antes != m.pasos_ida_ahora)
                  | (m.pasos_vuelta_antes != m.pasos_vuelta_ahora)]
    m["dif_err_km"] = (m.err_ida_vuelta_km_ahora - m.err_ida_vuelta_km_antes).abs()
    m["dif_kepler_km"] = (m.err_kepler_km_ahora - m.err_kepler_km_antes).abs()
    print(f"Pasos de ida y de vuelta identicos: {len(m) - len(distintos)} de {len(m)}")
    if len(distintos):
        print(distintos[CLAVE + ["pasos_ida_antes", "pasos_ida_ahora", "pasos_vuelta_antes",
                                 "pasos_vuelta_ahora"]].to_string(index=False))
    grandes = m[m.dif_err_km > 1e-9]
    print(f"\nError de ida y vuelta con diferencia > 1e-9 km: {len(grandes)} casos")
    if len(grandes):
        print(grandes[CLAVE + ["err_ida_vuelta_km_antes", "err_ida_vuelta_km_ahora",
                               "dt_parada_s", "dif_err_km"]].to_string(index=False))
    print(f"\nDiferencia maxima con Kepler: {m.dif_kepler_km.max():.3e} km")
    return int(len(m) != len(a) or len(distintos) > 0)


if __name__ == "__main__":
    sys.exit(main())
