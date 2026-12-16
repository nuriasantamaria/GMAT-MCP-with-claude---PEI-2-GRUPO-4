"""E4. Inclinacion critica: con J2, el perigeo de la Molniya se congela en
i = arcsen(sqrt(4/5)) = 63,4349 grados.

Modelo J2, Molniya con i de 61 a 66 grados cada 0,5 (y la critica), 180 dias,
GBS a 1e-11. La mision 'por_vuelta' para en cada perigeo y reporta RAAN, AOP,
ECC e INC (muestrear siempre en el mismo punto de la orbita filtra las
oscilaciones de periodo corto) y las tasas teoricas que calcula el propio
script con los elementos iniciales:
  dRAAN/dt = -3/2 n J2 (R/p)^2 cos i
  dAOP/dt  =  3/4 n J2 (R/p)^2 (4 - 5 sin^2 i)
La tasa medida es la pendiente (ajuste lineal) de AOP(t) y RAAN(t).

Cuidado al comparar: el catalogo da elementos OSCULADORES y las formulas usan
elementos MEDIOS, y GMAT da los elementos en EarthMJ2000Eq (no en el ecuador
verdadero). Las diferencias son pequenas pero visibles (guia, problemas
conocidos).

Uso (desde trabajoAM2):  python datos_orbitas\\estudios\\e4_inclinacion_critica.py [--paralelo N] [--dias D]
"""
from __future__ import annotations

import _comun
from gbs_gmat import catalogo as cat, graficas, metricas
from gbs_gmat.estudio import Resultado, carpeta_figuras, ejecutar_estudio

NOMBRE = "e4_inclinacion_critica"
INCLINACIONES = sorted({61.0 + 0.5 * k for k in range(11)} | {63.4349})


def casos(dias: float) -> list[cat.Caso]:
    molniya = cat.ORBITAS["Molniya"]
    return [cat.Caso(molniya.con(nombre=f"Molniya_i{i:g}", inc=i), cat.MODELOS["J2"],
                     cat.INTEGRADORES["GBS"].con(accuracy=1e-11), cat.MISIONES["por_vuelta"], dias)
            for i in INCLINACIONES]


def reducir(r: Resultado) -> dict[str, float]:
    v = r.informes["por_vuelta"]
    t = v["t_dias"]
    return {"inc": r.caso.orbita.inc, "vueltas": len(t) - 1,
            "wdot_medida": metricas.tasa_secular(t, v["Sat.EarthMJ2000Eq.AOP"]),
            "wdot_teo": float(v["wdot_teo"][0]),
            "Wdot_medida": metricas.tasa_secular(t, v["Sat.EarthMJ2000Eq.RAAN"]),
            "Wdot_teo": float(v["Wdot_teo"][0]),
            "ecc_variacion": metricas.maximo(v["Sat.Earth.ECC"] - v["Sat.Earth.ECC"][0])}


def figuras(t, lista: list[cat.Caso]) -> None:
    carpeta = carpeta_figuras(NOMBRE)
    t = t.sort_values("inc")
    graficas.medida_frente_teoria(t.inc.values, {"dAOP/dt": t.wdot_medida.values},
                                  {"dAOP/dt": t.wdot_teo.values},
                                  "E4 · Rotación del perigeo con J2 (Molniya)",
                                  "inclinación [°]", "dAOP/dt [°/día]",
                                  carpeta / "aop_frente_inclinacion.png")
    graficas.medida_frente_teoria(t.inc.values, {"dRAAN/dt": t.Wdot_medida.values},
                                  {"dRAAN/dt": t.Wdot_teo.values},
                                  "E4 · Regresión del nodo con J2 (Molniya)",
                                  "inclinación [°]", "dRAAN/dt [°/día]",
                                  carpeta / "raan_frente_inclinacion.png")
    series = {}
    for c in lista:
        if c.orbita.inc in (61.0, 63.4349, 66.0):
            r = _comun.leer_caso(NOMBRE, c)
            if r.ok:
                v = r.informes["por_vuelta"]
                series[f"i = {c.orbita.inc:g}°"] = (
                    v["t_dias"], metricas.desenrollar_grados(v["Sat.EarthMJ2000Eq.AOP"]))
    graficas.lineas(series, "E4 · Argumento del perigeo en cada perigeo", "tiempo [días]",
                    "AOP [°]", carpeta / "aop_frente_tiempo.png")


if __name__ == "__main__":
    args = _comun.argumentos(__doc__.splitlines()[0], paralelo=4, dias=180)
    lista = casos(args.dias)
    tabla = ejecutar_estudio(NOMBRE, lista, reducir, args.paralelo, forzar=args.forzar)
    ok = tabla[tabla.estado == "ok"]
    figuras(ok, lista)
    print(ok[["inc", "vueltas", "wdot_medida", "wdot_teo", "Wdot_medida", "Wdot_teo",
              "ecc_variacion", "evals"]].to_string(index=False))
