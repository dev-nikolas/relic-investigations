# RELIC Investigations

Public research log for **RELIC** (local-first C99 inference engine, CPU-only). This repo tracks evidence-driven investigations: hypotheses, protocols, measurements, critiques, and small demonstrable artifacts.

## Knowledge library

Start here: [`docs/library/README.md`](docs/library/README.md) â€” consolidated findings, evidence index, reproduction notes, and a progress log with the reason for each commit.

## Problem
Local CPU inference is constrained by hardware and by bad reasoning-budget decisions. Two practical questions:

- **D1 (systems):** What actually limits TL2/Q4 decode on CPU â€” memory bandwidth, compute/accumulation, or cache/LUT access?
- **D2 (reasoning policy):** When should a local agent spend extra reasoning compute (more samples/verifications) without hurting latency or answer quality?

The goal is not big claims, but **measurable, reproducible** improvements or falsified hypotheses.

## What is being done
- Build small falsifiable hypotheses.
- Prefer real measurements over intuition; mark everything **NOT VERIFIED / BLOCKED** when not measured.
- Keep artifacts reproducible (scripts, logs, hashes, commands, tasksets).
- Use this local machine when possible (i7-6500U, 2C/4T, 32 GB) while noting target-hardware limits.

## Formulas (working model)

**D1 â€” roofline / bandwidth bound (decode, per-token matvec):**

```text
AI = FLOPs / Bytes
T_mem   = Bytes_moved / BW_sustained
T_comp  = FLOPs / FLOP_s_sustained
T_lower = max(T_mem, T_comp)
```

For a Q4-like weight (example used in notes): ~0.5625 bytes/weight => ~0.5625 GB moved per 1B-parameter matvec pass (weights only; KV/activations/overheads add traffic; measured bytes matter).

**D2 â€” budget / acceptance gate (simplified):**

```text
cost_total = tokens_gen * c_gen + n_verify * c_verify
accept if verifier_pass
abstain/stop if budget_exceeded or repeated same failure
promote policy only if accuracy_loss <= gate_acc and p95_latency/tokens <= gate_p95
```

H4 (synthetic, NOT validated): 0/126 configs passed acc+p95 gate (`p95 <= 1.20 * S1_p95`); 30/126 passed accuracy-only but hurt p95 (~1.71â€“1.75x).

## Local measured evidence (real execution, this machine)

![D1 memcpy baseline on i7-6500U](docs/cycle-0/assets/d1-memcpy-baseline-i7-6500u.svg)

- **Memcpy baseline (real, i7-6500U, 128 MiB, 21 trials, SHA256-verified):** median **7.096 GB/s**, min 0.991, max 8.819 (`docs/cycle-0/local-evidence-2026-12-23/memcpy_baseline.log`).
- **Q4 failure mode reproduced + fix verified (test-only, temp build):** original `tests/integration/test_q4_0_bench.c` (unmodified source) crashed with access violation (0xC0000005) on this i7-6500U when built against existing library objects. A temp-compiled copy with only `RelicQuantizedVec xv = {0};` passed part 1 (`[OK] Q4_0xQ8_0 avx2 == batch_avx2 ...`), then stopped only because the 3B model file was absent. Evidence: `docs/cycle-0/local-evidence-2026-12-23/q4_bench_repro.txt`. Original RELIC source not modified.

- **Original unit test (only test recompiled, no source changes):** `tests/unit/ops/test_kernels.c` recompiled with MSVC and linked against existing `build/obj_win64` library objects. Rebuilt test on this i7-6500U: **EXIT=0, PASS** (Q4_0 parity reported OK). Evidence: `docs/cycle-0/local-evidence-2026-12-23/test_kernels_rebuilt*.{log,meta.txt}`. This test does not show the earlier reported pilot failure on this build.
  - Proves: uninitialized `q8_blocks` can reproduce this failure mode in the isolated probe.
  - Does **not** prove yet: the original RELIC pilot failure root cause or full-model speedup (needs rebuild/run of original test).

## What is still not proven (important)
- D1 not closed: no original RELIC Q4/TL2 test rerun with patch + no end-to-end model benchmark on target HW.
- D2/H4 not validated: synthetic/replay only; no real logprobs/verifier latency traces from a real RELIC run.
- H-X1/H-X2/H-X3 remain NOT VERIFIED.

## Prior art / novelty check (honest)
- **Checked manually:** arXiv:2504.01005 â€” "When To Solve, When To Verify" (COLM 2025) â€” relevant to D2 candidate-first/verification budget idea; our D2 conclusion remains NOT VERIFIED for RELIC.
- **Not fully checked:** broad web/issue novelty search for the exact Q4/AVX2 uninitialized-`q8_blocks` symptom was not completed in this pass because web search returned HTTP 402. Treat the probe finding as a local reproducible debugging signal, not a claimed global novelty.

## Repository layout
- `docs/library/` â€” consolidated knowledge library (start here).
- `docs/library/theory-d1-d2.md` - theoretical consolidation (roofline, Q4/q8_blocks contract, D2 gate), with verified vs pending status.
- `docs/library/d2-closure.md` - D2 closure decision (NO-GO on synthetic data; real-trace validation pending).
- `docs/cycle-0/` â€” direction, board, cycle notes, evidence.
- `docs/cycle-0/local-evidence-2026-12-23/` â€” local real-execution evidence (probe + memcpy baseline).
- `docs/cycle-0/Track B/` â€” D1/D2 harnesses, sweeps, runbooks.
- `docs/cycle-0/Track E/` â€” protocol/checklists/scripts.
- `lean/` â€” Lean 4 formal notes/artifacts (roofline).
- `notes/` â€” lab log / rejected hypotheses.

## License
MIT (see `LICENSE`).

