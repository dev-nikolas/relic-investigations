#!/usr/bin/env python3
"""
s3_cost_aware_sweep.py — RELIC lab (Flint)
Barrido S3 (cost-aware) con split calibración/evaluación.

Pregunta: ¿S3 puede no perder accuracy vs S1 (bajo coste de verificador caro)
calibrando value_correct_tokens/umbrales en CAL y evaluando en EVAL?
Resultado esperado honesto: puede ser negativo; documentarlo es útil.

Sin dependencias externas.
"""
from __future__ import annotations
import argparse, csv, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import d2_policy_sim as sim

def eval_s3(items, k_max, t_accept, t_verify, t_abstain, vcost, vms, value_correct_tokens):
    dec = [sim.policy_s3_cost_aware(it, k_max=k_max, t_accept=t_accept, t_verify=t_verify,
            t_abstain=t_abstain, verification_cost_tokens=vcost, verification_cost_ms=vms,
            value_correct_tokens=value_correct_tokens) for it in items]
    return sim.summarize(dec)

def eval_grid_for_seed(seed, n_cal, n_eval, k_fixed, k_max, vcost, max_acc_drop, max_p95_ratio=1.20):
    rng_cal = random.Random(seed)
    rng_eval = random.Random(seed + 10007)
    cal = sim.make_trace(rng_cal, n=n_cal, max_attempts=max(k_fixed, k_max))
    ev = sim.make_trace(rng_eval, n=n_eval, max_attempts=max(k_fixed, k_max))
    s1_cal = sim.summarize([sim.policy_s1_fixed_best_of_k(it, k=k_fixed) for it in cal])
    s1_eval = sim.summarize([sim.policy_s1_fixed_best_of_k(it, k=k_fixed) for it in ev])
    grid_v = [60, 120, 200, 400, 800, 1600, 3200]
    grid_ta = [0.70, 0.78, 0.86]
    grid_tv = [0.45, 0.55, 0.65]
    grid_tab = [0.25, 0.35]
    rows = []
    for v in grid_v:
        for ta in grid_ta:
            for tv in grid_tv:
                if tv >= ta: continue
                for tab in grid_tab:
                    if tab >= tv: continue
                    s_cal = eval_s3(cal, k_max, ta, tv, tab, vcost, 0.0, v)
                    s_eval = eval_s3(ev, k_max, ta, tv, tab, vcost, 0.0, v)
                    acc_drop_cal = s1_cal["accuracy"] - s_cal["accuracy"]
                    acc_drop_eval = s1_eval["accuracy"] - s_eval["accuracy"]
                    p95_ratio = (s_eval["p95_tokens"] / s1_eval["p95_tokens"]) if s1_eval["p95_tokens"] else 0.0
                    p95_pass = p95_ratio <= max_p95_ratio
                    rows.append({
                        "seed": seed, "vcost": vcost,
                        "value_correct_tokens": v, "t_accept": ta, "t_verify": tv, "t_abstain": tab,
                        "cal_accuracy": s_cal["accuracy"], "cal_mean_tokens": s_cal["mean_tokens"], "cal_p95_tokens": s_cal["p95_tokens"],
                        "eval_accuracy": s_eval["accuracy"], "eval_mean_tokens": s_eval["mean_tokens"], "eval_p95_tokens": s_eval["p95_tokens"],
                        "eval_abstain_rate": s_eval["abstain_rate"],
                        "delta_acc_eval_vs_s1": s_eval["accuracy"] - s1_eval["accuracy"],
                        "delta_mean_tokens_eval_vs_s1": s_eval["mean_tokens"] - s1_eval["mean_tokens"],
                        "acc_drop_cal": acc_drop_cal, "acc_drop_eval": acc_drop_eval,
                        "feasible_cal": acc_drop_cal <= max_acc_drop,
                        "s1_eval_p95_tokens": s1_eval["p95_tokens"],
                        "p95_ratio_eval_vs_s1": p95_ratio,
                        "p95_gate_pass": p95_pass,
                        "s1_eval_accuracy": s1_eval["accuracy"], "s1_eval_mean_tokens": s1_eval["mean_tokens"],
                    })
    return rows

def main_multi(args) -> int:
    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
    all_rows = []
    per_seed = {}
    for seed in seeds:
        rows = eval_grid_for_seed(seed, args.n_cal, args.n_eval, args.k_fixed, args.k_max, args.verification_cost_tokens, args.max_acc_drop, args.max_p95_ratio)
        per_seed[seed] = rows
        all_rows.extend(rows)
    # Selección peor-caso entre semillas: config factible en CAL en TODAS las semillas y con mejor worst-case mean_tokens eval
    # clave de config
    def cfg_key(r):
        return (r["value_correct_tokens"], r["t_accept"], r["t_verify"], r["t_abstain"])
    # indexar por config
    by_cfg = {}
    for r in all_rows:
        by_cfg.setdefault(cfg_key(r), []).append(r)
    candidates = []
    for cfg, rs in by_cfg.items():
        if len(rs) != len(seeds):
            continue
        feasible_all = all(r["feasible_cal"] for r in rs)
        worst_eval_acc_drop = max(r["acc_drop_eval"] for r in rs)
        worst_p95_ratio = max(r["p95_ratio_eval_vs_s1"] for r in rs)
        p95_pass_all = all(r["p95_gate_pass"] for r in rs)
        worst_eval_mean = max(r["eval_mean_tokens"] for r in rs)
        mean_eval_mean = sum(r["eval_mean_tokens"] for r in rs) / len(rs)
        mean_eval_acc = sum(r["eval_accuracy"] for r in rs) / len(rs)
        candidates.append({
            "config": cfg, "feasible_all_cal": feasible_all,
            "worst_eval_acc_drop": worst_eval_acc_drop,
            "worst_p95_ratio": worst_p95_ratio,
            "p95_pass_all": p95_pass_all,
            "worst_eval_mean_tokens": worst_eval_mean,
            "mean_eval_mean_tokens": mean_eval_mean,
            "mean_eval_accuracy": mean_eval_acc,
            "rows": rs,
        })
    out = args.out
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    # guardar detalle
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    # guardar resumen por config
    summary_out = out.replace(".csv", "_worstcase_summary.csv")
    sum_rows = []
    for c in candidates:
        v,ta,tv,tab = c["config"]
        sum_rows.append({
            "value_correct_tokens": v, "t_accept": ta, "t_verify": tv, "t_abstain": tab,
            "feasible_all_cal": c["feasible_all_cal"],
            "worst_eval_acc_drop": c["worst_eval_acc_drop"],
            "worst_p95_ratio": c["worst_p95_ratio"],
            "p95_pass_all": c["p95_pass_all"],
            "worst_eval_mean_tokens": c["worst_eval_mean_tokens"],
            "mean_eval_mean_tokens": c["mean_eval_mean_tokens"],
            "mean_eval_accuracy": c["mean_eval_accuracy"],
        })
    sum_rows.sort(key=lambda r: (not r["feasible_all_cal"], not r["p95_pass_all"], r["worst_eval_acc_drop"], r["mean_eval_mean_tokens"]))
    with open(summary_out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(sum_rows[0].keys()))
        w.writeheader()
        w.writerows(sum_rows)

    print("# S3 worst-case-across-seeds sweep — NO VALIDADO contra trazas reales")
    print(f"# seeds={seeds} n_cal={args.n_cal} n_eval={args.n_eval} vcost={args.verification_cost_tokens} max_acc_drop={args.max_acc_drop} max_p95_ratio={args.max_p95_ratio}")
    print(f"# configs={len(candidates)} detail_csv={out} summary_csv={summary_out}")
    feasible = [c for c in candidates if c["feasible_all_cal"]]
    print(f"# feasible_all_cal={len(feasible)}")
    # elegir: factible en cal en todas Y menor worst_eval_acc_drop, luego menor mean tokens
    pool = feasible if feasible else candidates
    pool_sorted = sorted(pool, key=lambda c: (c["worst_eval_acc_drop"], c["mean_eval_mean_tokens"]))
    best = pool_sorted[0]
    v,ta,tv,tab = best["config"]
    print("## SELECTED (worst-case across seeds, acc-first)")
    print(f"  config value_correct_tokens={v} t_accept={ta} t_verify={tv} t_abstain={tab}")
    print(f"  feasible_all_cal={best['feasible_all_cal']} worst_eval_acc_drop={best['worst_eval_acc_drop']:.4f} worst_p95_ratio={best['worst_p95_ratio']:.4f} p95_pass_all={best['p95_pass_all']}")
    print(f"  worst_eval_mean_tokens={best['worst_eval_mean_tokens']:.2f} mean_eval_mean_tokens={best['mean_eval_mean_tokens']:.2f} mean_eval_accuracy={best['mean_eval_accuracy']:.4f}")
    for r in sorted(best["rows"], key=lambda x: x["seed"]):
        print(f"  seed={r['seed']} eval_acc={r['eval_accuracy']:.4f} delta_acc={r['delta_acc_eval_vs_s1']:+.4f} eval_mean_tokens={r['eval_mean_tokens']:.2f} eval_p95={r['eval_p95_tokens']:.2f} p95_ratio={r['p95_ratio_eval_vs_s1']:.3f} abstain={r['eval_abstain_rate']:.4f}")
    # robusto por accuracy
    robust = [c for c in feasible if c["worst_eval_acc_drop"] <= args.max_acc_drop]
    print(f"# robust_pass_eval_acc_all_seeds={len(robust)}")
    if robust:
        b = sorted(robust, key=lambda c: c["mean_eval_mean_tokens"])[0]
        v,ta,tv,tab = b["config"]
        print("## ROBUST_ACC (passes eval acc drop on all seeds)")
        print(f"  config value_correct_tokens={v} t_accept={ta} t_verify={tv} t_abstain={tab} worst_eval_acc_drop={b['worst_eval_acc_drop']:.4f} worst_p95_ratio={b['worst_p95_ratio']:.4f} p95_pass_all={b['p95_pass_all']} mean_eval_mean_tokens={b['mean_eval_mean_tokens']:.2f}")
    else:
        print("## ROBUST_ACC: NONE")
    # robusto por accuracy + p95 gate
    robust_p95 = [c for c in robust if c["p95_pass_all"]]
    print(f"# robust_pass_eval_acc_and_p95_all_seeds={len(robust_p95)}")
    if robust_p95:
        b = sorted(robust_p95, key=lambda c: c["mean_eval_mean_tokens"])[0]
        v,ta,tv,tab = b["config"]
        print("## ROBUST_ACC_P95 (passes eval acc + p95 gate on all seeds)")
        print(f"  config value_correct_tokens={v} t_accept={ta} t_verify={tv} t_abstain={tab} worst_eval_acc_drop={b['worst_eval_acc_drop']:.4f} worst_p95_ratio={b['worst_p95_ratio']:.4f} mean_eval_mean_tokens={b['mean_eval_mean_tokens']:.2f}")
    else:
        print("## ROBUST_ACC_P95: NONE (ninguna config pasa acc+ p95 gate en EVAL en todas las semillas)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42, help="semilla única (si no se usa --seeds)")
    ap.add_argument("--seeds", default="", help="lista de semillas separadas por coma para selección peor-caso")
    ap.add_argument("--n-cal", type=int, default=1000)
    ap.add_argument("--n-eval", type=int, default=2000)
    ap.add_argument("--k-fixed", type=int, default=3)
    ap.add_argument("--k-max", type=int, default=5)
    ap.add_argument("--verification-cost-tokens", type=int, default=20)
    ap.add_argument("--max-acc-drop", type=float, default=0.005)
    ap.add_argument("--max-p95-ratio", type=float, default=1.20, help="gate p95: eval_p95 <= s1_eval_p95 * ratio")
    ap.add_argument("--out", default="results_h4/s3_sweep.csv")
    args = ap.parse_args()

    if args.seeds.strip():
        return main_multi(args)

    rng_cal = random.Random(args.seed)
    rng_eval = random.Random(args.seed + 10007)
    cal = sim.make_trace(rng_cal, n=args.n_cal, max_attempts=max(args.k_fixed, args.k_max))
    ev = sim.make_trace(rng_eval, n=args.n_eval, max_attempts=max(args.k_fixed, args.k_max))

    s1_cal = sim.summarize([sim.policy_s1_fixed_best_of_k(it, k=args.k_fixed) for it in cal])
    s1_eval = sim.summarize([sim.policy_s1_fixed_best_of_k(it, k=args.k_fixed) for it in ev])

    print("# S3 cost-aware sweep (cal/eval split) — NO VALIDADO contra trazas reales")
    print(f"# seed={args.seed} n_cal={args.n_cal} n_eval={args.n_eval} vcost={args.verification_cost_tokens} max_acc_drop={args.max_acc_drop}")
    print("## S1 baseline (eval)")
    sim.print_summary(s1_eval)

    grid_v = [60, 120, 200, 400, 800, 1600, 3200]
    grid_ta = [0.70, 0.78, 0.86]
    grid_tv = [0.45, 0.55, 0.65]
    grid_tab = [0.25, 0.35]
    rows = []
    best = None
    for v in grid_v:
        for ta in grid_ta:
            for tv in grid_tv:
                if tv >= ta: continue
                for tab in grid_tab:
                    if tab >= tv: continue
                    s_cal = eval_s3(cal, args.k_max, ta, tv, tab, args.verification_cost_tokens, 0.0, v)
                    s_eval = eval_s3(ev, args.k_max, ta, tv, tab, args.verification_cost_tokens, 0.0, v)
                    acc_drop_cal = s1_cal["accuracy"] - s_cal["accuracy"]
                    acc_drop_eval = s1_eval["accuracy"] - s_eval["accuracy"]
                    feasible = acc_drop_cal <= args.max_acc_drop
                    row = {
                        "seed": args.seed, "vcost": args.verification_cost_tokens,
                        "value_correct_tokens": v, "t_accept": ta, "t_verify": tv, "t_abstain": tab,
                        "cal_accuracy": s_cal["accuracy"], "cal_mean_tokens": s_cal["mean_tokens"], "cal_p95_tokens": s_cal["p95_tokens"],
                        "eval_accuracy": s_eval["accuracy"], "eval_mean_tokens": s_eval["mean_tokens"], "eval_p95_tokens": s_eval["p95_tokens"],
                        "eval_abstain_rate": s_eval["abstain_rate"],
                        "delta_acc_eval_vs_s1": s_eval["accuracy"] - s1_eval["accuracy"],
                        "delta_mean_tokens_eval_vs_s1": s_eval["mean_tokens"] - s1_eval["mean_tokens"],
                        "acc_drop_cal": acc_drop_cal, "acc_drop_eval": acc_drop_eval, "feasible_cal": feasible,
                    }
                    rows.append(row)
                    if feasible:
                        key = (s_cal["mean_tokens"], -s_cal["accuracy"])
                        if best is None or key < best[0]:
                            best = (key, row)

    out = args.out
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"# sweep_rows={len(rows)} feasible={sum(1 for r in rows if r['feasible_cal'])} csv={out}")

    if best is None:
        print("## RESULTADO: NO HAY CONFIG FACTIBLE (S3 no logra no-perder-accuracy en CAL bajo este grid)")
        print("## Mejor compromiso (menor caída accuracy en cal):")
        best_effort = min(rows, key=lambda r: (r["acc_drop_cal"], r["cal_mean_tokens"]))
    else:
        print("## RESULTADO: existe config factible en CAL")
        best_effort = best[1]
    for k in ["value_correct_tokens","t_accept","t_verify","t_abstain","cal_accuracy","cal_mean_tokens","eval_accuracy","eval_mean_tokens","eval_p95_tokens","eval_abstain_rate","delta_acc_eval_vs_s1","delta_mean_tokens_eval_vs_s1"]:
        print(f"  {k}={best_effort[k]}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
