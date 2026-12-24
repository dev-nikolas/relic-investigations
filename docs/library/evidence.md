# Evidence Index

## Verified local evidence

| Artifact | What it is | Verifies | Does not verify |
|---|---|---|---|
| `docs/cycle-0/local-evidence-2026-12-23/memcpy_baseline.log` | Raw PowerShell/.NET memory-copy benchmark output (21 trials, 128 MiB). | Real local memory-copy throughput on i7-6500U (median 7.096 GB/s). | Q4/TL2 kernel throughput, model decode speed. |
| `docs/cycle-0/local-evidence-2026-12-23/memcpy_baseline_run.txt` | Runner metadata. | How the memcpy measurement was launched. | Correctness/performance of RELIC kernels. |
| `docs/cycle-0/local-evidence-2026-12-23/Track A-q4-verify-20261223-224304.log` | Isolated Q4 probe output (fixed vs control). | Isolated probe behavior: fix candidate passes 20/20; control reproduces AVX2=0 symptom. | Original RELIC test binary behavior, root cause in full project, end-to-end speedup. |
| `docs/cycle-0/local-evidence-2026-12-23/Track A-q4-probe-diff.patch` | Patch used for the isolated probe. | Exact change tested in isolation. | That the same change is correct/applied in original RELIC source. |
| `docs/cycle-0/local-evidence-2026-12-23/Track A-q4-fixed.exe` / `Track A-q4-control.exe` | Probe binaries used for the run. | Reproducible local probe artifacts. | Original test_kernels result. |
| `docs/cycle-0/local-evidence-2026-12-23/Track A-q4-*.sha256.txt` | Hashes for probe source/binaries. | Artifact identity. | Correctness. |

## Synthetic / replay evidence

| Artifact | What it is | Verifies | Does not verify |
|---|---|---|---|
| `docs/cycle-0/Track B/results_h4_real_i7-6500U/summary.json` | Local run of synthetic D2 sim. | The simulator runs on this machine and emits summary metrics. | Real D2 quality/latency on real RELIC traces. |
| `docs/cycle-0/Track B/h4_worstcase_s3_sweep_3seeds.csv` | Synthetic worst-case sweep output. | Gate behavior under the synthetic model. | Real-world policy safety. |
| `docs/cycle-0/Track B/results_replay_v1/` | Replay results. | Replay pipeline mechanics. | Real benchmark outcomes. |

## Protocols / plans (not evidence of performance)

- `docs/cycle-0/Track E/PLAN_D1_D2.md`
- `docs/cycle-0/Track E/CHECKLIST_EJECUTABLE.md`
- `docs/cycle-0/Track B/RUN_ON_i5-9400F.md`
- `docs/cycle-0/Track B/D1_i5-9400F_CHECKLIST.md`

These are execution guides. They do not count as measured results.


