# Servidor MCP: controlar GMAT desde un asistente

`servidor_gmat.py` es un servidor [MCP (Model Context Protocol)](https://modelcontextprotocol.io). Con él, un asistente como Claude Code o Claude Desktop puede manejar GMAT con nuestro plugin:

- lanzar propagaciones con cualquier órbita, modelo de fuerzas, integrador, tolerancia y paso máximo;
- recompilar la DLL;
- leer los resultados de los casos y de los estudios.

Por dentro usa el paquete `gbs_gmat`, igual que los estudios: mismo catálogo, mismas plantillas, una carpeta por caso y la misma lectura. **Todos los números que devuelve salen de GMAT** (ReportFile y consola); el servidor no calcula nada de mecánica orbital.

## Qué herramientas ofrece

| Herramienta | Qué hace |
|---|---|
| `estado` | Comprueba GMAT (carpeta y versión, según `configuracion.json` y `configuracion.local.json`), la DLL `plugin/bin/libGBS.dll` y los integradores que registra |
| `catalogo` | Órbitas (con sus elementos), modelos de fuerzas, integradores (con sus valores por defecto) y misiones |
| `propagar` | Un caso: órbita del catálogo, opcionalmente con elementos cambiados (`sma_km`, `ecc`, `inc_deg`, `raan_deg`, `aop_deg`, `ta_deg`); modelo (`dos_cuerpos`, `J2`, `J2_sol_luna`, `completo`); integrador; tolerancia; `paso_max_s`; misión (`ida_vuelta`, `kepler`, `por_vuelta`, `por_apogeo`, `por_paso`, `trayectoria` para la interfaz 3D) y días. Devuelve el estado, los contadores de la DLL (evaluaciones de F, intentos, rechazos, tiempos), la primera y la última fila de cada ReportFile y, con el GBS, la estimación de serie/paralelo. Los ficheros quedan en `resultados/mcp/<caso>/` |
| `ejecutar_script` | Ejecuta cualquier `.script` de `trabajoAM2` con la DLL cargada; salidas en `resultados/scripts/<script>/` |
| `leer_fichero` | Lee un fichero de texto de `trabajoAM2` (informes, logs, CSV, código) |
| `compilar_plugin` | Ejecuta `plugin/compilar.bat`. Hace falta después de tocar el C++ |
| `resultados_estudio` | Filas de `resultados/<estudio>/resumen.csv`, filtradas; sin argumentos, lista los estudios con resultados |

Por seguridad, solo lee y ejecuta dentro de `trabajoAM2`.

Un caso ya hecho (mismo caso y misma DLL) no se vuelve a lanzar: se relee. `propagar(..., repetir=True)` lo fuerza.

## Puesta en marcha

1. `pip install -r requirements.txt`. Instala `mcp` (la versión 2.3 o posterior del SDK oficial).
2. GMAT configurado como en el `LEEME.md` general (`configuracion.local.json`).

**Claude Code:** el fichero `.mcp.json` de la carpeta raíz (`PEI2_GBS_grupo4`) ya registra el servidor con el nombre `gmat`. **Abre Claude Code en `PEI2_GBS_grupo4`**, no en `trabajoAM2`: la ruta de `.mcp.json` es relativa a esa carpeta. La primera vez pide permiso para usarlo; con `/mcp` se ve si está conectado y, en *View tools*, los parámetros de cada herramienta.

**Después de cambiar `servidor_gmat.py`:** sal de Claude Code (`/exit`) y ábrelo con una conversación **nueva** (`claude`, no `claude -c`). Una conversación retomada puede seguir usando la definición antigua de las herramientas.

**Claude Desktop u otro cliente:** añade a su configuración (en Claude Desktop, `claude_desktop_config.json`), con la ruta de tu copia:

```json
{
  "mcpServers": {
    "gmat": {
      "command": "python",
      "args": ["C:\\ruta\\a\\PEI2_GBS_grupo4\\trabajoAM2\\servidor_mcp\\servidor_gmat.py"]
    }
  }
}
```

## Ejemplos de lo que se le puede pedir

- «Propaga la Molniya 30 días con J2 y la misión `por_vuelta`, a 62° y a 63,4349° de inclinación, y compara cómo se mueve el perigeo.»
- «Compara GBS y PrinceDormand78Contado en la Molniya con el modelo completo a 1e-12: evaluaciones de F y error.»
- «Repite el GBS con el modelo completo y `paso_max_s=300`.»
- «He cambiado `GBS.cpp`: compílalo y ejecuta `pruebas/referencia/prueba_gbs_ref.script`.»
- «¿Qué estudios tienen resultados? Enséñame E4.»

## Ojo con el error de ida y vuelta

La misión `ida_vuelta` da `err_r_km`: lo que no coincide al volver a la época inicial. Si los pasos de ida y de vuelta son casi iguales (por ejemplo, cuando manda el paso máximo), parte del error se deshace al volver y `err_r_km` sale **menor que el error real**. En dos cuerpos usa `err_kepler_r_km` (en `ida`), que es el error real. Con otros modelos, compara la posición final de la ida (`Sat.EarthMJ2000Eq.X/Y/Z` en `ida`) con una propagación más precisa (es lo que hace el estudio E3).

## Notas

- Las herramientas tardan lo que tarde GMAT: segundos en dos cuerpos y más con el modelo completo y tolerancias finas. `compilar_plugin` tarda uno o dos minutos.
- Los clientes MCP arrancan el servidor con un entorno de Windows reducido. `compilar_plugin` añade las variables que necesitan `compilar.bat` y las Build Tools.
- Las pruebas `pruebas/test_estudio_y_mcp_sin_gmat.py` comprueban `propagar` sin GMAT (con salidas reales copiadas).
