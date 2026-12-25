# D1 | Techo teórico por lectura de pesos Q4_0

Referencia aportada (registro sin verificar) — i7-6500U, copia de 128 MiB, 21 pruebas, BW_med = 7.096 GB/s. Fuente indicada en docs/cycle-0/local-evidence-2026-12-23/memcpy_baseline.log.

Se supone un token por pasada, una lectura completa de P pesos desde memoria y el mismo ancho de banda útil que en la copia. GB = 10⁹ bytes.

Tráfico W = P × 0.5625 bytes/peso. Techo = (7.096 × 10⁹ bytes/s) / (W bytes/token).

| P (miles de millones) | Bytes por pasada | Techo (tok/s) |
|---:|---:|---:|
| 1 | 562500000 | 12.615111 |
| 3 | 1687500000 | 4.205037 |
| 7 | 3937500000 | 1.802159 |
| 8 | 4500000000 | 1.576889 |

Cota condicional, sin medición de inferencia. Se omiten el tráfico de caché KV y activaciones, la descuantización y los límites de cómputo o latencia cuando el ancho de banda no domina. La copia y la lectura de pesos pueden alcanzar tasas distintas.
