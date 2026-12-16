# Interfaz de la demo

`index.html` es la interfaz de la presentación: cuatro vistas, una por conclusión, y una caja para pedir misiones en lenguaje natural.

1. **El GBS en la Molniya:** GBS y PrinceDormand78 sobre la Molniya de Madrid (modelo completo, 2 días), con los pasos de cada uno.
2. **Frente a GMAT:** E8 (`resultados/e8_comparativa/comparativa.json`): error frente a evaluaciones y la tabla a igual error (1 m).
3. **En paralelo:** el lote de 8 Molniyas con 1 y 4 procesos (`resultados/serie_paralelo_procesos/reparto.json`). Se puede relanzar desde la vista.
4. **Madrid:** la órbita de la aplicación en SAT VIEW, con el semieje del targeter, las horas de servicio y la diferencia de ventanas.
5. **Misiones:** «¿Por qué una Molniya?» y «Cobertura del Ártico» (Molniya de Madrid), y las propuestas 001 POLAR WATCH, 002 EAGLE EYE, 003 GHOST ORBIT y 004 BLACK SHADOW (las mismas de la tabla de abajo). Si falta algún caso, *Calcular en GMAT* lo lanza.

Se abre con el servidor propio, que además lanza GMAT desde los botones:

```
python gui\interfaz\servir.py
```

y en el navegador `http://localhost:8000/gui/interfaz/`. Las órdenes solo aceptan casos del catálogo de `gbs_gmat`. La petición en lenguaje natural llama a Claude Code (`claude -p`) con solo las herramientas `propagar` y `catalogo` del MCP: sin terminal ni edición de ficheros. Cada petición queda registrada en `resultados/demo_pedidos/`.

La interfaz completa anterior (misiones 001–004, editor, diseñador y simulaciones) sigue en `completa.html`. Lo que sigue describe esa interfaz completa.

---

# 007 Orbital Intelligence: interfaz 3D de GMAT-GBS

Página web que enseña en 3D lo que **GMAT ya ha calculado** con nuestro GBS. No integra nada ni inventa trayectorias: lee los ReportFile de `resultados/` y los dibuja. Es HTML, CSS y JavaScript con three.js en local (`vendor/`), sin compilar y sin internet.

## Abrirla

Desde `trabajoAM2`:

```
python -m http.server 8000
```

y en Chrome o Edge: <http://localhost:8000/gui/interfaz/>. El servidor tiene que lanzarse desde `trabajoAM2` para que la página llegue a `resultados/`; abrir `index.html` con doble clic no funciona, porque el navegador no deja leer ficheros locales.

## De dónde salen los datos

La misión **`trayectoria`** (`conexion_gmat/gbs_gmat/plantillas/misiones/trayectoria.tpl`) escribe una fila por paso del integrador, como `por_paso`, así que no cambia la integración. Cada fila lleva:

| Columnas | Para qué |
|---|---|
| `Sat.UTCModJulian`, `Sat.ElapsedSecs` | Tiempo (época del caso en `caso.json`; MJD = UTCModJulian + 29999,5) |
| `Sat.EarthMJ2000Eq.X…VZ` | Órbita 3D en ejes inerciales (ECI) |
| `Sat.EarthFixed.X…VZ` | Traza terrestre y vista ECEF, ya transformadas por GMAT |
| `Sat.Earth.Latitude/Longitude/Altitude`, `Sat.EarthMJ2000Eq.RA` | Panel; θ = RA − longitud gira la Tierra en la vista ECI |
| `Sun.EarthMJ2000Eq.X/Y/Z` | Terminador día/noche |

Un caso nuevo se lanza como siempre, con la herramienta `propagar` del MCP y `mision='trayectoria'`:

```
propagar(orbita='Molniya', modelo='J2', mision='trayectoria', dias=2)
```

El **Diseñador orbital** escribe esa orden, y su versión para PowerShell, para la órbita que hayas configurado. En cuanto aparece la carpeta en `resultados/mcp/`, la interfaz la detecta: la misión pasa por *preparada → ejecutándose* (con el progreso real del fichero que GMAT va escribiendo) *→ completada* y se carga sola.

## Rigor: qué es dato de GMAT y qué no

- **Nodos:** los puntos blancos de la órbita son las filas de GMAT (un paso del GBS cada uno).
- **Curva entre nodos:** Hermite cúbico con la posición y la velocidad de GMAT; pasa exactamente por los nodos. Su error frente a GMAT con paso de 60 s es de **29 km (J2) y 39 km (dos cuerpos) como mucho**, justo antes del perigeo. Resultados lo mide solo si existe un caso igual con paso máximo ≤ 120 s. Para una curva más fiel, lanza el caso con `paso_max_s` menor.
- **Traza terrestre:** sale de `EarthFixed`, de GMAT; la interfaz no hace ninguna transformación de coordenadas. En el globo no hay corte en el meridiano de 180°.
- **Tierra en la vista ECI:** girada θ = RA − longitud, tomado de GMAT. Desprecia precesión, nutación y movimiento del polo: 1,7 km de diferencia en la Molniya (Resultados lo mide en cada caso).
- **Perigeo y apogeo:** son los cambios de signo de r·v sobre la curva de GMAT, no una elipse teórica. Con J2 el radio del apogeo es ~264 km mayor que a(1+e), porque los elementos iniciales son osculadores. GMAT da lo mismo en sus filas, y en dos cuerpos sale exactamente a(1+e) − R.
- **Elevación de Madrid en SAT VIEW:** es geométrica, con Tierra esférica. La visibilidad oficial es la del ContactLocator de GMAT (`datos_orbitas/aplicacion/`).
- **Estrellas de fondo:** decorativas.

## Menú (en el orden de la presentación)

1. **Presentación**: el argumento en 5 pasos, cada uno con su vista 3D y sus datos de GMAT:
   1. La Molniya es muy excéntrica (perigeo y apogeo de GMAT, velocidad × (1+e)/(1−e), tiempo en la mitad lejana).
   2. Buen punto de partida para el GBS: el paso de cada nodo frente al tiempo (corto en el perigeo, largo en el apogeo), evaluaciones y orden efectivo.
   3. Resultados claros: órdenes medidos de E2, error frente a Kepler de E1, C++ = Python.
   4. **GBS frente a Runge-Kutta del mismo orden**: GBS adaptativo, GBS con fila fija k = 3 (orden 8), PrinceDormand78 (orden 8, estimador 7) y RungeKutta89 (orden 9, estimador 8), a 5 tolerancias. Coste en evaluaciones de F, error final frente a PD78 a 1e−13 (paso máximo 60 s) y el orden de cada uno. Modelo y duración se cambian ahí mismo; si faltan casos, da las órdenes.
   5. Curiosidad: las Molniya como órbitas de misiones espía → las propuestas 001–004.
2. **Integradores**: los estudios de `resultados/<estudio>/` (figuras, `resumen.csv` filtrable, `tabla.md`).
3. **Misiones**: punto de partida (Molniya clásica, Madrid), propuestas inspiradas en misiones espía (001–004) y copias propias. **Todas se editan** con *Editar*.
4. **Resultados**: el análisis de la misión cargada (gráfica con clic para ir a ese instante), contadores de GMAT, extremos y coherencia de la visualización.
5. **Diseñador orbital**: un caso suelto, por elementos o por altitudes.
6. **Simulaciones**: todos los casos `trayectoria` (con filtro), *Ver* y *Comparar*.

## Editar misiones

*Editar* abre un formulario con todo lo que define la misión:

- título y objetivo;
- simulación común a sus órbitas: modelo de fuerzas, integrador, tolerancia, días y paso máximo;
- cada órbita (hasta 4): nombre, órbita base del catálogo y elementos, o altitudes de perigeo y apogeo (se ven a la vez a, e, hp, ha, el periodo y el tipo); *Añadir órbita* y *×* para quitar;
- el análisis y sus parámetros: estación (nombre, latitud, longitud, elevación mínima), región (caja lat/lon y malla), casquete polar (latitud umbral y borde), distancia entre dos satélites o paso del integrador.

*Guardar y visualizar* comprueba la entrada, guarda en el navegador (`localStorage`, nunca en el proyecto) y carga la misión; si falta algún caso de GMAT, enseña las órdenes de `propagar` y la carga sola al terminar. *Restaurar original* deshace la edición; *Duplicar como propia* crea una misión nueva a partir de otra.

## Vistas

- **ORBIT 3D:** órbita (azul), pasos del integrador (puntos blancos), traza (cian discontinua), marca cada hora (más densas cerca del apogeo), P y A, satélite con su velocidad, órbitas superpuestas (discontinuas, de colores).
- **ECI / ECEF:** ejes inerciales (la Tierra gira) o fijos a la Tierra (la órbita deja de ser una elipse).
- **SAT VIEW:** cámara en la posición del satélite, mirando al nadir, con la huella de visibilidad (elevación ≥ 10°).

| Misión | Casos de GMAT | Análisis |
|---|---|---|
| Molniya clásica | Molniya del catálogo, J2, 2 d | Paso del integrador, extremos, orden |
| Observación regional · Madrid | Semieje del targeter (aplicación), RAAN 270°, modelo completo, 3 d | Elevación desde Madrid y ventanas |
| 001 POLAR WATCH (Molniya) | Molniya clásica, J2, 5 d | Tiempo por encima de 50° N, horas por vuelta, cobertura del casquete ≥ 60° N |
| 002 EAGLE EYE (Oko) | Molniya con RAAN 270°, J2 + Sol + Luna, 4 d | % de Europa (36–60° N, 10° W–30° E) visible y ventanas de cobertura completa |
| 003 GHOST ORBIT (Shijian-21) | Objeto (Molniya) e inspector (a + 0,2 km, ν + 0,01°), J2, 3 d, paso máximo 60 s | Distancia entre ambos por evolución natural, sin maniobras |
| 004 BLACK SHADOW (propia) | Molniya, SJ31, Molniya con ω = 0° y tipo Tundra, todas con RAAN 270°, J2, 2 d | Horas al día, elevación máxima y ventanas desde Madrid |

Los análisis son geométricos sobre los estados de GMAT (Tierra esférica, muestras cada 60 s).

Enlaces directos (también útiles para la presentación):

```
#paso=4                                   (paso de la presentación, 1-5)
#mision=shadow                            (clasica, madrid, polar, eagle, ghost, shadow)
#mision=ghost&editar=ghost                (abre el editor)
#caso=<carpeta>&vista=satelite&marco=ecef&t=0.25&cajon=resultados&comp=<carpeta>
#estudio=e3_trabajo_precision
```

donde `t` es la fracción de la simulación.

## Módulos (`js/`)

Mapa completo de llamadas en `trabajoAM2/MAPA_CODIGO.md`.

| Carpeta | Responsabilidad |
|---|---|
| `app.js` | Orquestador: arranque, carga de casos y misiones, espera, reparto del instante, enlaces |
| `datos/` | `reportfile.js` (lector de ReportFile, la misma regla que `lectura.py`), `fuente.js` (acceso a `resultados/`), `trayectoria.js` (estados e interpolación), `coherencia.js` (comprobaciones), `seguimiento.js` (espera de casos), `tablas.js` (CSV y Markdown) |
| `marcos/` | Ejes de GMAT → escena, huella, geometría sobre la superficie |
| `orbital/` | Elementos ↔ altitudes, periodo, tipo de órbita |
| `misiones/` | `casos.js` (reconocer casos, orden de `propagar`), `predefinidas.js` (modelo único de misión), `almacen.js` (editadas), `editor.js`, `analisis.js`, `disenador.js` |
| `integradores/` | `ordenes.js` (orden de cada integrador), `mismo_orden.js` (comparación GBS / RK) |
| `presentacion/` | `guion.js` (los 5 pasos) y `presentacion.js` (navegación) |
| `vista3d/` | Escena, Tierra, órbita, vista del satélite |
| `traza/` | Traza terrestre |
| `ui/` | Menú, cajones, panel derecho, barra de tiempo, gráficas SVG (`grafica.js`) y formato de números (`formato.js`) |
| `estudios/` | Vista Integradores (`vista_estudios.js`) y presentación de cada estudio (`descripciones.js`) |
