"""Bucle comun de un estudio: generar, ejecutar, leer y reducir cada caso.

  resultados/<estudio>/<caso>/   caso.script, caso.json, consola.txt, gmat.log,
                                 ejecucion.json y los ReportFile
  resultados/<estudio>/resumen.csv   una fila por caso

Un caso ya hecho (mismo caso.json, misma DLL y ejecucion correcta) no se
vuelve a lanzar: solo se relee (forzar=True lo repite). Con paralelo = N se
lanzan N GmatConsole a la vez; los tiempos se reparten la CPU, asi que los
estudios que miden tiempo usan paralelo = 1 (la columna 'procesos' lo
recuerda).

Cada ejecucion del estudio deja ademas resultados/<estudio>/ejecucion_estudio.json
con el tiempo de pared total, cuantos casos se lanzaron de verdad y con cuantos
procesos: es la medida de serie frente a paralelo por procesos.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import generador, lectura, metricas
from .catalogo import Caso
from .configuracion import Configuracion, cargar
from .ejecutor import ejecutar


@dataclass(frozen=True)
class Resultado:
    """Lo leido de un caso, listo para reducir."""
    caso: Caso
    carpeta: Path
    estado: str
    procesos: int
    segundos_reloj: float
    tiempo_gmat_s: float | None
    contadores: list[dict[str, float | str]]
    informes: dict[str, dict[str, np.ndarray]]
    inicio_unix: float | None = None      # reloj del sistema al lanzar y al terminar
    fin_unix: float | None = None         # (para dibujar el reparto en procesos)

    @property
    def ok(self) -> bool:
        return self.estado == "ok"


Reductor = Callable[[Resultado], dict[str, Any]]
_imprimir = threading.Lock()


def huella_dll(conf: Configuracion) -> str:
    return hashlib.sha1(conf.dll.read_bytes()).hexdigest()[:12]


def extra_json(conf: Configuracion) -> dict[str, str]:
    return {"dll_sha1": huella_dll(conf), "gmat_version": conf.gmat_version}


def ya_hecho(caso: Caso, carpeta: Path, extra: dict[str, str]) -> bool:
    """Mismo caso.json (caso y DLL), mismo script (por si cambia una plantilla)
    y ejecucion correcta."""
    previo, ejec = carpeta / "caso.json", carpeta / "ejecucion.json"
    script = carpeta / generador.NOMBRE_SCRIPT
    if not (previo.exists() and ejec.exists() and script.exists()):
        return False
    mismo = (previo.read_text(encoding="utf-8") == generador.caso_json(caso, extra)
             and script.read_text(encoding="utf-8") == generador.componer(caso))
    return mismo and json.loads(ejec.read_text(encoding="utf-8"))["estado"] == "ok"


def lanzar(caso: Caso, carpeta: Path, extra: dict[str, str], procesos: int,
           conf: Configuracion) -> None:
    script = generador.generar(caso, carpeta, extra)
    for nombre in caso.mision.ficheros:                 # no leer salidas viejas
        (carpeta / f"{nombre}.txt").unlink(missing_ok=True)
    inicio = time.time()
    ej = ejecutar(script, carpeta, conf)
    datos = {"estado": ej.estado.value, "codigo": ej.codigo,
             "segundos_reloj": ej.segundos_reloj, "procesos": procesos,
             "inicio_unix": inicio, "fin_unix": time.time()}
    (carpeta / "ejecucion.json").write_text(json.dumps(datos, indent=2), encoding="utf-8")


def leer(caso: Caso, carpeta: Path) -> Resultado:
    ejec = json.loads((carpeta / "ejecucion.json").read_text(encoding="utf-8"))
    consola = (carpeta / "consola.txt").read_text(encoding="utf-8")
    informes = {n: lectura.leer_reportfile(carpeta / f"{n}.txt")
                for n in caso.mision.ficheros if (carpeta / f"{n}.txt").exists()}
    return Resultado(caso, carpeta, ejec["estado"], ejec["procesos"], ejec["segundos_reloj"],
                     lectura.leer_tiempo(consola), lectura.leer_contadores(consola), informes,
                     ejec.get("inicio_unix"), ejec.get("fin_unix"))


def fila_base(r: Resultado) -> dict[str, Any]:
    c = r.caso
    return {"caso": c.nombre, "orbita": c.orbita.nombre, "modelo": c.fuerzas.nombre,
            "integrador": c.integrador.tipo, "accuracy": c.integrador.accuracy,
            "mision": c.mision.nombre, "dias": c.dias, "estado": r.estado,
            "procesos": r.procesos, "t_gmat_s": r.tiempo_gmat_s,
            "segundos_reloj": r.segundos_reloj, "inicio_unix": r.inicio_unix,
            "fin_unix": r.fin_unix} | metricas.sumar_contadores(r.contadores)


def ejecutar_caso(caso: Caso, carpeta: Path, conf: Configuracion | None = None,
                  procesos: int = 1, forzar: bool = False) -> tuple[Resultado, bool]:
    """Un caso suelto (lo usa tambien el MCP): lo lanza si hace falta y lo lee.
    Devuelve el resultado y si se lanzo de verdad (False = se releyo)."""
    conf = conf or cargar()
    extra = extra_json(conf)
    nuevo = forzar or not ya_hecho(caso, carpeta, extra)
    if nuevo:
        lanzar(caso, carpeta, extra, procesos, conf)
    return leer(caso, carpeta), nuevo


def procesar(caso: Caso, carpeta: Path, procesos: int, conf: Configuracion,
             reducir: Reductor, cuenta: str, forzar: bool) -> dict[str, Any]:
    r, nuevo = ejecutar_caso(caso, carpeta, conf, procesos, forzar)
    fila = fila_base(r) | (reducir(r) if r.ok else {}) | {"lanzado": nuevo}
    with _imprimir:
        print(f"[{cuenta}] {caso.nombre}: {r.estado}{'' if nuevo else ' (ya hecho)'}",
              flush=True)
    return fila


def comprobar_nombres(casos: Sequence[Caso]) -> None:
    nombres = [c.nombre for c in casos]
    repetidos = {n for n in nombres if nombres.count(n) > 1}
    if repetidos:
        raise ValueError(f"Casos con el mismo nombre (da una etiqueta): {sorted(repetidos)}")


def ejecutar_estudio(nombre: str, casos: Sequence[Caso], reducir: Reductor,
                     paralelo: int = 1, conf: Configuracion | None = None,
                     forzar: bool = False) -> pd.DataFrame:
    """Ejecuta (o relee) todos los casos y escribe resultados/<nombre>/resumen.csv
    y resultados/<nombre>/ejecucion_estudio.json (tiempo de pared total).

    paralelo = N: hasta N GmatConsole a la vez (un proceso por caso).
    forzar = True: repite tambien los casos ya hechos (para medir tiempos).
    """
    conf = conf or cargar()
    comprobar_nombres(casos)
    raiz = conf.resultados / nombre
    n = len(casos)
    tareas = [(c, raiz / c.nombre, paralelo, conf, reducir, f"{i + 1}/{n}", forzar)
              for i, c in enumerate(casos)]
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max(1, paralelo)) as grupo:
        filas = list(grupo.map(lambda t: procesar(*t), tareas))
    segundos = time.perf_counter() - t0
    tabla = pd.DataFrame(filas)
    raiz.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(raiz / "resumen.csv", index=False)
    resumen = {"estudio": nombre, "casos": n, "lanzados": int(tabla["lanzado"].sum()),
               "paralelo": paralelo, "segundos_total": segundos,
               "segundos_suma_casos": float(tabla["segundos_reloj"].sum())}
    (raiz / "ejecucion_estudio.json").write_text(json.dumps(resumen, indent=2),
                                                  encoding="utf-8")
    tabla.attrs.update(resumen)
    print(f"{nombre}: {n} casos ({resumen['lanzados']} lanzados) en {segundos:.1f} s "
          f"con paralelo = {paralelo}", flush=True)
    return tabla


def carpeta_figuras(nombre: str, conf: Configuracion | None = None) -> Path:
    carpeta = (conf or cargar()).resultados / nombre / "figuras"
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta
