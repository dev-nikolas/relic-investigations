# Theoretical notes (D1/D2) - grounded

Status date: 2026-12-23/25 (local evidence). Labels: VERIFIED = measured/reproduced, CODE-CONFIRMED = read in source, NOT VERIFIED = hypothesis/pending.

## D1 - memory roofline (weight-stream ceiling)

Model (idealized, weights only):
- Q4_0 footprint: `b = 0.5625 bytes/weight` (example used in notes).
- Weight bytes per token pass: `B = P * b`, where `P` is parameter count.
- Measured copy bandwidth (local): `BW_med = 7.096 GB/s` (i7-6500U, 128 MiB memcpy, 21 trials, SHA256-verified; see `docs/cycle-0/local-evidence-2026-12-23/memcpy_baseline.log`).
- Upper bound (not expected performance): `tok/s_max = BW_med / B`.

| P (params) | Bytes/pass (GB, 10^9) | Ceiling tok/s (BW_med) |
|---:|---:|---:|
| 1B | 0.5625 | 12.615 |
| 3B | 1.6875 | 4.205 |
| 7B | 3.9375 | 1.802 |
| 8B | 4.5000 | 1.577 |

Assumptions / missing costs (NOT included): KV cache traffic, activations, dequant/compute cost, cache effects, non-streaming access, OS/runtime noise. A copy benchmark is not the same as model weight-read bandwidth. These numbers are ceilings only.

## D1 - Q4/Q8 AVX2 failure mode (confirmed)

CODE-CONFIRMED (RELIC source): `src/ops/q4/matvec_q4_0_avx2.c` reads `X->q8_blocks`; if it is NULL it quantizes `float_x` into Q8 blocks, but if it is non-NULL it assumes valid pre-quantized blocks and skips quantization.

Observed/verified consequence:
- `tests/integration/test_q4_0_bench.c` declared `RelicQuantizedVec xv;` uninitialized (field `q8_blocks` indeterminate).
- Unmodified test, built against existing objects and run on i7-6500U: access violation `0xC0000005` before part 1 output (VERIFIED).
- Same test with only `RelicQuantizedVec xv = {0};` in a temp-compiled copy: part 1 PASS (`[OK] Q4_0xQ8_0 avx2 == batch_avx2 ...`), part 2 not run because 3B model file absent (VERIFIED). Project source was not modified.

Interpretation: uninitialized `q8_blocks` is a real defect for this test path. It explains crash/invalid-output class; the earlier reported pilot symptom (`ref=2.924886 avx=-0.000000`) is consistent with the same class but NOT REPRODUCED by this exact run. End-to-end fix in RELIC source remains pending.

## D2 - routing gate (theoretical, not validated)

Model:
- `J = a*delta_acc - c*delta_p95`
- Accept only if `delta_acc >= 0` and `p95 <= 1.20 * p95_S1` (H4 gate).

Observed (synthetic, local): 0/126 configs passed acc+p95; 30/126 passed accuracy-only but p95 worsened (~1.71-1.75x). NOT VALIDATED on real traces.

Theoretical implication: verification/escalation pays off only when selective (low-confidence cases) or when verifier cost is much lower than full solve cost. Candidate-first/solve-then-verify is plausible (external literature noted) but not validated for this local gate.

## What is still missing
- Apply/init fix in RELIC source and run integration part 2 with a real model (hash logged).
- Reproduce original pilot failure on original config/hardware or explain mismatch.
- Real D1 TL2/Q4 measurement on target i5-9400F.
- Real-trace D2 validation.
