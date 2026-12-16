# E8 · GBS frente a los integradores de GMAT

Molniya de Madrid (a = 26 420,568 km, RAAN 270°), modelo completo, 30 días de ida y vuelta. Error real tras la ida frente a PD78 a 1e-13 con paso máximo de 60 s; incertidumbre de la referencia 5.7e-05 km (errores por debajo de 2e-04 km no se distinguen). Tiempo: mediana de 3 ejecuciones, un caso cada vez.

## A la misma tolerancia (1e-11)

| Integrador | Pasos | Evaluaciones | Evals por intento | Orden medio | Integrador [s] | Error real [km] | Camino crítico (estimado) |
|---|---|---|---|---|---|---|---|
| GBS adaptativo (nuestro) | 2849 | 188509 | 56.5 | 13.2 | 1.81 | 2.0e-02 | 56694 (3.3× menos) |
| GBS con fila fija k = 3 (orden 8) | 12767 | 306408 | 24.0 | 8.0 | 2.77 | 5.0e-05 | 114903 (2.7× menos) |
| PrinceDormand78 (GMAT, orden 8) | 12205 | 167882 | 13.0 | — | 1.45 | 5.2e-05 | — |
| RungeKutta89 (GMAT, orden 9) | 9520 | 174880 | 16.0 | — | 1.69 | 4.7e-04 | — |

La misma tolerancia no da el mismo error en integradores distintos: para comparar coste hay que mirar a igual error. El camino crítico son las evaluaciones que quedarían una detrás de otra si las filas del GBS se calculasen a la vez (lo cuenta la DLL; GMAT no permite hacerlo de verdad). Las etapas de un Runge-Kutta no se pueden repartir así.

## A igual error (interpolado en cada curva; «—» = no llega a ese error)

| Error [km] | GBS adaptativo (nuestro) | GBS con fila fija k = 3 (orden 8) | PrinceDormand78 (GMAT, orden 8) | RungeKutta89 (GMAT, orden 9) |
|---|---|---|---|---|
| 1e-01 | 171 903 ev · 1.64 s (camino crítico 51 695) | — | — | — |
| 1e-02 | 193 342 ev · 1.85 s (camino crítico 57 803) | — | 115 226 ev · 1.04 s | 146 376 ev · 1.55 s |
| 1e-03 | 210 821 ev · 1.99 s (camino crítico 61 763) | 242 021 ev · 2.24 s (camino crítico 90 758) | 129 866 ev · 1.13 s | 168 169 ev · 1.68 s |
