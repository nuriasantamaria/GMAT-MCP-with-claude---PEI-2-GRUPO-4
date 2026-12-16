"""E6. Deriva del apogeo sobre el suelo: Shijian-31 frente a una Molniya.

Una Molniya tiene un periodo de medio dia sidereo: en cada vuelta la Tierra
gira 180 grados y el apogeo vuelve a las mismas dos longitudes. SJ31 tiene un
periodo algo mayor (12,485 h): la Tierra gira unos 188 grados por vuelta, asi
que el apogeo se desplaza unos 8 grados hacia el oeste en cada vuelta y barre
toda la franja de longitudes en unos 23 dias.

Modelo J2, 25 dias, GBS a 1e-11. La mision 'por_apogeo' para en cada apogeo y
reporta longitud, latitud y altura (calculadas por GMAT). La deriva por vuelta
se mide comparando cada apogeo con el de dos vueltas antes (mismo lado de la
Tierra): deriva = (lon[n+2] - lon[n]) / 2, llevada a (-180, 180].

Uso (desde trabajoAM2):  python datos_orbitas\\estudios\\e6_barrido_sj31.py [--paralelo N] [--dias D]
"""
from __future__ import annotations

import numpy as np

import _comun
from gbs_gmat import catalogo as cat, graficas, metricas
from gbs_gmat.estudio import Resultado, carpeta_figuras, ejecutar_estudio

NOMBRE = "e6_barrido_sj31"
ORBITAS = ["SJ31", "Molniya"]


def casos(dias: float) -> list[cat.Caso]:
    return [cat.Caso(cat.ORBITAS[o], cat.MODELOS["J2"], cat.INTEGRADORES["GBS"].con(accuracy=1e-11),
                     cat.MISIONES["por_apogeo"], dias) for o in ORBITAS]


def reducir(r: Resultado) -> dict[str, float]:
    a = r.informes["por_apogeo"]
    lon, t = a["Sat.Earth.Longitude"], a["t_dias"]
    deriva = metricas.envolver_grados(lon[2:] - lon[:-2]) / 2.0
    por_vuelta = float(np.mean(deriva)) if len(deriva) else float("nan")
    periodo_dias = float(np.mean(np.diff(t))) if len(t) > 1 else float("nan")
    return {"apogeos": len(lon), "deriva_por_vuelta_deg": por_vuelta,
            "periodo_dias": periodo_dias,
            "dias_para_360": abs(360.0 / por_vuelta * periodo_dias) if por_vuelta else float("inf"),
            "lat_apogeo_media_deg": float(np.mean(a["Sat.Earth.Latitude"])),
            "altura_apogeo_media_km": float(np.mean(a["Sat.Earth.Altitude"]))}


def figuras(lista: list[cat.Caso]) -> None:
    carpeta = carpeta_figuras(NOMBRE)
    series_lon, series_mapa = {}, {}
    for c in lista:
        r = _comun.leer_caso(NOMBRE, c)
        if not r.ok:
            continue
        a = r.informes["por_apogeo"]
        lon = a["Sat.Earth.Longitude"]
        series_lon[c.orbita.nombre] = (a["t_dias"][::2], metricas.desenrollar_grados(lon[::2]))
        series_mapa[c.orbita.nombre] = (lon, a["Sat.Earth.Latitude"])
    graficas.lineas(series_lon, "E6 · Longitud del apogeo (una vuelta de cada dos)",
                    "tiempo [días]", "longitud del apogeo [°]", carpeta / "longitud_apogeo.png")
    graficas.puntos(series_mapa, "E6 · Apogeos sobre el suelo", "longitud [°]", "latitud [°]",
                    carpeta / "apogeos_mapa.png")


if __name__ == "__main__":
    args = _comun.argumentos(__doc__.splitlines()[0], paralelo=2, dias=25)
    lista = casos(args.dias)
    tabla = ejecutar_estudio(NOMBRE, lista, reducir, args.paralelo, forzar=args.forzar)
    figuras(lista)
    print(tabla[["caso", "estado", "apogeos", "periodo_dias", "deriva_por_vuelta_deg",
                 "dias_para_360", "lat_apogeo_media_deg"]].to_string(index=False))
