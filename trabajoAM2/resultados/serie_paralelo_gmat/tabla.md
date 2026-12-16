# GBS en serie y en paralelo dentro de GMAT (estimado)

Generado por `estudios/serie_paralelo_gmat.py`: 10 días de ida y vuelta.

| Órbita | Modelo | Tolerancia | Tiempo del integrador [s] | Evaluaciones de F | Fracción en F | Acel. ideal | Acel. Amdahl | Desperdicio |
|---|---|---|---|---|---|---|---|---|
| LEO | dos_cuerpos | 1e-09 | 0.103 | 115522 | 84.9% | 3.70x | 2.63x | 27% |
| LEO | dos_cuerpos | 1e-11 | 0.153 | 167666 | 89.7% | 3.70x | 2.90x | 27% |
| LEO | dos_cuerpos | 1e-13 | 0.226 | 245723 | 89.6% | 3.70x | 2.89x | 27% |
| LEO | completo | 1e-09 | 1.466 | 138888 | 98.9% | 3.80x | 3.69x | 24% |
| LEO | completo | 1e-11 | 2.161 | 217244 | 99.0% | 4.25x | 4.11x | 11% |
| LEO | completo | 1e-13 | 3.223 | 341059 | 98.8% | 3.71x | 3.59x | 27% |
| Molniya | dos_cuerpos | 1e-09 | 0.041 | 49662 | 89.0% | 3.21x | 2.58x | 45% |
| Molniya | dos_cuerpos | 1e-11 | 0.059 | 62107 | 85.9% | 3.37x | 2.53x | 40% |
| Molniya | dos_cuerpos | 1e-13 | 0.068 | 78953 | 89.3% | 3.83x | 2.94x | 23% |
| Molniya | completo | 1e-09 | 0.560 | 49014 | 99.1% | 3.17x | 3.11x | 44% |
| Molniya | completo | 1e-11 | 0.641 | 61319 | 99.0% | 3.30x | 3.23x | 42% |
| Molniya | completo | 1e-13 | 0.769 | 80522 | 98.9% | 3.57x | 3.48x | 32% |
