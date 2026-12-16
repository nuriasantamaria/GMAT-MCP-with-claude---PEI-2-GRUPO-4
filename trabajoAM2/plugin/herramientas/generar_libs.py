"""Genera las bibliotecas de importacion (.lib) de GMAT a partir de sus DLL.

La instalacion de GMAT trae libGmatBase.dll y libGmatUtil.dll, pero no los
.lib que el enlazador de MSVC necesita para usarlas. Este script:
  1. lee con dumpbin la lista de simbolos exportados de cada DLL,
  2. distingue funciones (seccion de codigo) de datos (resto de secciones),
  3. escribe un .def y lo convierte en .lib con la herramienta lib.

Hay que ejecutarlo con el entorno de las Build Tools cargado (vcvars64.bat);
compilar.bat ya lo hace.

Uso: python generar_libs.py <carpeta bin de GMAT> <carpeta de salida>
"""
import re
import subprocess
import sys
from pathlib import Path

DLLS = ["libGmatBase", "libGmatUtil"]


def dumpbin(*args):
    return subprocess.run(["dumpbin", "/nologo", *args], capture_output=True,
                          text=True, check=True).stdout


def secciones_de_codigo(dll):
    """Devuelve los rangos [inicio, fin) de RVA de las secciones ejecutables."""
    texto = dumpbin("/headers", str(dll))
    rangos = []
    for bloque in texto.split("SECTION HEADER #")[1:]:
        tam = re.search(r"([0-9A-F]+) virtual size", bloque)
        dir_ = re.search(r"([0-9A-F]+) virtual address", bloque)
        if tam and dir_ and "Execute" in bloque:
            inicio = int(dir_.group(1), 16)
            rangos.append((inicio, inicio + int(tam.group(1), 16)))
    return rangos


def exportaciones(dll):
    """Devuelve una lista (nombre, rva) de los simbolos exportados."""
    texto = dumpbin("/exports", str(dll))
    patron = re.compile(r"^\s+\d+\s+[0-9A-F]+\s+([0-9A-F]{8})\s+(\S+)", re.M)
    return [(m.group(2), int(m.group(1), 16)) for m in patron.finditer(texto)]


def main():
    bin_gmat, salida = Path(sys.argv[1]), Path(sys.argv[2])
    salida.mkdir(parents=True, exist_ok=True)
    for nombre in DLLS:
        dll = bin_gmat / f"{nombre}.dll"
        codigo = secciones_de_codigo(dll)
        simbolos = exportaciones(dll)
        n_datos = 0
        lineas = [f"LIBRARY {nombre}.dll", "EXPORTS"]
        for simbolo, rva in simbolos:
            es_codigo = any(a <= rva < b for a, b in codigo)
            if not es_codigo:
                n_datos += 1
            lineas.append(f"    {simbolo}" + ("" if es_codigo else " DATA"))
        fichero_def = salida / f"{nombre}.def"
        fichero_def.write_text("\n".join(lineas) + "\n", encoding="ascii")
        subprocess.run(["lib", "/nologo", "/machine:x64",
                        f"/def:{fichero_def}", f"/out:{salida / (nombre + '.lib')}"],
                       check=True)
        print(f"{nombre}: {len(simbolos)} simbolos ({n_datos} de datos) -> {nombre}.lib")


if __name__ == "__main__":
    main()
