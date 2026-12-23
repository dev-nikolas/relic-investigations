#!/usr/bin/env python3
"""
d2_threshold_sweep.py — RELIC lab (Agent B / Flint)
Barrido de umbrales para S2 con split calibración/evaluación (anti-fuga).

Motivación (H4): los umbrales de S2 no deben elegirse sobre el mismo set de
evaluación. Este script genera dos trazas sintéticas independientes (calibración
y evaluación), busca umbrales en calibración bajo una restricción, y reporta el
resultado en evaluación.

Estado: NO VALIDADO contra trazas reales. Sin dependencias externas.

Uso:
    python d2_threshold_sweep.py --seed 42 --n-cal 1000 --n-eval 2000
"""
from __future__ import annotations

import argparse
import os
import random
import sys
from typing import Dict, List

# Permite ejecutar desde cualquier cwd (importa el módulo hermano).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import d2_policy_sim as sim


def eval_policy(items: List[sim.Item], k_max: int, t_accept: float, t_verify: float, t_abstain: float,
                verification_cost_tokens: int = 0, verification_cost_ms: float = 0.0) -> Dict[str, object]:
    dec = [sim.policy_s2_adaptive(it, k_max=k_max, t_accept=t_accept,
                                  t_verify=t_verify, t_abstain=t_abstain,
                                  verification_cost_tokens=verification_cost_tokens,
                                  verification_cost_ms=verification_cost_ms) for it in items]
    return sim.summarize(dec)


def sweep(cal_items: List[sim.Item], eval_items: List[sim.Item], k_fixed: int, k_max: int,
          max_acc_drop: float, verification_cost_tokens: int = 0, verification_cost_ms: float = 0.0) -> None:
    # Baselines
    s1_cal = sim.summarize([sim.policy_s1_fixed_best_of_k(it, k=k_fixed) for it in cal_items])
    s1_eval = sim.summarize([sim.policy_s1_fixed_best_of_k(it, k=k_fixed) for it in eval_items])

    print("# D2 threshold sweep (calibration/eval split) — NO VALIDADO contra trazas reales")
    print(f"# k_fixed={k_fixed} k_max={k_max} max_acc_drop={max_acc_drop} "
          f"verification_cost_tokens={verification_cost_tokens} verification_cost_ms={verification_cost_ms}")
    print("## baseline S1 (cal)")
    sim.print_summary(s1_cal)
    print("## baseline S1 (eval)")
    sim.print_summary(s1_eval)

    best = None  # (mean_tokens, params, cal_summary)
    grid_t_accept = [0.70, 0.75, 0.78, 0.82, 0.86, 0.90]
    grid_t_verify = [0.40, 0.50, 0.55, 0.60, 0.65]
    grid_t_abstain = [0.25, 0.35, 0.45]

    rows = []
    for ta in grid_t_accept:
        for tv in grid_t_verify:
            if tv >= ta:
                continue
            for tab in grid_t_abstain:
                if tab >= tv:
                    continue
                s_cal = eval_policy(cal_items, k_max, ta, tv, tab, verification_cost_tokens, verification_cost_ms)
                acc_drop = s1_cal["accuracy"] - s_cal["accuracy"]
                feasible = acc_drop <= max_acc_drop
                rows.append((feasible, s_cal["mean_tokens"], ta, tv, tab, s_cal, acc_drop))
                if feasible:
                    key = (s_cal["mean_tokens"], -s_cal["accuracy"])
                    if best is None or key < (best[0]["mean_tokens"], -best[0]["accuracy"]):
                        best = (s_cal, (ta, tv, tab))

    print(f"## grid evaluated={len(rows)} feasible={sum(1 for r in rows if r[0])}")
    if best is None:
        print("## no feasible S2 config under constraint; report best-effort on eval for default")
        ta, tv, tab = 0.78, 0.55, 0.35
    else:
        s_cal_best, (ta, tv, tab) = best
        print(f"## selected on CAL: t_accept={ta} t_verify={tv} t_abstain={tab}")
        print("## selected config (cal)")
        sim.print_summary(s_cal_best)

    # Evaluar en EVAL (sin tocar umbrales)
    s_eval = eval_policy(eval_items, k_max, ta, tv, tab, verification_cost_tokens, verification_cost_ms)
    print(f"## selected on CAL evaluated on EVAL: t_accept={ta} t_verify={tv} t_abstain={tab}")
    sim.print_summary(s_eval)
    print("## delta S2(eval)-S1(eval)")
    print(f"  accuracy_delta={s_eval['accuracy'] - s1_eval['accuracy']:+.4f}")
    print(f"  mean_tokens_delta={s_eval['mean_tokens'] - s1_eval['mean_tokens']:+.2f}")
    print(f"  p95_tokens_delta={s_eval['p95_tokens'] - s1_eval['p95_tokens']:+.2f}")
    print(f"  abstain_rate_delta={s_eval['abstain_rate'] - s1_eval['abstain_rate']:+.4f}")
    print("# NOTA: umbrales elegidos en CAL, reportados en EVAL. Sigue siendo sintético.")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n-cal", type=int, default=1000)
    ap.add_argument("--n-eval", type=int, default=2000)
    ap.add_argument("--k-fixed", type=int, default=3)
    ap.add_argument("--k-max", type=int, default=5)
    ap.add_argument("--max-acc-drop", type=float, default=0.005, help="caída máxima de accuracy permitida en CAL (pp en fracción)")
    ap.add_argument("--verification-cost-tokens", type=int, default=0, help="coste verificador por comparación (H4)")
    ap.add_argument("--verification-cost-ms", type=float, default=0.0)
    args = ap.parse_args()

    rng_cal = random.Random(args.seed)
    rng_eval = random.Random(args.seed + 10007)
    cal = sim.make_trace(rng_cal, n=args.n_cal, max_attempts=max(args.k_fixed, args.k_max))
    ev = sim.make_trace(rng_eval, n=args.n_eval, max_attempts=max(args.k_fixed, args.k_max))
    sweep(cal, ev, k_fixed=args.k_fixed, k_max=args.k_max, max_acc_drop=args.max_acc_drop,
          verification_cost_tokens=args.verification_cost_tokens,
          verification_cost_ms=args.verification_cost_ms)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
