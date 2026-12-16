"""Serie frente a paralelo MEDIDO: el mismo lote de propagaciones lanzado con
1, 2 y 4 procesos de GMAT a la vez.

Cada caso es un GmatConsole independiente, con su carpeta, su modelo de
fuerzas y su CSPICE, asi que se pueden ejecutar a la vez sin compartir nada.
El lote son 8 Molniya que solo cambian de plano (RAAN de 0 a 315 grados),
modelo completo, GBS a 1e-11, 30 dias: un trabajo tipico de analisis de
mision. Se repite entero con cada numero de procesos (forzar=True: nada se
relee), varias veces y alternando el orden, y se mide el tiempo de pared:

  aceleracion  S(P) = T(1) / T(P)       (con las medianas de las repeticiones)
  eficiencia   E(P) = S(P) / P

Tambien se comprueba que cada caso da exactamente lo mismo (mismas
evaluaciones de F y mismo estado final) con cualquier numero de procesos, y se
guarda cuando empieza y acaba cada caso para dibujar el reparto (reparto.png
y reparto.json, que lee la interfaz).

Uso (desde trabajoAM2):  python integradores\\estudios\\serie_paralelo_procesos.py [--procesos 1 2 4] [--repeticiones 3]
Mide tiempos: no uses el ordenador mientras se ejecuta.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics

import _comun
from gbs_gmat import graficas
from gbs_gmat.estudio import ejecutar_estudio
from gbs_gmat.lote_paralelo import DIAS, casos, reducir   # el lote, compartido con la interfaz

NOMBRE = "serie_paralelo_procesos"


def carriles(tabla) -> list[tuple[int, float, float, str]]:
    """Cada caso en el primer proceso libre (los casos se lanzan en orden),
    con los tiempos relativos al inicio del lote."""
    t0 = tabla.inicio_unix.min()
    libres: list[float] = []
    barras = []
    for f in tabla.sort_values("inicio_unix").itertuples():
        a, b = f.inicio_unix - t0, f.fin_unix - t0
        k = next((i for i, fin in enumerate(libres) if fin <= a + 0.05), None)
        if k is None:
            k = len(libres)
            libres.append(b)
        else:
            libres[k] = b
        barras.append((k, a, b, f.orbita.replace("Molniya_W", "Ω=") + "°"))
    return barras


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--procesos", type=int, nargs="+", default=[1, 2, 4],
                   help="numeros de procesos a probar (el primero debe ser 1)")
    p.add_argument("--repeticiones", type=int, default=3)
    args = p.parse_args()
    if args.procesos[0] != 1:
        raise SystemExit("La primera medida tiene que ser con 1 proceso (la serie)")
    print(f"Nucleos que ve Windows: {os.cpu_count()}")

    tablas: dict[tuple[int, int], object] = {}
    for rep in range(1, args.repeticiones + 1):
        orden = args.procesos if rep % 2 else args.procesos[::-1]     # alternar el orden
        for n in orden:
            tablas[n, rep] = ejecutar_estudio(f"{NOMBRE}/p{n}_r{rep}", casos(), reducir,
                                              paralelo=n, forzar=True)
    base = tablas[1, 1]
    if (base.estado != "ok").any():
        raise SystemExit("Algun caso fallo en serie: revisa resultados/serie_paralelo_procesos")

    iguales = all((t.evals.values == base.evals.values).all() and
                  (t.radper_final_km.values == base.radper_final_km.values).all()
                  for t in tablas.values())
    total = {n: [tablas[n, r].attrs["segundos_total"] for r in range(1, args.repeticiones + 1)]
             for n in args.procesos}
    por_caso = {n: statistics.median(statistics.mean(tablas[n, r].segundos_reloj)
                                     for r in range(1, args.repeticiones + 1))
                for n in args.procesos}
    t1 = statistics.median(total[1])

    texto = ["# Serie frente a paralelo por procesos (medido)\n",
             f"Lote: {len(base)} Molniya (RAAN de 0 a 315°), modelo completo, GBS a 1e-11, "
             f"{DIAS} días. Núcleos: {os.cpu_count()}. Mediana de {args.repeticiones} "
             "repeticiones (entre paréntesis, mín–máx).\n",
             "| Procesos | Tiempo total [s] | Aceleración | Eficiencia | Tiempo medio por caso [s] |",
             "|---|---|---|---|---|"]
    for n in args.procesos:
        tp = statistics.median(total[n])
        texto.append(f"| {n} | {tp:.1f} ({min(total[n]):.1f}–{max(total[n]):.1f}) | "
                     f"{t1 / tp:.2f}x | {t1 / tp / n:.0%} | {por_caso[n]:.2f} |")
    texto.append(f"\nResultados idénticos en todas las ejecuciones: {'sí' if iguales else 'NO'}.")
    carpeta = _comun.carpeta_resultados(NOMBRE)
    (carpeta / "tabla.md").write_text("\n".join(texto) + "\n", encoding="utf-8")
    print("\n".join(texto))

    ps = list(args.procesos)
    graficas.lineas({"medida": (ps, [t1 / statistics.median(total[n]) for n in ps]),
                     "ideal (S = P)": (ps, ps)},
                    "Varias propagaciones de GMAT a la vez", "procesos P",
                    "aceleración S = T(1) / T(P)", carpeta / "figuras" / "aceleracion.png")
    ultima = args.repeticiones
    paneles = {f"{n} proceso{'s' if n > 1 else ''}": carriles(tablas[n, ultima]) for n in ps}
    graficas.reparto(paneles, f"Los {len(base)} casos en el tiempo (repetición {ultima})",
                     "tiempo desde el inicio del lote [s]", carpeta / "figuras" / "reparto.png")
    (carpeta / "reparto.json").write_text(json.dumps(
        {"casos": len(base), "dias": DIAS, "repeticion": ultima, "identicos": iguales,
         "tiempos_total_s": {str(n): total[n] for n in ps},
         "paneles": {str(n): [dict(zip(("proceso", "inicio_s", "fin_s", "caso"), b))
                              for b in carriles(tablas[n, ultima])] for n in ps}},
        indent=2, ensure_ascii=False), encoding="utf-8")
    if not iguales:
        raise SystemExit("ATENCION: algun caso no da lo mismo en paralelo que en serie")


if __name__ == "__main__":
    main()
