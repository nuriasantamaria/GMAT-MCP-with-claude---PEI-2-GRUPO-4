"""E3. Trabajo-precision: error REAL frente a coste (evaluaciones de F) en la
Molniya, con los cinco integradores y tres modelos de fuerzas.

Error de cada caso (todo reportado por GMAT; Python solo resta columnas):
  - dos cuerpos: err_kepler_r_km de la ida (GMAT calcula Kepler en el script);
  - J2 y completo: distancia entre la posicion final de la ida y la de una
    propagacion de referencia (PrinceDormand78 a 1e-13 con paso maximo de
    60 s). Una segunda referencia (RungeKutta89, igual) mide la incertidumbre
    de la referencia: errores por debajo de unas 3 veces esa incertidumbre no
    se pueden resolver. Si la parada de un caso cae en una epoca un bit
    distinta de la de la referencia (~0,3 us), la referencia se lleva a esa
    epoca con r + v dt.
Ademas se guarda el error de ida y vuelta (err_r_km), que es la medida de la
comparativa antigua, para ver cuanto se aparta del error real: cuando los
pasos de ida y de vuelta coinciden, parte del error se cancela al volver.

Coste: evaluaciones de F, intentos y rechazos (CONTADOR_INTEGRADOR) y tiempo
del integrador. Mide tiempos: por defecto, un caso cada vez.

Uso (desde trabajoAM2):  python integradores\\estudios\\e3_trabajo_precision.py [--paralelo N] [--dias D]
"""
from __future__ import annotations

from itertools import product

import numpy as np
import pandas as pd

import _comun
from gbs_gmat import catalogo as cat, graficas, metricas
from gbs_gmat.estudio import Resultado, carpeta_figuras, ejecutar_estudio

NOMBRE = "e3_trabajo_precision"
ORBITA = "Molniya"
MODELOS = ["dos_cuerpos", "J2", "completo"]
INTEGRADORES = ["GBS", "BulirschStoerGMAT", "BulirschStoerCorregido",
                "RungeKutta89Contado", "PrinceDormand78Contado"]
TOLERANCIAS = [1e-9, 1e-10, 1e-11, 1e-12, 1e-13]
REFERENCIAS = {"ref_PD78": "PrinceDormand78Contado", "ref_RK89": "RungeKutta89Contado"}
COLUMNAS_R = ["Sat.EarthMJ2000Eq.X", "Sat.EarthMJ2000Eq.Y", "Sat.EarthMJ2000Eq.Z"]
COLUMNAS_V = ["Sat.EarthMJ2000Eq.VX", "Sat.EarthMJ2000Eq.VY", "Sat.EarthMJ2000Eq.VZ"]
EPOCA = "Sat.A1ModJulian"


def casos(dias: float) -> list[cat.Caso]:
    mision = cat.MISIONES["ida_vuelta"]
    lista = [cat.Caso(cat.ORBITAS[ORBITA], cat.MODELOS[m], cat.INTEGRADORES[i].con(accuracy=t),
                      mision, dias)
             for m, i, t in product(MODELOS, INTEGRADORES, TOLERANCIAS)]
    for m in MODELOS[1:]:
        for etiqueta, tipo in REFERENCIAS.items():
            integ = cat.INTEGRADORES[tipo].con(accuracy=1e-13, paso_max=60.0)
            c = cat.Caso(cat.ORBITAS[ORBITA], cat.MODELOS[m], integ, mision, dias)
            lista.append(c.con(etiqueta=f"{etiqueta}_{m}_{dias:g}d"))
    return lista


def reducir(r: Resultado) -> dict[str, float]:
    ida, iv = r.informes["ida"], r.informes["ida_vuelta"]
    fila = {c: metricas.final(ida[c]) for c in COLUMNAS_R + COLUMNAS_V + [EPOCA]}
    fila |= {"err_ida_vuelta_km": metricas.final(iv["err_r_km"]),
             "err_kepler_km": metricas.final(ida["err_kepler_r_km"]),
             "referencia": next((e for e in REFERENCIAS
                                 if r.caso.etiqueta.startswith(e + "_")), "")}
    return fila


def errores_reales(t: pd.DataFrame) -> pd.DataFrame:
    """Anade err_real_km y la incertidumbre de la referencia de cada modelo."""
    t = t.copy()
    t["err_real_km"] = np.where(t.modelo == "dos_cuerpos", t.err_kepler_km, np.nan)
    t["incertidumbre_ref_km"] = np.nan
    for m in MODELOS[1:]:
        refs = {e: t[(t.modelo == m) & (t.referencia == e)] for e in REFERENCIAS}
        if any(len(r) != 1 or r.estado.iloc[0] != "ok" for r in refs.values()):
            print(f"Sin referencias correctas para {m}: no se calcula su error real")
            continue
        r0, r1 = (refs[e][COLUMNAS_R].to_numpy(float)[0] for e in REFERENCIAS)
        v0 = refs["ref_PD78"][COLUMNAS_V].to_numpy(float)[0]
        t0 = float(refs["ref_PD78"][EPOCA].iloc[0])
        # La parada en Sat.ElapsedDays cae en epocas que pueden diferir en un
        # bit de la fecha (~0,3 us): se lleva la referencia a la epoca de cada
        # caso con r + v dt, como hace el script en la ida y vuelta.
        sel = (t.modelo == m) & (t.referencia == "")
        dt = ((t.loc[sel, EPOCA].to_numpy(float) - t0) * 86400.0)[:, None]
        t.loc[sel, "dt_parada_s"] = dt[:, 0]
        r_caso = t.loc[sel, COLUMNAS_R].to_numpy(float)
        t.loc[sel, "err_real_km"] = np.linalg.norm(r_caso - (r0 + v0 * dt), axis=1)
        dt1 = (float(refs["ref_RK89"][EPOCA].iloc[0]) - t0) * 86400.0
        t.loc[t.modelo == m, "incertidumbre_ref_km"] = float(np.linalg.norm(r1 - (r0 + v0 * dt1)))
    t["ida_vuelta_entre_real"] = t.err_ida_vuelta_km / t.err_real_km
    return t


def figuras(t: pd.DataFrame) -> None:
    carpeta = carpeta_figuras(NOMBRE)
    for m, g in t[t.referencia == ""].groupby("modelo"):
        series = {i: (s.evals.values, s.err_real_km.values)
                  for i, s in g.sort_values("accuracy").groupby("integrador")}
        graficas.loglog(series, f"E3 · {ORBITA}, {m}: error real frente a coste",
                        "evaluaciones de F", "error real de posición tras la ida [km]",
                        carpeta / f"trabajo_precision_{m}.png")
        series = {i: (s.err_real_km.values, s.err_ida_vuelta_km.values)
                  for i, s in g.groupby("integrador")}
        graficas.puntos_loglog(series, f"E3 · {m}: error de ida y vuelta frente al error real",
                               "error real [km]", "error de ida y vuelta [km]",
                               carpeta / f"ida_vuelta_frente_real_{m}.png")


if __name__ == "__main__":
    args = _comun.argumentos(__doc__.splitlines()[0], paralelo=1, dias=10)
    tabla = ejecutar_estudio(NOMBRE, casos(args.dias), reducir, args.paralelo, forzar=args.forzar)
    tabla = errores_reales(tabla[tabla.estado == "ok"])
    tabla.to_csv(_comun.carpeta_resultados(NOMBRE) / "errores_reales.csv", index=False)
    figuras(tabla)
    print(tabla[tabla.referencia == ""][["modelo", "integrador", "accuracy", "evals",
          "t_integrador_s", "err_real_km", "err_ida_vuelta_km", "ida_vuelta_entre_real"]]
          .to_string(index=False))
    print(tabla.groupby("modelo").incertidumbre_ref_km.first())
