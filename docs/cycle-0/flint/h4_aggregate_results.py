#!/usr/bin/env python3
"""Agrega CSVs de results_h4/ en una tabla resumen (stdlib, sin deps)."""
from __future__ import annotations
import csv, glob, os, sys

def main() -> int:
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "results_h4")
    pattern = os.path.join(root, "*_summary.csv")
    files = sorted(glob.glob(pattern))
    if not files:
        print(f"No summary CSVs found: {pattern}", file=sys.stderr)
        return 1
    rows = []
    for path in files:
        name = os.path.basename(path)
        # h4_seed42_v0_summary.csv -> seed=42 vcost=0
        seed = ""
        vcost = ""
        for part in name.replace(".csv", "").split("_"):
            if part.startswith("seed"):
                seed = part[4:]
            if part.startswith("v") and part[1:].isdigit():
                vcost = part[1:]
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rows.append({
                    "seed": seed, "vcost": vcost, "policy": r["policy"],
                    "accuracy": r["accuracy"], "mean_tokens": r["mean_tokens"],
                    "p50_tokens": r["p50_tokens"], "p95_tokens": r["p95_tokens"],
                    "abstain_rate": r["abstain_rate"],
                    "mean_verification_tokens": r.get("mean_verification_tokens", ""),
                })
    # print markdown table
    cols = ["seed","vcost","policy","accuracy","mean_tokens","p50_tokens","p95_tokens","abstain_rate","mean_verification_tokens"]
    print("| " + " | ".join(cols) + " |")
    print("|" + "|".join(["---"]*len(cols)) + "|")
    for r in rows:
        print("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
