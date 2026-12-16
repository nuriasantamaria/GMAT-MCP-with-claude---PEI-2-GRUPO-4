"""Servidor local de la interfaz: sirve trabajoAM2 y lanza GMAT desde los botones.

Uso (desde cualquier carpeta):
    python gui\\interfaz\\servir.py [--puerto 8000]
y abrir http://localhost:8000/gui/interfaz/

Ficheros: tipos MIME fijos (en Windows el registro puede dar text/plain a .js
y el navegador no carga los modulos) y sin cache.

Ordenes (POST con JSON). Solo escucha en localhost y solo acepta peticiones
que traen la cabecera X-Demo-GBS (una pagina de otro sitio no puede ponerla
sin permiso del servidor). Nunca ejecuta texto libre: todo pasa por el
catalogo de gbs_gmat, igual que el MCP. Un trabajo cada vez.

  /api/caso      casos 'trayectoria' de la lista {orbita, modelo, integrador,
                 tolerancia, dias, y los elementos que cambien: sma, ecc, inc,
                 raan, aop, ta}; van a resultados/mcp/<caso>/, como los del MCP
  /api/procesos  el lote de 8 Molniya (gbs_gmat/lote_paralelo.py, el mismo del estudio) con
                 1, 2 o 4 GMAT a la vez, en resultados/demo_procesos/p<N>/
  /api/pedir     una peticion en lenguaje natural: Claude Code (claude -p) con
                 SOLO las herramientas propagar y catalogo de nuestro MCP; sin
                 terminal ni edicion de ficheros
  GET /api/estado  lo que esta corriendo y como va
"""
from __future__ import annotations

import argparse
import functools
import json
import shutil
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TRABAJO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TRABAJO / "conexion_gmat"))

from gbs_gmat import catalogo as cat, lote_paralelo, rutas  # noqa: E402
from gbs_gmat.configuracion import cargar, leer  # noqa: E402
from gbs_gmat.estudio import ejecutar_caso, ejecutar_estudio  # noqa: E402

TIPOS = {".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json",
         ".css": "text/css", ".html": "text/html", ".csv": "text/csv",
         ".txt": "text/plain", ".md": "text/markdown", ".png": "image/png",
         ".jpg": "image/jpeg", ".svg": "image/svg+xml"}
CABECERA = "X-Demo-GBS"
MAX_DIAS = 10
MAX_CASOS = 4
LIMITE_PEDIDO_S = 900

REGLAS = f"""Estás detrás de la interfaz de un trabajo de clase: un integrador
Gragg-Bulirsch-Stoer (GBS) metido en GMAT como plugin. Quien escribe pide una
misión en lenguaje natural. Tradúcela a llamadas a la herramienta propagar del
servidor MCP gmat (mira catalogo si dudas de nombres u órbitas), siempre con
mision='trayectoria', que es lo que dibuja la interfaz.
Reglas: como mucho {MAX_CASOS} casos y {MAX_DIAS} días por caso; si no dicen otra
cosa, integrador='GBS', tolerancia=1e-11, modelo='J2' y la órbita 'Molniya' del
catálogo (la de Madrid es 'Molniya_Madrid'). No uses paso_fijo ni fila_fija salvo
que lo pidan. Si la petición no es una misión que se pueda propagar, dilo sin
llamar a nada.
Al terminar responde en español en 2 o 3 frases: qué has lanzado y qué sale, con
números SOLO de lo que devuelve propagar (pasos, evaluaciones, altitudes). Nada
de markdown."""


# ---------------------------------------------------------------- trabajos
class Trabajos:
    """Un trabajo cada vez; su estado se lee con GET /api/estado."""

    def __init__(self) -> None:
        self.cerrojo = threading.Lock()
        self.estado: dict = {"ocupado": False}

    def lanzar(self, tipo: str, funcion, *args) -> dict:
        with self.cerrojo:
            if self.estado.get("ocupado"):
                return {"error": f"Ya hay un trabajo en marcha ({self.estado['tipo']})"}
            self.estado = {"ocupado": True, "tipo": tipo, "inicio": time.time()}

        def correr():
            try:
                self.estado.update(funcion(*args) or {})
            except Exception as e:                    # se enseña en la interfaz
                self.estado["error"] = f"{type(e).__name__}: {e}"
            finally:
                self.estado.update(ocupado=False, fin=time.time())

        threading.Thread(target=correr, daemon=True).start()
        return {"ok": True}


TRABAJOS = Trabajos()


def caso_de(d: dict) -> cat.Caso:
    """Caso 'trayectoria' a partir de la peticion, validado contra el catalogo."""
    orbita, modelo, integ = d.get("orbita"), d.get("modelo"), d.get("integrador")
    if orbita not in cat.ORBITAS or modelo not in cat.MODELOS or integ not in cat.INTEGRADORES:
        raise ValueError(f"Fuera del catálogo: {orbita}, {modelo}, {integ}")
    dias = float(d.get("dias", 2))
    tol = float(d.get("tolerancia", 1e-11))
    if not (0 < dias <= MAX_DIAS and 1e-14 <= tol <= 1e-6):
        raise ValueError("Días o tolerancia fuera de rango")
    # Elementos cambiados, con el mismo nombre de orbita que pone propagar() del MCP
    cambios = {k: float(d[k]) for k in ("sma", "ecc", "inc", "raan", "aop", "ta") if d.get(k) is not None}
    orb = cat.ORBITAS[orbita]
    if cambios:
        orb = orb.con(nombre=f"{orbita}_" + "_".join(f"{k}{v:g}" for k, v in cambios.items()), **cambios)
    integrador = cat.INTEGRADORES[integ].con(accuracy=tol)
    if d.get("paso_max") is not None:                 # Prop.MaxStep, como paso_max_s del MCP
        paso_max = float(d["paso_max"])
        if not 1 <= paso_max <= 86400:
            raise ValueError("Paso máximo fuera de rango")
        integrador = integrador.con(paso_max=paso_max)
    return cat.Caso(orb, cat.MODELOS[modelo], integrador, cat.MISIONES["trayectoria"], dias)


def trabajo_casos(casos: list[cat.Caso]) -> dict:
    conf = cargar()
    hechos = []
    for i, c in enumerate(casos):
        TRABAJOS.estado["mensaje"] = f"GMAT: caso {i + 1} de {len(casos)} ({c.nombre})"
        r, _ = ejecutar_caso(c, conf.resultados / "mcp" / c.nombre, conf)
        hechos.append({"caso": c.nombre, "estado": r.estado})
    return {"casos": hechos, "mensaje": "Casos terminados"}


def carpeta_procesos(n: int) -> Path:
    return leer().resultados / "demo_procesos" / f"p{n}"


def trabajo_procesos(n: int) -> dict:
    carpeta = carpeta_procesos(n)
    shutil.rmtree(carpeta, ignore_errors=True)          # para ver el progreso desde cero
    TRABAJOS.estado.update(procesos=n, carpeta=str(carpeta))
    tabla = ejecutar_estudio(f"demo_procesos/p{n}", lote_paralelo.casos(), lote_paralelo.reducir, paralelo=n, forzar=True)
    return {"segundos_total": tabla.attrs["segundos_total"],
            "identicos_evals": [int(x) for x in tabla.evals], "mensaje": "Lote terminado"}


def progreso_procesos(n: int) -> dict:
    """Cada caso del lote: esperando, corriendo (desde que GMAT crea su log) o hecho."""
    carpeta = carpeta_procesos(n)
    casos = []
    for c in lote_paralelo.casos():
        d = carpeta / c.nombre
        e = {"caso": c.orbita.nombre, "estado": "esperando"}
        ejec, log = d / "ejecucion.json", d / "gmat.log"
        if ejec.exists():
            j = json.loads(ejec.read_text(encoding="utf-8"))
            e.update(estado="hecho" if j["estado"] == "ok" else "error",
                     inicio=j.get("inicio_unix"), fin=j.get("fin_unix"))
        elif log.exists():
            e.update(estado="corriendo", inicio=log.stat().st_mtime)
        casos.append(e)
    return {"procesos": n, "casos": casos, "ahora": time.time()}


def trabajo_pedido(texto: str) -> dict:
    claude = shutil.which("claude")
    if not claude:
        raise RuntimeError("No encuentro 'claude' (Claude Code) en el PATH")
    conf = leer()                      # el MCP comprueba GMAT por su cuenta
    carpeta = conf.resultados / "demo_pedidos"
    carpeta.mkdir(parents=True, exist_ok=True)
    mcp = carpeta / "mcp_gmat.json"
    mcp.write_text(json.dumps({"mcpServers": {"gmat": {
        "command": sys.executable, "args": [str(rutas.MCP / "servidor_gmat.py")]}}}),
        encoding="utf-8")
    orden = [claude, "-p", texto, "--output-format", "stream-json", "--verbose",
             "--strict-mcp-config", "--mcp-config", str(mcp),
             "--tools", "",
             "--allowedTools", "mcp__gmat__propagar", "mcp__gmat__catalogo",
             "--disallowedTools", "mcp__gmat__compilar_plugin", "mcp__gmat__ejecutar_script",
             "mcp__gmat__leer_fichero", "mcp__gmat__resultados_estudio",
             "--permission-mode", "dontAsk", "--max-turns", "15",
             "--append-system-prompt", REGLAS]
    est = TRABAJOS.estado
    est.update(texto=texto, eventos=[], casos=[], respuesta=None)
    registro = carpeta / f"pedido_{time.strftime('%Y%m%d_%H%M%S')}.jsonl"
    p = subprocess.Popen(orden, cwd=TRABAJO, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    vigilante = threading.Timer(LIMITE_PEDIDO_S, p.kill)
    vigilante.start()
    with registro.open("w", encoding="utf-8") as log:
        for linea in p.stdout:
            log.write(linea)
            try:
                ev = json.loads(linea)
            except json.JSONDecodeError:
                continue
            leer_evento(ev, est)
    p.wait()
    vigilante.cancel()
    if p.returncode != 0 and not est.get("respuesta"):
        raise RuntimeError((p.stderr.read() or f"claude terminó con código {p.returncode}")[-800:])
    return {"mensaje": "Petición terminada"}


def leer_evento(ev: dict, est: dict) -> None:
    """Pasa los mensajes de 'claude -p --output-format stream-json' al estado."""
    tipo = ev.get("type")
    if tipo == "assistant":
        for b in ev.get("message", {}).get("content", []):
            if b.get("type") == "tool_use":
                nombre = b.get("name", "").removeprefix("mcp__gmat__")
                est["eventos"].append({"tipo": "herramienta", "nombre": nombre, "entrada": b.get("input", {})})
                est["mensaje"] = f"GMAT: {nombre}…"
            elif b.get("type") == "text" and b.get("text", "").strip():
                est["eventos"].append({"tipo": "texto", "texto": b["text"].strip()})
    elif tipo == "user":
        for b in ev.get("message", {}).get("content", []):
            if b.get("type") != "tool_result":
                continue
            contenido = b.get("content")
            textos = [x.get("text", "") for x in contenido] if isinstance(contenido, list) else [str(contenido)]
            for t in textos:
                try:
                    datos = json.loads(t)
                except (json.JSONDecodeError, TypeError):
                    continue
                if isinstance(datos, dict) and datos.get("mision") == "trayectoria" and datos.get("caso"):
                    est["casos"].append({"caso": datos["caso"], "estado": datos.get("estado"),
                                         "carpeta": datos.get("carpeta")})
    elif tipo == "result":
        est["respuesta"] = ev.get("result")
        if ev.get("is_error"):
            est["error"] = ev.get("result") or "Claude terminó con error"


# ------------------------------------------------------------------ HTTP
class Manejador(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, **TIPOS}

    def guess_type(self, path):              # sin pasar por el registro de Windows
        return TIPOS.get(Path(str(path)).suffix.lower()) or super().guess_type(path)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, formato, *args):    # solo las ordenes, no cada fichero
        if "/api/" in (self.path or "") and "estado" not in self.path:
            super().log_message(formato, *args)

    def responder(self, datos: dict, codigo: int = 200) -> None:
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        if self.path.startswith("/api/estado"):
            est = dict(TRABAJOS.estado)
            if est.get("tipo") == "procesos" and est.get("procesos"):
                est["progreso"] = progreso_procesos(est["procesos"])
            return self.responder(est)
        return super().do_GET()

    def do_POST(self):
        if not self.headers.get(CABECERA):
            return self.responder({"error": "Falta la cabecera de la interfaz"}, 403)
        try:
            largo = int(self.headers.get("Content-Length", 0))
            d = json.loads(self.rfile.read(min(largo, 20000)) or b"{}")
            if self.path == "/api/caso":
                casos = [caso_de(x) for x in d.get("casos", [])][:MAX_CASOS]
                return self.responder(TRABAJOS.lanzar("caso", trabajo_casos, casos))
            if self.path == "/api/procesos":
                n = int(d.get("procesos", 1))
                if n not in (1, 2, 4):
                    raise ValueError("procesos debe ser 1, 2 o 4")
                return self.responder(TRABAJOS.lanzar("procesos", trabajo_procesos, n))
            if self.path == "/api/pedir":
                texto = str(d.get("texto", "")).strip()[:1000]
                if not texto:
                    raise ValueError("Escribe una petición")
                return self.responder(TRABAJOS.lanzar("pedido", trabajo_pedido, texto))
            return self.responder({"error": "Orden desconocida"}, 404)
        except (ValueError, TypeError, json.JSONDecodeError) as e:
            return self.responder({"error": str(e)}, 400)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--puerto", type=int, default=8000)
    args = p.parse_args()
    servidor = ThreadingHTTPServer(("localhost", args.puerto),
                                   functools.partial(Manejador, directory=str(TRABAJO)))
    print(f"Sirviendo {TRABAJO}")
    print(f"Abre http://localhost:{args.puerto}/gui/interfaz/  (Ctrl+C para parar)")
    servidor.serve_forever()


if __name__ == "__main__":
    main()
