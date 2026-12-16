# GBS en serie y en paralelo dentro de GMAT

Generado por `serie_paralelo_gmat.py`: 10 días de ida y vuelta, mismos casos que la comparativa.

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
