#!/usr/bin/env python3
"""
Genera un resumen Markdown reproducible a partir de los CSV existentes en results_h4/.
No inventa datos: solo lee CSVs. Incluye p95 gate (s3_worstcase_*_summary.csv).

Uso:
  python make_h4_report.py --results results_h4 --out results_h4/H4_REPORT.md
"""
from __future__ import annotations
import argparse, csv, glob, os

def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def fmt(x, nd=4):
    try:
        return f"{float(x):.{nd}f}"
    except Exception:
        return str(x)

def md_table(rows, cols):
    if not rows:
        return "_(sin filas)_"
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    return "\n".join(out)

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=os.path.join(os.path.dirname(__file__), "results_h4"))
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    res = args.results

    lines = ["# H4 — Resumen reproducible (generado desde CSV)", "",
             "Fuente: CSVs en `results_h4/`. No se inventan datos. Estado: sintético / NO validado en HW real.", ""]

    # 1) S1/S2/S3 por semilla y vcost
    summary_files = sorted(glob.glob(os.path.join(res, "h4_all_seed*_summary.csv")))
    rows = []
    for path in summary_files:
        name = os.path.basename(path)
        seed = next((p[4:] for p in name.replace(".csv","").split("_") if p.startswith("seed")), "")
        vcost = next((p[1:] for p in name.replace(".csv","").split("_") if p.startswith("v") and p[1:].isdigit()), "")
        for r in read_csv(path):
            rows.append({
                "seed": seed, "vcost": vcost, "policy": r.get("policy",""),
                "accuracy": fmt(r.get("accuracy","")), "mean_tokens": fmt(r.get("mean_tokens",""),2),
                "p95_tokens": fmt(r.get("p95_tokens",""),2), "abstain_rate": fmt(r.get("abstain_rate","")),
                "mean_verification_tokens": fmt(r.get("mean_verification_tokens",""),2),
            })
    lines += ["## S1/S2/S3 por semilla y coste de verificación", "",
              md_table(rows, ["seed","vcost","policy","accuracy","mean_tokens","p95_tokens","abstain_rate","mean_verification_tokens"]),
              ""]

    # 2) Worst-case sweep (acc + p95 gate)
    wc_files = sorted(glob.glob(os.path.join(res, "s3_worstcase_*_worstcase_summary.csv")))
    for path in wc_files:
        name = os.path.basename(path)
        rs = read_csv(path)
        # show robust candidates (feasible_all_cal true) sorted
        robust = [r for r in rs if str(r.get("feasible_all_cal","")).lower() == "true"]
        robust_acc = [r for r in robust if float(r.get("worst_eval_acc_drop","1")) <= 0.005]
        robust_acc_p95 = [r for r in robust_acc if str(r.get("p95_pass_all","")).lower() == "true"]
        cols = ["value_correct_tokens","t_accept","t_verify","t_abstain","feasible_all_cal","worst_eval_acc_drop","worst_p95_ratio","p95_pass_all","mean_eval_mean_tokens","mean_eval_accuracy"]
        cols = [c for c in cols if rs and c in rs[0]]
        lines += [f"## Worst-case sweep: {name}", "",
                  f"- configs totales: {len(rs)}; feasible_all_cal: {len(robust)}; robust_acc (drop<=0.005): {len(robust_acc)}; robust_acc+p95: {len(robust_acc_p95)}", ""]
        # top 10 by (p95_pass_all desc, worst_eval_acc_drop asc, mean_eval_mean_tokens asc)
        def key(r):
            p95 = 0 if str(r.get("p95_pass_all","")).lower() == "true" else 1
            return (p95, float(r.get("worst_eval_acc_drop","9")), float(r.get("mean_eval_mean_tokens","9e9")))
        top = sorted(rs, key=key)[:10]
        lines += ["Top 10 (prioriza p95_pass_all, luego acc drop, luego mean tokens):", "", md_table(top, cols), ""]

    report = "\n".join(lines) + "\n"
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"Wrote {args.out}")
    else:
        print(report)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
