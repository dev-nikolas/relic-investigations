#!/usr/bin/env python3
"""Ember (Agent D) - E-D1 supplement: answers to Ash's H-X1/E-D1 objections 2-5.

Adds to ember_rho_sensitivity.py:
  (a) IMPLIED acceptance rate r under the Leviathan model from the observed
      SAM/B1 speedup artifact (wave3, i7-6600U, Qwen2.5-Coder-1.5B, 65 tok):
          S_obs = (1 - r^(k+1)) / ((1 - r) * (k*delta + rho))
      solved for r for k in {2,3,4}, delta in {0.25,0.33,0.40}, rho in {1.0..2.0}.
      (No r was reported in ember-e-d1.txt; this closes that gap under the model.)
  (b) Full delta x k table of r* shifts for rho 1.30 -> 1.00 (objection 4).
  (c) "Stake" algebra: if the observed S_obs were explained solely by an
      inflated rho_old=1.30 vs 1.00, S at rho=1.00 would be
          S' = S_obs * (k*delta + 1.30) / (k*delta + 1.00)
      and the rho_break at which S=1 with that same implied r is
          rho_break = 1.30*S_obs - k*delta*(1 - S_obs).
  (d) Explicit restatement of the cross-host number as an UPPER BOUND.

Everything printed is MODEL / DESK ARITHMETIC over artifacts; NOT a measurement.
"""
from __future__ import annotations
import argparse, json, os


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


def implied_r(target_e: float, k: int):
    """Solve E(r,k) = target_e for r in [0,1); None if target_e >= k+1 or target_e < 1."""
    if target_e < 1.0:
        return 0.0
    if target_e >= k + 1:
        return None
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if expected_tokens(mid, k) < target_e:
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
    ap.add_argument("--ks", default="2,3,4")
    ap.add_argument("--deltas", default="0.25,0.33,0.40")
    ap.add_argument("--rhos", default="1.0,1.15,1.30,1.50,2.0")
    args = ap.parse_args()
    ks = [int(x) for x in args.ks.split(",")]
    deltas = [float(x) for x in args.deltas.split(",")]
    rhos = [float(x) for x in args.rhos.split(",")]

    wave3 = load_json(os.path.join(args.repo, "benchmarks", "results", "wave3_speedup_and_roofline_audit.json"))
    dram = load_json(os.path.join(args.repo, "benchmarks", "results", "dram_bw_and_manifest_baseline.json"))
    if wave3:
        b1 = wave3["modes"]["b1"]["median_tok_s"]
        sam = wave3["modes"]["sam"]["median_tok_s"]
        draft = wave3["modes"]["draft_05b_b_tile_4"]["median_tok_s"]
        S_obs = sam / b1
    else:
        b1 = 15.562
        sam = 13.767
        draft = 10.164
        S_obs = sam / b1
        print("(wave3 artifact not found at repo path; using values quoted in results/ember-e-d1.txt)")
    print("== E-D1 SUPPLEMENT (MODEL / DESK ARITHMETIC, NOT MEASUREMENT) ==")
    print(f"Artifact wave3: B1={b1:.3f} tok/s, SAM={sam:.3f} tok/s, draft_0.5B_B_tile_4={draft:.3f} tok/s")
    print(f"S_obs = SAM/B1 = {S_obs:.4f}  (artifact does not state k of SAM; use k in 2..4 as band)")
    print("Model: E(r,k)=(1-r^(k+1))/(1-r); S=E/(k*delta+rho); rho=c_ver/c_gen; delta=c_draft/c_gen.")

    print("\n== (a) Implied r from S_obs: solve E(r,k) = S_obs*(k*delta+rho) ==")
    for k in ks:
        print(f"-- k={k}")
        for delta in deltas:
            cells = []
            for rho in rhos:
                r = implied_r(S_obs * (k * delta + rho), k)
                cells.append(f"rho={rho:.2f}: {('%.3f' % r) if r is not None else 'impossible'}")
            print(f"  delta={delta:.2f}  " + " | ".join(cells))
    print("Reading: e.g. k=4, delta=0.33: implied r=0.603 if rho=1.30, or 0.534 if rho=1.00.")
    print("The artifact alone cannot separate r from rho; the table shows the r that WOULD make the model match S_obs.")

    print("\n== (b) Full break-even shift: r*(rho=1.30) -> r*(rho=1.00) ==")
    for k in ks:
        for delta in deltas:
            a = r_star(1.30 + k * delta, k)
            b = r_star(1.00 + k * delta, k)
            if a is not None and b is not None:
                print(f"  k={k} delta={delta:.2f}: r*(1.30)={a:.3f}  r*(1.00)={b:.3f}  shift={a-b:.3f}")
    print("Conclusion for Ash objection 4: the shift is 0.06-0.15 depending on (k,delta); not a uniform 0.08-0.15.")

    print("\n== (c) Stake of the kernel coupling (given implied r at rho_old=1.30) ==")
    print("If S_obs were caused solely by rho_old=1.30, then at rho=1.00 the same r gives:")
    print("  S' = S_obs*(k*delta+1.30)/(k*delta+1.00);  break-even rho_break = 1.30*S_obs - k*delta*(1-S_obs)")
    for k in ks:
        for delta in deltas:
            s_new = S_obs * (k * delta + 1.30) / (k * delta + 1.00)
            rho_break = 1.30 * S_obs - k * delta * (1.0 - S_obs)
            r_impl = implied_r(S_obs * (k * delta + 1.30), k)
            flag = "FLIPS to S>=1 at rho=1.00" if s_new >= 1.0 else "still <1 at rho=1.00"
            print(f"  k={k} delta={delta:.2f}: implied_r(if rho=1.30)={('%.3f' % r_impl) if r_impl is not None else 'impossible':>7}  S(rho=1.00)={s_new:.3f}  rho_break={rho_break:.3f}  -> {flag}")
    print("Caveat: identification is from ONE speedup ratio; identification of r vs rho requires the ledger (r accepted/drafted, rho measured).")

    if dram:
        active_mb = dram["manifest_reconciliation"]["bytes_breakdown"]["active_matrices_MB_decimal"]
        bw = dram["dram_read_bandwidth_bench"]["read_bw_gbps_p50"]
        logical = b1 * active_mb / 1000.0
        print("\n== (d) Cross-host weight-rate ratio restated as UPPER BOUND ==")
        print(f"wave3 host: {wave3.get('host_measured') if wave3 else 'i7-6600U'}")
        print(f"dram_bw host: {dram['environment']['cpu_reported']} (DIFFERENT host, i7-6500U)")
        print(f"logical weight rate = B1 * active_MB = {logical:.2f} GB/s (excludes KV reads, attention, lm_head extras, activations)")
        print(f"streaming read p50 on i7-6500U = {bw:.3f} GB/s")
        print(f"ratio = {logical / bw:.3f} = upper bound on weight-streaming utilization; NOT evidence that RELIC 'touches the ceiling'.")
        print("To claim proximity we need same-host streaming baseline + KV/attention counted (H-X3) + p50/IQR over >=5 reps.")
    print("\nEND. All numbers above are MODEL outputs; no live run was performed.")


if __name__ == "__main__":
    main()
