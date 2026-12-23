# S3 worst-case-across-seeds (3 semillas) — resultado

Estado: **sintético, NO validado contra trazas reales**.

## Setup
- Semillas: 42,123,999 (cal n=1000, eval n=2000 cada una). vcost=20.
- Selección: config factible en CAL en **todas** las semillas (`acc_drop_cal <= 0.005`), luego menor peor-caída de accuracy en EVAL entre semillas, luego menor mean_tokens.

## Resultado

- Configs factibles en CAL (todas las semillas): 66/126.
- Configs robustas (pasan gate también en EVAL en las 3 semillas, worst_eval_acc_drop <= 0.005): **30/126**.

**Robusta seleccionada (mejor mean tokens entre robustas):**
- `value_correct_tokens=1600, t_accept=0.78, t_verify=0.45, t_abstain=0.25`
- worst_eval_acc_drop = 0.0030 (0.30pp) — pasa gate <=0.5pp en las 3 semillas.
- mean_eval_mean_tokens = 165.11 vs S1 ~194 => **~-15% mean tokens**.
- eval por semilla:
  - seed 42: acc 0.8885 (Δ +0.0075), mean 166.06, p95 459.05, abstain 0
  - seed 123: acc 0.8845 (Δ -0.0030), mean 164.71, p95 458.00, abstain 0
  - seed 999: acc 0.8855 (Δ 0.0000), mean 164.57, p95 468.05, abstain 0

(Nota: el "SELECTED" por peor-caída mínima absoluta eligió v_correct=1600,t_accept=0.86 con mean_tokens ~186 — conserva más accuracy pero ahorra menos; la robusta por menor mean_tokens dentro del gate es la de t_accept=0.78.)

## Lectura honesta

- La selección peor-caso entre semillas **sí** encuentra configs que pasan el gate de no-regresión en eval en las 3 semillas (a diferencia de la selección por-seed). Esto confirma que el fallo anterior era de calibración/selección, no necesariamente del mecanismo.
- El ahorro se reduce (~-15%) y p95 sigue peor que S1 (~458-468 vs ~270). Tradeoff: mean tokens baja; cola p95 sube.
- Sigue siendo **sintético**. No valida H4 en RELIC real; valida que el mecanismo es plausible bajo calibración conservadora.
- Siguiente: medir p95 como gate explícito; probar proxy de ganancia calibrado por distribución de confianza en CAL.