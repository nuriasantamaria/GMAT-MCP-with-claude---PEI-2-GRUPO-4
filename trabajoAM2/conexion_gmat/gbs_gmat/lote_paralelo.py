"""El lote de serie frente a paralelo: 8 Molniya que solo cambian de plano.

Lo comparten el estudio integradores/estudios/serie_paralelo_procesos.py y la
interfaz web (gui/interfaz/servir.py, vista "En paralelo"), que lo relanza con
1, 2 o 4 procesos de GMAT. Aqui solo se declara el lote; el tiempo lo mide
quien lo lanza.
"""
from __future__ import annotations

from . import catalogo as cat
from . import metricas
from .estudio import Resultado

RAAN = [0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0]
DIAS = 30


def casos() -> list[cat.Caso]:
    """Molniya del catalogo con cada RAAN, modelo completo, GBS a 1e-11."""
    molniya = cat.ORBITAS["Molniya"]
    return [cat.Caso(molniya.con(nombre=f"Molniya_W{w:g}", raan=w), cat.MODELOS["completo"],
                     cat.INTEGRADORES["GBS"], cat.MISIONES["por_vuelta"], DIAS)
            for w in RAAN]


def reducir(r: Resultado) -> dict[str, float]:
    v = r.informes["por_vuelta"]
    return {"vueltas": len(v["t_dias"]) - 1,
            "radper_final_km": metricas.final(v["Sat.Earth.RadPer"]),
            "raan_final_deg": metricas.final(v["Sat.EarthMJ2000Eq.RAAN"])}
