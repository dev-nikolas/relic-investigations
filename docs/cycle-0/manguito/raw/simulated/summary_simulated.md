# Resumen D2 (generado por summarize.py)

## Por ejecucion (politica x semilla)

| run_id | politica | seed | n | acc | IC95 Wilson acc | cobertura | FP/respondidas | abst. correcta | rescatados | tok medias | lat p50 s | lat p95 s | TTFT p50 s | TPOT p50 s | t verif. media s |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| smoke_adaptive_k2@s1 | adaptive | 1 | 12 | 0.833 | [0.552, 0.953] | 0.833 | 0.000 | 1.0 | 2 | 1.33 | 0.0118 | 0.3477 | 0.011 | None | 0.000103 |
| smoke_adaptive_k2@s2 | adaptive | 2 | 12 | 0.833 | [0.552, 0.953] | 0.833 | 0.000 | 1.0 | 2 | 1.33 | 0.0117 | 0.0246 | 0.0108 | None | 8e-05 |
| smoke_adaptive_k2@s3 | adaptive | 3 | 12 | 0.833 | [0.552, 0.953] | 0.833 | 0.000 | 1.0 | 2 | 1.33 | 0.0175 | 0.0386 | 0.0112 | None | 7.7e-05 |
| smoke_adaptive_k2@s4 | adaptive | 4 | 12 | 0.833 | [0.552, 0.953] | 0.833 | 0.000 | 1.0 | 2 | 1.33 | 0.0124 | 0.0227 | 0.0107 | None | 6.8e-05 |
| smoke_adaptive_k2@s5 | adaptive | 5 | 12 | 0.833 | [0.552, 0.953] | 0.833 | 0.000 | 1.0 | 2 | 1.33 | 0.0118 | 0.0249 | 0.0109 | None | 7.3e-05 |
| smoke_adaptive_k3@s1 | adaptive | 1 | 12 | 1.000 | [0.7575, 1.0] | 1.000 | 0.000 | - | 4 | 1.5 | 0.011 | 0.358 | 0.0106 | None | 0.000106 |
| smoke_adaptive_k3@s2 | adaptive | 2 | 12 | 1.000 | [0.7575, 1.0] | 1.000 | 0.000 | - | 4 | 1.5 | 0.0131 | 0.0365 | 0.0111 | None | 0.000116 |
| smoke_adaptive_k3@s3 | adaptive | 3 | 12 | 1.000 | [0.7575, 1.0] | 1.000 | 0.000 | - | 4 | 1.5 | 0.0113 | 0.0419 | 0.0106 | None | 7.5e-05 |
| smoke_adaptive_k3@s4 | adaptive | 4 | 12 | 1.000 | [0.7575, 1.0] | 1.000 | 0.000 | - | 4 | 1.5 | 0.0141 | 0.0365 | 0.0112 | None | 7.5e-05 |
| smoke_adaptive_k3@s5 | adaptive | 5 | 12 | 1.000 | [0.7575, 1.0] | 1.000 | 0.000 | - | 4 | 1.5 | 0.013 | 0.0347 | 0.0108 | None | 7.5e-05 |
| smoke_best_of_k_k2@s1 | best_of_k | 1 | 12 | 0.833 | [0.552, 0.953] | 1.000 | 0.167 | - | 2 | 2.0 | 0.0242 | 0.337 | 0.0108 | None | 0.000145 |
| smoke_best_of_k_k2@s2 | best_of_k | 2 | 12 | 0.833 | [0.552, 0.953] | 1.000 | 0.167 | - | 2 | 2.0 | 0.0236 | 0.0498 | 0.0116 | None | 9.9e-05 |
| smoke_best_of_k_k2@s3 | best_of_k | 3 | 12 | 0.833 | [0.552, 0.953] | 1.000 | 0.167 | - | 2 | 2.0 | 0.0231 | 0.034 | 0.0111 | None | 0.000111 |
| smoke_best_of_k_k2@s4 | best_of_k | 4 | 12 | 0.833 | [0.552, 0.953] | 1.000 | 0.167 | - | 2 | 2.0 | 0.0225 | 0.0286 | 0.0111 | None | 0.000105 |
| smoke_best_of_k_k2@s5 | best_of_k | 5 | 12 | 0.833 | [0.552, 0.953] | 1.000 | 0.167 | - | 2 | 2.0 | 0.0235 | 0.0398 | 0.0114 | None | 0.000106 |
| smoke_fixed_budget_k1@s1 | fixed_budget | 1 | 12 | 0.667 | [0.3906, 0.8619] | 1.000 | 0.333 | - | 0 | 1.0 | 0.0115 | 0.331 | 0.0108 | None | 8.6e-05 |
| smoke_fixed_budget_k1@s2 | fixed_budget | 2 | 12 | 0.667 | [0.3906, 0.8619] | 1.000 | 0.333 | - | 0 | 1.0 | 0.0111 | 0.0135 | 0.0107 | None | 4.7e-05 |
| smoke_fixed_budget_k1@s3 | fixed_budget | 3 | 12 | 0.667 | [0.3906, 0.8619] | 1.000 | 0.333 | - | 0 | 1.0 | 0.0114 | 0.0237 | 0.011 | None | 4.9e-05 |
| smoke_fixed_budget_k1@s4 | fixed_budget | 4 | 12 | 0.667 | [0.3906, 0.8619] | 1.000 | 0.333 | - | 0 | 1.0 | 0.0127 | 0.0201 | 0.0121 | None | 5.1e-05 |
| smoke_fixed_budget_k1@s5 | fixed_budget | 5 | 12 | 0.667 | [0.3906, 0.8619] | 1.000 | 0.333 | - | 0 | 1.0 | 0.0129 | 0.0191 | 0.0126 | None | 5.4e-05 |
| smoke_greedy_k1@s1 | greedy | 1 | 12 | 0.667 | [0.3906, 0.8619] | 1.000 | 0.333 | - | 0 | 1.0 | 0.0125 | 0.3769 | 0.012 | None | 7.8e-05 |
| smoke_greedy_k1@s2 | greedy | 2 | 12 | 0.667 | [0.3906, 0.8619] | 1.000 | 0.333 | - | 0 | 1.0 | 0.012 | 0.0237 | 0.0116 | None | 7.1e-05 |
| smoke_greedy_k1@s3 | greedy | 3 | 12 | 0.667 | [0.3906, 0.8619] | 1.000 | 0.333 | - | 0 | 1.0 | 0.0146 | 0.0253 | 0.0142 | None | 4.7e-05 |
| smoke_greedy_k1@s4 | greedy | 4 | 12 | 0.667 | [0.3906, 0.8619] | 1.000 | 0.333 | - | 0 | 1.0 | 0.0115 | 0.0266 | 0.011 | None | 4.5e-05 |
| smoke_greedy_k1@s5 | greedy | 5 | 12 | 0.667 | [0.3906, 0.8619] | 1.000 | 0.333 | - | 0 | 1.0 | 0.0114 | 0.0131 | 0.0111 | None | 5e-05 |

## Agregado entre ejecuciones (media +- desv. pob. entre semillas/ejecuciones)

| politica | B_tok | k | ignore_nll | ejecuciones | acc (media+-sd) | cobertura | tok medias | lat p50 s | lat p95 s | TPOT p50 s | t verif. media s |
|---|---:|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| adaptive | 72 | 2 | False | 5 | 0.8333 +- 0.0 | 0.8333 | 1.33 | 0.013 | 0.0917 | None | 0.0001 |
| adaptive | 72 | 3 | False | 5 | 1.0 +- 0.0 | 1.0 | 1.5 | 0.0125 | 0.1015 | None | 0.0001 |
| best_of_k | 72 | 2 | False | 5 | 0.8333 +- 0.0 | 1.0 | 2.0 | 0.0234 | 0.0978 | None | 0.0001 |
| fixed_budget | 72 | 1 | False | 5 | 0.6667 +- 0.0 | 1.0 | 1.0 | 0.0119 | 0.0815 | None | 0.0001 |
| greedy | 72 | 1 | False | 5 | 0.6667 +- 0.0 | 1.0 | 1.0 | 0.0124 | 0.0931 | None | 0.0001 |

## Pares contra Best-of-K (mismos items y semilla; McNemar bilateral exacto sobre strict_pass)

| politica | k | vs best_of_k k | pares semilla | b (A pasa, B falla) | c (A falla, B pasa) | delta acc (A-B) | p McNemar |
|---|---:|---:|---:|---:|---:|---:|---:|
| adaptive | 2 | 2 | 5 | 0 | 0 | +0.0000 | 1.0 |
| adaptive | 3 | 2 | 5 | 10 | 0 | +0.1667 | 0.001953 |
| fixed_budget | 1 | 2 | 5 | 0 | 10 | -0.1667 | 0.001953 |
| greedy | 1 | 2 | 5 | 0 | 10 | -0.1667 | 0.001953 |
