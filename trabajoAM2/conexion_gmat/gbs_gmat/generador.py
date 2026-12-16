"""Caso -> script de GMAT, a partir de las plantillas de plantillas/.

Las plantillas usan string.Template ($nombre) para no chocar con las llaves de
GMAT. El script se compone en este orden: nave(s), fuerzas, propagador (con
Type el primero) y mision. Junto al script se guarda caso.json.
"""
from __future__ import annotations

import json
from pathlib import Path
from string import Template

from .catalogo import Caso

PLANTILLAS = Path(__file__).resolve().parent / "plantillas"
CON_KEPLER = {"ida_vuelta", "kepler"}       # misiones que usan SatKepler
NOMBRE_SCRIPT = "caso.script"


def leer_plantilla(relativa: str) -> Template:
    return Template((PLANTILLAS / relativa).read_text(encoding="utf-8"))


def numero(x: float | int | bool) -> str:
    """Numero tal cual lo escribe Python (repr: todas las cifras)."""
    if isinstance(x, bool):
        return "true" if x else "false"
    return repr(x)


def valores(caso: Caso) -> dict[str, str]:
    """Todos los huecos de las plantillas."""
    o, i = caso.orbita, caso.integrador
    v = {k: numero(getattr(o, k)) for k in ("sma", "ecc", "inc", "raan", "aop", "ta")}
    v |= {k: numero(x) for k, x in caso.constantes.items()}
    v |= {"epoca": caso.epoca, "tipo": i.tipo, "dias": numero(float(caso.dias)),
          "accuracy": numero(i.accuracy), "paso_inicial": numero(i.paso_inicial),
          "paso_min": numero(i.paso_min), "paso_max": numero(i.paso_max),
          "intentos_max": str(i.intentos_max), "error_control": caso.fuerzas.error_control,
          "muestra_s": numero(caso.mision.muestra_s), "opciones_gbs": opciones_gbs(caso)}
    return v


def opciones_gbs(caso: Caso) -> str:
    """Lineas FixedRow/FixedStep, solo si se piden (y solo valen para el GBS)."""
    i = caso.integrador
    lineas = []
    if i.fila_fija >= 0:
        lineas.append(f"Prop.FixedRow = {i.fila_fija};")
    if i.paso_fijo:
        lineas.append("Prop.FixedStep = true;")
    if lineas and i.tipo != "GBS":
        raise ValueError("FixedRow y FixedStep solo existen en el GBS")
    return "\n".join(lineas)


def fragmentos(caso: Caso, v: dict[str, str]) -> dict[str, str]:
    """Trozos de mision que se insertan en las plantillas de mision."""
    kepler = caso.mision.nombre in CON_KEPLER
    trozo = lambda n: leer_plantilla(f"fragmentos/{n}.tpl").substitute(v)  # noqa: E731
    return {"kepler_recursos": trozo("kepler_recursos") if kepler else "",
            "kepler_inicio": trozo("kepler_inicio") if kepler else "",
            "kepler_muestra": trozo("kepler_muestra") if kepler else "",
            "tasas_j2": trozo("tasas_j2"),
            "pasos_recurso": trozo("pasos_recurso") if caso.mision.pasos else ""}


def componer(caso: Caso) -> str:
    """Texto completo del script."""
    v = valores(caso)
    partes = [f"%  Generado por gbs_gmat.generador: {caso.nombre}",
              leer_plantilla("nave.tpl").substitute(v)]
    if caso.mision.nombre in CON_KEPLER:
        partes.append(leer_plantilla("nave_kepler.tpl").substitute(v))
    partes += [leer_plantilla(f"fuerzas/{caso.fuerzas.nombre}.tpl").substitute(v),
               leer_plantilla("propagador.tpl").substitute(v),
               leer_plantilla(f"misiones/{caso.mision.nombre}.tpl")
               .substitute(v | fragmentos(caso, v))]
    return "\n\n".join(p.strip("\n") for p in partes) + "\n"


def caso_json(caso: Caso, extra: dict | None = None) -> str:
    return json.dumps(caso.a_dict() | (extra or {}), indent=2, sort_keys=True, ensure_ascii=False)


def generar(caso: Caso, carpeta: Path, extra: dict | None = None) -> Path:
    """Escribe caso.script y caso.json en carpeta. extra se anade a caso.json
    (p. ej. la huella de la DLL). Devuelve la ruta del script."""
    carpeta.mkdir(parents=True, exist_ok=True)
    script = carpeta / NOMBRE_SCRIPT
    script.write_text(componer(caso), encoding="utf-8")
    (carpeta / "caso.json").write_text(caso_json(caso, extra), encoding="utf-8")
    return script
