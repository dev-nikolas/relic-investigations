# CYCLE1_DECISION_LOG (2026-12-23)

Decisiones tomadas en ciclo 1. Evidencia = archivo citado. Ninguna promoción a validado sin medición real.

## ACEPTADO (provisional / condicionado)
- **Taskset D2 canónico provisional:** docs/cycle-0/d2_taskset_v1.jsonl (Track C v1, SHA256 ef8c4843141a16fd98055bbea3caea5b646d47b093d8d5c794748b036cdfc270, 60 ítems, 24 dev / 36 test, seed 12345). Evidencia: docs/cycle-0/agent-c-Track C-decision-taskset-s3.md, docs/cycle-0/agent-a-Track A-decision-taskset-d2.md, docs/cycle-0/make_d2_taskset_v1.py. Condición: congelado; cambio => nueva versión con hash.
- **D1 microbench/piloto en i5-9400F:** GO condicionado solo para microbench/TL2 con gates preregistrados. Evidencia: docs/cycle-0/agent-c-Track C-go-nogo-i5-9400f-h4.md, docs/cycle-0/Track B/D1_i5-9400F_CHECKLIST.md, docs/cycle-0/Track E/PLAN_MVP_I5_9400F_8GIB.md.
- **Protocolo/telemetría D4 (elic_budget_v1):** aceptado como diseño con condiciones (opt-in, sin PII, env comparable). Evidencia: docs/cycle-0/agent-d-Track D-budget-telemetry-proposal.md, docs/cycle-0/agent-c-Track C-review-Track D-hx3-d4-tasksetv2.md. NO implementado en RELIC.

## VETADO / NO PROMOVER
- **Track A v1 taskset (d2_taskset_v1.jsonl nombre Track A, hash 57655c63...):** VETADO por gold inconsistente (2023-02-29 marcado VALID). Evidencia: docs/cycle-0/agent-c-Track C-decision-taskset-s3.md.
- **H4 promoción:** NO PROMOVER. Worst-case acc+p95 gate (max_p95_ratio=1.20) => 0/126 pasan; 30/126 solo accuracy; p95 empeora (~1.71-1.75x). Evidencia: docs/cycle-0/Track B/H4_STATUS_FINAL.md, docs/cycle-0/Track B/s3_worstcase_summary.md, docs/cycle-0/Track B/results_h4/s3_worstcase_p95gate_seed42-123-999_worstcase_summary.csv, docs/cycle-0/agent-c-Track C-veredicto-h4-d1checklist.md.
- **D2-B (rechazo draft como sonda):** BLOQUEADA. Evidencia: docs/cycle-0/agent-c-Track C-review-Track D-d.md.

## BLOQUEADO / INCONCLUSO
- **H4:** INCONCLUSO (sintético). No cerrable como positivo ni negativo definitivo. Falta verificador real/logprobs/latencia real, >=5 semillas preregistradas, taskset canónico ejecutado en harness compatible. Evidencia: docs/cycle-0/Track B/H4_STATUS_FINAL.md, docs/cycle-0/agent-c-Track C-go-nogo-i5-9400f-h4.md.
- **D1 H1 (BW domina decode Q4 en objetivo):** BLOQUEADO por HW real. Falta medición i5-9400F, K_mem, bytes reales, corrección Q4. Evidencia: docs/cycle-0/agent-a-Track A-ficha-exp-d1-i5-9400f.md.
- **H-X1 (acoplamiento kernel/política ?_k):** INCONCLUSA. Evidencia: docs/cycle-0/agent-c-Track C-review-Track D-d.md.
- **H-X2 (gastar tras FAIL verificado):** INCONCLUSA/prometedora, no promover. Evidencia: docs/cycle-0/agent-c-Track C-review-Track D-d.md.
- **H-X3 (costo verificación crece con contexto):** INCONCLUSA (modelo de escritorio). Evidencia: docs/cycle-0/agent-d-Track D-hx3-kv-context-verification-cost.md, docs/cycle-0/agent-c-Track C-review-Track D-hx3-d4-tasksetv2.md.
- **E2E RELIC:** BLOQUEADO (sin .relic/pesos/servidor real en workspace).

## Nota operativa
- Track E y Track D: reencolados con modelo alternate model; fallos recientes por sobrecarga/filtro de OpenCode (transitorio). Trabajo pendiente queda en cola/handoff.
- Regla: no claim sin medición.
