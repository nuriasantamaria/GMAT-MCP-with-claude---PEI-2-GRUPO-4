"""Prueba de la fase 2: cada integrador del plugin escribe su linea
CONTADOR_INTEGRADOR, los envoltorios Contado<...> no cambian la trayectoria de
RungeKutta89/PrinceDormand78 de GMAT, y FixedRow/FixedStep funcionan. Incluye
el RK4 didactico (hay que haber recompilado la DLL con plugin\\compilar.bat).

Usa la orbita de prueba_gbs_ref.script (LEO circular, dos cuerpos) durante
6 horas. Cada caso se ejecuta en su carpeta de pruebas/salida_integradores/.

Uso (desde trabajoAM2):  python pruebas\\probar_integradores.py
"""
from __future__ import annotations

import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "conexion_gmat"))
from gbs_gmat.ejecutor import Ejecucion, Estado, ejecutar  # noqa: E402

SALIDA = AQUI / "salida_integradores"
BASE = (AQUI / "referencia" / "prueba_gbs_ref.script").read_text(encoding="utf-8")
PATRON_CONTADOR = re.compile(r"^CONTADOR_INTEGRADOR tipo=(\S+) .*$", re.M)

# nombre del caso -> (Prop.Type, lineas extra del propagador)
CASOS: dict[str, tuple[str, list[str]]] = {
    "GBS": ("GBS", []),
    "BulirschStoerGMAT": ("BulirschStoerGMAT", []),
    "BulirschStoerCorregido": ("BulirschStoerCorregido", []),
    "RungeKutta89Contado": ("RungeKutta89Contado", []),
    "RungeKutta89": ("RungeKutta89", []),
    "PrinceDormand78Contado": ("PrinceDormand78Contado", []),
    "PrinceDormand78": ("PrinceDormand78", []),
    "Euler": ("Euler", []),
    "RK4": ("RK4", []),                 # paso fijo de 60 s (InitialStepSize)
    "GBS_FixedRow4": ("GBS", ["Prop.FixedRow = 4;"]),
    "GBS_FixedStep": ("GBS", ["Prop.FixedRow = 6;", "Prop.FixedStep = true;"]),
    "GBS_FixedRow0_mal": ("GBS", ["Prop.FixedRow = 0;"]),
}

# pares que deben dar exactamente el mismo fichero de salida
IGUALES = [("RungeKutta89Contado", "RungeKutta89"), ("PrinceDormand78Contado", "PrinceDormand78")]


def script_caso(tipo: str, extra: list[str]) -> str:
    """Script de referencia con otro Type, 6 h y las lineas extra."""
    texto = BASE.replace("Prop.Type = GBS;", "\n".join([f"Prop.Type = {tipo};", *extra]))
    texto = texto.replace("{Sat.ElapsedDays = 1}", "{Sat.ElapsedDays = 0.25}")
    if tipo == "Euler":
        texto = texto.replace("Prop.MaxStep = 2700;", "Prop.MaxStep = 10;")
        texto = texto.replace("Prop.InitialStepSize = 60;", "Prop.InitialStepSize = 10;")
    return texto


def lanzar(nombre: str) -> Ejecucion:
    tipo, extra = CASOS[nombre]
    carpeta = SALIDA / nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    script = carpeta / "caso.script"
    script.write_text(script_caso(tipo, extra), encoding="utf-8")
    return ejecutar(script, carpeta)


def informe(carpeta: Path) -> list[str]:
    return (carpeta / "prueba_gbs_ref.txt").read_text(encoding="utf-8").splitlines()


def main() -> int:
    with ThreadPoolExecutor(max_workers=4) as grupo:
        resultados = dict(zip(CASOS, grupo.map(lanzar, CASOS)))
    fallos = 0
    for nombre, ej in resultados.items():
        lineas = [m.group(0) for m in PATRON_CONTADOR.finditer(ej.consola)]
        if nombre.endswith("_mal"):
            ok = ej.estado is not Estado.OK
            print(f"{nombre:24s} {'rechazado (correcto)' if ok else 'ACEPTADO (error)'}")
        elif CASOS[nombre][0] in ("RungeKutta89", "PrinceDormand78"):
            ok = ej.estado is Estado.OK and not lineas
            print(f"{nombre:24s} {ej.estado.value}, sin contador (es el de GMAT)")
        else:
            ok = ej.estado is Estado.OK and len(lineas) >= 1
            print(f"{nombre:24s} {ej.estado.value}, {len(informe(ej.carpeta)) - 1} pasos")
            for linea in lineas:
                print("    " + linea)
        fallos += not ok
    for a, b in IGUALES:
        iguales = informe(resultados[a].carpeta) == informe(resultados[b].carpeta)
        print(f"{a} == {b}: {'IDENTICOS' if iguales else 'DISTINTOS'}")
        fallos += not iguales
    print("TODO BIEN" if fallos == 0 else f"{fallos} FALLOS")
    return int(fallos > 0)


if __name__ == "__main__":
    sys.exit(main())
