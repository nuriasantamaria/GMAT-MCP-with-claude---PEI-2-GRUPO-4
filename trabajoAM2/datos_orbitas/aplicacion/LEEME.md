# Aplicación: una Molniya que da servicio a Madrid

Problema práctico de la entrega, resuelto entero en GMAT con nuestro GBS: diseñar una órbita Molniya que dé servicio a Madrid y comprobarla durante un año con el modelo completo (JGM3 20x20 + Sol + Luna).

- **Órbita de partida:** la Molniya del catálogo con RAAN = 270°. E5 muestra que con esa RAAN el perigeo no baja en 2 años; con la época del catálogo, el apogeo europeo cae sobre el Atlántico, al oeste de la Península.
- **Problema:** con el semieje kepleriano (26 561,76 km) el apogeo deriva ~1,4° por vuelta (E6). Por eso el semieje se ajusta con el targeter de GMAT.

Python solo escribe los scripts y lee lo que GMAT escribe. Los scripts se ejecutan con la herramienta `ejecutar_script` del MCP, desde Claude Code.

## Pasos (desde `trabajoAM2`)

1. **Diseño.** `python datos_orbitas\aplicacion\preparar.py` escribe `datos_orbitas\aplicacion\a1_disenar_semieje.script`. Ejecútalo con el MCP (`ejecutar_script`) y lee `resultados\scripts\a1_disenar_semieje\diseno.txt` (`sma_sol` y la deriva final, que debe ser ~0).
   - Estimación previa a partir de E6: si se quita la deriva de −1,42° por vuelta, el periodo baja un 0,78 % y el semieje unos 139 km, hasta **~26 423 km**.
   - El modelo completo (Sol, Luna, armónicos) lo moverá algo.
2. **Un año de servicio.** `python datos_orbitas\aplicacion\preparar.py --sma <sma_sol>` escribe cuatro scripts:
   - `a2_servicio_GBS_1em09`, `a2_servicio_GBS_1em11`, `a2_servicio_PD78_1em09` y `a2_servicio_PD78_1em11`;
   - además, `gui\servicio_madrid.script`.

   Ejecuta los cuatro con el MCP, de uno en uno y sin usar el ordenador (se compara tiempo). Cada uno escribe dos ficheros:
   - `contactos_madrid.txt`: ventanas en que Madrid ve el satélite por encima de 10°, calculadas por el ContactLocator de GMAT;
   - `por_apogeo.txt`: longitud, latitud y altura del perigeo en cada apogeo.
3. **Resumen.** `python datos_orbitas\aplicacion\resumen.py` deja `resultados\aplicacion\tabla.md` y las figuras: horas visibles por día, longitud del apogeo europeo y altura del perigeo. Las diferencias se miden frente a PD78 a 1e-11.
4. **Para la presentación:** `python gui\abrir_gui.py gui\servicio_madrid.script`.

## Qué se quiere ver

- **Servicio:** cuántas horas al día tiene Madrid y si se mantienen durante el año. La traza deriva también por la resonancia de 12 h con los armónicos teserales y por el Sol y la Luna; eso es lo que obliga a mantener la órbita.
- **GBS frente a PD78:** si las ventanas coinciden (diferencia en segundos), y cuánto cuesta cada uno en evaluaciones y en tiempo. El GBS a 1e-9 es la opción "más barata con algo más de error".

## Estado (15 dic 2026, ejecutado en un solo ordenador)

- **Paso 1:** el targeter converge en 5 iteraciones: `sma_sol = 26420.56837876372` km (deriva −2,3e-6°), 141 km por debajo del kepleriano y a 2,4 km de la previsión de E6. Apogeo inicial en −10,46° E, 63,46° N.
- **Paso 2:** los cuatro scripts corren bien y el **ContactLocator funciona con nuestro GBS** (475–476 ventanas en el año).
- **Paso 3:** `resultados\aplicacion\tabla.md`. Madrid tiene entre 10,9 y 17,9 h diarias por encima de 10° (media de 12,7 h). El apogeo europeo deriva de −10,5° a +110° E en el año (la deriva crece con el tiempo): hay que mantener la órbita.
- **GBS frente a PD78:** a 1e-11, ventanas a 1,2 s de PD78 1e-11 en mediana (16 s como mucho). A 1e-9 el GBS se desfasa 77 s en mediana (806 s como mucho, en ventanas rasantes) y hace más evaluaciones que PD78 a 1e-9 (1,10 M frente a 0,78 M), que se queda a 0,3 s en mediana. En este caso el GBS a 1e-9 **no** es más barato que PD78.
