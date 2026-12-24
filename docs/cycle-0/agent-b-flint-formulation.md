# Cycle 0 — Agent B (Track B) Formulation

**Role:** Agent B — mathematical/computational formulation and solution design.  
**Status:** Completed (report received 2026-12-23). Not executed/benchmarked (NO VERIFICADA).

## Sources read
- `relic_research_lab_direction.md`
- `board.md`

No benchmarks executed; no code modified. The 61–63% vs llama.cpp figure is treated as a documented audit result, not a measurement.

## D1 — What really limits TL2/Q4 on CPU (bandwidth vs accumulation/cache access)?

### Formulation (roofline, decode batch=1)
For a linear layer `y = dequant(W_q) · x`, decode reads weights ~once per generated token.
- `N = m*n`, quantization `b=4` bits, group `g` (e.g. 32), group overhead `s_g` bytes.
- Bytes moved (minimum): `B_w ≈ N*b/8 + (N/g)*s_g` (+ LUT/metadata if TL2 uses table).
- Work: `Ops_mac ≈ 2*N` (+ dequant/unpack/LUT cost `Ops_dq`, ISA/format dependent).
- Arithmetic intensity: `AI = Ops_mac / B_total` ≈ 3–4 ops/byte (order of magnitude), below typical CPU ridge point => memory-bound hypothesis by default, **not conclusive** because of cache/LUT effects.

Roofline: `t >= max(B_total / BW_eff(W), Ops_eff / Peak)`; `tok/s ~ 1 / sum_l t_l`. `BW_eff(W)` is effective bandwidth at working set (L1/L2/L3/DRAM), not peak.

### Invariants/costs
- Traffic: `B_total = B_w + B_x + B_y + B_lut`; decode makes `B_x,B_y` small.
- Accumulation: dot-product reduction; poor register/SIMD accumulation causes spills/dependency latency.
- Cache/LUT: indexed lookups/gather/desalignment may dominate even if bytes drop.
- Numeric error: quantization error per group + accumulation error (fp32 vs fp16). Correctness invariant: `||y_q - y_ref||/||y_ref||` bounded on fixed test; no speedup at correctness cost.
- Assumptions (declared): batch=1 decode; weights stream outside L2/L3 for large models; fixed threads; no AVX-512/VNNI/dotprod.

### Comparable solutions
**S1 (simple diagnostic) — 3-rung roofline microbenchmark.**
- Measure (a) sequential read BW for sizes {L1,L2,L3,>L3}, (b) compute peak FMA/int, (c) real Q4/TL2 kernel on same shapes.
- Causal decision: BW-saturated if `BW_obs_kernel >= 0.70*BW_stream(W)` and low compute utilization; compute/accumulation if low BW and dependency-bound; cache/LUT if sharp drop crossing L2/L3 or with LUT-index randomization.
- Low cost, isolated; limitation: not end-to-end.

**S2 (comparative) — two-kernel ablation + memcpy ceiling.**
- Same shape/data: (K_ref) scalar dequant+dot; (K_tl2) current TL2/LUT; (K_mem) memcpy weights + trivial sum (byte-move ceiling). Optional conservative mitigation (K_block): cache-blocked/contiguous panel layout reusing `x` in registers without changing bits.
- Prediction: `t_tl2 ≈ t_mem + δ` => BW dominates. `t_tl2 >> t_mem` but low observed BW => dequant/LUT/accumulation/non-sequential access dominates. `K_block` improves stalls without changing `B_w` => cache/reuse issue.

### Minimal portable pseudocode (C99)
```c
// D1 microbench: measure BW and kernel; repeat R times, median.
struct Res { double bytes, sec, gb_s, gops; };

Res bench_memcpy(uint8_t* buf, size_t W, int R) {
  tic(); for(int r=0;r<R;r++) acc += sum(buf,W); toc();
  return {.bytes=W*R, .sec=dt, .gb_s=(W*R/dt)/1e9};
}

Res bench_q4_dot(const q4_block* Wq, const float* x, float* y,
                 int m,int n,int g,int R) {
  tic(); for(int r=0;r<R;r++) q4_matvec(Wq,x,y,m,n,g); toc();
  return {.bytes=B_total*R, .sec=dt, .gb_s=B_total*R/dt/1e9, .gops=2.0*m*n*R/dt/1e9};
}
// Compare: K_mem vs K_ref scalar vs K_tl2 vs K_block.
// Record: W size, threads=1/N, pinning, CPU freq/governor if available.
```

### Pre-registered benchmark / rejection criteria
- Environment: HW (i5-9400F/i7-6600U/ARMv8-A), OS, compiler/flags, fixed CPU governor, threads, affinity, `R>=10`, median+p95.
- Cases: sizes in L2/L3/>L3 and one real layer shape.
- Metrics: GB/s, ns/element, cycles if available, correctness checksum vs fp32.
- **H1 accepted (BW dominates):** `BW_obs(K_tl2) >= 0.70 * BW_stream(W)` on >L3 AND `t_tl2 <= 1.20 * t_mem(B_w)` AND near-linear scaling with bytes outside cache.
- **H1 rejected (compute/LUT/access dominates):** `BW_obs(K_tl2) < 0.40 * BW_stream(W)` while `t_tl2 > 1.5 * t_mem(B_w)` and counters/profile show execution stalls (or L1->L2 degrades more than sequential BW).
- **Inconclusive:** between thresholds or thread/freq-sensitive.
- **Correctness gate:** `max_abs_err(y_q,y_ref_fp32)` and cosine >= layer-defined threshold; failure invalidates speed result.

**Status:** NO VERIFICADA (no measurement on target hardware).

## D2 — When to spend extra local reasoning compute without hurting latency/accuracy?

### Formulation
Per-request state: `s = (x, task_type, remaining_budget B, cheap_signals z)`. Policy `π(s) -> {ACCEPT, GENERATE_MORE, VERIFY, ABSTAIN, STOP}`.
Objective: maximize `E[utility(y;x)]` subject to `E[cost] <= B` and `p95(latency) <= L`.
Cost: `C = n_gen * c_gen(T_out) + n_ver * c_ver(T_in) + c_fixed`; `c_gen` dominates on CPU decode.
Cheap signals: mean NLL/logprob of greedy answer, top1-top2 margin, length, format/grammar compliance, deterministic verifier pass/fail/NA, cheap self-consistency only if budget allows.

### Comparable policies
**S1 (simple) — uncertainty gate + fixed step budget.**
- Generate 1 greedy answer `y1`, compute `u=mean_nll(y1)` + `v=deterministic_verifier(y1)`.
- If `v==pass` and `u <= τ_low`: ACCEPT.
- If `v==fail` and repairable and budget allows: one repair attempt, verify; if second fail ABSTAIN/STOP.
- If `u >= τ_high` or task marked hard: escalate to `k=2` only if budget allows; pick by verifier or lower NLL.
- Never exceed `B_max`.

**S2 (comparative) — signal-adapted budget vs fixed Best-of-K.**
- Assign `k(x) ∈ {1,2,3}` by `u` and task type, with `E[k] <= k_fixed`. For `k>1` use diverse sampling (fixed temp) + verifier; early stop if two answers agree and pass verifier.
- Baselines (same limits): greedy (k=1), fixed Best-of-K, fixed token budget cutoff. Same model/quant/hw/decoding params.

### Metrics/protocol
- Quality: accuracy, correct abstention rate, false positives, coverage.
- Cost: total generated tokens, p50/p95 latency, verifier calls, end-to-end tok/s.
- Correctness: deterministic verifier when available; tasks without verifier marked limited.
- Protocol: frozen task set by type; fixed seeds; log prompts/config; dev (calibrate τ) separate from test.

### Pseudocode (S1)
```python
def decide(x, model, verifier, B_tokens, tau_lo, tau_hi):
    y1, nll1 = generate(model, x, mode="greedy", max_tokens=B_tokens)
    v = verifier(x, y1)  # pass/fail/na
    if v == "pass" and nll1 <= tau_lo:
        return accept(y1, cost=tokens(y1))
    if v == "fail" and is_repairable(v) and budget_left(B_tokens, y1) > MIN:
        y2, _ = generate(model, x, mode="repair", max_tokens=MIN)
        v2 = verifier(x, y2)
        return accept(y2) if v2=="pass" else abstain(cost=tokens(y1)+tokens(y2))
    if (nll1 >= tau_hi or v == "fail") and budget_left(B_tokens, y1) >= MIN:
        y2, nll2 = generate(model, x, mode="sample", max_tokens=MIN, seed=2)
        pick = best_verified([y1,y2], verifier, [nll1,nll2])
        return accept(pick) if pick else abstain()
    return accept(y1) if v != "fail" else abstain()
```

### Pre-registered rejection criteria
- **S1 accepted (candidate):** vs fixed Best-of-K at same mean budget, accuracy non-inferior (Δacc >= -1.0 pp) AND >=10% reduction in mean tokens or p50 latency, AND false positives do not increase >2.0 pp.
- **S1 rejected:** loses >1.0 pp accuracy at equal cost, or increases false positives >2.0 pp, or gain disappears with fixed seeds/hardware.
- **S2 rejected:** adaptive allocation does not beat fixed budget at equal `E[tokens]` (within seed noise).
- **Mandatory ablation:** remove verifier; remove NLL signal; compare against always-escalate / never-escalate. If benefit depends only on verifier, reasoning policy is not the cause.

**Status:** NO VERIFICADA (no execution on target hardware; no frozen task set; τ requires dev set).

### Real-measurement dependencies / risks
- NLL/entropy calibration depends on model, quantization, domain.
- `c_gen`/latency depend on real hw tok/s and length.
- Deterministic verifier exists only for a subset; open questions block accuracy metric without ground truth/verifier.
- "Stop on repeated errors" risks false negatives (a later attempt may succeed) — must measure rescue rate at k>2.
