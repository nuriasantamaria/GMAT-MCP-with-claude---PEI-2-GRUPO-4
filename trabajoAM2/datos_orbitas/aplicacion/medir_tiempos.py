"""Aplicacion: tiempos de GMAT del ano de servicio, repetidos y alternados.

Una sola medida por variante no basta para hablar de tiempo. Este script
ejecuta los cuatro a2_servicio_*.script varias veces, de uno en uno y
alternando el orden en cada repeticion. Tambien ejecuta cada uno sin el
ContactLocator, para ver de donde sale el tiempo fuera del integrador.

No calcula nada fisico: lanza GMAT y lee su consola ('Total Run Time' y la
linea CONTADOR_INTEGRADOR).

Uso (desde trabajoAM2, sin usar el ordenador mientras corre, ~10-15 min):
    python datos_orbitas\\aplicacion\\medir_tiempos.py [--repeticiones 3]

Guarda resultados/aplicacion_tiempos/tiempos.csv y tabla.md.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

TRABAJO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TRABAJO / "conexion_gmat"))

from gbs_gmat import configuracion, metricas, rutas  # noqa: E402
from gbs_gmat.ejecutor import Estado, ejecutar  # noqa: E402
from gbs_gmat.lectura import leer_contadores, leer_tiempo  # noqa: E402

ORDEN = ["GBS_1em11", "PD78_1em11", "GBS_1em09", "PD78_1em09"]


def sin_localizador(texto: str) -> str:
    """El mismo script sin el ContactLocator (lineas 'Create ContactLocator' y 'Visibilidad.')."""
    return "\n".join(l for l in texto.splitlines()
                     if not l.strip().startswith(("Create ContactLocator", "Visibilidad.")))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--repeticiones", type=int, default=3)
    args = p.parse_args()

    conf = configuracion.cargar()
    salida = conf.resultados / "aplicacion_tiempos"
    scripts = salida / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)

    variantes: list[tuple[str, bool, Path]] = []
    for n in ORDEN:
        original = rutas.APLICACION / f"a2_servicio_{n}.script"
        if not original.exists():
            raise SystemExit(f"Falta {original}: ejecuta antes preparar.py --sma ...")
        texto = original.read_text(encoding="utf-8", errors="replace")
        con = scripts / f"{n}_con_localizador.script"
        sin = scripts / f"{n}_sin_localizador.script"
        con.write_text(texto, encoding="utf-8")
        sin.write_text(sin_localizador(texto), encoding="utf-8")
        variantes += [(n, True, con), (n, False, sin)]

    filas = []
    total = args.repeticiones * len(variantes)
    for rep in range(args.repeticiones):
        k = rep % len(variantes)
        for n, loc, script in variantes[k:] + variantes[:k]:       # orden rotado
            ej = ejecutar(script, salida / "ejecuciones" / f"{script.stem}_rep{rep + 1}", conf)
            c = metricas.sumar_contadores(leer_contadores(ej.consola))
            filas.append({"variante": n, "localizador": loc, "repeticion": rep + 1,
                          "estado": ej.estado.value, "pasos": c.get("aceptados"),
                          "evals": c.get("evals"), "t_integrador_s": c.get("t_integrador_s"),
                          "t_gmat_s": leer_tiempo(ej.consola), "t_reloj_s": ej.segundos_reloj})
            print(f"[{len(filas)}/{total}] {script.stem} rep {rep + 1}: {ej.estado.value}, "
                  f"GMAT {filas[-1]['t_gmat_s']} s, integrador {filas[-1]['t_integrador_s']:.2f} s")
            if ej.estado is not Estado.OK:
                raise SystemExit(f"Fallo en {script.name}: mira {ej.carpeta / 'consola.txt'}")

    t = pd.DataFrame(filas)
    t.to_csv(salida / "tiempos.csv", index=False)
    g = t.groupby(["localizador", "variante"], sort=False)
    md = ["# Tiempos del año de servicio (mediana de "
          f"{args.repeticiones} ejecuciones; entre paréntesis, mín–máx)", "",
          "| ContactLocator | Variante | Pasos | Evaluaciones | Integrador [s] | GMAT total [s] "
          "| Fuera del integrador [s] |", "|---|---|---|---|---|---|---|"]
    for (loc, n), d in g:
        fuera = d.t_gmat_s - d.t_integrador_s
        md.append(f"| {'sí' if loc else 'no'} | {n} | {d.pasos.median():.0f} | {d.evals.median():.0f} | "
                  f"{d.t_integrador_s.median():.2f} ({d.t_integrador_s.min():.2f}–{d.t_integrador_s.max():.2f}) | "
                  f"{d.t_gmat_s.median():.1f} ({d.t_gmat_s.min():.1f}–{d.t_gmat_s.max():.1f}) | "
                  f"{fuera.median():.1f} |")
    (salida / "tabla.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"\nTabla en {salida / 'tabla.md'}")


if __name__ == "__main__":
    main()
