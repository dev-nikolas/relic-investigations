# S3 cost-aware sweep — resumen (3 semillas, cal/eval split)

Estado: **sintético, NO validado contra trazas reales**. No evidencia de mejora en RELIC.

## Setup
- S1 baseline: Best-of-K fijo k=3.
- S3: cost-aware (`no escalar si coste_esperado > ganancia_esperada`), `verification_cost_tokens=20`.
- Grid: `value_correct_tokens` ∈ {60,120,200,400,800,1600,3200} × `t_accept` ∈ {0.70,0.78,0.86} × `t_verify` ∈ {0.45,0.55,0.65} × `t_abstain` ∈ {0.25,0.35} (126 configs).
- Selección: factible en CAL si `acc_drop_cal <= 0.005`; entre factibles, menor mean_tokens(cal).
- Eval: holdout (seed distinta, n=2000). Sin tocar umbrales en eval.

## Resultado por semilla (config seleccionada en CAL)

| seed | vcost | v_correct | t_accept | t_verify | t_abstain | cal_acc | eval_acc | eval_acc_delta_vs_S1 | eval_mean_tokens | eval_mean_tokens_delta | eval_p95 | eval_abstain | veredicto |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 42  | 20 | 400 | 0.78 | 0.45 | 0.25 | 0.903 | 0.8850 | +0.0040 | 108.00 | -87.17 | 267.05 | 0.0 | pasa cal y eval |
| 123 | 20 | 400 | 0.78 | 0.45 | 0.25 | 0.885 | 0.8740 | -0.0135 | 105.40 | -88.66 | 271.00 | 0.0 | pasa cal, **falla eval** (>0.5pp) |
| 999 | 20 | 400 | 0.78 | 0.45 | 0.25 | 0.878 | 0.8765 | -0.0090 | 104.15 | -89.08 | 261.05 | 0.0 | pasa cal, **falla eval** (>0.5pp) |

(S1 eval accuracy: 0.8810 / 0.8875 / 0.8855; mean tokens ~194-195)

## Lectura honesta (resultado negativo útil)

- S3 **sí** encuentra configs "factibles" en calibración y reduce mucho mean tokens (~-88) con p95 similar.
- Pero la no-pérdida de accuracy **no generaliza** en 2/3 semillas (cae -1.35pp y -0.90pp en eval). El criterio "no perder >0.5pp" **falla en evaluación** para 2/3 semillas.
- La misma config fue elegida en las 3 semillas (posible estabilidad de la regla, pero la ganancia aparente en CAL no se sostiene).
- Con defaults ingenuos (v_correct=120) S3 era aún peor (accuracy ~0.74-0.77, abstención ~8-10%, ver `aggregate_all.md`): la calibración importa mucho.

**Conclusión provisional (NO VERIFICADA):** S3 cost-aware muestra un tradeoff real y útil (gran ahorro de tokens) pero, con este proxy de ganancia (`p_gain*(t_accept-conf)`), **no cumple robustamente el gate de no-regresión de accuracy**. Próximo paso: proxy de ganancia mejor calibrado (p. ej. basado en distribución de confianza observada en CAL), o constraint más estricto + selección por peor-caso entre seeds.
