# D1 · Auditoría del 25 de diciembre de 2026

**D1 sigue abierto. Defecto confirmado en la prueba de integración.** Inicializar xv a cero permitió completar la parte 1 en la compilación local del i7-6500U. La corrección se probó en una copia temporal. La fuente de RELIC quedó intacta.

Repositorio relic-investigations, revisión f71c554202bcd1f2feda27dc6b32fc8a880b59d9. Auditoría documental con comprobación de integridad, sin nueva ejecución de binarios. Los registros citados están en docs/cycle-0/local-evidence-2026-12-23/.

## Evidencia

- Integración. q4_bench_repro.txt, líneas 1–13. El original terminó con 0xC0000005 sin emitir salida. El registro atribuye el fallo al puntero q8_blocks indeterminado de xv. Con el único cambio `RelicQuantizedVec xv = {0};`, la diferencia AVX2 frente a lote fue inferior a 0,0001 y se cumplió la tolerancia escalar. Faltaba el modelo 3B. La parte 2 quedó sin ejecutar y el proceso terminó con código 1.
- Prueba unitaria. test_kernels_rebuilt.meta.txt, líneas 1–9. Se recompiló solo la prueba, reutilizando objetos existentes. Salida 0. Verifiqué ambos SHA-256 de los registros test_kernels_rebuilt.log y test_kernels_rebuilt_run2.log. Ambos indican paridad Q4 en la línea 4. El piloto `ref=2.924886 avx=-0.000000` no se reprodujo. Su causa sigue abierta.
- docs/library/repro.md, líneas 45–47, y findings.md, línea 9, conservan un estado anterior. Los registros posteriores y progress-log.md, líneas 36–46, documentan la recompilación y distinguen ambas pruebas.

## Riesgos de sobreafirmación

Un puntero indeterminado puede producir resultados distintos. El cero del control aislado (repro.md, líneas 23–36) y la caída de integración no identifican por sí solos la causa del piloto. La paridad tampoco mide velocidad. Los 7,096 GB/s corresponden a copia de memoria (findings.md, líneas 7–10). Faltan mediciones Q4/TL2 y rendimiento completo en el i5-9400F.

## Tres pasos mínimos propuestos

1. Repetir el piloto con revisión, datos, semilla, objetos y opciones originales. PASS si reaparece la discrepancia y desaparece al variar únicamente la inicialización implicada, dentro de la tolerancia original. FAIL de atribución si falta el control, no se reproduce o persiste.
2. Incorporar el cambio en una rama de RELIC, reconstruir desde cero y ejecutar con el modelo 3B identificado por su hash. PASS si ambas partes superan sus comprobaciones y la salida es 0. FAIL si hay caída, omisión o discrepancia.
3. Comparar referencia y candidata en el i5-9400F con igual modelo, entradas e hilos. Medir Q4/TL2 y tokens/s de decodificación en corridas pareadas. PASS de mejora si se conserva la paridad y el intervalo de confianza del 95 % de la ganancia en tokens/s queda por encima de cero. FAIL de validación en otro caso, incluidos datos insuficientes.
