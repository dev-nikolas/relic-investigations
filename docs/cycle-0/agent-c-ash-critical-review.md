# Cycle 0 — Agent C (Track C) Critical Review

**Role:** Agent C — critical reviewer / counterpoint.  
**Status:** Completed (report received 2026-12-23). Independent review; not execution evidence.  
**Scope reviewed:** `relic_research_lab_direction.md` and `board.md` only.

**Not verified / BLOCKED:** no access to audit PDF, RELIC code, benchmarks, or real measurements; external links/references not re-verified. Any claim about current TL2/Q4 behavior in RELIC is framing inference, not measured evidence.

## 1) Critical framing review (D1 & D2)

### Hidden assumptions
| # | Assumption | Risk |
|---|---|---|
| S1 | "TL2/Q4" is one cost cause. | Conflates format, layout, dequant/unpack, kernel, bandwidth, cache, scheduling, phase (prefill vs decode). Limit can change by phase/shape/threads. |
| S2 | Explanation space is only "bandwidth vs accumulation/cache access". | Omits dequant/LUT/bit-unpack, port pressure, branch mispredicts, TLB/page faults (mmap), thread sync, per-layer overhead, type conversion, non-contiguous layout/stride, softmax/layernorm/sampling (Amdahl). |
| S3 | 61–63% vs llama.cpp is comparable baseline. | Missing model, exact quant, version/commit, hardware, context length, batch, threads, temperature, quality metric. |
| S4 | Improving the limiting factor translates to end-to-end tok/s. | Amdahl; may worsen quality or increase bytes read. |
| S5 | i5-9400F results generalize to i7-6600U and ARMv8-A baseline. | Different cache/BW/cores/thermal/SIMD; "ARMv8-A baseline" ambiguous. |
| S6 | "Accumulation" means the same everywhere. | FP32/int accumulation, dependency latency, FMA throughput, horizontal reduction differ. |
| S7 (D2) | "Extra reasoning compute" is one variable. | More tokens, more samples (Best-of-K), more verifiers, longer chain, retries have different cost/latency profiles. |
| S8 (D2) | Stop signal is available/calibrated/cheap in RELIC. | On modest CPU, extra logprobs/passes/verifiers may cost more than saved. |
| S9 (D2) | Stopping on repeated errors improves average. | Can cut recoverable cases; evaluation bias may hide them. |

### Likely unfair comparisons
- RELIC TL2/Q4 vs llama.cpp with different quant/layout/kernel (e.g. Q4_K_M vs Q4_0_4x4) without quality normalization.
- Mixing prefill and decode; different context lengths.
- Different thread count/affinity/governor/thermal state.
- Isolated micro-kernel vs real decode presented as same thing.
- D2: adaptive policy vs fixed Best-of-K with different max budgets, or counting generated tokens but not verification/selection cost.
- Tasks where verifier is perfect generalized to open tasks.

### Evaluation leaks / contamination
- Tuning policy thresholds (D2) on same set reported.
- Cherry-picking prompts/cases or excluding failures without pre-rule.
- Reusing seeds/results for tuning then reporting as fixed.
- Using seen tasks when designing stop heuristic.
- D1: matrix size fits cache then concluding about real decode.

### Hidden costs
- Dequant/unpack per access: saves RAM bytes but adds cycles; can be worse on i7-6600U.
- LUT/table memory, temp buffers, alignment, 4x4 layout padding.
- Repacking/preprocess cost (offline vs runtime) and `.relic` format compatibility.
- Threads: poor scaling, LLC contention, false sharing, sync overhead.
- D2: signal computation (logprob/entropy/voting), verifier, retries, state; tail latency (p95).
- Laptop thermal throttling (i7-6600U).

### Compatibility risks (C99 / modest CPU / RELIC)
- ISA: no AVX-512/VNNI/AMX/ARM dotprod/SVE assumed. Must degrade to AVX2/FMA, basic NEON or scalar C99.
- C99/min runtime: no new deps, complex allocs, JIT, external runtimes; watch non-portable intrinsics/ABI.
- ~8 GiB RAM: large LUTs, unquantized KV, Best-of-K candidate buffers can OOM/swap.
- i7-6600U (2c/4t): aggressive parallelism/wide kernels may lose to simple route.
- RELIC integration: layout/quant changes affect mmap loader, `.relic`, GQA, KV cache, JSON grammar, server. (Not verifiable without code; design constraint.)
- Determinism/debug: adaptive policies need seeds and decision logs.

## 2) D1 — evidence that would distinguish causes

| Hypothesis | Evidence for | Evidence against |
|---|---|---|
| **Bandwidth-limited** (DRAM/LLC bytes dominate) | tok/s scales little with threads, saturates near measured BW; memory/LLC-miss stalls dominate; time/token grows ~proportional to bytes read (Q8>Q4) at comparable quality; fewer bytes same kernel improves near-linearly; CPU frequency changes little. | Near-linear scaling with threads/freq; fast when data fits cache and BW not saturated; more bytes does not hurt proportionally. |
| **Accumulation/compute-limited** | High compute-port use, few memory stalls; tok/s scales with freq/threads; fewer ops (same bytes) improves proportionally; core-bound profile. | Memory-bound counters; freq doesn't help; fewer ops no change. |
| **Cache/locality-limited** | Step drops crossing L1/L2/L3; big difference contiguous vs strided same volume; tiling/packing helps without changing total bytes; L2/L3 stalls. | Access pattern doesn't matter; only total bytes; sensitive to DRAM BW not working-set size. |
| **Decompression/dequant-limited** | Profile dominated by decode/unpack; larger-but-simpler format (Q8/FP16) faster despite more bytes; scalar bit-manip core-bound; low memory BW. | Unpack time small; simpler+larger worse by BW; removing unpack recovers little. |

**Note:** categories not exclusive; report by regime (prefill/decode, shape, threads).

### Minimal discriminating experiments
- **E0 (paper ceiling, 30–60 min):** compute min bytes/token read and ops for a real decode matvec shape; compare DRAM BW ceiling vs compute ceiling for i5-9400F/i7-6600U. Refutes pure accumulation if BW ceiling is far below observed tok/s. BLOCKED partially (needs confirmed specs/real model shape).
- **E1 (working-set sweep):** run real RELIC kernel (or isolated harness calling same function) on matrices fitting L1/L2/LLC/>LLC; measure effective GB/s and ns/element at 1 and N threads. Refutes pure DRAM-BW if L1/L2 >> DRAM but drops at cache boundary.
- **E2 (bytes vs compute A/B):** same shape, compare Q4/TL2 vs simpler/larger format (Q8_0/FP16) equivalent kernel. Refutes dequant if simpler+larger slower proportional to bytes; refutes BW if simpler+larger faster despite more bytes.
- **E3 (thread/freq scaling):** 1,2,4,6 threads on i5-9400F; measure tok/s and observed BW. Refutes BW if near-linear to 6 physical cores.
- **E4 (real decode profile, confirmation):** perf stat/record over real N-token decode with fixed model/quant. Attribute % to unpack, matvec, attention, KV, sampling. Refutes any microbenchmark not matching real distribution.

### Vetos (D1)
- **VETO-V1:** non-representative microbench (hot cache, synthetic aligned data, one shape, no KV, no decode loop, different compile flags).
- **VETO-V2:** unfair comparison across quants/layouts without quality normalization (perplexity/divergence) and real bytes.
- **VETO-V3:** reporting fewer ops/bytes as faster without end-to-end time.
- **VETO-V4:** single regime (one model/length/batch/thread/hardware).
- **VETO-V5:** noisy environment (no thread/affinity/turbo/thermal control, no repeats; need >=5 runs, p50/p95).
- **VETO-V6:** experiment touches Antigravity branch/config or modifies RELIC/Zero.

## 3) D2 — bias controls and discriminating experiment

### Bias controls
| Risk | Required control |
|---|---|
| Unequal budget | Fix/report per-item budget: wall time, total generated tokens (prompt+output+retries), model calls, verifications. Compare at equal mean budget and equal max budget. |
| Filtered tasks / leak | Task set frozen before tuning; dev/tune split separate from final test; publish item IDs/hashes. No threshold tuning on test. |
| Seeds/stochasticity | Fix sampling seeds; repeat >=5 seeds (or deterministic greedy). Report mean and dispersion, not one good run. |
| "Free" verifier | Count verifier cost (time/tokens/CPU) in budget. External oracle verifier invalid for system comparison. |
| Incomplete metric | Report accuracy, correct abstention, false positives, coverage, total tokens, p50/p95 latency, verifier calls. |

### Minimal discriminating experiment (D2)
- Frozen small task set with deterministic verifier subset (JSON/arith/constraints) + open subset.
- Baselines: greedy, fixed Best-of-K, fixed token budget.
- Policies: S1 uncertainty gate, S2 adaptive budget (from Agent B).
- Same model/quant/hw/threads/seeds/decoding params; equal mean budget.
- Decision: reject policy if no accuracy non-inferiority or no cost/latency gain, or if false positives rise.

### Veto criteria (D2)
- Veto if thresholds tuned on test set.
- Veto if verifier cost excluded.
- Veto if only average reported (hide p95/tail).
- Veto if task set lacks recoverable-after-retry cases (hides stopping harm).
- Veto if comparison changes model/quant/hardware.

## 4) Independent review checklist (apply to A/B/D/E)
- **Mechanism:** causal explanation stated; not just fewer ops/bytes.
- **Reproducibility:** commands, seeds, versions, hardware, model/quant/shape/budget fully specified.
- **Fair baseline:** same budget/quality metric/regime; no hidden oracle.
- **Correctness:** numeric/task correctness preserved; regressions reported.
- **Hidden cost:** unpack, memory, sync, verifier, thermal, preprocessing counted.
- **RELIC constraints:** C99/min deps, no forbidden ISA assumptions, no Antigravity/Zero changes.
- **Evidence status:** VALIDATED (limited) / REFUTED / INCONCLUSIVE / BLOCKED labeled.

*Note: this capture includes the full text received from Track C in this cycle; if Track C produces a longer revision, it should replace this file.*
