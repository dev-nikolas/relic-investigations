#!/usr/bin/env python3
"""Ember (Agent D) - desk sensitivity for H-X1 (kernel <-> policy coupling).

Answers: for speculative / batched verification, how much does the break-even
acceptance rate r* move when rho = c_ver(k)/c_gen (a D1 kernel property) moves?

Model (Leviathan et al. 2022, expected tokens per step with acceptance rate r):
    E(r, k) = (1 - r^(k+1)) / (1 - r)          for r < 1,  E(1, k) = k + 1
    speedup S = E(r, k) / (k * delta + rho)
    delta = c_d / c_gen (draft cost per token / target decode cost per token)
    rho   = c_ver(k) / c_gen (one target verification pass of k tokens / one decode token)

Speculation pays iff S > 1  <=>  E(r, k) > k*delta + rho.  r* is the smallest r with S >= 1.

Inputs are OPTIONAL repo artifacts (measured on other hosts); nothing is fabricated.
If artifacts are missing, the script still prints the pure analytical table.
All numbers in the table are MODEL OUTPUTS, not measurements.
"""
from __future__ import annotations
import argparse, json, math, os


def expected_tokens(r: float, k: int) -> float:
    if r >= 1.0:
        return float(k + 1)
    return (1.0 - r ** (k + 1)) / (1.0 - r)


def r_star(cost_ratio: float, k: int) -> float | None:
    """Smallest r in [0,1] with E(r,k) >= cost_ratio, or None if unreachable."""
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


def load_json(path: str):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=r"C:\Users\Nicolas Pachon\Desktop\Proyectos\RELIC-project")
    ap.add_argument("--rhos", default="1.0,1.15,1.3,1.5,2.0")
    ap.add_argument("--deltas", default="0.25,0.33,0.40")
    ap.add_argument("--ks", default="2,3,4")
    args = ap.parse_args()

    rhos = [float(x) for x in args.rhos.split(",")]
    deltas = [float(x) for x in args.deltas.split(",")]
    ks = [int(x) for x in args.ks.split(",")]

    print("== Analytical break-even acceptance r* (MODEL, not measurement) ==")
    for delta in deltas:
        for k in ks:
            cells = []
            for rho in rhos:
                r = r_star(rho + k * delta, k)
                cells.append(f"rho={rho:.2f}:{('%.2f' % r) if r is not None else 'never'}")
            print(f"delta={delta:.2f} k={k}  " + "  ".join(cells))

    print("\n== Delta r* when rho falls 1.30 -> 1.00 (k=3,4) ==")
    for delta in deltas:
        for k in ks:
            a, b = r_star(1.30 + k * delta, k), r_star(1.00 + k * delta, k)
            if a is not None and b is not None:
                print(f"delta={delta:.2f} k={k}: r*(1.30)={a:.3f}  r*(1.00)={b:.3f}  shift={a - b:.3f}")

    wave3_path = os.path.join(args.repo, "benchmarks", "results", "wave3_speedup_and_roofline_audit.json")
    dram_path = os.path.join(args.repo, "benchmarks", "results", "dram_bw_and_manifest_baseline.json")
    wave3 = load_json(wave3_path)
    dram = load_json(dram_path)
    if wave3 and dram:
        b1 = wave3["modes"]["b1"]["median_tok_s"]
        sam = wave3["modes"]["sam"]["median_tok_s"]
        draft = wave3["modes"]["draft_05b_b_tile_4"]["median_tok_s"]
        active_mb = dram["manifest_reconciliation"]["bytes_breakdown"]["active_matrices_MB_decimal"]
        bw = dram["dram_read_bandwidth_bench"]["read_bw_gbps_p50"]
        logical_b1 = b1 * active_mb / 1000.0  # GB/s
        print("\n== Artifact cross-check (wave3 on i7-6600U vs dram_bw on i7-6500U; DIFFERENT HOSTS) ==")
        print(f"wave3 host={wave3.get('host_measured')}")
        print(f"model={wave3.get('model')}")
        print(f"B1={b1:.3f} tok/s, SAM={sam:.3f} tok/s (ratio {sam/b1:.3f}), draft_0.5B_B_tile_4={draft:.3f} tok/s")
        print(f"active Q4 matrices={active_mb:.2f} MB -> B1 implied logical weight rate={logical_b1:.2f} GB/s")
        print(f"dram_bw host={dram['environment']['cpu_reported']} streaming read p50={bw:.3f} GB/s")
        print(f"logical B1 rate / streaming p50 = {logical_b1 / bw:.3f} (cross-host, upper bound: ignores KV/attention/lm_head overhead)")
        print(f"SAM/B1 observed = {sam/b1:.3f} (<1 means speculation is currently net-negative on that host)")
    else:
        print("\n(Artifacts not found at repo path; analytical table only.)")


if __name__ == "__main__":
    main()
