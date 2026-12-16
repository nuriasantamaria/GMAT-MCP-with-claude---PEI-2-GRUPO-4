"""E5. Perturbacion lunisolar a largo plazo: el Sol y la Luna cambian la
excentricidad de la Molniya y su perigeo sube o baja segun la orientacion
de la orbita (RAAN).

Modelo J2_sol_luna, Molniya (AOP = 270) con RAAN = 0, 90, 180 y 270 grados,
2 anos por defecto, GBS y PrinceDormand78Contado a 1e-11. La mision
'por_vuelta' reporta el radio del perigeo (Sat.Earth.RadPer) y la
excentricidad en cada perigeo.

Salidas: altura del perigeo (RadPer menos el radio ecuatorial de entrada)
frente al tiempo; acuerdo entre los dos integradores (diferencia maxima de
RadPer en el mismo perigeo, columnas de GMAT restadas) y coste de cada uno en
un arco largo.

Uso (desde trabajoAM2):  python datos_orbitas\\estudios\\e5_lunisolar.py [--paralelo N] [--dias D]
"""
from __future__ import annotations

from itertools import product

import numpy as np

import _comun
from gbs_gmat import catalogo as cat, graficas, metricas
from gbs_gmat.estudio import Resultado, carpeta_figuras, ejecutar_estudio

NOMBRE = "e5_lunisolar"
RAAN = [0.0, 90.0, 180.0, 270.0]
INTEGRADORES = ["GBS", "PrinceDormand78Contado"]
RADIO = cat.CONSTANTES["radio"]          # dato de entrada, el mismo que usa GMAT


def casos(dias: float) -> list[cat.Caso]:
    molniya = cat.ORBITAS["Molniya"]
    return [cat.Caso(molniya.con(nombre=f"Molniya_W{w:g}", raan=w), cat.MODELOS["J2_sol_luna"],
                     cat.INTEGRADORES[i].con(accuracy=1e-11), cat.MISIONES["por_vuelta"], dias)
            for w, i in product(RAAN, INTEGRADORES)]


def reducir(r: Resultado) -> dict[str, float]:
    v = r.informes["por_vuelta"]
    h = v["Sat.Earth.RadPer"] - RADIO
    return {"raan0": r.caso.orbita.raan, "vueltas": len(h) - 1,
            "h_perigeo_inicial_km": float(h[0]), "h_perigeo_min_km": float(np.min(h)),
            "h_perigeo_final_km": metricas.final(h),
            "ecc_final": metricas.final(v["Sat.Earth.ECC"])}


def comparar_integradores(lista: list[cat.Caso]) -> dict[float, float]:
    """Diferencia maxima de RadPer entre GBS y PD78 en los perigeos comunes."""
    salida = {}
    for w in RAAN:
        rp = {}
        for c in lista:
            if c.orbita.raan == w:
                r = _comun.leer_caso(NOMBRE, c)
                if r.ok:
                    rp[c.integrador.tipo] = r.informes["por_vuelta"]["Sat.Earth.RadPer"]
        if len(rp) == 2:
            a, b = rp.values()
            n = min(len(a), len(b))
            salida[w] = float(np.max(np.abs(a[:n] - b[:n])))
    return salida


def figuras(lista: list[cat.Caso]) -> None:
    carpeta = carpeta_figuras(NOMBRE)
    series = {}
    for c in lista:
        if c.integrador.tipo == "GBS":
            r = _comun.leer_caso(NOMBRE, c)
            if r.ok:
                v = r.informes["por_vuelta"]
                series[f"RAAN = {c.orbita.raan:g}°"] = (v["t_dias"], v["Sat.Earth.RadPer"] - RADIO)
    graficas.lineas(series, "E5 · Altura del perigeo con J2 + Sol + Luna (GBS)",
                    "tiempo [días]", "altura del perigeo [km]", carpeta / "altura_perigeo.png")


if __name__ == "__main__":
    args = _comun.argumentos(__doc__.splitlines()[0], paralelo=4, dias=730)
    lista = casos(args.dias)
    tabla = ejecutar_estudio(NOMBRE, lista, reducir, args.paralelo, forzar=args.forzar)
    figuras(lista)
    acuerdo = comparar_integradores(lista)
    print(tabla[["caso", "estado", "evals", "t_integrador_s", "h_perigeo_min_km",
                 "h_perigeo_final_km"]].to_string(index=False))
    for w, d in acuerdo.items():
        print(f"RAAN {w:5.0f}: diferencia maxima de RadPer GBS - PD78 = {d:.3e} km")
