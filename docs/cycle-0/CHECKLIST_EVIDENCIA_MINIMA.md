# CHECKLIST_EVIDENCIA_MINIMA (D1/D2)

Una corrida se acepta para analisis solo si trae esto.

## D1 (microbench/roofline)
- [ ] Host real identificado (CPU, RAM, OS, governor/freq, carga).
- [ ] Hash SHA256 de fuente, binario, flags y compilador.
- [ ] 3 corridas separadas (raw logs) + mediana/p95/CV.
- [ ] Test de correctitud PASS (Q4/TL2); si falla => NO publicar resultado de ese kernel.
- [ ] Baseline memcpy mismo host/buffer.
- [ ] Working set / N documentado; si <= L3 no concluir H1.
- [ ] manifest.json + comandos exactos.

## D2 (policy/replay)
- [ ] Taskset canonico por hash (default d2_taskset_v1.jsonl ef8c4843...).
- [ ] Dev/test separado; sin calibrar en test.
- [ ] >=5 semillas o declarar no-determinismo.
- [ ] Log por caso (PASS/FAIL/UNKNOWN), tokens, p50/p95, wall, coste verificador.
- [ ] Trazas/logprobs reales (si se afirma evidencia real); si no, marcar SIMULADO/REPLAY.
- [ ] Script/comando + hash de inputs/outputs.

## Regla
Falta un item critico => resultado NO VERIFICADO / invalido para promocion.
