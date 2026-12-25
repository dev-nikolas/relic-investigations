# Progress Log (advance + why)

This log records what changed and why. It exists so each commit can be audited for intent, not just file diffs.

## Commit record

| Commit | Date/time context | Advance | Why |
|---|---|---|---|
| `e3e7bbe` | 2026-12-23 | Added H4 report generator script. | Make H4 summary reproducible from CSV outputs instead of hand-copied numbers. |
| `43f7593` | 2026-12-23 | Added D1/H4 verdict/checklist notes; updated lab log. | Record go/no-go state and keep blockers explicit before close. |
| `f17ed71` | 2026-12-23 | Added D1-D4 master index; logged overload retry. | Give one navigation point for cycle artifacts and record execution disruption. |
| `5d97ff8` | 2026-12-23 | Added handoff and decision log. | Preserve closeout decisions and next gates for the next cycle. |
| `5b990ef` | 2026-12-23 | Added D1 i5-9400F runbook. | Make the blocked D1 target run executable when hardware/access is available. |
| `1c53908` | 2026-12-23 | Added handoff v2, evidence checklist, status memo, review note. | Consolidate closeout state and minimum evidence requirements. |
| `9fe190b` | 2026-12-23 22:00 America/Bogota | Final cycle-0 consolidation commit. | Close the day with an honest state snapshot (no invented results). |
| `95d7a4d` | 2026-12-23 | Real local i7-6500U run of D2 simulator (synthetic data) + env note. | Move from plan-only to an actual local execution, while labeling data as synthetic. |
| `10feb1d` | 2026-12-23 | Noted real local D2 run equivalence vs prior synthetic result + D1 TODO. | Prevent misreading identical synthetic outputs as new validation; record compiler blocker. |
| `61bb73b` | 2026-12-23 | Collected one-cycle outputs; no validated advance. | Keep record of attempted cycle without promoting unverified ideas. |
| `b272d9e` | 2026-12-23 | Added real local evidence: isolated Q4 probe (20/20 pass) + memcpy baseline on i7-6500U. | Replace speculation with measured local signals; isolate a plausible failure mode. |
| `8ae797d` | 2026-12-23 | README rewritten with problem, formulas, measured evidence chart, prior-art note. | Make repo understandable to outsiders and show evidence/status honestly. |
| (this commit) | 2026-12-23 | Add knowledge library, clean names from repo docs/log, record original-test recompilation attempt. | Centralize knowledge in one place and comply with repo documentation rule (no personal/tool names in docs); keep progress/why traceable per commit. |

## Rule for future commits

Every future commit must add/update a row in this table (or an equivalent entry) with:
- what advanced,
- why the change was made,
- what remains blocked/unverified.

## 2026-12-23 - external evidence check + honest audit (local docs update)
- **Advance:** External sources were read and recorded (llama.cpp AVX2 Q4?Q8 accumulator/scale mechanism; no equivalent public report for the exact uninitialized-block-to-zero case; ToolComp and ?-bench as D2 evaluation methods). An honest audit consolidated what is demonstrated vs. hypothetical and corrected a README footprint math error (0.5625 GB per 1B weights, not 4.5 GB).
- **Why:** Prevents overclaiming novelty/causality, anchors D2 in published evaluation methods, and fixes a quantitative error that could mislead bandwidth reasoning.
- **Evidence:** `docs/cycle-0/local-evidence-2026-12-23/web-evidence.md`, `docs/cycle-0/local-evidence-2026-12-23/audit.md`, README math fix.
- **Status:** external mechanism support = VERIFIED (source read). Equivalent public bug/fix = NOT FOUND. D2 local gate validated by those methods = NO. Original RELIC test causal fix = still NO.

## 2026-12-23 - original test rebuilt and executed (test only)
- **Advance:** Recompiled only `tests/unit/ops/test_kernels.c` (MSVC) and linked it against existing `build/obj_win64` library objects; no source modified. Executed on i7-6500U: EXIT=0, PASS (Q4_0 parity reported OK). Log+SHA256 saved.
- **Why:** Tests whether the originally reported D1 failure reproduces in the original test on this machine/build.
- **Evidence:** `docs/cycle-0/local-evidence-2026-12-23/test_kernels_rebuilt.log`, `test_kernels_rebuilt_run2.log`, `test_kernels_rebuilt.meta.txt`.
- **Status:** original test PASS on this machine/build. Earlier pilot failure (ref=2.924886 avx=-0.000000) NOT REPRODUCED here; root cause remains NOT CONFIRMED.

## 2026-12-23 - D1 integration test reproduced and fixed in temp verification
- **Advance:** Built and ran the original `tests/integration/test_q4_0_bench.c` (unmodified source) against existing library objects. It crashed with access violation (0xC0000005) before part 1 output. A temp-compiled copy with only `RelicQuantizedVec xv = {0};` passed part 1: `[OK] Q4_0xQ8_0 avx2 == batch_avx2 ...` then stopped only because the 3B model file was absent (part 2).
- **Why:** Confirms the concrete failure mode (uninitialized `q8_blocks` pointer) and confirms the one-line initialization fixes that failure mode.
- **Evidence:** `docs/cycle-0/local-evidence-2026-12-23/q4_bench_repro.txt`, `d1-q4-init.patch`.
- **Status:** VERIFIED for this test/failure mode on this machine/build. Original project source NOT modified. End-to-end model performance/quality still NOT MEASURED.

## 2026-12-25 - theoretical consolidation pass (D1/D2)
- **Advance:** Consolidated theoretical D1/D2 memo with code-confirmed Q4/q8_blocks contract, measured roofline ceiling table (1B/3B/7B/8B at 7.096 GB/s, Q4_0), and explicit verified-vs-not-verified status; added roofline CSV/MD and solution audit artifacts.
- **Why:** Make the investigation state usable (formulas, ceilings, confirmed failure mode) without overclaiming end-to-end performance or D2 validation.
- **Evidence:** `docs/library/theory-d1-d2.md`, `docs/cycle-0/local-evidence-2026-12-23/roofline_q4.csv`, `roofline_q4.md`, `audit-d1-solution.md`, `q4_bench_repro.txt`, `src/ops/q4/matvec_q4_0_avx2.c` contract.
- **Status:** D1 mechanism/ceiling = local theoretical+code-confirmed; D1 end-to-end speedup = NOT VERIFIED. D2 = theoretical/synthetic only.


## 2026-12-25 - D1 integration test fix applied in RELIC source
- **Advance:** Applied the one-line fix (`RelicQuantizedVec xv = {0};`) in `RELIC-project/tests/integration/test_q4_0_bench.c` (only that change). Recompiled only that test and ran it: part 1 PASS (`[OK] Q4_0xQ8_0 avx2 == batch_avx2 ...`). Part 2 did not run because the 3B model file is not present on this machine.
- **Why:** Resolve the reproduced D1 failure mode (uninitialized q8_blocks causing AVX2 crash/invalid output).
- **Evidence:** local run output (part 1 PASS); prior repro `docs/cycle-0/local-evidence-2026-12-23/q4_bench_repro.txt`.
- **Status:** D1 integration-test crash cause fixed and verified for part 1. Part 2/end-to-end with real model still PENDING (model not available locally).

## 2026-12-25 - D2 closure (synthetic NO-GO)
- **Advance:** Team recomputed D2 gate on existing synthetic data: 0/126 configurations pass combined gate; simple selective-escalation variant also failed the gate (accuracy loss). D2 closure document added.
- **Why:** Close D2 decision honestly for available evidence and prevent further overclaiming.
- **Evidence:** `docs/library/d2-closure.md`, `docs/cycle-0/metrics/tasksets/d2_taskset_v1.jsonl`, `docs/cycle-0/Track B/results_*`, `docs/cycle-0/metrics/s3_worstcase_p95gate_*.csv`.
- **Status:** CLOSED as NO-GO on synthetic data. NOT VALIDATED on real traces.
