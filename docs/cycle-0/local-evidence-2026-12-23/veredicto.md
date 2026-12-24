# RELIC · Dictamen de Track C · 23 de diciembre de 2026

**Ninguna mejora real demostrada en D1 ni D2/H4.** El resultado reproducible es negativo y limitado a la simulación. Revisé dev-nikolas/relic-investigations en 61bb73b955ac0356db474f5ebbd38dc8232e416a, rutas relativas a docs/cycle-0.

## D2/H4 · 0 de 126
Recalculé los filtros de Track B/make_h4_report.py:64–66 sobre Track B/results_h4/s3_worstcase_p95gate_seed42-123-999_worstcase_summary.csv:2–127. De 66 configuraciones que pasan calibración, 12 pasan p95 y 30 conservan precisión en evaluación. Ninguna cumple ambos requisitos. Entre las 12, la menor caída máxima es 0,75 puntos porcentuales (límite 0,5). Entre las 30, el mejor p95 en el peor caso es 1,723 veces S1 (límite 1,20). El p95 mide tokens, no milisegundos (Track B/s3_cost_aware_sweep.py:45–46,86,178).

Track B/results_h4_real_i7-6500U/RUN_ENV.md:7–8 confirma datos sintéticos. En summary_seed42_v20.csv:2–4, S2 sube el p95 de 270 a 452,25 tokens y S3 baja la precisión de 88,6 % a 76,75 %. Esto no descarta otras políticas.

**Prueba decisiva.** Congelar política antes de evaluar. Ejecutar S1 y candidata con el mismo modelo, hardware y tareas reservadas de d2_taskset_v1.jsonl (SHA-256 comprobado ef8c4843141a16fd98055bbea3caea5b646d47b093d8d5c794748b036cdfc270). Guardar por tarea y semilla 42, 123 y 999 respuestas, aciertos, abstenciones, tokens totales incluida verificación y tiempo real. Exigir en cada semilla caída de precisión =0,5 puntos y p95 de tokens =1,20× S1. Para afirmar ahorro, demostrar además menor media de tokens con intervalo pareado del 95 % que excluya cero. La aceleración requiere medir tiempos por separado.

## D1 · Bloqueado
CYCLE1_HANDOFF.md:5 documenta ref=2.924886 frente a avx=-0.000000. El registro original citado en INDICE_MAESTRO_CYCLE0_D1D2D3D4.md:66 falta en esta revisión. No reproduje el fallo ni atribuyo causa. Primero compilar y repetir Q4 escalar y AVX con entradas idénticas y tolerancia prefijada. Solo tras validar equivalencia, comparar tiempos repetidos contra la referencia en la CPU objetivo, con control de ancho de banda y registros crudos. Pasar corrección por sí solo no demuestra aceleración.
