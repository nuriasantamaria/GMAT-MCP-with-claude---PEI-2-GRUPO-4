"""E8. Comparativa definitiva: nuestro GBS frente a los integradores de GMAT.

Un solo escenario, el de la aplicacion: la Molniya de Madrid (semieje del
targeter, RAAN 270), modelo completo, 30 dias de ida y vuelta. Integradores:

  GBS adaptativo (nuestro)       sube y baja de orden (fila) en cada paso
  GBS con fila fija k = 3        el mismo metodo con orden fijo 8
  PrinceDormand78 (GMAT)         Runge-Kutta de orden 8
  RungeKutta89 (GMAT)            Runge-Kutta de orden 9

a 5 tolerancias, mas dos referencias (PD78 y RK89 a 1e-13 con paso maximo de
60 s). Para cada caso:

  error real   distancia entre la posicion final de la ida y la de la
               referencia PD78 (llevada a la misma epoca con r + v dt). La
               distancia entre las dos referencias es la incertidumbre: por
               debajo de ~3 veces ese valor no se distingue nada.
  coste        pasos, evaluaciones de F y tiempo del integrador (mediana de
               3 ejecuciones, alternando el orden, un caso cada vez).

La tolerancia no significa lo mismo en cada integrador, asi que la tabla
importante es la de "a igual error": cuantas evaluaciones y cuanto tiempo
necesita cada uno para un error dado (interpolando en su curva, sin
extrapolar). Python no calcula nada fisico: lee lo que escribe GMAT.

Uso (desde trabajoAM2):  python integradores\\estudios\\e8_comparativa.py [--repeticiones 3] [--solo-tabla]
Unos 15-20 minutos; no uses el ordenador mientras corre.
Guarda resultados/e8_comparativa/: resumen.csv, comparativa.csv, tabla.md,
comparativa.json (para la interfaz) y figuras/.
"""
from __future__ import annotations

import argparse
import json
import statistics
from itertools import product

import numpy as np
import pandas as pd

import _comun
from gbs_gmat import catalogo as cat, graficas, metricas
from gbs_gmat.configuracion import cargar
from gbs_gmat.ejecutor import Estado, ejecutar
from gbs_gmat.estudio import Resultado, carpeta_figuras, ejecutar_estudio
from gbs_gmat.lectura import leer_contadores, leer_tiempo

NOMBRE = "e8_comparativa"
ORBITA = "Molniya_Madrid"
MODELO = "completo"
DIAS = 30
TOLERANCIAS = [1e-9, 1e-10, 1e-11, 1e-12, 1e-13]
INTEGRADORES = {                      # clave: (integrador del catalogo, nombre para mostrar)
    "GBS": (cat.INTEGRADORES["GBS"], "GBS adaptativo (nuestro)"),
    "GBS_k3": (cat.INTEGRADORES["GBS"].con(fila_fija=3), "GBS con fila fija k = 3 (orden 8)"),
    "PD78": (cat.INTEGRADORES["PrinceDormand78Contado"], "PrinceDormand78 (GMAT, orden 8)"),
    "RK89": (cat.INTEGRADORES["RungeKutta89Contado"], "RungeKutta89 (GMAT, orden 9)"),
}
REFERENCIAS = {"ref_PD78": "PrinceDormand78Contado", "ref_RK89": "RungeKutta89Contado"}
COLUMNAS_R = ["Sat.EarthMJ2000Eq.X", "Sat.EarthMJ2000Eq.Y", "Sat.EarthMJ2000Eq.Z"]
COLUMNAS_V = ["Sat.EarthMJ2000Eq.VX", "Sat.EarthMJ2000Eq.VY", "Sat.EarthMJ2000Eq.VZ"]
EPOCA = "Sat.A1ModJulian"
ERRORES_OBJETIVO = [1e-1, 1e-2, 1e-3, 1e-4, 1e-5]


def casos() -> tuple[list[cat.Caso], dict[str, str]]:
    """Los casos y, para cada nombre de caso, la clave de su integrador."""
    orbita, modelo, mision = cat.ORBITAS[ORBITA], cat.MODELOS[MODELO], cat.MISIONES["ida_vuelta"]
    lista, clave = [], {}
    for k, t in product(INTEGRADORES, TOLERANCIAS):
        c = cat.Caso(orbita, modelo, INTEGRADORES[k][0].con(accuracy=t), mision, DIAS)
        lista.append(c)
        clave[c.nombre] = k
    for etiqueta, tipo in REFERENCIAS.items():
        integ = cat.INTEGRADORES[tipo].con(accuracy=1e-13, paso_max=60.0)
        c = cat.Caso(orbita, modelo, integ, mision, DIAS).con(etiqueta=f"{etiqueta}_{DIAS}d")
        lista.append(c)
        clave[c.nombre] = etiqueta
    return lista, clave


def reducir(r: Resultado) -> dict[str, float]:
    ida = r.informes["ida"]
    return {c: metricas.final(ida[c]) for c in COLUMNAS_R + COLUMNAS_V + [EPOCA]}


def medir_tiempos(tabla: pd.DataFrame, repeticiones: int) -> pd.DataFrame:
    """Repite cada caso (repeticiones - 1) veces mas, alternando el orden, y
    devuelve la mediana del tiempo del integrador y del total de GMAT."""
    conf = cargar()
    raiz = conf.resultados / NOMBRE
    muestras = {c: ([ti], [tg]) for c, ti, tg in
                zip(tabla.caso, tabla.t_integrador_s, tabla.t_gmat_s)}
    nombres = list(tabla.caso)
    total = (repeticiones - 1) * len(nombres)
    hecho = 0
    for rep in range(2, repeticiones + 1):
        orden = nombres if rep % 2 else nombres[::-1]
        for nombre in orden:
            ej = ejecutar(raiz / nombre / "caso.script", raiz / "tiempos" / f"{nombre}_r{rep}", conf)
            hecho += 1
            if ej.estado is not Estado.OK:
                raise SystemExit(f"Fallo al repetir {nombre}: {ej.carpeta / 'consola.txt'}")
            c = metricas.sumar_contadores(leer_contadores(ej.consola))
            muestras[nombre][0].append(c["t_integrador_s"])
            muestras[nombre][1].append(leer_tiempo(ej.consola))
            print(f"[tiempos {hecho}/{total}] {nombre}: {c['t_integrador_s']:.2f} s", flush=True)
    t = tabla.copy()
    t["t_integrador_med_s"] = [statistics.median(muestras[c][0]) for c in t.caso]
    t["t_integrador_min_s"] = [min(muestras[c][0]) for c in t.caso]
    t["t_integrador_max_s"] = [max(muestras[c][0]) for c in t.caso]
    t["t_gmat_med_s"] = [statistics.median(muestras[c][1]) for c in t.caso]
    t["repeticiones"] = repeticiones
    return t


def errores(t: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Error real de cada caso frente a ref_PD78 y la incertidumbre (ref_RK89)."""
    ref = {e: t[t.clave == e] for e in REFERENCIAS}
    r0 = ref["ref_PD78"][COLUMNAS_R].to_numpy(float)[0]
    v0 = ref["ref_PD78"][COLUMNAS_V].to_numpy(float)[0]
    e0 = float(ref["ref_PD78"][EPOCA].iloc[0])

    def distancia(fila_r, epoca):
        dt = (epoca - e0) * 86400.0             # la parada puede caer un bit distinta
        return float(np.linalg.norm(fila_r - (r0 + v0 * dt)))

    t = t.copy()
    t["err_real_km"] = [distancia(r, e) for r, e in
                        zip(t[COLUMNAS_R].to_numpy(float), t[EPOCA].to_numpy(float))]
    incert = float(t.loc[t.clave == "ref_RK89", "err_real_km"].iloc[0])
    t["evals_por_intento"] = t.evals / t.intentos
    # Fila media del GBS: un intento que llega a la fila k cuesta (k+1)(k+3)
    # evaluaciones, asi que k = -2 + sqrt(1 + evals/intento). Es una estimacion
    # (no cuenta que unos intentos paran antes que otros).
    gbs = t.clave.str.startswith("GBS")
    t.loc[gbs, "fila_media"] = -2.0 + np.sqrt(1.0 + t.loc[gbs, "evals_por_intento"])
    t.loc[gbs, "orden_medio"] = 2.0 * t.loc[gbs, "fila_media"] + 2.0
    return t, incert


def a_igual_error(t: pd.DataFrame, incert: float) -> pd.DataFrame:
    """Evaluaciones y tiempo para cada error objetivo, interpolando en log-log
    sobre la curva de cada integrador (sin extrapolar)."""
    filas = []
    for k, g in t[t.clave.isin(INTEGRADORES)].groupby("clave", sort=False):
        g = g[g.err_real_km > 0].sort_values("err_real_km")
        le = np.log10(g.err_real_km.to_numpy(float))
        for objetivo in ERRORES_OBJETIVO:
            fila = {"clave": k, "integrador": INTEGRADORES[k][1], "error_km": objetivo,
                    "resoluble": objetivo >= 3 * incert}
            lo = np.log10(objetivo)
            if le.min() <= lo <= le.max() and len(g) > 1:
                for col in ("evals", "t_integrador_med_s", "aceptados", "evals_camino_critico"):
                    if col in g and g[col].notna().all() and (g[col] > 0).all():
                        fila[col] = float(10 ** np.interp(lo, le,
                                                          np.log10(g[col].to_numpy(float))))
            filas.append(fila)
    return pd.DataFrame(filas)


def figuras(t: pd.DataFrame, incert: float) -> None:
    carpeta = carpeta_figuras(NOMBRE)
    curvas = t[t.clave.isin(INTEGRADORES)]
    for x, etiqueta_x, fichero in (("evals", "evaluaciones de F", "error_frente_evaluaciones.png"),
                                   ("t_integrador_med_s", "tiempo del integrador [s] (mediana)",
                                    "error_frente_tiempo.png")):
        series = {INTEGRADORES[k][1]: (g.sort_values("accuracy")[x].values,
                                       g.sort_values("accuracy").err_real_km.values)
                  for k, g in curvas.groupby("clave", sort=False)}
        graficas.loglog(series, f"Molniya de Madrid, modelo completo, {DIAS} días "
                        f"(zona sin resolución < {3 * incert:.0e} km)",
                        etiqueta_x, "error real de posición [km]", carpeta / fichero)


def tabla_md(t: pd.DataFrame, igual: pd.DataFrame, incert: float, repeticiones: int) -> str:
    curvas = t[t.clave.isin(INTEGRADORES)]
    md = [f"# E8 · GBS frente a los integradores de GMAT\n",
          f"Molniya de Madrid (a = 26 420,568 km, RAAN 270°), modelo completo, {DIAS} días de "
          f"ida y vuelta. Error real tras la ida frente a PD78 a 1e-13 con paso máximo de 60 s; "
          f"incertidumbre de la referencia {incert:.1e} km (errores por debajo de "
          f"{3 * incert:.0e} km no se distinguen). Tiempo: mediana de {repeticiones} "
          "ejecuciones, un caso cada vez.\n",
          "## A la misma tolerancia (1e-11)\n",
          "| Integrador | Pasos | Evaluaciones | Evals por intento | Orden medio "
          "| Integrador [s] | Error real [km] | Camino crítico (estimado) |",
          "|---|---|---|---|---|---|---|---|"]
    for k, (_, nombre) in INTEGRADORES.items():
        f = curvas[(curvas.clave == k) & np.isclose(curvas.accuracy, 1e-11, rtol=1e-6, atol=0.0)]
        if f.empty:
            continue
        f = f.iloc[0]
        orden = f"{f.orden_medio:.1f}" if pd.notna(f.get("orden_medio")) else "—"
        cc = f.get("evals_camino_critico")
        critico = (f"{cc:.0f} ({f.evals / cc:.1f}× menos)"
                   if k.startswith("GBS") and pd.notna(cc) and cc > 0 else "—")
        md.append(f"| {nombre} | {f.aceptados:.0f} | {f.evals:.0f} | {f.evals_por_intento:.1f} | "
                  f"{orden} | {f.t_integrador_med_s:.2f} | {f.err_real_km:.1e} | {critico} |")
    md += ["\nLa misma tolerancia no da el mismo error en integradores distintos: "
           "para comparar coste hay que mirar a igual error. El camino crítico son las "
           "evaluaciones que quedarían una detrás de otra si las filas del GBS se calculasen "
           "a la vez (lo cuenta la DLL; GMAT no permite hacerlo de verdad). Las etapas de un "
           "Runge-Kutta no se pueden repartir así.\n",
           "## A igual error (interpolado en cada curva; «—» = no llega a ese error)\n",
           "| Error [km] | " + " | ".join(n for _, n in INTEGRADORES.values()) + " |",
           "|---|" + "---|" * len(INTEGRADORES)]
    for objetivo in ERRORES_OBJETIVO:
        g = igual[igual.error_km == objetivo].set_index("clave")
        if not g.resoluble.any():
            continue
        celdas = []
        for k in INTEGRADORES:
            if k in g.index and pd.notna(g.loc[k].get("evals")):
                texto = f"{g.loc[k].evals:,.0f} ev · {g.loc[k].t_integrador_med_s:.2f} s"
                cc = g.loc[k].get("evals_camino_critico")
                if k.startswith("GBS") and pd.notna(cc):
                    texto += f" (camino crítico {cc:,.0f})"
                celdas.append(texto.replace(",", " "))
            else:
                celdas.append("—")
        md.append(f"| {objetivo:.0e} | " + " | ".join(celdas) + " |")
    return "\n".join(md) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--repeticiones", type=int, default=3)
    p.add_argument("--solo-tabla", action="store_true",
                   help="no lanza GMAT: rehace tablas y figuras desde comparativa.csv")
    args = p.parse_args()
    carpeta = _comun.carpeta_resultados(NOMBRE)
    if args.solo_tabla:
        tabla = pd.read_csv(carpeta / "comparativa.csv")
        args.repeticiones = int(tabla.repeticiones.iloc[0])
    else:
        lista, clave = casos()
        tabla = ejecutar_estudio(NOMBRE, lista, reducir, paralelo=1)
        if (tabla.estado != "ok").any():
            raise SystemExit("Algún caso falló: revisa su consola.txt en resultados/e8_comparativa")
        tabla["clave"] = tabla.caso.map(clave)
        tabla = medir_tiempos(tabla, args.repeticiones)
    tabla, incert = errores(tabla)
    igual = a_igual_error(tabla, incert)
    tabla.to_csv(carpeta / "comparativa.csv", index=False)
    igual.to_csv(carpeta / "igual_error.csv", index=False)
    figuras(tabla, incert)
    texto = tabla_md(tabla, igual, incert, args.repeticiones)
    (carpeta / "tabla.md").write_text(texto, encoding="utf-8")
    columnas = ["clave", "accuracy", "aceptados", "evals", "intentos", "evals_por_intento",
                "evals_camino_critico",
                "orden_medio", "t_integrador_med_s", "t_integrador_min_s", "t_integrador_max_s",
                "t_gmat_med_s", "err_real_km"]
    (carpeta / "comparativa.json").write_text(json.dumps(
        {"orbita": ORBITA, "modelo": MODELO, "dias": DIAS, "incertidumbre_km": incert,
         "nombres": {k: n for k, (_, n) in INTEGRADORES.items()},
         "casos": json.loads(tabla[tabla.clave.isin(INTEGRADORES)][columnas]
                             .to_json(orient="records")),
         "igual_error": json.loads(igual.to_json(orient="records"))},
        indent=2, ensure_ascii=False), encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
