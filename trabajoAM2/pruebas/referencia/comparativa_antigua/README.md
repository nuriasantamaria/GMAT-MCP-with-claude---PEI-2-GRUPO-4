> **Copia de la comparativa antigua** (carpeta `comparativa/`, anterior a la reestructuración del 15 de diciembre de 2026). Se conserva porque `pruebas/equivalencia_comparativa.py` compara con `resultados.csv` (fase 4). Las rutas y órdenes de este texto son las de entonces. **Ojo:** el error de esta batería es el de ida y vuelta, que puede infravalorar el error real de forma distinta según el integrador (fundamento teórico, nota de la sección 8.2).

# Comparativa de integradores dentro de GMAT

Nuestro GBS (plugin `libGBS.dll`) frente a los integradores de GMAT R2025a.

## Cómo se ha hecho

| Qué | Valor |
|---|---|
| Órbitas | LEO circular de 7000 km, i = 51,6° · Molniya de a = 26 600 km, e = 0,74, i = 63,4° |
| Modelos de fuerzas | Dos cuerpos (Tierra puntual) · Completo: gravedad JGM-3 20×20 + Sol + Luna |
| Integradores | GBS (nuestro), BulirschStoer (GMAT), BulirschStoerCorregido (GMAT con el desfase arreglado), RungeKutta89, PrinceDormand78 |
| Tolerancias (`Accuracy`) | 1e-9, 1e-10, 1e-11, 1e-12, 1e-13 |
| Resto del propagador | `InitialStepSize` 60 s, `MinStep` 0,001 s, `MaxStep` 2700 s, `ErrorControl` RSSStep |
| Error | Ida y vuelta (método de NASA): 10 días hacia delante y vuelta a la época inicial. En dos cuerpos, además, frente a la solución exacta de Kepler |
| Coste | `Total Run Time` de GMAT (el mejor de 3 ejecuciones si el caso tarda menos de 5 s) y número de pasos |

Para repetirlo: `python comparativa.py` (unos 30 min, sobre todo por el BulirschStoer de GMAT con el modelo completo) y después `python graficar.py`.

## Resultados

- Gráficas: `resultados/comparativa_error_coste.png` (error frente a tiempo) y `resultados/comparativa_pasos.png` (error frente a pasos).
- Datos de los 100 casos: `resultados/resultados.csv`.
- Resumen a tolerancia 1e-11: `resultados/tabla_1e-11.md`.

Conclusiones:

1. **Dos cuerpos:** el GBS es el más rápido para errores hasta unos 1e-5 km. Para precisiones extremas gana PrinceDormand78.
2. **Modelo completo:** el GBS va a la par con PrinceDormand78, por delante de RungeKutta89 y muy por delante del BulirschStoer de GMAT.
3. **El BulirschStoer de GMAT falla con fuerzas que dependen del tiempo.** En `MidpointMethod` evalúa el subpaso z_i en t + (i−1)h en vez de t + ih. Con el modelo completo (la gravedad 20×20 gira con la Tierra) se dispara: en LEO a 1e-11 da 21 853 pasos y 74 s. La DLL oficial de NASA da lo mismo. Con esa única línea corregida (`BulirschStoerCorregido`) baja a 1812 pasos y 5,4 s. En dos cuerpos las dos versiones dan resultados idénticos, como debe ser.

## Limitación conocida del GBS: pasos largos con la gravedad 20×20

Con el modelo completo y tolerancias muy finas (1e-12, 1e-13), el error de ida y vuelta del GBS se estanca en torno a 1e-4 km (LEO) y 6e-4 km (Molniya), aunque se pida más precisión. PrinceDormand78 sigue bajando hasta 1e-6 km.

Pruebas para acotarlo (LEO, tolerancia 1e-13, 10 días de ida y vuelta):

| Caso | Pasos del GBS | Error del GBS [km] | Error de PD78 [km] |
|---|---|---|---|
| Modelo completo, `MaxStep` 2700 s (el de la batería) | 2704 | 1,4e-4 | 3,6e-6 |
| Modelo completo, `MaxStep` 300 s | 2883 | 2,5e-5 | 3,6e-6 |
| Solo gravedad 20×20 | 2706 | 7,6e-5 | 8,3e-7 |
| Solo Tierra puntual + Sol + Luna | 1950 | 3,1e-5 | 7,1e-6 |

- La causa está en la **gravedad 20×20**: con el Sol y la Luna solos el error es como en dos cuerpos.
- Tiene que ver con los **pasos largos**: limitando el paso a 300 s el error baja casi 6 veces, con solo un 7 % más de pasos.
- **Explicación probable (hipótesis, no demostrada):** el GBS estima el error con la diferencia entre las dos últimas columnas de la tabla de extrapolación. Esa estimación solo es fiable si el paso es lo bastante corto para que la serie en h² ya converja. En LEO los armónicos de grado 20 cambian con un periodo de unos 300 s (periodo orbital / 20). Con pasos de 600 a 2700 s, la fuerza oscila varias veces dentro de un paso, y la estimación sale optimista: el GBS cree que cumple la tolerancia y no la cumple. PrinceDormand78 da pasos más cortos (unos 120 s) y no tiene el problema.
- El BulirschStoerCorregido de GMAT se estanca en el mismo punto (1,4e-4 km en LEO), lo que apunta a que es propio del método de extrapolación con pasos largos y no de nuestra traducción.

**Qué hacer si hace falta más precisión con el modelo completo:** poner `MaxStep` de unos 300 s en el propagador. No se ha cambiado en la batería para comparar todos los integradores con los mismos ajustes.

## GBS en serie y en paralelo

En cada paso del GBS, las filas de la tabla de extrapolación (Gragg con 2, 4, 6… subpasos) son independientes: se podrían calcular a la vez, una por procesador, y solo la extrapolación (barata) las junta.

**En Python (`gbs_python/gbs_paralelo.py`, `serie_paralelo.py`):** se calcula en paralelo de verdad, con procesos.

- La trayectoria es **idéntica bit a bit** a la de la versión en serie: misma extrapolación y mismo control del paso.
- La ganancia depende de lo cara que sea F. Mover una fila a otro proceso cuesta del orden de 0,1 ms. Con dos cuerpos en numpy (unos µs por evaluación) el paralelo es 2 o 3 veces **más lento**. Compensa a partir de unos 50 µs por evaluación, y con 1 ms llega a unos 3x (gráfica `gbs_python/serie_paralelo.png`).

**En GMAT:** la DLL no paraleliza, porque el modelo de fuerzas de GMAT no se puede llamar desde varios hilos (CSPICE, que da el Sol y la Luna, no es seguro con hilos). Lo que hace el GBS de la DLL es contar lo que costaría en paralelo y cronometrar el modelo de fuerzas, y al acabar cada tramo escribe una línea `GBS serie/paralelo: ...` en la consola. `serie_paralelo_gmat.py` recoge esas líneas (10 días de ida y vuelta):

| Órbita | Modelo | Tolerancia | Tiempo del integrador [s] | Evaluaciones de F | Fracción en F | Acel. ideal | Acel. Amdahl | Desperdicio |
|---|---|---|---|---|---|---|---|---|
| LEO | dos cuerpos | 1e-09 | 0.157 | 115522 | 90.6% | 3.70x | 2.96x | 27% |
| LEO | dos cuerpos | 1e-11 | 0.383 | 167666 | 91.9% | 3.70x | 3.04x | 27% |
| LEO | dos cuerpos | 1e-13 | 0.690 | 245723 | 91.9% | 3.70x | 3.04x | 27% |
| LEO | completo | 1e-09 | 3.526 | 138888 | 99.3% | 3.80x | 3.72x | 24% |
| LEO | completo | 1e-11 | 6.767 | 217044 | 99.1% | 4.22x | 4.10x | 12% |
| LEO | completo | 1e-13 | 11.290 | 341278 | 99.2% | 3.70x | 3.62x | 27% |
| Molniya | dos cuerpos | 1e-09 | 0.105 | 49969 | 90.5% | 3.23x | 2.66x | 45% |
| Molniya | dos cuerpos | 1e-11 | 0.118 | 62057 | 91.5% | 3.36x | 2.80x | 40% |
| Molniya | dos cuerpos | 1e-13 | 0.153 | 79372 | 90.0% | 3.85x | 3.00x | 22% |
| Molniya | completo | 1e-09 | 1.740 | 50864 | 99.3% | 3.24x | 3.19x | 43% |
| Molniya | completo | 1e-11 | 1.350 | 63428 | 99.3% | 3.34x | 3.28x | 41% |
| Molniya | completo | 1e-13 | 2.666 | 83270 | 99.2% | 3.60x | 3.53x | 31% |

- **Fracción en F:** con el modelo completo, el 99 % del tiempo del integrador está en el modelo de fuerzas, así que casi todo se podría repartir. Con dos cuerpos baja al 90 %.
- **Aceleración ideal:** ronda 3,2–4,2x. Es el número de evaluaciones en serie dividido entre la fila más larga de cada intento. No es k+1 porque las filas no pesan lo mismo (2, 4, 6… subpasos).
- **Aceleración Amdahl:** es la ideal, contando que la parte que no es F se queda en serie. Es una **cota superior**, porque no incluye el coste de repartir el trabajo entre hilos.
- **Desperdicio:** el paralelo calcula siempre todas las filas hasta kopt+1, aunque el paso se habría aceptado antes. Son entre un 12 % y un 45 % de evaluaciones de más, y más en la Molniya, donde el número de filas cambia más a lo largo de la órbita.

**Sobre los tiempos:** las mediciones de esta sección se hicieron con GMAT R2026a, y ahí el GBS tarda unas 4 veces más que en `resultados.csv` (LEO, modelo completo, 1e-11: 6,0 s frente a 1,5 s, con los mismos 1469 pasos y el mismo error). La DLL original sin contadores da lo mismo (6,2 s), así que la diferencia es de la instalación o del ordenador, no del código. Para comparar tiempos entre sí, todo debe medirse en la misma instalación.
