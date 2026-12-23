#!/usr/bin/env python3
"""Ember (Agent D) - desk model for H-X3: verification cost as a function of
context length L and KV-cache / attention layout asymmetry in RELIC.

ALL OUTPUTS ARE MODEL + ARITHMETIC OVER CODE-CONSTANTS AND ONE REPO ARTIFACT.
They are NOT measurements on a live model. `arch` comes from the manifest
reconciliation of benchmarks/results/dram_bw_and_manifest_baseline.json
(Qwen2.5-Coder-1.5B analytical Q4_0_FP16_4X4). Cache sizes (L1D 32 KiB, L2
256 KiB/core, L3 4 MB i7-6600U / 9 MB i5-9400F) are public specs listed by
Spark's roofline note; they are not re-read from hardware here.

Code facts the model encodes (commit 3f3440e of RELIC-project):
  * KV cache is int8 with ONE float scale per (layer, pos):
      k_cache[layer][pos][kv_dim] int8, v_cache same, k_scales/v_scales float
      => bytes/token/layer = 2*kv_dim + 8   (model_attn.c:128-134,
         model_prefill_layer.c:112-118, model_buffers_os.c:99-105)
  * Decode (B=1) attention is GQA-grouped: reads each KV-head slice once and
    serves all kv_mul Q heads from it (model_attn_gqa.c:22-114, "R6").
  * Batch verification (relic_model_verify_batch_logits -> prefill_batch) has a
    head-outer loop: for each query position b, for each of num_heads Q heads,
    scan all ti in [0, seq_len) reading K (128 B) + k_scale and V (128 B) +
    v_scale (model_prefill_attn.c:47-109). It is NOT GQA-grouped, so KV bytes
    loaded scale with num_heads * sum_b(seq_len_b), ~kv_mul*B times decode.
"""
from __future__ import annotations
import argparse, json, os

ARCH = dict(layers=28, hidden=1536, inter=8960, heads=12, kv_heads=2, head_dim=128, vocab=151936)
KV_DIM = ARCH["kv_heads"] * ARCH["head_dim"]          # 256
KV_BYTES_PER_TOK_LAYER = 2 * KV_DIM + 8                # K + V int8 + 2 float scales = 520
KV_BYTES_PER_TOK = ARCH["layers"] * KV_BYTES_PER_TOK_LAYER  # 14,560 B
W_BYTES = 868_257_792                                  # active matrices (artifact)
L2_BYTES = 256 * 1024
L3_6600U = 4 * 1024 * 1024
L3_9400F = 9 * 1024 * 1024


def kv_read_per_entry() -> int:
    """Bytes read per (head or kv_head, ti) in either attention path: K+V+2 scales."""
    return 2 * ARCH["head_dim"] + 8


def decode_kv_bytes(L: int) -> int:
    """B=1 GQA-grouped decode attention KV loads at context L (cached positions L; seq_len=L+1)."""
    return ARCH["layers"] * ARCH["kv_heads"] * (L + 1) * kv_read_per_entry()


def batch_kv_bytes(L: int, B: int) -> int:
    """Batch verification attention KV loads for B query tokens starting at context L (current layout)."""
    total = 0
    for b in range(B):
        total += ARCH["layers"] * ARCH["heads"] * (L + b + 1) * kv_read_per_entry()
    return total


def grouped_batch_kv_bytes(L: int, B: int) -> int:
    """Hypothetical KV-grouped/tiled batch attention: fetch each KV row once per KV head per tile."""
    return ARCH["layers"] * ARCH["kv_heads"] * (L + B) * kv_read_per_entry()


def expected_tokens(r: float, k: int) -> float:
    if r >= 1.0:
        return float(k + 1)
    return (1.0 - r ** (k + 1)) / (1.0 - r)


def r_star(cost_ratio: float, k: int):
    if expected_tokens(0.0, k) >= cost_ratio:
        return 0.0
    if expected_tokens(1.0, k) < cost_ratio:
        return None
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if expected_tokens(mid, k) < cost_ratio:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--alpha", default="0.15,0.30,0.50,1.00",
                    help="cost of 1 KV-load byte relative to 1 weight byte (L3 discount); model parameter")
    ap.add_argument("--delta", type=float, default=0.33)
    ap.add_argument("--ks", default="3,4")
    ap.add_argument("--Ls", default="128,256,512,1024,2048,4096")
    args = ap.parse_args()
    alphas = [float(x) for x in args.alpha.split(",")]
    ks = [int(x) for x in args.ks.split(",")]
    Ls = [int(x) for x in args.Ls.split(",")]
    delta = args.delta

    print("== H-X3 desk model: KV bytes, layout asymmetry, context length ==")
    print(f"arch={ARCH}")
    print(f"KV int8 bytes/token/layer={KV_BYTES_PER_TOK_LAYER}  bytes/token(all layers)={KV_BYTES_PER_TOK} ({KV_BYTES_PER_TOK/1024:.1f} KiB)")
    print(f"active weight bytes={W_BYTES} ({W_BYTES/1e6:.2f} MB decimal)")
    print(f"KV per layer fits L2(256 KiB) up to L~{(L2_BYTES)//KV_BYTES_PER_TOK_LAYER} tokens; "
          f"fits L3 4 MB up to L~{L3_6600U//KV_BYTES_PER_TOK_LAYER}; L3 9 MB up to L~{L3_9400F//KV_BYTES_PER_TOK_LAYER}")
    print(f"total KV footprint exceeds L3 4 MB at L~{L3_6600U//KV_BYTES_PER_TOK} tokens; 9 MB at L~{L3_9400F//KV_BYTES_PER_TOK} tokens")

    print("\n== Per-pass KV bytes loaded by attention (bytes) ==")
    print("L      decode(B=1,grouped)  verify(B=4,current)  verify(B=4,grouped-hyp)  verify/weights  verify/grouped")
    for L in Ls:
        d = decode_kv_bytes(L)
        v = batch_kv_bytes(L, 4)
        g = grouped_batch_kv_bytes(L, 4)
        print(f"{L:<6d} {d:>14,d} {v:>22,d} {g:>24,d} {v/W_BYTES:>15.3f} {v/g:>15.1f}x")

    print("\n== Break-even context lengths for verify pass (B=4, k=3): KV-load bytes = q * weight bytes ==")
    for q in (0.10, 0.25, 0.50, 1.00):
        # 88704 * (4L+10) = q * W  -> L = (q*W/88704 - 10)/4
        per_ti_all = ARCH["layers"] * ARCH["heads"] * kv_read_per_entry()
        L = (q * W_BYTES / per_ti_all - 10.0) / 4.0
        print(f"q={q:.2f} -> L~{L:.0f} tokens (current layout); grouped-hyp would need L~{(q*W_BYTES/ (ARCH['layers']*ARCH['kv_heads']*kv_read_per_entry()) - 4):.0f}")

    print(f"\n== Threshold r*_k(delta={delta}) as rho grows with context (rho(L)=1+alpha*q(L,B=4)) ==")
    for alpha in alphas:
        print(f"-- alpha={alpha:.2f} (KV byte costs alpha x a weight byte)")
        for k in ks:
            row = []
            for L in Ls:
                q = batch_kv_bytes(L, 4) / W_BYTES
                rho = 1.0 + alpha * q
                r = r_star(rho + k * delta, k)
                row.append(f"L={L}: rho={rho:.3f} r*={r:.3f}" if r is not None else f"L={L}: rho={rho:.3f} r*=never")
            print(f"  k={k}: " + " | ".join(row))
            base = r_star(1.0 + alpha * batch_kv_bytes(Ls[0], 4) / W_BYTES + k * delta, k)
            for L in Ls:
                rr = r_star(1.0 + alpha * batch_kv_bytes(L, 4) / W_BYTES + k * delta, k)
                if base is not None and rr is not None and L in (512, 1024, 2048, 4096):
                    print(f"      shift vs L={Ls[0]}: L={L} dr*={rr-base:+.3f}")
            if len(ks) and len(Ls):
                g_rho = 1.0 + alpha * grouped_batch_kv_bytes(Ls[-1], 4) / W_BYTES
                g_r = r_star(g_rho + k * delta, k)
                c_r = r_star(1.0 + alpha * batch_kv_bytes(Ls[-1], 4) / W_BYTES + k * delta, k)
                if g_r is not None and c_r is not None:
                    print(f"      at L={Ls[-1]}: current-layout r*={c_r:.3f} (rho={1.0 + alpha * batch_kv_bytes(Ls[-1], 4) / W_BYTES:.3f}) vs grouped-hyp r*={g_r:.3f} (rho={g_rho:.3f})  recovered={c_r - g_r:+.3f}")

    print("\n== Reading guide (model outputs, NOT measurements) ==")
    print("- Current batch attention loads ~kv_mul*B = 24.4x more KV bytes than grouped decode at B=4.")
    print("- Whether those bytes are DRAM or L3 matters: alpha is a free parameter (0.15=L3-fast .. 1.0=DRAM-like).")
    print("- Hypothesis H-X3 is only about the SLOPE of rho_k(L); it is refuted if live c_ver(k,L=2048)/c_ver(k,L=128) <= 1.05 or")
    print("  if grouped batch attention recovers <10% of the verify pass time at L=2048 (see H-X3 doc, E-D3).")


if __name__ == "__main__":
    main()
