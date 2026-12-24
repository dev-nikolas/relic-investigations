# Reproduction Notes

## Local machine used for verified local evidence

- CPU: Intel i7-6500U (2 cores / 4 threads)
- RAM: 32 GB
- OS: Windows

## 1) Memory-copy baseline (VERIFIED local)

Evidence: `docs/cycle-0/local-evidence-2026-12-23/memcpy_baseline.log`

Method (PowerShell/.NET):
- 128 MiB buffer, 21 trials
- `Buffer.BlockCopy` warmup + timed trials
- SHA256 printed for buffer identity

Result:
- median: 7.096 GB/s
- min: 0.991 GB/s
- max: 8.819 GB/s

## 2) Isolated Q4 probe (VERIFIED local, isolated)

Evidence: `docs/cycle-0/local-evidence-2026-12-23/Track A-q4-verify-20261223-224304.log`

Method:
- Compiled isolated probe with Zig 0.14.1 (`cc -target x86_64-windows-gnu`)
- Compared fixed case (`q8_blocks` initialized) vs control (`q8_blocks` NULL/zero path)

Result:
- fixed: 20/20 PASS, max abs scalar-vs-AVX2 0.02116 (< 0.08), AVX2-vs-batch max abs 0
- control: reproduced AVX2=0 symptom

Important limit:
- This does **not** prove the original RELIC test root cause. It only proves the failure mode is reproducible in isolation.

## 3) Original RELIC test recompilation (only test)

Source project (not modified by this research log): `RELIC-project/tests/unit/ops/test_kernels.c`

Recompiled object (local):
- `build/obj_win64/test_kernels.o` rebuilt from `tests/unit/ops/test_kernels.c` using Zig 0.14.1.

Link/run status:
- A relink attempt for a rebuilt test binary was interrupted during this session; no rebuilt binary/run log is recorded here yet.
- This means the original-test confirmation is still pending.

## 4) Synthetic D2 simulator (SYNTHETIC)

Evidence: `docs/cycle-0/Track B/results_h4_real_i7-6500U/summary.json`

Method:
- `python docs/cycle-0/Track B/d2_sim.py --out-dir docs/cycle-0/Track B/results_h4_real_i7-6500U --seed 42 --n-cases 2000 --verify-cost 20 --tokens-cap 200 --passes 2`

Result:
- Run completed locally; data is synthetic (not real RELIC traces).

