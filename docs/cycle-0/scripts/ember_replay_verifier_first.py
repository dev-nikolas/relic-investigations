#!/usr/bin/env python3
"""Ember (Agent D) - desk replay for H-X2: verifier-first spend policy vs entropy gate.

Inputs (read-only repo artifacts under RELIC-project/benchmarks):
  results/real_logit_traces.jsonl  (40 prompts with first-token entropy/margin/verdict)
  results/bok_k1_greedy.json, bok_k1_repair2.json, bok_k1_retry2.json, bok_k4_reff.json
     (20 paired coding tasks, per-arm strict_pass / attempts / decode_tokens / wall_s)

Outputs: per-policy pass count, total wall_s, mean decode tokens, plus AUCs.
Everything printed is a REPLAY over existing artifacts, not a new model run.
Known caveats (also printed): n=20 single run; McNemar not significant; trace
`verdict` is not 1:1 with BoK `strict_pass` (different runs/candidates).
"""
from __future__ import annotations
import argparse, json, os
from collections import Counter


def load_jsonl(path: str):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_json(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def auc(values, labels) -> float | None:
    pos = [v for v, l in zip(values, labels) if l]
    neg = [v for v, l in zip(values, labels) if not l]
    if not pos or not neg:
        return None
    s = 0.0
    for p in pos:
        for n in neg:
            s += 1.0 if p > n else 0.5 if p == n else 0.0
    return s / (len(pos) * len(neg))


def deep_gate(entropy: float, margin: float, thr: float = 2.2, mg: float = 0.12) -> bool:
    return entropy >= thr or margin < mg


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=r"C:\Users\Nicolas Pachon\Desktop\Proyectos\RELIC-project")
    ap.add_argument("--results", default=None, help="override benchmarks/results dir")
    args = ap.parse_args()
    res = args.results or os.path.join(args.repo, "benchmarks", "results")

    traces = load_jsonl(os.path.join(res, "real_logit_traces.jsonl"))
    print(f"== real_logit_traces.jsonl: n={len(traces)} ==")
    print("verdicts:", dict(Counter(t["verdict"] for t in traces)))
    for cat in sorted(set(t["category"] for t in traces)):
        sub = [t for t in traces if t["category"] == cat]
        n_deep = sum(deep_gate(t["entropy"], t["top2_margin"]) for t in sub)
        print(f"  {cat}: n={len(sub)} verdicts={dict(Counter(t['verdict'] for t in sub))} deep_gate={n_deep}")
    deep_ids = [t["task_id"] for t in traces if deep_gate(t["entropy"], t["top2_margin"])]
    print("  DEEP triggered on:", deep_ids)
    code = [t for t in traces if t["category"] == "code_python"]
    lab = [t["verdict"] == "PASS" for t in code]
    print("  code_python AUC(entropy -> PASS):", round(auc([t["entropy"] for t in code], lab) or -1, 3))
    print("  code_python AUC(-margin -> PASS):", round(auc([-t["top2_margin"] for t in code], lab) or -1, 3))
    ents = sorted(t["entropy"] for t in traces)
    mars = sorted(t["top2_margin"] for t in traces)
    print(f"  entropy median={ents[len(ents)//2]:.4f} bits; margin median={mars[len(mars)//2]:.2f}; gate margin threshold=0.12")

    arms = {}
    for name in ("k1_greedy", "k1_repair2", "k1_retry2", "k4_reff"):
        j = load_json(os.path.join(res, f"bok_{name}.json"))
        arms[name] = {r["id"]: r for r in j["results"]}
        n = len(j["results"])
        passed = sum(1 for r in j["results"] if r["strict_pass"])
        wall = sum(r["wall_s"] for r in j["results"])
        tok = sum(r["decode_tokens"] for r in j["results"])
        att = sum(r["attempts"] for r in j["results"])
        print(f"{name:11s} passed={passed}/{n} wall_s={wall:.1f} mean_tokens={tok / n:.1f} mean_attempts={att / n:.2f}")

    g = arms["k1_greedy"]
    for name in ("k1_repair2", "k1_retry2", "k4_reff"):
        flips = [(i, g[i]["strict_pass"], arms[name][i]["strict_pass"]) for i in sorted(g)
                 if arms[name][i]["strict_pass"] != g[i]["strict_pass"]]
        losses = sum(1 for _, a, b in flips if a and not b)
        gains = sum(1 for _, a, b in flips if not a and b)
        print(f"  {name} vs greedy: gains(fail->pass)={gains} losses(pass->fail)={losses} flips={flips}")

    # Replay: what would an entropy-gated policy have done?
    # On these 20 coding traces the gate never opens (deep_gate = False for all), so
    # "gate opens -> k4_reff else greedy" degenerates to greedy. Print proof.
    code_traces = {t["task_id"]: t for t in traces if t["category"] == "code_python"}
    opens = sum(deep_gate(code_traces[i]["entropy"], code_traces[i]["top2_margin"]) for i in g)
    print(f"entropy-gated policy on 20 coding tasks: gate opens on {opens}/20 -> would spend extra compute on {opens} cases")
    print("verifier-first policy proxy (arm k1_repair2): spend only after a verified failure; stop on pass/unknown")


if __name__ == "__main__":
    main()
