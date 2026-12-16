# PEI2 · GBS dentro de GMAT — guía rápida

Integrador Gragg-Bulirsch-Stoer (GBS) propio, metido en **GMAT R2026a** como plugin de C++ (`libGBS.dll`), y aplicado a **órbitas de tipo Molniya**. GMAT pone la física; la DLL decide cómo avanzar cada paso; Python genera los scripts, lanza GMAT, lee lo que GMAT escribe y dibuja. **Todos los resultados salen de GMAT.**

## Organización

```
trabajoAM2/
├── integradores/             el método GBS y su comparación con otros integradores
│   ├── prototipo_python/         el GBS en Python, Kepler, filas en paralelo
│   └── estudios/                 E1, E2, E3, E7, E8, comparativa completa, serie/paralelo
├── datos_orbitas/            la física de la Molniya y la aplicación
│   ├── estudios/                 E4, E5, E6
│   └── aplicacion/               servicio Molniya sobre Madrid (targeter + GBS frente a PD78)
├── conexion_gmat/            Python ⇄ GMAT: paquete gbs_gmat (lo usan todas las demás)
├── servidor_mcp/             manejar GMAT desde Claude
├── plugin/                   el GBS en C++ → libGBS.dll (y las cabeceras de GMAT para compilar)
├── gui/                      GUI de GMAT e interfaz web 3D
├── docs/                     memoria, guías, MAPA_CODIGO.md y CAMBIOS
├── pruebas/                  comprueban todo lo anterior
├── resultados/               lo que escribe GMAT, una carpeta por estudio y caso
└── configuracion.json        carpeta de GMAT, versión y DLL
```

Las dependencias van en un solo sentido: `integradores/`, `datos_orbitas/`, `servidor_mcp/`, `gui/` y `pruebas/` usan `conexion_gmat/`, y `conexion_gmat/` usa GMAT con el `plugin/`. La organización de carpetas está escrita en un único sitio, `conexion_gmat/gbs_gmat/rutas.py`. `pruebas/test_modularidad.py` vigila estas reglas: si un fichero importa de donde no debe o escribe una ruta a mano, `python -m pytest pruebas` falla y dice dónde.

Documentación completa en `docs/`: `memoria.pdf` (la memoria de la entrega), `guia_organizacion_v3.pdf` (cómo está organizado) y `fundamento_teorico.pdf` (la teoría). El mapa de quién llama a quién está en `docs/MAPA_CODIGO.md`.

## Qué hay en cada carpeta

| Carpeta | Qué es | Empieza leyendo |
|---|---|---|
| `integradores/prototipo_python/` | El GBS en Python con la notación de clase (documenta el C++; no alimenta los estudios), Kepler, la versión con las filas en paralelo | `gbs.py` |
| `integradores/estudios/` | Estudios del integrador: validación, orden, trabajo-precisión, historia del paso, comparativa con los de GMAT, serie/paralelo | `e8_comparativa.py` |
| `datos_orbitas/estudios/` | Estudios de la órbita: inclinación crítica, Sol y Luna, deriva del apogeo (SJ31) | `e4_inclinacion_critica.py` |
| `datos_orbitas/aplicacion/` | La aplicación: diseñar el semieje con el targeter de GMAT y dar servicio a Madrid | `LEEME.md` |
| `conexion_gmat/gbs_gmat/` | Paquete de Python: catálogo de órbitas, modelos, integradores y misiones; plantillas de script; ejecución (una carpeta por caso); lectura; métricas; gráficas; rutas | `catalogo.py`, luego `estudio.py` |
| `servidor_mcp/` | Servidor MCP para manejar GMAT desde Claude Code | `README.md` |
| `plugin/` | El GBS en C++ y los demás integradores de la DLL: `GBS`, `BulirschStoerGMAT` (copia del de GMAT), `BulirschStoerCorregido`, `RungeKutta89Contado` y `PrinceDormand78Contado` (los de GMAT, contando evaluaciones), y los didácticos `Euler` y `RK4`. La DLL compilada está en `plugin/bin/`; las cabeceras de GMAT R2026a y CSPICE, en `plugin/dependencias/` (solo para compilar; no tocar) | `src/integradores/didacticos/Euler.cpp`, luego `src/integradores/GBS.cpp` |
| `gui/` | Scripts para ver órbitas en la interfaz gráfica de GMAT, y `interfaz/`: la interfaz 3D web con la presentación guiada y las misiones editables (lee la misión `trayectoria`) | `LEEME.md`, `interfaz/LEEME.md` |
| `docs/` | Memoria, guía de organización, fundamento teórico, mapa del código y registro de cambios | `memoria.pdf` |
| `pruebas/` | pytest sin GMAT, prueba de humo, prueba de referencia y prueba de integradores con GMAT | — |
| `resultados/` | `<estudio>/<caso>/` (script, consola, informes), `resumen.csv`, `figuras/` | — |

## Qué hace falta instalado

1. **GMAT R2026a** de 64 bits (el de la web de NASA).
2. **Python 3.10 o superior**: `pip install -r requirements.txt` (numpy, matplotlib, pandas, pytest, mcp).
3. Solo para compilar: **Visual Studio Build Tools 2022 o 2026** con «Desarrollo para el escritorio con C++».

## Puesta en marcha (una vez por ordenador)

1. Descomprime la carpeta donde quieras.
2. Crea `trabajoAM2\configuracion.local.json` con **tu** carpeta `bin` de GMAT (es el único ajuste por ordenador; no se comparte):
   ```json
   { "gmat_bin": "C:/GMAT/gmat-win-R2026a/bin" }
   ```
3. Compila: doble clic en `plugin\compilar.bat`. Debe terminar en `Listo: plugin\bin\libGBS.dll`.
4. Comprueba, desde una terminal en `trabajoAM2`, en este orden:

| Orden | Debe decir |
|---|---|
| `python -m pytest pruebas` | todas correctas (sin GMAT) |
| `python pruebas\referencia\comparar_referencia.py` | `IDENTICA` (el GBS da la trayectoria de siempre, cifra a cifra) |
| `python pruebas\probar_integradores.py` | `TODO BIEN` (todos los integradores, con sus contadores) |
| `python pruebas\comparar_cpp_python.py` | los mismos pasos en C++ y en el prototipo de Python |
| `python pruebas\prueba_humo.py` | `PRUEBA DE HUMO CORRECTA` |

## Estudios

Todos se lanzan desde `trabajoAM2`. Un caso ya hecho (mismo caso y misma DLL) no se repite: se relee. `--forzar` lo repite; `--paralelo N` lanza N GMAT a la vez; `--dias D` cambia la duración.

| Estudio | Qué muestra | Orden |
|---|---|---|
| E1 Kepler | Error real en dos cuerpos (LEO, Molniya, SJ31) | `python integradores\estudios\e1_kepler.py` |
| E2 Orden | El GBS de la DLL alcanza el orden 2k+2 | `python integradores\estudios\e2_orden.py` |
| E3 Trabajo-precisión | Error real frente a evaluaciones de F, 5 integradores, 3 modelos (mide tiempos) | `python integradores\estudios\e3_trabajo_precision.py` |
| E4 Inclinación crítica | Con J2, el perigeo se congela en 63,4349° | `python datos_orbitas\estudios\e4_inclinacion_critica.py` |
| E5 Sol y Luna | El perigeo sube o baja en años según el RAAN | `python datos_orbitas\estudios\e5_lunisolar.py` |
| E6 SJ31 | El apogeo de SJ31 deriva ~8° por vuelta sobre el suelo | `python datos_orbitas\estudios\e6_barrido_sj31.py` |
| E7 Historia del paso | El paso se encoge en el perigeo | `python integradores\estudios\e7_historia_paso.py` |
| Serie/paralelo medido | El mismo lote con 1, 2 y 4 procesos de GMAT | `python integradores\estudios\serie_paralelo_procesos.py` |
| Serie/paralelo estimado | Cuánto ganaría el GBS con las filas en paralelo dentro de GMAT | `python integradores\estudios\serie_paralelo_gmat.py` |
| Equivalencia (fase 4) | La batería antigua de 100 casos, sobre el paquete nuevo | `python integradores\estudios\comparativa_completa.py` y luego `python pruebas\equivalencia_comparativa.py` |

Resultados en `resultados\<estudio>\resumen.csv` y `resultados\<estudio>\figuras\`.

## Usar el GBS en un script de GMAT propio

```
Create Propagator Prop;
Prop.Type = GBS;          % tiene que ir antes que el resto de campos
Prop.FM = FM;
Prop.InitialStepSize = 60;
Prop.Accuracy = 1e-11;
Prop.MaxStep = 2700;      % con gravedad 20x20 y mucha precision, mejor 300
```

Para verlo en la interfaz gráfica: `python gui\abrir_gui.py <script>`. Para ejecutarlo sin ventanas, con la herramienta `ejecutar_script` del MCP.

## Cambiar o añadir un integrador

1. Edita (o crea) su clase en `plugin\src\integradores\`. Cada función del GBS tiene su equivalente en `integradores\prototipo_python\gbs.py`.
2. Si es nuevo: regístralo en `plugin\src\factoria\GBSFactory.cpp` (en `CreatePropagator` y en los dos `creatables`), en `plugin\CMakeLists.txt` (`PLUGIN_SRCS`) y en `INTEGRADORES` de `conexion_gmat\gbs_gmat\catalogo.py`.
3. `plugin\compilar.bat` y repite `comparar_referencia.py` y `probar_integradores.py`.

## Problemas típicos

| Síntoma | Solución |
|---|---|
| `No existe ...GmatConsole.exe` | Corrige `gmat_bin` en `configuracion.local.json`: la carpeta `bin`, la que contiene `GmatConsole.exe` |
| `El GMAT de ... esta compilado el ...` | Tu GMAT no es la versión que declara `configuracion.json` (R2026a, 26 de marzo de 2026) |
| `No encuentro las Build Tools` | Instálalas con «Desarrollo para el escritorio con C++» |
| GMAT dice que no conoce el tipo `GBS` (o `RK4`) | La DLL no se ha cargado o no está recompilada: lanza los casos con el paquete (o `abrir_gui.py`), no con GMAT a secas, y recompila tras cambiar el C++ |
| La GUI de GMAT sale sin la Tierra de fondo | Lánzala con `gui\abrir_gui.py`, que arranca GMAT desde `bin` |
| El MCP no ve un parámetro nuevo | Sal de Claude Code y abre una conversación nueva (`claude`, no `claude -c`) |
| Los tiempos salen 3 o 4 veces más altos | El ordenador estaba ocupado; los estudios que miden tiempo usan un proceso cada vez |
| `Library "...libMatlabInterface" did not open` | Normal si no tienes MATLAB; no afecta |
