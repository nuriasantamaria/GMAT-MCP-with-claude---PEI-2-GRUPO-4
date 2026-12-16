# Visualización en la interfaz gráfica de GMAT

Las gráficas de GMAT (`OrbitView`, `GroundTrackPlot`, `XYPlot`) solo existen en `GMAT.exe`. Los estudios usan `GmatConsole` y dibujan con matplotlib; estos scripts son **solo para ver** las órbitas (y para la presentación).

```
python gui\abrir_gui.py gui\traza_molniya.script
```

`abrir_gui.py` crea un fichero de arranque con nuestra DLL (`plugin/bin/libGBS.dll`), manda las salidas a `gui/salida/<script>/` y lanza GMAT **desde su carpeta `bin`** (si no, falta la textura de la Tierra). Con `--sin-ejecutar` solo carga el script y se ejecuta con el botón Run.

| Script | Qué enseña |
|---|---|
| `gbs_en_gmat.script` | **Para la presentación.** Molniya de Madrid, modelo completo, 2 días con GBS (amarillo), PrinceDormand78 (verde) y Euler de paso fijo (rojo). GBS y PD78 dan la misma órbita y Euler se va; al final GMAT escribe en la ventana de mensajes la distancia entre ellos y los contadores de cada integrador |
| `traza_molniya.script` | Molniya con J2, 2 días: traza sobre el suelo con Madrid y vista 3D |
| `ver_molniya_gbs.script` | Molniya (a = 26 600 km, AOP = 270°), dos cuerpos, 2 días, vista 3D y traza |
| `ver_eliptica_e067_gbs.script` | Elíptica ecuatorial e = 0,67 |
| `ver_geo_gbs.script` | GEO, 1 día |
| `traza_madrid_leo.script` | (fase anterior) LEO a 550 km e i = 50°, traza con Madrid |
| `hohmann_leo.script` | (fase anterior) Hohmann 200 → 550 km con el targeter de GMAT y el GBS |

## Interfaz 3D propia (`interfaz/`)

Página web (three.js) que dibuja los casos con la misión `trayectoria`: Tierra 3D, órbita, traza, vista desde el satélite y panel. Desde `trabajoAM2`: `python -m http.server 8000` y abre <http://localhost:8000/gui/interfaz/>. Detalles en `interfaz/LEEME.md`.

Con pasos grandes la traza sale en zigzag: GMAT solo dibuja los puntos donde para el integrador. Por eso estos scripts limitan `MaxStep` (solo para dibujar).
