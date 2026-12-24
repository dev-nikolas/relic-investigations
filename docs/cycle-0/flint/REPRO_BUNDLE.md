# Repro bundle — Track B (D1/D2/H3/H4)

Paquete mínimo para reproducir/inspeccionar las entregas de Track B (Agente B).  
Estado global: **sintético / NO validado en HW objetivo**.

## Archivos mínimos

Código:
- `d1_tl2_microbench.c` — microbench D1 (C99).
- `d2_policy_sim.py` — simulador D2 (S1/S2/S3, `verification_cost_tokens`, `value_correct_tokens`).
- `d2_threshold_sweep.py` — sweep S2 cal/eval.
- `s3_cost_aware_sweep.py` — sweep S3 cost-aware cal/eval.
- `h4_aggregate_results.py` — agregador de summaries.

Docs / preregistro:
- `REPRODUCE.md` — comandos de reproducción.
- `D1_build_run.md` — compilación gcc/clang/MSVC para D1.
- `RUN_ON_i5-9400F.md` — qué falta para correr en i5-9400F (comandos concretos).
- `NOTAS_ASH_Track E_INTEGRADAS.md` — coste verificador / split cal-eval / schema integrados.
- `experiment_ficha_template.yaml` / `experiment_ficha_format.md` — formato de ficha.
- `H3_H4_hipotesis.md` — hipótesis H3/H4.
- `EXP-20261223-H3-budget-by-regime.yaml` / `EXP-20261223-H4-verify-before-escalate.yaml`.

Resultados crudos (sintéticos):
- `results_h4/h4_all_seed{42,123,999}_v{0,20}_{decisions,summary}.csv` + `.txt`
- `results_h4/aggregate_all.md`
- `results_h4/s3_sweep_seed{42,123,999}.csv` + `results_h4/s3_sweep_summary.md`
- `results_h4/s3_worstcase_seed42-123-999.csv` + `_worstcase_summary.csv` + `s3_worstcase_summary.md`

## Reproducir

```sh
python d2_policy_sim.py --seed 42 --n 2000 --k-fixed 3 --k-max 5 --verification-cost-tokens 20 --policy all
python s3_cost_aware_sweep.py --seed 42 --n-cal 1000 --n-eval 2000 --verification-cost-tokens 20 --max-acc-drop 0.005 --out results_h4/s3_sweep_seed42.csv
python h4_aggregate_results.py results_h4 > results_h4/aggregate_summary.md
```

## Nota de validez

Sintético. No tocar Antigravity/Teamwork ni RELIC Zero. D1 requiere HW objetivo real.
