# Auditoría del ciclo 0 · 23 de diciembre de 2026

**Veredicto.** La investigación sirve para descartar una decisión de presupuesto en simulación y acotar un fallo de prueba. No demuestra una aceleración, la causa del fallo original ni una mejora de calidad en uso real.

Revisión a9bd6ea7a42b3d729c1cdbbc812f9a142f7433de. Se cotejaron documentos, código y registros y se recalcularon estadísticas sin ejecutar el motor. Las referencias cortas identifican el contenido exacto de cada archivo en esa revisión. Los registros locales están en docs/cycle-0/local-evidence-2026-12-23/. La carpeta solicitada docs/cycle-0/metrics/ no figura en la revisión.

## Qué resiste la revisión

- **D1, copia.** Registro a0850440, líneas 1–25. Al dividir 134 217 728 bytes por los nanosegundos de cada ensayo, la mediana de 21 copias es 7,096 GB/s en un i7-6500U con un hilo. El intervalo observado de 0,991 a 8,819 muestra mucha variación. Se cuentan bytes útiles de copia. El tráfico físico y el rendimiento de decodificación siguen sin medirse.
- **D1, control numérico.** Código 2715c410, líneas 9–31, y registro 33a997aa, líneas 16–37. Con la estructura inicializada, 20 procesos repitieron los mismos datos y dieron 12 salidas finitas por proceso. Diferencia máxima de 0,0211635 frente al cálculo escalar y cero entre las dos rutas vectorizadas. El control apuntó deliberadamente a bloques válidos llenos de ceros. La primera salida vectorizada fue cero frente a 2,924885 de referencia. Ambas ramas inicializan la estructura. El control no observó un puntero indeterminado, pese a la afirmación de docs/library/findings.md, línea 8.
- **D2, descarte sintético.** En s3_worstcase_p95gate_seed42-123-999_worstcase_summary.csv (0d7abc6c, líneas 2–127), conté 30 de 126 configuraciones con pérdida máxima de exactitud ≤0,005 entre tres semillas. Ninguna cumple además p95 relativo ≤1,20. Entre esas 30, el peor p95 relativo por configuración va de 1,723 a 1,764. Es un percentil de tokens. No se cronometró la espera del usuario.

## Qué podría inducir a error

- README.md, línea 34, multiplica mal. A 0,5625 bytes por peso, mil millones de pesos ocupan 0,5625 GB por lectura, no 4,5 GB. Usar esa cifra inflaría ocho veces el tiempo teórico de lectura. El tráfico adicional requiere medición.
- El parche 2e1a7898, líneas 12–23, cambia tests/integration/test_q4_0_bench.c. La recompilación parcial de docs/library/repro.md, sección 3, corresponde a tests/unit/ops/test_kernels.c. La sonda llama directamente a funciones vectorizadas. Dar por corregido el sistema confundiría tres pruebas distintas. El intento de generación 65138936 terminó sin resultados y el umbral 0,04 quedó inconcluso en 7e7157fc.
- La sección 1 de docs/library/repro.md atribuye la copia a otra rutina que la registrada en a0850440, línea 3. Varias rutas de docs/library/evidence.md no existen en esta revisión. Para reproducir, usar el registro y el código archivados.
- Elegir el mejor promedio después de explorar 126 variantes favorece la confirmación. Reutilizar esas semillas para validar la ganadora sesga la estimación. Tampoco se puede extrapolar del i7 al i5 objetivo.

## Valor práctico y tres pruebas prioritarias

D1 orienta dónde invertir esfuerzo si la multiplicación domina la generación. Si domina otra etapa, acelerar ese cálculo apenas cambiará la espera. D2 puede ahorrar trabajo en consultas fáciles, pero una verificación lenta puede perjudicar precisamente a quienes más esperan. Los siguientes criterios son propuestas para fijar antes de medir.

1. **Repetir el banco de integración original.** Compilar la misma revisión con y sin el único cambio 2e1a7898. Mantener entradas, opciones y despacho, registrar la ruta efectiva y ejecutar 20 pares. Aceptar la corrección para ese caso si se reproduce el fallo previo y las 20 ejecuciones corregidas tienen 12 valores finitos, error frente a referencia ≤0,08 y diferencia entre rutas vectorizadas ≤0,0001. Rechazar ante cualquier fallo corregido. Sin fallo previo o sin ruta confirmada, dejar abierta la causalidad.
2. **Medir D1 en el i5-9400F.** Con modelo, contexto e hilos fijos, medir tiempo por etapa y tokens/s en 20 pares alternados de referencia y variante con resultados equivalentes. Aceptar prioridad de optimización si la etapa ocupa más del 50 % de la decodificación y el intervalo de confianza del 95 % de la mejora total queda por encima de cero. Descartar prioridad si la etapa es minoritaria o la mejora es nula o negativa de forma concluyente. Un intervalo que cruza cero deja la mejora abierta. Atribuirla a memoria exige medir tráfico y saturación.
3. **Contrastar D2 con consultas reales reservadas.** Congelar la política antes de evaluar los mismos casos contra S1. Registrar aciertos, abstenciones, tokens y milisegundos completos, incluida la verificación. Contar abstenciones como casos sin resolver. Aceptar solo con ahorro medio de tokens, pérdida de exactitud ≤0,5 puntos porcentuales y p95 de tiempo ≤1,20 veces S1. Rechazar si incumple algún límite y dejar inconcluso si la incertidumbre estadística impide decidir.
