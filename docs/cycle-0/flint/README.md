# Entregables Track B (Agente B) — D1/D2 + H3/H4

Estado: entregables incrementales en archivos. **No ejecutado en HW objetivo** (mediciones marcadas NO VERIFICADAS / pendientes). Sin cambios a Antigravity/Teamwork ni a RELIC Zero.

## Qué hay aquí

| Archivo | Qué es | Estado |
|---|---|---|
| `d1_tl2_microbench.c` | Esqueleto C99 portable (S1/D1): memcpy BW por tamaño, dot FP32 escalar de referencia, stub Q4-like (modelo de tráfico, no kernel TL2 real), harness mediana/p95, salida CSV. | Compilación NO verificada aquí (no hay compilador en PATH); lógica revisada manualmente. |
| `d2_policy_sim.py` | Simulación Python (sin deps) de políticas D2: S1 Best-of-K fijo vs S2 adaptativa (accept/verify/escalate/abstain) sobre trazas sintéticas; reporta accuracy, abstención, mean/p50/p95 tokens y latencia proxy. Soporta `--verification-cost-tokens/ms` (H4). | Ejecutado localmente (smoke run). Resultado sintético, NO validado contra trazas reales. |
| `d2_threshold_sweep.py` | Barrido de umbrales S2 con split calibración/evaluación (anti-fuga de umbrales), comparación contra S1 en eval. Soporta coste de verificación. | Ejecutado localmente (smoke run). Sintético. |
| `D1_build_run.md` | Instrucciones de compilación/ejecución gcc/clang/MSVC para D1. | Referencia (no compilado aquí). |
| `results_h4/` | CSV crudos + txt + `aggregate_summary.md` por semilla (42/123/999), `verification_cost_tokens=0` y `20` (H4). | Sintético, reproducible. |
| `h4_aggregate_results.py` | Agrega `results_h4/*_summary.csv` en tabla Markdown. | Ejecutado. |
| `experiment_ficha_template.yaml` | Plantilla canónica de ficha de experimento (preregistro). | Plantilla. |
| `experiment_ficha_format.md` | Guía de campos obligatorios y veredictos. | Documento. |
| `H3_H4_hipotesis.md` | H3 (presupuesto adaptado por régimen BW/compute) y H4 (verificar antes de escalar en régimen BW), con mecanismo, predicción, criterio éxito/rechazo y riesgos. | Propuestas NO VERIFICADAS. |
| `EXP-20261223-H3-budget-by-regime.yaml` | Ficha EXP preregistrada para H3. | PENDIENTE (no ejecutado). |
| `EXP-20261223-H4-verify-before-escalate.yaml` | Ficha EXP preregistrada para H4. | PENDIENTE (no ejecutado). |

## Cómo correr (reproducible)

```sh
# D2 simulación (desde este directorio o pasando la ruta)
python d2_policy_sim.py --seed 42 --n 2000 --k-fixed 3 --k-max 5 --out decisions.csv --out-summary summary.csv

# D2 barrido umbrales con cal/eval split
python d2_threshold_sweep.py --seed 42 --n-cal 1000 --n-eval 2000 --max-acc-drop 0.005

# D1 microbench (cuando haya compilador y HW objetivo)
cc -std=c99 -O2 -Wall -Wextra -pedantic -lm -o d1_bench d1_tl2_microbench.c
./d1_bench --csv d1_results.csv --iters 200 --max-mb 64
```

## Hallazgos de los smoke runs (sintéticos, NO evidencia de RELIC)

- S2 reduce tokens medios vs S1 fijo (k=3) manteniendo accuracy en la traza sintética, pero **aumenta p95** (escala en casos difíciles). Tradeoff explícito: bueno para p50/mean, revisar p95.
- H4 (3 semillas, n=2000, `vcost=0`): delta accuracy +0.0010/+0.0065/+0.0070; delta mean tokens -40.04/-36.46/-37.65; delta p95 +102.25/+108.95/+109.05.
- H4 (3 semillas, `vcost=20` tokens por verificación): misma accuracy (el coste no cambia la decisión, solo la contabilidad) pero la ventaja en mean tokens se reduce (-14.05/-9.63/-11.21) y p95 empeora más. Esto hace visible el supuesto de "verificador barato".
- El barrido con split cal/eval evita elegir umbrales sobre el mismo set; aun así los números son de un generador sintético, no de un LLM real.
- D1: el harness compara GB/s observado (memcpy / dot) para clasificar régimen BW vs cómputo; requiere ejecución en i5-9400F / i7-6600U / ARMv8-A real.

## Límites / no verificado

- Ninguna medición en HW objetivo.
- `dot_q4_like_stub` NO es TL2 real (solo modela tráfico bytes/escala).
- Las trazas D2 son sintéticas (confianza/latencia simuladas), no logprobs reales.
- No se tocó código de RELIC ni rama Antigravity.

## Siguiente tarea en curso (cola continua)

- Hecho en este incremento: S3 cost-aware (decisión consciente de coste) + sweep cal/eval 3 semillas (`s3_cost_aware_sweep.py`, `results_h4/s3_sweep_*.csv`, `s3_sweep_summary.md`) + `REPRO_BUNDLE.md`.
- Hallazgo negativo útil (sintético): S3 reduce tokens ~-88 pero **no preserva accuracy robustamente en eval** (2/3 semillas caen >0.5pp aunque pasen cal). Requiere proxy de ganancia mejor calibrado / selección peor-caso.
- Siguiente: (1) sweep con selección "peor-caso entre seeds" o constraint más estricto; (2) añadir coste de verificación que dependa del tipo de verificador (barato determinista vs caro); (3) preparar paquete para commit del líder (limpiar duplicados de results_h4 si quiere). (4) D1 real bloqueado hasta HW objetivo.

## Texto de commit sugerido (para el líder)

`lab(Track B): add D1 microbench skeleton, D2 policy sim, experiment template, H3/H4`

Cuerpo: artefactos aislados (C99/Python stdlib). Sin cambios a RELIC/Antigravity. Resultados sintéticos/no verificados en HW objetivo; incluyen criterios de rechazo y split cal/eval.
