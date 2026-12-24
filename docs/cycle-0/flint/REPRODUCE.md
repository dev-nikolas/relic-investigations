# Reproducir el paquete (Track B / D1-D2-H4)

Todo corre con stdlib (Python 3.9+) y un compilador C99 opcional para D1. Sin dependencias externas.

## D2 / H4 — simulación de políticas (sintético)

Desde la raíz del paquete (`relic_lab/Track B/`):

```sh
# 1) Smoke run (S1/S2/S3)
python d2_policy_sim.py --seed 42 --n 500 --k-fixed 3 --k-max 5 --verification-cost-tokens 20 --policy all

# 2) Corridas H4 (3 semillas, coste verificador 0 y 20), CSV crudo
mkdir -p results_h4
for S in 42 123 999; do
  python d2_policy_sim.py --seed $S --n 2000 --k-fixed 3 --k-max 5 --verification-cost-tokens 0  --policy all --out results_h4/h4_all_seed${S}_v0_decisions.csv  --out-summary results_h4/h4_all_seed${S}_v0_summary.csv  > results_h4/h4_all_seed${S}_v0.txt
  python d2_policy_sim.py --seed $S --n 2000 --k-fixed 3 --k-max 5 --verification-cost-tokens 20 --policy all --out results_h4/h4_all_seed${S}_v20_decisions.csv --out-summary results_h4/h4_all_seed${S}_v20_summary.csv > results_h4/h4_all_seed${S}_v20.txt
done

# 3) Agregar tabla resumen
python h4_aggregate_results.py results_h4 > results_h4/aggregate_summary.md

# 4) Barrido de umbrales con split cal/eval (S2)
python d2_threshold_sweep.py --seed 42 --n-cal 1000 --n-eval 2000 --max-acc-drop 0.005 --verification-cost-tokens 20

# 5) Barrido S3 cost-aware (value_correct_tokens + umbrales) con cal/eval
python s3_cost_aware_sweep.py --seed 42  --n-cal 1000 --n-eval 2000 --verification-cost-tokens 20 --max-acc-drop 0.005 --out results_h4/s3_sweep_seed42.csv
python s3_cost_aware_sweep.py --seed 123 --n-cal 1000 --n-eval 2000 --verification-cost-tokens 20 --max-acc-drop 0.005 --out results_h4/s3_sweep_seed123.csv
python s3_cost_aware_sweep.py --seed 999 --n-cal 1000 --n-eval 2000 --verification-cost-tokens 20 --max-acc-drop 0.005 --out results_h4/s3_sweep_seed999.csv
```

PowerShell equivalente al paso 2:

```powershell
$seeds=@(42,123,999)
foreach($S in $seeds){
  python d2_policy_sim.py --seed $S --n 2000 --k-fixed 3 --k-max 5 --verification-cost-tokens 0  --policy all --out "results_h4/h4_all_seed${S}_v0_decisions.csv"  --out-summary "results_h4/h4_all_seed${S}_v0_summary.csv"  > "results_h4/h4_all_seed${S}_v0.txt"
  python d2_policy_sim.py --seed $S --n 2000 --k-fixed 3 --k-max 5 --verification-cost-tokens 20 --policy all --out "results_h4/h4_all_seed${S}_v20_decisions.csv" --out-summary "results_h4/h4_all_seed${S}_v20_summary.csv" > "results_h4/h4_all_seed${S}_v20.txt"
}
```

Políticas: `S1` fijo k; `S2` adaptativa; `S3` cost-aware (no escala si coste esperado > ganancia esperada; knob `--value-correct-tokens`).

## D1 — microbench (requiere compilador C99 + HW objetivo)

Ver `D1_build_run.md`. Ejemplo gcc:

```sh
gcc -std=c99 -O2 -Wall -Wextra -pedantic -march=native -o d1_bench d1_tl2_microbench.c -lm
./d1_bench --csv d1_results.csv --iters 200 --max-mb 64
```

## Notas de validez

- Resultados D2 son **sintéticos** (NO trazas reales de LLM/RELIC). Sirven para probar la mecánica de decisión, no para afirmar mejora en RELIC.
- D1 no ejecutado en HW objetivo aquí; requiere i5-9400F / i7-6600U / ARMv8-A real.
- No se toca Antigravity/Teamwork ni RELIC Zero.
