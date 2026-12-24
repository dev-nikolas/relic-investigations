# Findings

## D1 â€” TL2/Q4 decode limit (CPU)

| Finding | Status | Evidence | What it means | What is missing |
|---|---|---|---|---|
| Memory-copy baseline on this machine (i7-6500U, 2C/4T, 32 GB) is 7.096 GB/s median (min 0.991, max 8.819), 128 MiB, 21 trials, SHA256-verified buffer. | VERIFIED (local) | `docs/cycle-0/local-evidence-2026-12-23/memcpy_baseline.log` | Gives a local memory-bandwidth reference point for roofline reasoning. | Not a Q4/TL2 kernel measurement; not target i5-9400F. |
| In an isolated Q4 probe, leaving `q8_blocks` uninitialized reproduces the AVX2=0 symptom; initializing `q8_blocks` yields 20/20 PASS (max abs scalar-vs-AVX2 0.02116 < 0.08, AVX2-vs-batch 0). | VERIFIED (local, isolated probe) | `docs/cycle-0/local-evidence-2026-12-23/Track A-q4-verify-20261223-224304.log`, `docs/cycle-0/local-evidence-2026-12-23/Track A-q4-probe-diff.patch`, hashes in same folder | Confirms a plausible failure mode in an isolated reproduction. | Does **not** prove the original RELIC pilot failure root cause or a full-model speedup. Needs rebuild/run of the original test. |
| Existing compiled `test_kernels.exe` sensitivity: threshold 0.01 fails, 0.08 passes, 0.04 times out (>120s). | VERIFIED (local observation) | `docs/cycle-0/Track D-e1-test-kernels-binary-sensitivity.md` | Shows the observed binary is sensitive/unstable around this case. | Not a source-level fix confirmation; no rebuilt original test result recorded yet. |
| D1 real Q4/TL2 microbench on target hardware (i5-9400F). | BLOCKED / NOT VERIFIED | runbook/protocol docs only | â€” | Real target run, logs, hashes, pass/fail gate. |

## D2 â€” Reasoning budget / when to spend extra compute

| Finding | Status | Evidence | What it means | What is missing |
|---|---|---|---|---|
| Synthetic D2 simulator runs execute locally and produce CSV/summary outputs. | SYNTHETIC / REPLAY | `docs/cycle-0/Track B/results_h4_real_i7-6500U/` | The harness runs; useful for policy-shape exploration. | Real RELIC traces (logprobs, verifier latency, per-case outcomes). |
| H4 worst-case sweep: 0/126 configs pass accuracy+p95 gate (`p95 <= 1.20 * S1_p95`); 30/126 pass accuracy-only but worsen p95 (~1.71â€“1.75x). | SYNTHETIC / NOT VALIDATED | `docs/cycle-0/Track B/h4_status_final_2026-12-23.md`, `h4_worstcase_s3_sweep_3seeds.csv` | No safe promotion candidate under the tested synthetic gate. | Real workload validation; calibrated thresholds. |
| Candidate-first / solve-then-verify is a relevant prior-art direction for D2. | REFERENCE (external) | arXiv:2504.01005 (checked manually) | Useful design input. | RELIC-specific measurement; not validated in this repo. |

## Cross-cutting

- **No hypothesis is promoted to validated.**
- **Main blocker:** real target-hardware execution (D1) and real trace-based D2 validation.
- **This machine:** useful for local reproducible probes/baselines, but not a substitute for the target hardware.

## 5) External evidence (read, limited) - SUPPORTING, NOT CAUSAL PROOF
- llama.cpp AVX2 Q4?Q8 implementation confirms zero-accumulator then multiply by both block scales (mechanism consistent with observed zero-output when q8 scale/block is zero).
- No equivalent public report/fix was found for the exact uninitialized-`q8_blocks`-to-zero symptom (limited check).
- D2: ToolComp and ?-bench provide reproducible evaluation methods (step/result verification, pass^k consistency) relevant to candidate-first/verify routing; they do not validate the local synthetic gate.
- Status: SUPPORTING CONTEXT. Does not upgrade D1 to confirmed original-cause fix or D2 to validated improvement.

