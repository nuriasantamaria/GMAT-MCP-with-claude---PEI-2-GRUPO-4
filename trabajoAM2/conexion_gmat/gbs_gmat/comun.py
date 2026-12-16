"""Lo que comparten los scripts de estudios (integradores/estudios/ y
datos_orbitas/estudios/): la linea de ordenes (--paralelo, --forzar, --dias) y el acceso a resultados/."""
from __future__ import annotations

import argparse
from pathlib import Path


def argumentos(descripcion: str, paralelo: int, dias: float | None = None) -> argparse.Namespace:
    """--paralelo N: casos de GMAT a la vez (los que miden tiempo usan 1).
    --forzar: repite tambien los casos ya hechos. --dias D: duracion (si el
    estudio la admite)."""
    p = argparse.ArgumentParser(description=descripcion)
    p.add_argument("--paralelo", type=int, default=paralelo,
                   help=f"procesos de GMAT a la vez (por defecto {paralelo})")
    p.add_argument("--forzar", action="store_true",
                   help="repetir tambien los casos ya hechos")
    if dias is not None:
        p.add_argument("--dias", type=float, default=dias,
                       help=f"duracion de cada caso en dias (por defecto {dias:g})")
    return p.parse_args()


def leer_caso(nombre_estudio: str, caso):
    """Vuelve a leer un caso ya ejecutado (para dibujar series completas)."""
    from gbs_gmat.configuracion import cargar
    from gbs_gmat.estudio import leer
    return leer(caso, cargar().resultados / nombre_estudio / caso.nombre)


def carpeta_resultados(nombre: str) -> Path:
    """resultados/<nombre>/ (creada) segun configuracion.json."""
    from gbs_gmat.configuracion import cargar
    carpeta = cargar().resultados / nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta
