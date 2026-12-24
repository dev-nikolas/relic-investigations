# H4 — Estado final (Track B / Agente B)

Fecha: 2026-12-23 (America/Bogota)  
Estado: **INCONCLUSA (sintético) + resultado negativo útil**. NO validada en RELIC real / HW objetivo.

## Qué se probó

- Simulación D2/H4 en trazas sintéticas deterministas (stdlib), 3 semillas (42/123/999), n=2000 eval / n_cal=1000.
- Políticas: S1 Best-of-K fijo (k=3), S2 adaptativa (accept/verify/escalate/abstain), S3 cost-aware (no escalar si coste esperado > ganancia esperada).
- Coste de verificador modelado explícitamente: `verification_cost_tokens` (0 y 20) / `verification_cost_ms`.
- Split calibración/evaluación (holdout por semilla). Selección peor-caso entre semillas.
- Gate explícito añadido: `max_p95_ratio` (p95 eval <= p95 S1 * ratio). Corrida con `max_p95_ratio=1.20`.

Artefactos (crudos): `results_h4/h4_all_seed{42,123,999}_v{0,20}_*.csv|.txt`, `results_h4/s3_worstcase_p95gate_seed42-123-999*.csv`, `results_h4/aggregate_all.md`.

## Resultado

- S2 (vcost=20): accuracy ~igual a S1 (Δ +0.0010/+0.0065/+0.0070) pero ahorro medio modesto (-14.0/-9.6/-11.2 tokens) y **p95 empeora** (+182/+189/+189).
- S3 por-seed (selección en CAL, sin gate p95): reduce mean tokens mucho (~-88) pero **no generaliza** accuracy en 2/3 semillas (Δ eval -0.0135, -0.0090; 1/3 pasa).
- S3 peor-caso entre semillas (gate acc): 30/126 configs robustas para accuracy (worst_eval_acc_drop <= 0.005). Mejor robusta acc: `v_correct=1600,t_accept=0.78,t_verify=0.45,t_abstain=0.25`, mean tokens ~165 vs ~194 (**~-15%**), worst acc drop 0.0030. Pero **p95 ratio ~1.71-1.75** (regresión de cola).
- S3 peor-caso con gate acc+p95 (`max_p95_ratio=1.20`): **0/126 configs** pasan. Ninguna configuración cumple accuracy+cola p95 simultáneamente en las 3 semillas.

## Por qué queda INCONCLUSA / negativo útil

- El mecanismo cost-aware existe y puede ahorrar tokens medios bajo calibración conservadora.
- No cumple el gate conjunto "no perder accuracy y no disparar p95" en este modelo sintético: el ahorro aparece en media, la cola p95 empeora.
- La selección por-seed sobreajusta; la peor-caso mejora robustez de accuracy pero no resuelve p95.
- Todo es sintético (confianza/latencia simuladas). No prueba comportamiento en RELIC real, logprobs reales, ni tareas con verificador determinista real.

## Qué falta (HW real / validación)

- Trazas reales de RELIC (logprobs, tokens, latencia por intento, tareas con verificador determinista: JSON/gramática/aritmética).
- Ejecutar D1 en i5-9400F (y/o i7-6600U/ARMv8-A) y medir BW/bytes por token reales; conectar M/B con la política.
- Medir p95/TTFT/TPOT reales (no proxy).
- Repetir con gate p95 como criterio de aceptación preregistrado y selección peor-caso.
- Revisión crítica independiente de Track C (ya solicitada en paquete; no sustituida aquí).