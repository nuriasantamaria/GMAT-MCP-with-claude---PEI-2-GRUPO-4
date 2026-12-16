"""Servidor MCP (Model Context Protocol) para manejar GMAT y el plugin libGBS.dll.

Deja que un asistente (Claude Code, Claude Desktop o cualquier cliente MCP)
lance propagaciones en GMAT, cambie de orbita, modelo, integrador y
tolerancia, ejecute scripts, recompile la DLL y lea los resultados. Por dentro
usa el paquete gbs_gmat, exactamente igual que los estudios: mismo catalogo,
mismas plantillas, misma ejecucion (una carpeta por caso) y misma lectura.
Todos los numeros que devuelve salen de GMAT (ReportFile y consola).

Herramientas:
  estado                GMAT encontrado y de la version esperada, DLL compilada
  catalogo              orbitas, modelos, integradores y misiones disponibles
  propagar              un caso: orbita (o elementos propios), modelo,
                        integrador, tolerancia, paso maximo, mision, dias
  ejecutar_script       cualquier .script de trabajoAM2 con la DLL cargada
  leer_fichero          un fichero de texto de trabajoAM2 (informes, logs)
  compilar_plugin       ejecuta plugin/compilar.bat (tras cambiar el C++)
  resultados_estudio    filas de resultados/<estudio>/resumen.csv

Solo lee y ejecuta dentro de trabajoAM2. Se arranca por stdio:
  python servidor_mcp\\servidor_gmat.py
(el cliente lo lanza solo con .mcp.json; ver servidor_mcp/README.md)
"""
from __future__ import annotations

import csv
import os
import re
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

AQUI = Path(__file__).resolve().parent
TRABAJO = AQUI.parent
sys.path.insert(0, str(TRABAJO / "conexion_gmat"))

from gbs_gmat import catalogo as cat, configuracion, metricas, rutas  # noqa: E402
from gbs_gmat.ejecutor import ejecutar                          # noqa: E402
from gbs_gmat.estudio import ejecutar_caso, fila_base, huella_dll  # noqa: E402
from gbs_gmat.lectura import leer_contadores, leer_tiempo       # noqa: E402

PLUGIN = rutas.PLUGIN
MAX_CARACTERES = 20000
MAX_FILAS = 200

servidor = MCPServer(
    name="gmat-gbs",
    instructions=(
        "Controla GMAT R2026a con el plugin libGBS.dll del grupo 4 (PEI2, MUSE). "
        "Usa catalogo() para ver orbitas (LEO, Molniya, SJ31...), modelos de fuerzas "
        "(dos_cuerpos, J2, J2_sol_luna, completo), integradores y misiones, y "
        "propagar() para lanzar un caso. Todos los resultados salen de GMAT. El error "
        "de ida y vuelta puede infravalorar el error real cuando los pasos de ida y "
        "de vuelta coinciden (paso limitado por el paso maximo); en dos cuerpos usa "
        "err_kepler_r_km. Tras cambiar el C++ del plugin, llama a compilar_plugin()."),
)


# ----------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------
def dentro_de_trabajo(ruta: str) -> Path:
    """Ruta relativa a trabajoAM2 (o absoluta dentro de ella); nada fuera."""
    p = Path(ruta)
    p = (p if p.is_absolute() else TRABAJO / p).resolve()
    if p != TRABAJO and TRABAJO not in p.parents:
        raise ToolError(f"Solo se permiten rutas dentro de {TRABAJO}")
    return p


def relativa(p: Path) -> str:
    """Ruta relativa a trabajoAM2 si esta dentro (si no, tal cual)."""
    return str(p.relative_to(TRABAJO)) if TRABAJO in p.parents else str(p)


def integradores_dll() -> list[str]:
    """Los que registra la factoria del plugin (creatables.push_back)."""
    fuente = (PLUGIN / "src" / "factoria" / "GBSFactory.cpp").read_text(encoding="utf-8")
    return list(dict.fromkeys(re.findall(r'creatables\.push_back\("(\w+)"\)', fuente)))


def a_json(x: Any) -> Any:
    """numpy y tipos raros -> tipos de JSON."""
    if hasattr(x, "tolist"):
        return x.tolist()
    if isinstance(x, float) and x != x:
        return None                      # NaN
    return x


def resumir_informe(columnas: dict[str, Any]) -> dict[str, Any]:
    """Filas, nombres de columna, primera y ultima fila de un ReportFile."""
    n = len(next(iter(columnas.values()))) if columnas else 0
    return {"filas": n, "columnas": list(columnas),
            "primera": {k: a_json(v[0]) for k, v in columnas.items()} if n else {},
            "ultima": {k: a_json(v[-1]) for k, v in columnas.items()} if n else {}}


def estimacion_paralelo(c: dict[str, float]) -> dict[str, float] | None:
    """Cuanto ganaria el GBS calculando las filas a la vez (cota superior)."""
    if not c.get("evals_camino_critico"):
        return None
    p = c["t_campo_s"] / c["t_integrador_s"]
    ideal = c["evals"] / c["evals_camino_critico"]
    return {"fraccion_tiempo_en_F": round(p, 4), "aceleracion_ideal": round(ideal, 3),
            "aceleracion_amdahl": round(1 / ((1 - p) + p / ideal), 3),
            "desperdicio": round(c["evals_trabajo_paralelo"] / c["evals"] - 1, 3)}


# ----------------------------------------------------------------------------
# Herramientas
# ----------------------------------------------------------------------------
@servidor.tool()
def estado() -> dict[str, Any]:
    """Comprueba la instalacion: GMAT, su version, la DLL y las cabeceras."""
    conf = configuracion.leer()
    datos = {"gmat_bin": str(conf.gmat_bin), "gmat_version": conf.gmat_version,
             "gmat_encontrado": conf.gmat_console.exists(), "dll": str(conf.dll),
             "dll_compilada": conf.dll.exists(),
             "dll_sha1": huella_dll(conf) if conf.dll.exists() else None,
             "integradores_dll": integradores_dll()}
    try:
        configuracion.comprobar(conf)
        datos["instalacion_correcta"] = True
    except configuracion.ErrorConfiguracion as e:
        datos["instalacion_correcta"] = False
        datos["problema"] = str(e)
    return datos


@servidor.tool()
def catalogo() -> dict[str, Any]:
    """Orbitas (con sus elementos), modelos de fuerzas, integradores (con sus
    valores por defecto) y misiones que acepta propagar()."""
    return {"orbitas": {n: asdict(o) for n, o in cat.ORBITAS.items()},
            "modelos": list(cat.MODELOS),
            "integradores": {n: asdict(i) for n, i in cat.INTEGRADORES.items()},
            "misiones": {n: list(m.ficheros) for n, m in cat.MISIONES.items()},
            "constantes_de_entrada": cat.CONSTANTES, "epoca": cat.EPOCA}


@servidor.tool()
def propagar(integrador: str = "GBS", orbita: str = "Molniya", modelo: str = "dos_cuerpos",
             mision: str = "ida_vuelta", dias: float = 1.0, tolerancia: float = 1e-11,
             paso_max_s: float | None = None, paso_inicial_s: float | None = None,
             sma_km: float | None = None, ecc: float | None = None,
             inc_deg: float | None = None, raan_deg: float | None = None,
             aop_deg: float | None = None, ta_deg: float | None = None,
             fila_fija: int | None = None, paso_fijo: bool = False,
             repetir: bool = False) -> dict[str, Any]:
    """Propaga un caso en GMAT (GmatConsole con la DLL) y devuelve lo que reporta.

    orbita: una del catalogo (ver catalogo()). Los elementos sma_km, ecc,
      inc_deg, raan_deg, aop_deg y ta_deg, si se dan, sustituyen a los de esa
      orbita (p. ej. orbita='Molniya', inc_deg=62 para estudiar la inclinacion).
    modelo: 'dos_cuerpos', 'J2', 'J2_sol_luna' o 'completo' (JGM-3 20x20 + Sol + Luna).
    integrador: 'GBS', 'BulirschStoerGMAT', 'BulirschStoerCorregido',
      'RungeKutta89Contado', 'PrinceDormand78Contado', 'RK4' o 'Euler'.
    mision: 'ida_vuelta' (N dias y vuelta: err_r_km; en dos cuerpos tambien
      err_kepler_r_km en la ida), 'kepler' (error frente a Kepler cada 6 h),
      'por_vuelta' (elementos en cada perigeo y tasas teoricas de J2),
      'por_apogeo' (longitud y latitud de cada apogeo), 'por_paso' (una fila
      por paso del integrador) o 'trayectoria' (estado inercial y fijo a la
      Tierra en cada paso, para la interfaz 3D de gui/interfaz).
    paso_max_s: paso maximo del integrador en segundos (Prop.MaxStep; por
      defecto el del catalogo, 2700 s). Con el modelo completo, limitarlo
      (p. ej. 300 s) mejora el GBS.
    paso_inicial_s: Prop.InitialStepSize (con paso_fijo=True es el paso H).
    fila_fija, paso_fijo: solo GBS (estudio de orden): fila k fija y paso fijo.
    repetir: vuelve a lanzar GMAT aunque el caso ya este hecho.

    Devuelve el estado, el tiempo, los contadores de la DLL (evaluaciones de F,
    intentos, aceptados, rechazados, tiempo del integrador y dentro de F), la
    primera y la ultima fila de cada ReportFile y, con el GBS, la estimacion
    de lo que ganaria calculando las filas en paralelo. Los ficheros quedan en
    resultados/mcp/<caso>/ (leelos con leer_fichero).
    """
    if orbita not in cat.ORBITAS:
        raise ToolError(f"orbita debe ser una de {list(cat.ORBITAS)}")
    if modelo not in cat.MODELOS:
        raise ToolError(f"modelo debe ser uno de {list(cat.MODELOS)}")
    if integrador not in cat.INTEGRADORES:
        raise ToolError(f"integrador debe ser uno de {list(cat.INTEGRADORES)}")
    if mision not in cat.MISIONES:
        raise ToolError(f"mision debe ser una de {list(cat.MISIONES)}")

    cambios = {k: v for k, v in (("sma", sma_km), ("ecc", ecc), ("inc", inc_deg),
                                 ("raan", raan_deg), ("aop", aop_deg), ("ta", ta_deg))
               if v is not None}
    orb = cat.ORBITAS[orbita]
    if cambios:
        sufijo = "_".join(f"{k}{v:g}" for k, v in cambios.items())
        orb = orb.con(nombre=f"{orbita}_{sufijo}", **cambios)

    integ = cat.INTEGRADORES[integrador].con(accuracy=tolerancia, paso_fijo=paso_fijo)
    if paso_max_s is not None:
        integ = integ.con(paso_max=paso_max_s)
    if paso_inicial_s is not None:
        integ = integ.con(paso_inicial=paso_inicial_s)
    if fila_fija is not None:
        integ = integ.con(fila_fija=fila_fija)

    caso = cat.Caso(orb, cat.MODELOS[modelo], integ, cat.MISIONES[mision], dias)
    conf = configuracion.cargar()
    carpeta = conf.resultados / "mcp" / caso.nombre
    try:
        r, lanzado = ejecutar_caso(caso, carpeta, conf, forzar=repetir)
    except ValueError as e:                     # p. ej. FixedRow en un RK
        raise ToolError(str(e)) from e

    datos: dict[str, Any] = {k: a_json(v) for k, v in fila_base(r).items()}
    datos["lanzado"] = lanzado
    datos["paso_max_s"] = integ.paso_max
    datos["carpeta"] = relativa(carpeta)
    datos["informes"] = {n: resumir_informe(c) for n, c in r.informes.items()}
    if r.ok and integrador == "GBS":
        datos["serie_paralelo"] = estimacion_paralelo(metricas.sumar_contadores(r.contadores))
    if not r.ok:
        datos["consola_final"] = (carpeta / "consola.txt").read_text(encoding="utf-8")[-3000:]
    return datos


@servidor.tool()
def ejecutar_script(ruta: str) -> dict[str, Any]:
    """Ejecuta un script de GMAT (.script) de trabajoAM2 con nuestra DLL cargada.

    ruta: relativa a trabajoAM2, p. ej. 'pruebas/referencia/prueba_gbs_ref.script'.
    Las salidas (ReportFile con Filename relativo, consola y log) van a
    resultados/scripts/<nombre del script>/; leelas con leer_fichero.
    """
    script = dentro_de_trabajo(ruta)
    if script.suffix != ".script" or not script.exists():
        raise ToolError(f"No existe el script {script}")
    carpeta = configuracion.cargar().resultados / "scripts" / script.stem
    antes = {f: f.stat().st_mtime for f in carpeta.glob("*")} if carpeta.exists() else {}
    ej = ejecutar(script, carpeta)
    nuevos = sorted(relativa(f) for f in carpeta.glob("*")
                    if f.is_file() and antes.get(f) != f.stat().st_mtime)
    return {"estado": ej.estado.value, "codigo_salida": ej.codigo,
            "tiempo_gmat_s": leer_tiempo(ej.consola), "segundos_reloj": ej.segundos_reloj,
            "contadores": metricas.sumar_contadores(leer_contadores(ej.consola)),
            "ficheros_escritos": nuevos, "consola_final": ej.consola[-3000:]}


@servidor.tool()
def leer_fichero(ruta: str, ultimas_lineas: int | None = None) -> str:
    """Lee un fichero de texto de trabajoAM2 (informe de GMAT, log, CSV, codigo).

    ultimas_lineas: si se da, solo las N ultimas (util en informes largos).
    """
    f = dentro_de_trabajo(ruta)
    if not f.is_file():
        raise ToolError(f"No existe el fichero {f}")
    texto = f.read_text(encoding="utf-8", errors="replace")
    if ultimas_lineas:
        texto = "\n".join(texto.splitlines()[-ultimas_lineas:])
    if len(texto) > MAX_CARACTERES:
        texto = texto[:MAX_CARACTERES] + f"\n[... recortado: {len(texto)} caracteres en total]"
    return texto


@servidor.tool()
def compilar_plugin() -> dict[str, Any]:
    """Recompila libGBS.dll con plugin/compilar.bat (unos 1-2 minutos).

    Hace falta despues de cambiar el C++ (plugin/src). La DLL queda en
    plugin/bin/libGBS.dll; los casos ya hechos se repiten solos porque cambia
    su huella (dll_sha1 en caso.json).
    """
    # Los clientes MCP arrancan el servidor con un entorno reducido (sin
    # ProgramFiles(x86), que compilar.bat necesita para encontrar vswhere, ni
    # las variables que usa vcvars64.bat): se completan las estandar de Windows
    entorno = dict(os.environ)
    unidad = entorno.get("SYSTEMDRIVE", "C:")
    windows = entorno.get("SYSTEMROOT", unidad + "\\Windows")
    for clave, valor in {"ProgramFiles": rf"{unidad}\Program Files",
                         "ProgramFiles(x86)": rf"{unidad}\Program Files (x86)",
                         "ProgramW6432": rf"{unidad}\Program Files",
                         "CommonProgramFiles": rf"{unidad}\Program Files\Common Files",
                         "CommonProgramFiles(x86)": rf"{unidad}\Program Files (x86)\Common Files",
                         "ProgramData": rf"{unidad}\ProgramData",
                         "windir": windows,
                         "ComSpec": rf"{windows}\System32\cmd.exe",
                         }.items():
        if not any(k.lower() == clave.lower() for k in entorno):
            entorno[clave] = valor
    r = subprocess.run(["cmd", "/c", str(PLUGIN / "compilar.bat")], cwd=PLUGIN, env=entorno,
                       capture_output=True, text=True, encoding="latin-1", timeout=1200)
    salida = r.stdout + r.stderr
    errores = [l for l in salida.splitlines() if " error " in l.lower() or "fatal error" in l.lower()]
    return {"correcto": r.returncode == 0 and "Listo" in salida,
            "codigo_salida": r.returncode,
            "errores": errores[:30],
            "salida_final": salida[-2000:]}


@servidor.tool()
def resultados_estudio(estudio: str | None = None, integrador: str | None = None,
                       orbita: str | None = None, modelo: str | None = None) -> Any:
    """Filas de resultados/<estudio>/resumen.csv, filtradas por integrador,
    orbita y/o modelo. Sin estudio, lista los estudios que tienen resultados."""
    raiz = configuracion.leer().resultados
    if estudio is None:
        return sorted(str(p.parent.relative_to(raiz)).replace("\\", "/")
                      for p in raiz.rglob("resumen.csv"))
    csv_path = dentro_de_trabajo(str(raiz / estudio / "resumen.csv"))
    if not csv_path.exists():
        raise ToolError(f"El estudio {estudio} no tiene resumen.csv todavia")
    with open(csv_path, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    filas = [r for r in filas
             if (integrador is None or r.get("integrador") == integrador)
             and (orbita is None or r.get("orbita") == orbita)
             and (modelo is None or r.get("modelo") == modelo)]
    return filas[:MAX_FILAS]


if __name__ == "__main__":
    servidor.run("stdio")
