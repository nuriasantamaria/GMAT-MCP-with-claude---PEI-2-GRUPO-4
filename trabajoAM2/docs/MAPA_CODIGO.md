# Mapa del código ("spaghetti code"): quién llama a quién

Este documento desenreda el proyecto: qué hace cada fichero, qué lee y qué escribe, y por dónde pasa el control. Si buscas cómo se instala o se lanza algo, mira `../LEEME.md`; la organización de carpetas está en un único sitio, `conexion_gmat/gbs_gmat/rutas.py`; aquí está el **cableado**.

> Regla de oro: **todos los números orbitales salen de GMAT.** El C++ decide cómo avanzar cada paso dentro de GMAT; Python y la interfaz web solo escriben entradas, leen salidas, restan columnas y dibujan.

---

## 1. Diagrama de flujo general

```mermaid
flowchart TD
  subgraph ENTRADA["Entradas"]
    CFG["configuracion.json<br/>+ configuracion.local.json"]
    CAT["conexion_gmat/gbs_gmat/catalogo.py<br/>órbitas · modelos · integradores · misiones"]
    TPL["conexion_gmat/gbs_gmat/plantillas/*.tpl"]
  end

  subgraph LANZADORES["Quién pide casos"]
    EST["integradores/estudios/<br/>datos_orbitas/estudios/<br/>e1…e8, serie/paralelo, comparativa_completa"]
    MCP["servidor_mcp/servidor_gmat.py<br/>propagar · ejecutar_script"]
    APL["datos_orbitas/aplicacion/preparar.py<br/>(scripts a1, a2)"]
    PRU["pruebas/prueba_humo.py …"]
  end

  subgraph PAQUETE["conexion_gmat/gbs_gmat (Python)"]
    ESTU["estudio.py<br/>ejecutar_estudio · ejecutar_caso"]
    GEN["generador.py<br/>Caso → caso.script + caso.json"]
    EJE["ejecutor.py<br/>startup.txt + GmatConsole"]
    LEC["lectura.py<br/>ReportFile · CONTADOR_INTEGRADOR"]
    MET["metricas.py"]
    GRA["graficas.py"]
  end

  subgraph GMAT["GMAT R2026a (instalado aparte)"]
    CON["GmatConsole.exe<br/>física: ForceModel, ContactLocator, targeter"]
    DLL["plugin/bin/libGBS.dll<br/>GBS · BS · RK89/PD78 contados · Euler · RK4"]
  end

  subgraph SALIDA["resultados/"]
    CASO["&lt;estudio&gt;/&lt;caso&gt;/<br/>caso.script · caso.json · consola.txt<br/>ejecucion.json · ReportFiles .txt"]
    RES["&lt;estudio&gt;/resumen.csv · tabla.md · figuras/"]
  end

  subgraph WEB["gui/interfaz (navegador)"]
    GUI["index.html + js/app.js<br/>3D · traza · SAT VIEW · presentación · misiones"]
  end

  CFG --> EJE
  CAT --> EST & MCP & PRU
  EST --> ESTU
  MCP --> ESTU
  PRU --> ESTU
  ESTU --> GEN --> EJE
  TPL --> GEN
  EJE --> CON
  DLL -. "plugin cargado por startup.txt" .-> CON
  CON --> CASO
  APL -- ".script" --> MCP
  CASO --> LEC --> MET --> ESTU
  ESTU --> RES
  MET --> GRA --> RES
  CASO -- "http.server (solo lectura)" --> GUI
  RES -- "http.server (solo lectura)" --> GUI
  GUI -- "orden propagar(...) para copiar" --> MCP
```

Si tu visor no dibuja Mermaid, la misma idea en texto:

```
catalogo.py ─┐                         ┌─> consola.txt (CONTADOR_INTEGRADOR)
plantillas ──┼─> generador.py ─> caso.script ─> ejecutor.py ─> GmatConsole + libGBS.dll ─┼─> ReportFiles .txt
config ──────┘        (caso.json)                                                       └─> ejecucion.json
                                                                                              │
estudios / MCP / pruebas ─> estudio.py ──(lectura.py, metricas.py)──> resumen.csv, figuras/ <─┘
                                                                                              │
interfaz web (navegador) <──────────────── http.server (solo lee resultados/) ────────────────┘
        └── da la orden `propagar(...)` cuando falta un caso (no lanza GMAT ella misma)
```

**Sentido único de las dependencias:** `integradores/estudios/ y datos_orbitas/estudios/`, `datos_orbitas/aplicacion/`, `servidor_mcp/`, `gui/`, `pruebas/` → `conexion_gmat/gbs_gmat` → GMAT. `catalogo.py` y `lectura.py` no importan nada del paquete. `integradores/prototipo_python/` va aparte (documenta el C++, no alimenta resultados). La interfaz web no importa nada de Python: solo lee ficheros por HTTP.

---

## 2. Recorridos típicos (trazas de llamadas)

### 2.1 Un estudio: `python integradores\estudios\e3_trabajo_precision.py`

```
e3_trabajo_precision.main()
 ├─ _comun.argumentos()                      --paralelo, --forzar, --dias
 ├─ arma la lista de cat.Caso(...)            catalogo.py (.con() para variar)
 └─ estudio.ejecutar_estudio(nombre, casos, reducir)
     ├─ comprobar_nombres()                   dos casos no pueden compartir carpeta
     └─ por caso (en paralelo si --paralelo): procesar()
         ├─ ya_hecho()?  ── sí ─> leer()      mismo caso.json, misma DLL, mismo script
         └─ no ─> lanzar()
              ├─ generador.generar()          caso.script + caso.json
              └─ ejecutor.ejecutar()          startup.txt, GmatConsole, consola.txt, ejecucion.json
         └─ leer() ─> lectura.leer_reportfile / leer_contadores ─> Resultado
         └─ reducir(Resultado) (en e3_*.py)  metricas.final / maximo / sumar_contadores
     └─ resumen.csv  ;  graficas.loglog(...) ─> figuras/
```

### 2.2 Un caso suelto desde el MCP: `propagar(orbita='Molniya', modelo='J2', mision='trayectoria', dias=2)`

```
servidor_gmat.propagar()
 ├─ valida nombres contra catalogo.ORBITAS / MODELOS / INTEGRADORES / MISIONES
 ├─ Orbita.con(...) si cambian elementos   (nombre: Molniya_raan270, ...)
 ├─ Integrador.con(accuracy, paso_max, fila_fija, ...)
 └─ estudio.ejecutar_caso(caso, resultados/mcp/<caso>/)   (mismo camino que 2.1)
     └─ devuelve contadores, primera/última fila de cada ReportFile y, con el GBS,
        estimacion_paralelo()
```

### 2.3 La aplicación de Madrid

```
datos_orbitas/aplicacion/preparar.py               ─> datos_orbitas/aplicacion/a1_disenar_semieje.script
MCP ejecutar_script(a1)              ─> resultados/scripts/a1_disenar_semieje/diseno.txt   (targeter de GMAT: sma_sol)
datos_orbitas/aplicacion/preparar.py --sma <sma>   ─> a2_servicio_{GBS,PD78}_{1em09,1em11}.script + gui/servicio_madrid.script
MCP ejecutar_script(a2_*)            ─> resultados/scripts/a2_*/contactos_madrid.txt, por_apogeo.txt, consola.txt
datos_orbitas/aplicacion/resumen.py                ─> resultados/aplicacion/tabla.md, resumen.csv, figuras/
```

### 2.4 La interfaz web carga una misión

```
index.html ─> js/app.js  App.iniciar()
 ├─ datos/fuente.comprobarServidor()             ¿http.server sirve trabajoAM2?
 ├─ datos/fuente.listarCasos()                   resultados/*/*_trayectoria_*/caso.json + ejecucion.json
 ├─ misiones/casos.orbitasBase()                 órbitas del catálogo vistas en caso.json (no hay catálogo propio)
 ├─ misiones/predefinidas.predefinidas()  +  misiones/almacen.combinar()   (fábrica + editadas en localStorage)
 └─ App.cargarMision(m)
     ├─ predefinidas.specs(m) ─> casos.buscar()   ¿existen los casos de todas sus órbitas?
     │    └─ no ─> App.esperarMision() ─> datos/seguimiento (relee cada 3 s) ; la orden la da cajones/editor
     └─ sí ─> App.cargar(caso, {extras, mision})
          ├─ fuente.leerCaso()                    trayectoria.txt + consola.txt
          ├─ new datos/Trayectoria(informe)       nodos de GMAT + Hermite entre ellos
          ├─ Trayectoria.extremos(), coherencia.comprobar()
          ├─ misiones/analisis.analizar(m, …)     polar · region · inspeccion · estacion · pasos
          ├─ vista3d/Orbita.construir(), traza/Traza.construir(), vista3d/Tierra.ponerZonas()
          └─ ui/Panel.cargar(), ui/BarraTiempo.configurar()
 bucle de animación: BarraTiempo.avanzar ─> App.alCambiarTiempo(t) ─> Trayectoria.estado(t) ─> Tierra/Traza/Orbita/VistaSatelite/Panel
```

### 2.5 Editar una misión en la interfaz

```
Misiones > Editar ─> App.editarMision(m) ─> Menu.abrir("editor") ─> misiones/EditorMision.abrir()
 Guardar ─> EditorMision.leer()/validar ─> casos.ordenes() para los casos que falten
        ─> App.guardarMision() ─> almacen.guardar() (localStorage) ─> App.cargarMision()
 (el usuario lanza propagar(...) ─> GMAT escribe resultados/mcp/<caso>/ ─> Seguimiento lo detecta ─> se carga sola)
```

### 2.6 Paso 4 de la presentación (GBS frente a RK del mismo orden)

```
presentacion/Presentacion.irA(3)
 ├─ App.cargarComparacion()            3D: GBS 1e-11 (nodos blancos) + PD78 1e-11 (nodos verdes)
 └─ guion.PASOS[3].contenido()
     └─ integradores/mismo_orden.cargar()
         ├─ especificaciones(): 4 series × 5 tolerancias + referencias PD78/RK89 1e-13, paso máx. 60 s
         ├─ fuente.leerCaso() de cada una (consola: evals; trayectoria: última fila)
         └─ error = |r_fin − (r_ref + v_ref·Δt)|  ;  integradores/ordenes.orden() para el orden de cada uno
     └─ ui/grafica.curvas()            trabajo-precisión log-log
```

---

## 3. Fichero por fichero: entradas y salidas

### 3.1 Raíz de `trabajoAM2/`

| Fichero | Qué es | Lee | Escribe |
|---|---|---|---|
| `LEEME.md` | Guía rápida: instalar, comprobar, lanzar | — | — |
| `docs/MAPA_CODIGO.md` | Este mapa | — | — |
| `docs/CAMBIOS_*.md` | Registro de cambios | — | — |
| `configuracion.json` | Versión de GMAT, DLL, carpeta de resultados, timeout (compartido) | — | — |
| `configuracion.local.json` | **Solo de cada ordenador**: `gmat_bin`. No se comparte ni se mete en el zip | — | — |
| `requirements.txt` | numpy, matplotlib, pandas, pytest, mcp | — | — |
| `.gitignore` | Lo que se regenera (build, cachés, resultados de casos, salidas de pruebas) | — | — |
| `../.mcp.json` | Arranca el servidor MCP para Claude Code | — | — |

### 3.2 `plugin/` (C++ → `libGBS.dll`)

| Fichero | Qué es | Entradas | Salidas |
|---|---|---|---|
| `src/integradores/GBS.cpp/.hpp` | **Nuestro GBS**, con la notación de clase: Leap-Frog con filtrado en cada malla, extrapolación a x = h² = 0 (polinomio de Lagrange evaluado con Neville), control de Δt y del número de mallas (q+1 mallas, orden 2q+2), `FixedRow`/`FixedStep` | Estado y `ForceModel` de GMAT; campos `Accuracy`, `MaxStep`, `FixedRow`… del script | El paso aceptado a GMAT; línea `CONTADOR_INTEGRADOR` en consola |
| `src/integradores/BulirschStoerGMAT.*` | Copia literal del BS de GMAT (con su fallo de tiempos), para comparar | ídem | ídem |
| `src/integradores/BulirschStoerCorregido.*` | El mismo con la línea del tiempo corregida | ídem | ídem |
| `src/integradores/Contado.hpp` | Plantilla que envuelve `RungeKutta89` y `PrinceDormand78` de GMAT para contar evaluaciones | ídem | ídem |
| `src/integradores/didacticos/Euler.*`, `RK4.*` | Métodos de paso fijo para enseñar | ídem | ídem |
| `src/instrumentacion/ContadorEvaluaciones.*` | Cuenta evals, intentos, rechazos, tiempos y camino crítico en paralelo | llamadas del integrador | texto de la línea `CONTADOR_INTEGRADOR` |
| `src/factoria/GBSFactory.*` | Registra los nombres (`GBS`, `RK4`…) para `Prop.Type` | — | objetos integrador |
| `src/plugin/GmatPluginFunctions.*` | Funciones de entrada que GMAT busca en la DLL | — | la factoría |
| `src/include/GBSDefs.hpp` | Macros de exportación | — | — |
| `CMakeLists.txt`, `compilar.bat`, `herramientas/generar_libs.py` | Compilación (genera los `.lib` de GMAT desde sus DLL) | `plugin/dependencias/GMAT-R2026a`, `configuracion*.json` | `plugin/bin/libGBS.dll` (y `build/`, que se borra y se rehace) |
| `bin/libGBS.dll` | La DLL compilada que carga GMAT | — | — |

### 3.3 `conexion_gmat/gbs_gmat/` (paquete de Python, sin física)

| Módulo | Qué hace | Entradas | Salidas |
|---|---|---|---|
| `catalogo.py` | Dataclasses inmutables `Orbita`, `ModeloFuerzas`, `Integrador`, `Mision`, `Caso` y sus catálogos; `.con()` para variar | — | objetos `Caso`; `Caso.nombre` = nombre de carpeta |
| `lote_paralelo.py` | El lote de 8 Molniyas de serie/paralelo, compartido por `integradores/estudios/serie_paralelo_procesos.py` y la interfaz web | — | `casos()`, `reducir()` |
| `rutas.py` | **Único sitio con la organización de carpetas** (`integradores/`, `datos_orbitas/`, `plugin/`, `gui/`…) y `script_estudio(nombre)` | — | rutas |
| `comun.py` | Línea de órdenes de los estudios (`--paralelo`, `--forzar`, `--dias`) y acceso a `resultados/` | — | — |
| `configuracion.py` | Lee y comprueba la instalación (GmatConsole, DLL, versión) | `configuracion.json`, `configuracion.local.json` | `Configuracion` |
| `generador.py` | Rellena las plantillas `string.Template` | `Caso`, `plantillas/**/*.tpl` | `caso.script`, `caso.json` |
| `ejecutor.py` | Crea `startup.txt` (DLL + OUTPUT_PATH) y lanza GmatConsole con rutas 8.3 | script, carpeta, `Configuracion` | `consola.txt`, `gmat.log`, `ejecucion.json`, estado (`ok`, `fallo_*`, `timeout`) |
| `lectura.py` | Lee ReportFiles con cabecera y las líneas `CONTADOR_INTEGRADOR` | ficheros de GMAT | dict de columnas, contadores, tiempo |
| `metricas.py` | Finales, máximos, sumas, pendientes (orden, tasas seculares) | columnas ya leídas | números |
| `graficas.py` | Figuras matplotlib con estilo común | series | PNG en `figuras/` |
| `estudio.py` | Bucle común: genera, lanza (o relee), lee, reduce; caché por `caso.json` + script + huella de la DLL | lista de `Caso`, función `reducir` | `resultados/<estudio>/<caso>/`, `resumen.csv` |
| `plantillas/` | `nave`, `propagador`, `fuerzas/{dos_cuerpos,J2,J2_sol_luna,completo}`, `misiones/{ida_vuelta,kepler,por_vuelta,por_apogeo,por_paso,trayectoria}`, `fragmentos/` | — | texto de script |

La misión **`trayectoria`** (`plantillas/misiones/trayectoria.tpl`) es la que alimenta la interfaz web: una fila por paso del integrador con época, estado inercial y fijo a la Tierra, latitud, longitud, altitud, RA, TA, |r| y la dirección del Sol.

### 3.4 `integradores/estudios/` y `datos_orbitas/estudios/`

Los del integrador están en `integradores/estudios/` y los de la órbita (E4, E5, E6) en `datos_orbitas/estudios/`. Todos siguen el mismo patrón (§2.1): arman casos con el catálogo, llaman a `estudio.ejecutar_estudio` y dibujan con `graficas`. Escriben en `resultados/<nombre>/`.

| Script | Pregunta | Salidas principales |
|---|---|---|
| `e1_kepler.py` | Error real frente a Kepler (dos cuerpos, 30 d) | `resumen.csv`, `figuras/error_*.png` |
| `e2_orden.py` | ¿La fila fija k da orden 2k+2? | `pendientes.csv`, `figuras/orden_*.png` |
| `e3_trabajo_precision.py` | Error real frente a evaluaciones, 5 integradores × 3 modelos | `errores_reales.csv`, `figuras/trabajo_precision_*.png` |
| `e4_inclinacion_critica.py` | ω̇ medida frente a la teoría de J2 | `resumen.csv`, figuras |
| `e5_lunisolar.py` | Perigeo con Sol y Luna según el RAAN, 2 años | ídem |
| `e6_barrido_sj31.py` | Deriva del apogeo sobre el suelo | ídem |
| `e7_historia_paso.py` | Paso frente a anomalía verdadera | ídem |
| `serie_paralelo_gmat.py` / `serie_paralelo_procesos.py` | Ganancia estimada de las filas en paralelo / N procesos de GMAT | ídem |
| `comparativa_completa.py` | La batería antigua sobre el paquete nuevo (equivalencia) | ídem |
| `e8_comparativa.py` | GBS frente a los integradores de GMAT con la misma tolerancia (Molniya de Madrid) | ídem |
| `_comun.py` (uno en cada carpeta) | Arranque: pone `conexion_gmat/` en `sys.path` y trae `gbs_gmat/comun.py` | — |

### 3.5 `datos_orbitas/aplicacion/`, `servidor_mcp/`, `gui/`

| Fichero | Qué es | Entradas | Salidas |
|---|---|---|---|
| `datos_orbitas/aplicacion/preparar.py` | Escribe los scripts de la aplicación | `--sma` (de `diseno.txt`) | `a1_disenar_semieje.script`, `a2_servicio_*.script`, `gui/servicio_madrid.script` |
| `datos_orbitas/aplicacion/resumen.py` | Resume el año de servicio | `resultados/scripts/a2_*/` | `resultados/aplicacion/tabla.md`, `resumen.csv`, `figuras/` |
| `servidor_mcp/servidor_gmat.py` | Herramientas MCP: `estado`, `catalogo`, `propagar`, `ejecutar_script`, `leer_fichero`, `compilar_plugin`, `resultados_estudio` | peticiones de Claude Code | casos en `resultados/mcp/`, scripts en `resultados/scripts/` |
| `gui/abrir_gui.py` | Abre un script en GMAT.exe con la DLL | ruta del script | `gui/salida/<script>/` (se regenera) |
| `gui/*.script` | Escenas para la GUI de GMAT (OrbitView, GroundTrack) | — | — |

### 3.6 `gui/interfaz/` (web estática, sin backend)

Se sirve con `python -m http.server 8000` desde `trabajoAM2` y **solo lee** `resultados/`. No lanza GMAT: cuando falta un caso, enseña la orden `propagar(...)` (MCP o PowerShell) y espera a que aparezca su carpeta.

| Módulo | Responsabilidad | Lee | Da a |
|---|---|---|---|
| `index.html`, `css/estilo.css` | Maquetación (menú, cajones, panel, barra de tiempo) y estilos | — | — |
| `js/app.js` | **Orquestador**: arranque, carga de casos y misiones, espera, reparto del instante, enlaces `#…` | todos los módulos | — |
| `datos/fuente.js` | Acceso a `resultados/` por HTTP (listados de http.server) | `caso.json`, `ejecucion.json`, `trayectoria.txt`, `consola.txt`, `resumen.csv`, `figuras/`, `diseno.txt` | objetos caso |
| `datos/reportfile.js` | Lector de ReportFile y de `CONTADOR_INTEGRADOR` (como `lectura.py`) | texto | columnas, contadores |
| `datos/trayectoria.js` | `Trayectoria`: nodos de GMAT, Hermite cúbico con r y v de GMAT, extremos, pasos, fecha UTC | columnas | `estado(t)` |
| `datos/coherencia.js` | Comprobaciones: \|r\| ECI = \|r\| ECEF, curva = nodos, error del giro θ, error de interpolación | `Trayectoria` | tabla de Resultados |
| `datos/seguimiento.js` | Espera casos que GMAT está calculando; progreso | lista de casos | aviso al completar |
| `datos/tablas.js` | Lee `resumen.csv` y `tabla.md` | texto | filas |
| `marcos/marcos.js` | Ejes GMAT → three.js (x, y, z) = (X, Z, −Y), escala 1:1000 km, giro θ = RA − lon, elevación | vectores | vectores de escena |
| `orbital/elementos.js` | Altitudes ↔ (a, e), periodo, validación de una entrada | elementos | — |
| `vista3d/escena.js` | Renderizador, cámaras, controles, recentrado junto al cajón | — | — |
| `vista3d/tierra.js` | Tierra con texturas de GMAT, día/noche con el Sol de GMAT, Madrid, zonas de misión | θ, Sol | — |
| `vista3d/orbita.js` | Órbita completa y recorrida, nodos (pasos), marcas horarias, P/A, satélite, órbitas superpuestas | `Trayectoria` | — |
| `vista3d/vista_satelite.js` | SAT VIEW: cámara en el satélite mirando al nadir, HUD | estado | — |
| `traza/traza.js` | Traza terrestre (EarthFixed de GMAT), huella de visibilidad | muestras | — |
| `misiones/casos.js` | Describe y **reconoce** casos (`coincide`, `buscar`), arma la orden `propagar(...)` | `caso.json` | spec ↔ caso |
| `misiones/predefinidas.js` | Las misiones de fábrica en un **modelo único** (`sim`, `orbitas[]`, `analisis`); `specs()`, `detalle()` | órbitas base | misiones |
| `misiones/almacen.js` | Misiones editadas y copias propias en `localStorage` | navegador | misiones |
| `misiones/editor.js` | Editor de cualquier misión (órbitas en elementos o altitudes, simulación, análisis) | misión | misión editada + órdenes |
| `misiones/analisis.js` | Análisis geométricos sobre estados de GMAT: `pasos`, `estacion`, `polar`, `region`, `inspeccion` | `Trayectoria` | series, tablas, zonas |
| `misiones/disenador.js` | Un caso suelto (Molniya personalizada) | órbitas base | spec + orden |
| `integradores/ordenes.js` | Orden de cada integrador; orden efectivo del GBS a partir de evals/intento | `caso.json`, contadores | texto y número |
| `integradores/mismo_orden.js` | Comparación GBS / GBS k=3 / PD78 / RK89: coste y error final frente a referencia | casos de `resultados/mcp/` | filas para tabla y gráfica |
| `presentacion/guion.js` | Los 5 pasos del argumento de la presentación | app, resultados | HTML |
| `presentacion/presentacion.js` | Navegación del guion (cajón Presentación) | guion | — |
| `js/estudios/descripciones.js`, `js/estudios/vista_estudios.js` | Vista "Integradores": figuras, `resumen.csv` filtrable y `tabla.md` de cada estudio | `resultados/<estudio>/` | — |
| `ui/menu.js`, `ui/panel.js`, `ui/barra_tiempo.js`, `ui/cajones.js`, `ui/grafica.js`, `ui/formato.js` | Menú y cajones, panel derecho, barra de tiempo, contenido de cajones, gráficas SVG, formato de números | — | — |
| `vendor/` | three.js r169 (sin CDN) | — | — |
| `texturas/` | Texturas de la Tierra copiadas de GMAT | — | — |

### 3.7 `integradores/prototipo_python/`, `pruebas/`, `docs/`, `plugin/dependencias/`

| Fichero | Qué es | Entradas | Salidas |
|---|---|---|---|
| `integradores/prototipo_python/gbs.py` | El GBS en Python con la notación de clase, función a función como el C++ (`leap_frog_filtrado`, `fila_extrapolacion`, `extrapolacion_lagrange`, `paso_gbs`, `integrar_gbs`) | F(U, t) | trayectoria, contadores |
| `integradores/prototipo_python/gbs_paralelo.py`, `serie_paralelo.py` | Filas en paralelo (procesos) y su medida | — | figura `docs/figuras/serie_paralelo.png` |
| `integradores/prototipo_python/gmat_bs_replica.py` | Réplica del BS de GMAT (con y sin el fallo) | — | — |
| `integradores/prototipo_python/cpu_gpu.py` | CPU frente a GPU: el GBS de `gbs.py` sobre un lote de N Molniyas (numpy y PyTorch; CUDA o Apple MPS), tiempos y precisión float32/float64. Fuera de GMAT | — | `resultados/cpu_gpu/<máquina>/` |
| `integradores/prototipo_python/kepler.py`, `validar_gbs.py` | Dos cuerpos exacto y validación del prototipo | — | figura `validacion_gbs.png` |
| `pruebas/test_*.py` | pytest **sin GMAT** (generador, lectura, métricas, estudios con un GMAT falso, MCP, "sin física", **modularidad**: `test_modularidad.py` vigila quién importa a quién, que las rutas solo estén en `rutas.py` y que cada script arranque desde cualquier carpeta) | `pruebas/ejemplos/` | — |
| `pruebas/prueba_humo.py` | Con GMAT: todas las misiones, modelos e integradores, casos cortos | GMAT | `resultados/prueba_humo/` |
| `pruebas/referencia/comparar_referencia.py` | La DLL da la trayectoria de siempre, cifra a cifra (`IDENTICA`) | `prueba_gbs_ref.*` | `pruebas/referencia/salida/` |
| `pruebas/probar_integradores.py` | Cada integrador cuenta y los envoltorios no cambian la trayectoria (`TODO BIEN`) | GMAT | `pruebas/salida_integradores/` (se regenera) |
| `pruebas/comparar_cpp_python.py` | Mismos pasos en C++ y en el prototipo | GMAT | `pruebas/salida_cpp_python/` (se regenera) |
| `pruebas/equivalencia_comparativa.py` | Fase 4: paquete nuevo = batería antigua | `resultados/comparativa_completa`, `referencia/comparativa_antigua` | informe |
| `docs/*.tex/.pdf` | Fundamento teórico, guía de organización y memoria | `docs/figuras`, `resultados/*/figuras` | PDF |
| `plugin/dependencias/` | Cabeceras de GMAT R2026a y CSPICE, solo para compilar (**no tocar**) | — | — |

---

## 4. Contratos de datos (lo que se pasan unos a otros)

| Contrato | Quién lo escribe | Quién lo lee | Forma |
|---|---|---|---|
| `caso.json` | `generador.py` | `estudio.ya_hecho`, MCP, interfaz (`casos.coincide`) | `Caso.a_dict()` + `dll_sha1` y `gmat_version`: órbita (elementos), fuerzas, integrador (tipo, accuracy, paso_max, fila_fija…), misión, días, constantes |
| `consola.txt` → `CONTADOR_INTEGRADOR tipo=… evals=… intentos=… aceptados=… rechazados=… t_integrador_s=… t_campo_s=… evals_trabajo_paralelo=… evals_camino_critico=…` | la DLL | `lectura.leer_contadores`, `reportfile.leerContadores` | una línea por `Propagate` |
| `ejecucion.json` | `ejecutor.py` | `estudio.py`, interfaz (estado) | `{estado, codigo, segundos_reloj, procesos}` |
| `<ReportFile>.txt` | GMAT | `lectura.py`, `reportfile.js` | cabecera con los nombres de GMAT + filas a 16 cifras |
| `resumen.csv` | cada estudio | interfaz (Integradores), memoria | una fila por caso |
| Misión de la interfaz | `predefinidas.js` / `editor.js` | `app.js`, `analisis.js` | `{id, codigo, titulo, grupo, objetivo, sim:{modelo, integrador, tolerancia, dias, paso_max}, orbitas:[{nombre, base, orbita:{sma…ta}}], analisis:{tipo, …}}` |

---

## 5. Dónde tocar para…

| Quiero… | Toca | Y después |
|---|---|---|
| Cambiar el GBS | `plugin/src/integradores/GBS.cpp` (+ `integradores/prototipo_python/gbs.py`) | `compilar.bat`, `comparar_referencia.py`, `probar_integradores.py`; si no deben cambiar las cuentas, `comparar_dll.py` (DLL antigua frente a nueva, byte a byte) y `test_gbs_clase.py` |
| Añadir una órbita al catálogo | `conexion_gmat/gbs_gmat/catalogo.py` (`ORBITAS`) | pytest |
| Añadir un modelo de fuerzas | `plantillas/fuerzas/<nombre>.tpl` + `MODELOS` | `prueba_humo.py` |
| Añadir una misión de GMAT (qué se reporta) | `plantillas/misiones/<nombre>.tpl` + `MISIONES` + columna en `prueba_humo.COLUMNA` | `prueba_humo.py` |
| Un estudio nuevo | copia un `eN_*.py` de `integradores/estudios/` o de `datos_orbitas/estudios/` | su entrada en `interfaz/js/estudios/descripciones.js` |
| Una misión nueva en la interfaz | desde la propia interfaz: **Duplicar** y **Editar** (sin código); o `misiones/predefinidas.js` | — |
| Un tipo de análisis nuevo | `misiones/analisis.js` (función + `analizar`) y `TIPOS_ANALISIS` en `predefinidas.js` | — |
| Cambiar el guion de la presentación | `presentacion/guion.js` | — |

---

## 6. Puntos enredados (con conciencia de ello)

- **`BulirschStoerGMAT.cpp` (1 358 líneas)** es una copia del de GMAT y se deja tal cual a propósito: sirve para demostrar su fallo. No es código nuestro que haya que mantener.
- **`app.js`** sigue siendo el centro de la interfaz (cargar, esperar, repartir el instante). Lo que no es coordinación ya está fuera: espera en `datos/seguimiento.js`, misiones en `misiones/`, comparación en `integradores/`, guion en `presentacion/`, formato en `ui/formato.js`.
- **Nombres de modelos e integradores en la interfaz** (`misiones/casos.js`: `MODELOS`, `INTEGRADORES`): son las *claves* que acepta `propagar`, no un segundo catálogo. Los elementos de las órbitas salen siempre de los `caso.json` escritos por el paquete.
- **El orden "efectivo" del GBS** que enseña la interfaz es una estimación: la DLL cuenta evaluaciones e intentos, pero no la fila de cada paso.
- **Dos lectores de ReportFile** (Python `lectura.py` y JS `reportfile.js`): hacen lo mismo porque viven en mundos distintos (paquete y navegador). Ninguno calcula nada.
