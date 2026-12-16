"""Lectura de lo que escribe GMAT: ReportFile y consola. Sin calculos.

No importa nada del paquete.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

PATRON_CONTADOR = re.compile(r"^CONTADOR_INTEGRADOR (.*)$", re.M)
PATRON_CAMPO = re.compile(r"(\w+)=(\S+)")
PATRON_TIEMPO = re.compile(r"Total Run Time:\s*([\d.]+)")
PALABRAS_GREGORIAN = 4          # '01 Jan 2000 12:00:00.000'


def palabras_columna(nombre: str) -> int:
    """Una columna Gregorian ocupa 4 palabras; las demas, 1."""
    return PALABRAS_GREGORIAN if nombre.endswith("Gregorian") else 1


def partir_fila(palabras: list[str], cabecera: list[str]) -> list[str]:
    """Agrupa las palabras de una fila segun las columnas de la cabecera."""
    valores, i = [], 0
    for nombre in cabecera:
        n = palabras_columna(nombre)
        valores.append(" ".join(palabras[i:i + n]))
        i += n
    if i != len(palabras):
        raise ValueError(f"La fila tiene {len(palabras)} palabras y la cabecera pide {i}")
    return valores


def convertir(columna: list[str]) -> np.ndarray:
    """A float si se puede; si no (fechas), se queda como texto."""
    try:
        return np.array(columna, dtype=float)
    except ValueError:
        return np.array(columna, dtype=object)


def leer_reportfile(ruta: Path) -> dict[str, np.ndarray]:
    """Columnas de un ReportFile con WriteHeaders = true, por su nombre.

    Cada Report repite la cabecera: las repeticiones se saltan.
    """
    lineas = [l.split() for l in Path(ruta).read_text(encoding="latin-1").splitlines()
              if l.strip()]
    if not lineas:
        return {}
    cabecera = lineas[0]
    filas = [partir_fila(l, cabecera) for l in lineas[1:] if l != cabecera]
    columnas = list(zip(*filas)) if filas else [[] for _ in cabecera]
    return {nombre: convertir(list(col)) for nombre, col in zip(cabecera, columnas)}


def valor_contador(texto: str) -> float | str:
    try:
        return float(texto)
    except ValueError:
        return texto            # 'nd' o el tipo


def leer_contadores(consola: str) -> list[dict[str, float | str]]:
    """Una entrada por linea CONTADOR_INTEGRADOR (una por Propagate y clon)."""
    return [{k: valor_contador(v) for k, v in PATRON_CAMPO.findall(linea)}
            for linea in PATRON_CONTADOR.findall(consola)]


def leer_tiempo(consola: str) -> float | None:
    """'Total Run Time' que imprime GMAT, en segundos."""
    m = PATRON_TIEMPO.search(consola)
    return float(m.group(1)) if m else None
