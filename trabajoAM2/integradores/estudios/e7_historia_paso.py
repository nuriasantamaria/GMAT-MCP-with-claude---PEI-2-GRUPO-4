"""E7. Historia del paso: como adapta el paso cada integrador a lo largo de
una orbita muy excentrica.

Molniya, dos cuerpos y modelo completo, 2 dias, GBS y PrinceDormand78Contado
a 1e-11. La mision 'por_paso' escribe una fila en cada paso del integrador
(Sat.ElapsedSecs, Sat.Earth.TA, Sat.RMAG); el paso H es la diferencia entre
dos filas consecutivas. Se espera que H se encoja en el perigeo (TA cerca de
0) y llegue al paso maximo en el apogeo (TA cerca de 180).

Escribe en disco en cada paso: no sirve para medir tiempos.

Uso (desde trabajoAM2):  python integradores\\estudios\\e7_historia_paso.py [--paralelo N] [--dias D]
"""
from __future__ import annotations

from itertools import product

import numpy as np

import _comun
from gbs_gmat import catalogo as cat, graficas, metricas
from gbs_gmat.estudio import Resultado, carpeta_figuras, ejecutar_estudio

NOMBRE = "e7_historia_paso"
MODELOS = ["dos_cuerpos", "completo"]
INTEGRADORES = ["GBS", "PrinceDormand78Contado"]


def casos(dias: float) -> list[cat.Caso]:
    return [cat.Caso(cat.ORBITAS["Molniya"], cat.MODELOS[m], cat.INTEGRADORES[i].con(accuracy=1e-11),
                     cat.MISIONES["por_paso"], dias) for m, i in product(MODELOS, INTEGRADORES)]


def pasos(r: Resultado) -> tuple[np.ndarray, np.ndarray]:
    """(anomalia verdadera al empezar cada paso, tamano del paso). Se quita el
    ultimo, que lo recorta la condicion de parada."""
    p = r.informes["por_paso"]
    h = np.diff(p["Sat.ElapsedSecs"])[:-1]
    return np.mod(p["Sat.Earth.TA"][:-2], 360.0), h


def reducir(r: Resultado) -> dict[str, float]:
    ta, h = pasos(r)
    return {"pasos": len(h), "H_min_s": float(h.min()), "H_max_s": float(h.max()),
            "H_medio_s": float(h.mean()),
            "H_perigeo_s": float(np.median(h[(ta < 20) | (ta > 340)])) if len(h) else float("nan"),
            "H_apogeo_s": float(np.median(h[(ta > 160) & (ta < 200)])) if len(h) else float("nan"),
            "evals_por_dia": metricas.sumar_contadores(r.contadores).get("evals", float("nan"))
            / r.caso.dias}


def figuras(lista: list[cat.Caso]) -> None:
    carpeta = carpeta_figuras(NOMBRE)
    for m in MODELOS:
        series = {}
        for c in (c for c in lista if c.fuerzas.nombre == m):
            r = _comun.leer_caso(NOMBRE, c)
            if r.ok:
                series[c.integrador.tipo] = pasos(r)
        graficas.puntos(series, f"E7 · Molniya, {m}: paso frente a anomalía verdadera",
                        "anomalía verdadera [°]", "paso H [s]",
                        carpeta / f"paso_frente_TA_{m}.png", logy=True)


if __name__ == "__main__":
    args = _comun.argumentos(__doc__.splitlines()[0], paralelo=4, dias=2)
    lista = casos(args.dias)
    tabla = ejecutar_estudio(NOMBRE, lista, reducir, args.paralelo, forzar=args.forzar)
    figuras(lista)
    print(tabla[["caso", "estado", "pasos", "H_min_s", "H_perigeo_s", "H_apogeo_s", "H_max_s",
                 "evals", "evals_por_dia"]].to_string(index=False))
