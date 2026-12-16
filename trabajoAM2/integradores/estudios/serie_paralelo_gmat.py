"""Serie y paralelo DENTRO de GMAT (estimado): cuanto ganaria el GBS calculando
las filas de la tabla a la vez.

El GBS de la DLL calcula las filas en serie, pero cuenta lo que costaria en
paralelo y cronometra el modelo de fuerzas (linea CONTADOR_INTEGRADOR). Aqui
se suman esas cuentas por caso:

  fraccion F     p = t_campo_s / t_integrador_s (parte repartible)
  acel. ideal    evals / evals_camino_critico (un procesador por fila)
  acel. Amdahl   1 / ((1 - p) + p / ideal)
  desperdicio    evals_trabajo_paralelo / evals - 1 (filas que la serie no
                 habria necesitado porque acepta antes)

Es una cota superior: no incluye el coste de repartir el trabajo, y el
modelo de fuerzas de GMAT no se puede llamar desde varios hilos (CSPICE). La
medida REAL de serie frente a paralelo, con procesos, esta en
serie_paralelo_procesos.py.

Uso (desde trabajoAM2):  python integradores\\estudios\\serie_paralelo_gmat.py [--paralelo N]
Guarda resultados/serie_paralelo_gmat/tabla.md.
"""
from __future__ import annotations

from itertools import product

import _comun
from gbs_gmat import catalogo as cat
from gbs_gmat.metricas import sumar_contadores
from gbs_gmat.estudio import Resultado, ejecutar_estudio

NOMBRE = "serie_paralelo_gmat"
ORBITAS = ["LEO", "Molniya"]
MODELOS = ["dos_cuerpos", "completo"]
TOLERANCIAS = [1e-9, 1e-11, 1e-13]
DIAS = 10


def casos() -> list[cat.Caso]:
    return [cat.Caso(cat.ORBITAS[o], cat.MODELOS[m], cat.INTEGRADORES["GBS"].con(accuracy=t),
                     cat.MISIONES["ida_vuelta"], DIAS)
            for o, m, t in product(ORBITAS, MODELOS, TOLERANCIAS)]


def reducir(r: Resultado) -> dict[str, float]:
    c = sumar_contadores(r.contadores)
    p = c["t_campo_s"] / c["t_integrador_s"]
    ideal = c["evals"] / c["evals_camino_critico"]
    return {"fraccion_F": p, "acel_ideal": ideal,
            "acel_amdahl": 1.0 / ((1.0 - p) + p / ideal),
            "desperdicio": c["evals_trabajo_paralelo"] / c["evals"] - 1.0}


def tabla_md(t) -> str:
    cab = ("| Órbita | Modelo | Tolerancia | Tiempo del integrador [s] | Evaluaciones de F "
           "| Fracción en F | Acel. ideal | Acel. Amdahl | Desperdicio |\n"
           "|---|---|---|---|---|---|---|---|---|")
    filas = [f"| {f.orbita} | {f.modelo} | {f.accuracy:.0e} | {f.t_integrador_s:.3f} | "
             f"{f.evals:.0f} | {f.fraccion_F:.1%} | {f.acel_ideal:.2f}x | "
             f"{f.acel_amdahl:.2f}x | {f.desperdicio:.0%} |" for f in t.itertuples()]
    return ("# GBS en serie y en paralelo dentro de GMAT (estimado)\n\n"
            f"Generado por `integradores/estudios/serie_paralelo_gmat.py`: {DIAS} días de ida y vuelta.\n\n"
            + cab + "\n" + "\n".join(filas) + "\n")


if __name__ == "__main__":
    args = _comun.argumentos(__doc__.splitlines()[0], paralelo=1)
    t = ejecutar_estudio(NOMBRE, casos(), reducir, args.paralelo, forzar=args.forzar)
    t = t[t.estado == "ok"]
    salida = _comun.carpeta_resultados(NOMBRE) / "tabla.md"
    salida.write_text(tabla_md(t), encoding="utf-8")
    print(tabla_md(t))
    print(f"Tabla en {salida}")
