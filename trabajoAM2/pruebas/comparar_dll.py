"""Comprueba que dos DLL del plugin dan exactamente lo mismo en GMAT.

Sirve para cambios que no deben tocar las cuentas (renombrar, reordenar,
comentar). Ejecuta los mismos casos con la DLL antigua y con la actual y
compara, byte a byte, todos los ReportFile, y los contadores de cada
integrador (evaluaciones, intentos, aceptados, rechazados, camino critico),
sin los tiempos, que cambian en cada ejecucion.

Los casos cubren todos los caminos del GBS: dos cuerpos, J2 y modelo completo;
LEO, Molniya y SJ31; adaptativo, fila fija y fila + paso fijos; ida y vuelta
(paso negativo); paradas exactas (Step(dt)); y el targeter de la aplicacion.

Uso (desde trabajoAM2, con la DLL antigua copiada antes de compilar):
  copy plugin\\bin\\libGBS.dll plugin\\bin\\libGBS_antes.dll
  plugin\\compilar.bat
  python pruebas\\comparar_dll.py [--antes plugin\\bin\\libGBS_antes.dll]
Las salidas quedan en resultados/comparar_dll/<caso>/{antes,ahora}/.
"""
from __future__ import annotations

import argparse
import dataclasses
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "conexion_gmat"))
from gbs_gmat import catalogo as cat, rutas  # noqa: E402
from gbs_gmat.configuracion import cargar  # noqa: E402
from gbs_gmat.ejecutor import Estado, ejecutar  # noqa: E402
from gbs_gmat.generador import generar  # noqa: E402

TIEMPOS = re.compile(r"\s*t_(integrador|campo)_s=\S+")
O, M, I = cat.ORBITAS, cat.MODELOS, cat.MISIONES
GBS = cat.INTEGRADORES["GBS"]


def casos() -> list[cat.Caso]:
    c = cat.Caso
    return [
        c(O["LEO"], M["dos_cuerpos"], GBS, I["kepler"], 1),
        c(O["LEO"], M["J2"], GBS.con(accuracy=1e-12), I["por_paso"], 1),
        c(O["Molniya"], M["dos_cuerpos"], GBS.con(accuracy=1e-9), I["ida_vuelta"], 2),
        c(O["Molniya"], M["J2"], GBS, I["por_vuelta"], 5),
        c(O["Molniya"], M["completo"], GBS, I["ida_vuelta"], 3),
        c(O["Molniya"], M["completo"], GBS.con(accuracy=1e-9), I["por_apogeo"], 2),
        c(O["Molniya"], M["J2_sol_luna"], GBS.con(accuracy=1e-13), I["ida_vuelta"], 1),
        c(O["Molniya_Madrid"], M["completo"], GBS, I["trayectoria"], 2),
        c(O["SJ31"], M["completo"], GBS.con(accuracy=1e-10), I["por_vuelta"], 3),
        c(O["Molniya"], M["dos_cuerpos"], GBS.con(fila_fija=3), I["kepler"], 1),
        c(O["Molniya"], M["dos_cuerpos"],
          GBS.con(fila_fija=5, paso_fijo=True, paso_inicial=300.0, paso_max=300.0), I["kepler"], 0.5),
        c(O["LEO"], M["dos_cuerpos"],
          GBS.con(fila_fija=0, paso_fijo=True, paso_inicial=30.0, paso_max=30.0), I["kepler"], 0.5),
        c(O["Molniya"], M["completo"], cat.INTEGRADORES["PrinceDormand78Contado"], I["ida_vuelta"], 2),
    ]


def scripts_sueltos(trabajo: Path) -> list[Path]:
    """Scripts escritos a mano que usan el GBS (el targeter de Madrid)."""
    a1 = rutas.APLICACION / "a1_disenar_semieje.script"
    return [a1] if a1.exists() else []


def informes(carpeta: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in carpeta.glob("*.txt")
            if p.name not in ("consola.txt", "startup.txt")}


def contadores(carpeta: Path) -> list[str]:
    consola = (carpeta / "consola.txt").read_text(encoding="utf-8")
    return [TIEMPOS.sub("", l) for l in consola.splitlines() if l.startswith("CONTADOR_INTEGRADOR")]


def correr(nombre: str, script_de, base: Path, confs: dict) -> tuple[str, str]:
    """Ejecuta un caso con las dos DLL y devuelve (nombre, veredicto)."""
    carpetas = {}
    for cual, conf in confs.items():
        carpeta = base / nombre / cual
        shutil.rmtree(carpeta, ignore_errors=True)
        script = script_de(carpeta)
        ej = ejecutar(script, carpeta, conf)
        if ej.estado is not Estado.OK:
            return nombre, f"GMAT termino con {ej.estado.value} ({cual}); ver {carpeta / 'consola.txt'}"
        carpetas[cual] = carpeta
    a, b = (informes(carpetas[k]) for k in ("antes", "ahora"))
    if not a:
        return nombre, "sin ReportFile"
    if a.keys() != b.keys():
        return nombre, f"ficheros distintos: {sorted(a)} / {sorted(b)}"
    distintos = [f for f in a if a[f] != b[f]]
    if distintos:
        return nombre, f"DIFERENTE en {distintos}"
    if contadores(carpetas["antes"]) != contadores(carpetas["ahora"]):
        return nombre, "DIFERENTE en los contadores"
    return nombre, f"IDENTICO ({len(a)} ficheros, {len(contadores(carpetas['ahora']))} contadores)"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--antes", type=Path, default=Path("plugin/bin/libGBS_antes.dll"))
    p.add_argument("--paralelo", type=int, default=4)
    args = p.parse_args()
    conf = cargar()
    antes = (conf.trabajo / args.antes).resolve()
    if not antes.exists():
        print(f"No existe {antes}: copia la DLL antigua antes de compilar")
        return 1
    if antes.read_bytes() == conf.dll.read_bytes():
        print("Aviso: las dos DLL son el mismo fichero; la comparacion no prueba nada")
    confs = {"antes": dataclasses.replace(conf, dll=antes), "ahora": conf}
    base = conf.resultados / "comparar_dll"

    tareas = [(c.nombre, lambda carpeta, c=c: generar(c, carpeta)) for c in casos()]
    for s in scripts_sueltos(conf.trabajo):
        def copiar(carpeta: Path, s: Path = s) -> Path:
            carpeta.mkdir(parents=True, exist_ok=True)
            return Path(shutil.copy(s, carpeta / s.name))
        tareas.append((s.stem, copiar))

    with ThreadPoolExecutor(args.paralelo) as pool:
        veredictos = list(pool.map(lambda t: correr(t[0], t[1], base, confs), tareas))
    for nombre, v in veredictos:
        print(f"{nombre:<60} {v}")
    malos = [n for n, v in veredictos if not v.startswith("IDENTICO")]
    if malos:
        print(f"\nNO SON IGUALES: {len(malos)} de {len(veredictos)} casos")
        return 1
    print(f"\nDLL IDENTICAS: {len(veredictos)} casos, ReportFile byte a byte y contadores")
    return 0


if __name__ == "__main__":
    sys.exit(main())
