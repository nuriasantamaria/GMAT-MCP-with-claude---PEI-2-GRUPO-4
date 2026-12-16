"""E2. Orden de convergencia del GBS dentro de GMAT.

Con FixedStep = true el GBS da siempre el paso H = InitialStepSize, y con
FixedRow = k usa siempre la fila k de la tabla, cuyo orden teorico es 2k + 2.
El error global frente a Kepler (calculado por GMAT, mision 'kepler' con una
sola muestra al final) tiene que bajar como H^(2k+2): en log-log, una recta de
pendiente 4, 6, ..., 14.

Configuracion: LEO circular y Molniya, dos cuerpos, 12 horas (43 200 s, que
es multiplo de todos los H), k = 1..6, H de 60 a 1440 s con una malla densa
(un metodo de orden 14 pasa del suelo del redondeo a la saturacion en un
intervalo de H muy corto: con H duplicandose solo caben 2 puntos).

Pendiente: el desarrollo asintotico vale para H pequeno, pero por debajo de
~1e-8 km manda el redondeo. Se usan los 3 puntos de H mas pequeno cuyo error
esta por encima de ERR_SUELO (100 veces el suelo) y por debajo de ERR_MAX
(los que revientan). Ademas se guardan las pendientes locales entre puntos
consecutivos (pendientes.csv) para ver si hay zona asintotica. Los casos que
revientan (NaN o fallo de GMAT) se descartan.

Uso (desde trabajoAM2):  python integradores\\estudios\\e2_orden.py [--paralelo N]
"""
from __future__ import annotations

from itertools import product

import numpy as np
import pandas as pd

import _comun
from gbs_gmat import catalogo as cat, graficas, metricas
from gbs_gmat.estudio import Resultado, carpeta_figuras, ejecutar_estudio

NOMBRE = "e2_orden"
ORBITAS = ["LEO", "Molniya"]
FILAS = [1, 2, 3, 4, 5, 6]
PASOS_S = [60.0, 90.0, 120.0, 180.0, 240.0, 360.0, 480.0, 720.0, 960.0, 1440.0]
DURACION_S = 43200.0
ERR_SUELO, ERR_MAX = 1e-6, 1e3        # km
PUNTOS = 3


def casos() -> list[cat.Caso]:
    mision = cat.MISIONES["kepler"].con(muestra_s=DURACION_S)
    return [cat.Caso(cat.ORBITAS[o], cat.MODELOS["dos_cuerpos"],
                     cat.INTEGRADORES["GBS"].con(fila_fija=k, paso_fijo=True, paso_inicial=h),
                     mision, DURACION_S / 86400.0)
            for o, k, h in product(ORBITAS, FILAS, PASOS_S)]


def reducir(r: Resultado) -> dict[str, float]:
    return {"fila": r.caso.integrador.fila_fija, "H_s": r.caso.integrador.paso_inicial,
            "err_km": metricas.final(r.informes["kepler"]["err_kepler_r_km"])}


def pendientes(t) -> list[dict]:
    filas = []
    for (orbita, k), g in t.groupby(["orbita", "fila"]):
        g = g.sort_values("H_s")
        util = g[(g.err_km > ERR_SUELO) & (g.err_km < ERR_MAX)].head(PUNTOS)
        h, e = util.H_s.to_numpy(float), util.err_km.to_numpy(float)
        locales = np.diff(np.log10(g.err_km.to_numpy(float))) / np.diff(np.log10(g.H_s.to_numpy(float)))
        filas.append({"orbita": orbita, "fila": int(k), "orden_teorico": 2 * int(k) + 2,
                      "pendiente_medida": metricas.pendiente_loglog(h, e) if len(h) >= 2 else np.nan,
                      "H_usados_s": " ".join(f"{x:g}" for x in h),
                      "pendientes_locales": " ".join(f"{x:.1f}" for x in locales)})
    return filas


def figuras(t) -> None:
    carpeta = carpeta_figuras(NOMBRE)
    for orbita, g in t.groupby("orbita"):
        series = {f"k = {int(k)} (orden {2 * int(k) + 2})": (s.H_s.values, s.err_km.values)
                  for k, s in g.sort_values("H_s").groupby("fila")}
        graficas.loglog(series, f"E2 · {orbita}: error frente al paso fijo H",
                        "paso H [s]", "error final frente a Kepler [km]",
                        carpeta / f"orden_{orbita}.png")


if __name__ == "__main__":
    args = _comun.argumentos(__doc__.splitlines()[0], paralelo=4)
    tabla = ejecutar_estudio(NOMBRE, casos(), reducir, args.paralelo, forzar=args.forzar)
    ok = tabla[(tabla.estado == "ok") & np.isfinite(tabla.get("err_km", np.nan))]
    figuras(ok)
    p = pd.DataFrame(pendientes(ok))
    p.to_csv(_comun.carpeta_resultados(NOMBRE) / "pendientes.csv", index=False)
    print(p.to_string(index=False))
