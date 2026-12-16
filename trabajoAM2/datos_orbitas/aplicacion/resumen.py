"""Aplicacion, paso 3: resume el ano de servicio a Madrid. Solo lee lo que
escribio GMAT (consola, por_apogeo.txt, contactos_madrid.txt) y lo ordena.

Uso (desde trabajoAM2), despues de ejecutar los a2_servicio_*.script:
    python datos_orbitas\\aplicacion\\resumen.py

Guarda resultados/aplicacion/tabla.md, resumen.csv y las figuras.
"""
from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

TRABAJO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TRABAJO / "conexion_gmat"))

from gbs_gmat import configuracion, graficas, metricas  # noqa: E402
from gbs_gmat.lectura import leer_contadores, leer_reportfile, leer_tiempo  # noqa: E402

REFERENCIA = "PD78_1em11"
DIAS = 365
LON_MADRID = -3.7038
FECHA = r"\d{2} \w{3} \d{4} \d{2}:\d{2}:\d{2}\.\d{3}"
PATRON_VENTANA = re.compile(rf"({FECHA})\s+({FECHA})\s+([\d.]+)")
EPOCA = datetime(2000, 1, 1, 12, 0, 0)


def leer_contactos(ruta: Path) -> pd.DataFrame:
    """Ventanas del ContactLocator: inicio y fin en dias desde la epoca (UTC)."""
    filas = []
    for ini, fin, dur in PATRON_VENTANA.findall(ruta.read_text(encoding="latin-1")):
        a = datetime.strptime(ini, "%d %b %Y %H:%M:%S.%f")
        b = datetime.strptime(fin, "%d %b %Y %H:%M:%S.%f")
        filas.append(((a - EPOCA).total_seconds() / 86400, (b - EPOCA).total_seconds() / 86400,
                      float(dur)))
    return pd.DataFrame(filas, columns=["inicio_d", "fin_d", "duracion_s"])


def horas_por_dia(v: pd.DataFrame, dias: int) -> np.ndarray:
    """Horas visibles en cada dia [k, k+1) contado desde la epoca."""
    horas = np.zeros(dias)
    for a, b in zip(v.inicio_d, v.fin_d):
        for k in range(max(int(a), 0), min(int(np.ceil(b)), dias)):
            horas[k] += 24.0 * max(0.0, min(b, k + 1) - max(a, k))
    return horas


def apogeos_europa(a: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """De los dos apogeos diarios, la serie que empieza mas cerca de Madrid."""
    t, lon = a["t_dias"], a["Sat.Earth.Longitude"]
    pares, impares = (t[0::2], lon[0::2]), (t[1::2], lon[1::2])
    cerca = lambda s: abs(metricas.envolver_grados(s[1][0] - LON_MADRID))  # noqa: E731
    t_e, lon_e = min((pares, impares), key=cerca)
    lon_u = metricas.desenrollar_grados(lon_e)
    return t_e, lon_u + (metricas.envolver_grados(lon_u[0]) - lon_u[0])


def leer_variante(carpeta: Path) -> dict:
    consola = (carpeta / "consola.txt").read_text(encoding="utf-8", errors="replace")
    contadores = metricas.sumar_contadores(leer_contadores(consola))
    contactos = next(carpeta.rglob("contactos_madrid.txt"), None)
    if contactos is None:
        raise SystemExit(f"No esta contactos_madrid.txt en {carpeta}: busca donde lo dejo GMAT.")
    return {"apogeo": leer_reportfile(carpeta / "por_apogeo.txt"),
            "ventanas": leer_contactos(contactos), "contadores": contadores,
            "tiempo_gmat_s": leer_tiempo(consola)}


def diferencias_ventanas(v: pd.DataFrame, ref: pd.DataFrame) -> np.ndarray:
    """Diferencia (s) de cada inicio y fin con el mas cercano de la referencia.

    El maximo lo dan las ventanas rasantes (las que nacen o mueren cerca de la
    elevacion minima), muy sensibles; la mediana mide el desfase tipico."""
    if v.empty or ref.empty:
        return np.array([np.nan])
    d = [np.min(np.abs(ref[c].to_numpy() - x)) for c in ("inicio_d", "fin_d") for x in v[c]]
    return np.asarray(d) * 86400


def main() -> None:
    conf = configuracion.leer()          # solo lee resultados: no hace falta GMAT
    raiz = conf.resultados / "scripts"
    carpetas = {c.name.removeprefix("a2_servicio_"): c for c in sorted(raiz.glob("a2_servicio_*"))}
    if REFERENCIA not in carpetas:
        raise SystemExit(f"Falta la referencia a2_servicio_{REFERENCIA} en {raiz}")
    datos = {n: leer_variante(c) for n, c in carpetas.items()}
    ref = datos[REFERENCIA]
    dias = min(int(np.floor(ref["apogeo"]["t_dias"][-1])), DIAS)   # dias completos

    filas = []
    for n, d in datos.items():
        a, v, c = d["apogeo"], d["ventanas"], d["contadores"]
        horas = horas_por_dia(v, dias)
        m = min(len(a["h_perigeo"]), len(ref["apogeo"]["h_perigeo"]))
        _, lon_e = apogeos_europa(a)
        filas.append({
            "variante": n, "evals": c.get("evals"), "t_integrador_s": c.get("t_integrador_s"),
            "tiempo_gmat_s": d["tiempo_gmat_s"], "ventanas": len(v),
            "horas_dia_media": horas.mean(), "horas_dia_min": horas.min(), "horas_dia_max": horas.max(),
            "dif_ventanas_s": float(np.max(dv := diferencias_ventanas(v, ref["ventanas"]))),
            "dif_ventanas_mediana_s": float(np.median(dv)),
            "lon_apogeo_min": lon_e.min(), "lon_apogeo_max": lon_e.max(),
            "h_perigeo_min_km": float(np.min(a["h_perigeo"])),
            "dif_perigeo_km": metricas.maximo(a["h_perigeo"][:m] - ref["apogeo"]["h_perigeo"][:m]),
        })
    t = pd.DataFrame(filas).set_index("variante")

    salida = conf.resultados / "aplicacion"
    figuras = salida / "figuras"
    salida.mkdir(parents=True, exist_ok=True)
    t.to_csv(salida / "resumen.csv")

    dibujar = [n for n in (REFERENCIA, "GBS_1em11", "GBS_1em09") if n in datos]
    graficas.lineas({n: (np.arange(dias) + 0.5, horas_por_dia(datos[n]["ventanas"], dias)) for n in dibujar},
                    "Horas al día que Madrid ve el satélite (elevación > 10°)", "día",
                    "horas visibles", figuras / "horas_visibles.png")
    graficas.lineas({n: apogeos_europa(datos[n]["apogeo"]) for n in dibujar},
                    "Longitud del apogeo europeo", "tiempo [días]", "longitud [°E]",
                    figuras / "longitud_apogeo.png")
    graficas.lineas({n: (datos[n]["apogeo"]["t_dias"], datos[n]["apogeo"]["h_perigeo"]) for n in dibujar},
                    "Altura del perigeo", "tiempo [días]", "altura [km]", figuras / "perigeo.png")

    md = ["# Aplicación: una Molniya para Madrid durante un año", "",
          f"Modelo completo, {dias} días. Referencia de las diferencias: {REFERENCIA}.", "",
          "| Variante | Evaluaciones | Integrador [s] | GMAT total [s] | Ventanas | Horas/día (media, mín–máx) "
          "| Dif. ventanas, mediana / máx. [s] | Long. apogeo [°E] | Perigeo mín. [km] | Dif. perigeo [km] |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for n, f in t.iterrows():
        md.append(f"| {n} | {f.evals:.0f} | {f.t_integrador_s:.2f} | {f.tiempo_gmat_s or float('nan'):.1f} | "
                  f"{int(f.ventanas)} | {f.horas_dia_media:.2f} ({f.horas_dia_min:.2f}–{f.horas_dia_max:.2f}) | "
                  f"{f.dif_ventanas_mediana_s:.2f} / {f.dif_ventanas_s:.2f} | {f.lon_apogeo_min:.1f} a {f.lon_apogeo_max:.1f} | "
                  f"{f.h_perigeo_min_km:.1f} | {f.dif_perigeo_km:.2e} |")
    (salida / "tabla.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"\nTabla y figuras en {salida}")


if __name__ == "__main__":
    main()
