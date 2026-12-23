#!/usr/bin/env python3
"""summarize.py — resumen reproducible de resultados crudos D2 (JSONL) y D1 (CSV canonico).

Uso D2:
  python summarize.py d2 raw/d2_*.jsonl --out-json summary_d2.json --out-md summary_d2.md
Uso D1:
  python summarize.py d1 raw/d1_canonical.csv --out-json summary_d1.json --out-md summary_d1.md

D2: una linea type=run_meta y una linea type=item por (politica, semilla, item).
No re-puntua: usa verdict.strict_pass / verdict.abstained / verdict.false_positive del crudo.
D1: CSV canonico (ver protocolo, seccion de formato). Agrupa por
(engine, engine_version, model, quant, workload, shape, threads, metric, unit, stat, validity)
y calcula p50/p95 sobre los valores disponibles.
"""
import argparse, csv, json, math, os, statistics, sys
from collections import defaultdict

def pct(vals, q):
    if not vals:
        return None
    s = sorted(vals)
    if len(s) == 1:
        return s[0]
    k = max(1, math.ceil(q * len(s)))
    return s[min(k, len(s)) - 1]

def mean(vals):
    return (sum(vals) / len(vals)) if vals else None

def rnd(x, d=4):
    return None if x is None else round(float(x), d)

def wilson(k, n, z=1.959963984540054):
    """IC 95% de Wilson para una proporcion k/n."""
    if n <= 0:
        return None
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [rnd(max(0.0, centre - half)), rnd(min(1.0, centre + half))]

def mcnemar_exact(b, c):
    """p bilateral exacto de McNemar para pares discordantes b (A pasa, B falla) y c (A falla, B pasa)."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / (2.0 ** n)
    return rnd(min(1.0, 2.0 * tail), 6)

def load_d2(paths):
    metas, items = {}, defaultdict(list)
    for p in paths:
        with open(p, encoding="utf-8") as f:
            for ln, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except Exception as e:
                    sys.exit(f"[ABORT] JSON invalido en {p}:{ln}: {e}")
                if rec.get("type") == "run_meta":
                    metas[rec["run_id"]] = rec
                elif rec.get("type") == "item":
                    items[rec["run_id"]].append(rec)
                else:
                    sys.exit(f"[ABORT] type desconocido en {p}:{ln}: {rec.get('type')}")
    return metas, items

def summarize_run(meta, recs):
    n = len(recs)
    if n == 0:
        return None
    ans = [r for r in recs if not r["verdict"]["abstained"]]
    abst = [r for r in recs if r["verdict"]["abstained"]]
    correct = sum(1 for r in recs if r["verdict"]["strict_pass"])
    fp = sum(1 for r in recs if r["verdict"]["false_positive"])
    corr_abst = sum(1 for r in abst if not r["verdict"]["any_attempt_verified"])
    unnec_abst = sum(1 for r in abst if r["verdict"]["any_attempt_verified"])
    toks = [r["budget"]["completion_tokens"] for r in recs]
    ptoks = [r["budget"]["prompt_tokens"] for r in recs]
    atts = [r["budget"]["n_attempts"] for r in recs]
    lat = [r["latency_total_s"] for r in recs]
    ttft = [r["ttft_first_s"] for r in recs if r.get("ttft_first_s") is not None]
    vt = [r["budget"].get("verifier_time_s") for r in recs if r["budget"].get("verifier_time_s") is not None]
    tpot = [a.get("tpot_s") for r in recs for a in r.get("attempts", []) if a.get("tpot_s") is not None]
    rescued = sum(1 for r in recs if r["verdict"]["any_attempt_verified"] and r.get("attempts")
                  and not (r["attempts"][0]["semantic_ok"] and r["attempts"][0]["format_ok"]))
    return {
        "run_id": meta.get("run_id"), "policy": meta.get("policy"), "policy_params": meta.get("policy_params"),
        "suite_sha256": meta.get("suite_sha256"), "model": meta.get("model"), "partial": meta.get("partial"),
        "seed": meta.get("seeds"), "n_items": n,
        "strict_correct": correct, "accuracy": rnd(correct / n), "accuracy_wilson95": wilson(correct, n),
        "answered": len(ans), "coverage": rnd(len(ans) / n),
        "accuracy_answered": rnd(correct / len(ans)) if ans else None,
        "false_positives": fp, "false_positive_rate_answered": rnd(fp / len(ans)) if ans else None,
        "abstained": len(abst), "rescued_items": rescued,
        "correct_abstention_rate": rnd(corr_abst / len(abst)) if abst else None,
        "correct_abstentions": corr_abst, "unnecessary_abstentions": unnec_abst,
        "verified_any_attempt_rate": rnd(sum(1 for r in recs if r["verdict"]["any_attempt_verified"]) / n),
        "completion_tokens_mean": rnd(mean(toks), 2), "completion_tokens_p50": rnd(pct(toks, 0.50), 2),
        "completion_tokens_p95": rnd(pct(toks, 0.95), 2),
        "prompt_tokens_mean": rnd(mean(ptoks), 2), "attempts_mean": rnd(mean(atts), 2),
        "verifier_time_s_mean": rnd(mean(vt), 6),
        "latency_s_mean": rnd(mean(lat)), "latency_s_p50": rnd(pct(lat, 0.50)), "latency_s_p95": rnd(pct(lat, 0.95)),
        "ttft_s_p50": rnd(pct(ttft, 0.50)), "ttft_s_p95": rnd(pct(ttft, 0.95)),
        "tpot_s_p50": rnd(pct(tpot, 0.50)), "tpot_s_p95": rnd(pct(tpot, 0.95)),
        "items_correct": sorted(r["item_id"] for r in recs if r["verdict"]["strict_pass"]),
    }

def agg_runs(runs):
    by = defaultdict(list)
    for r in runs:
        p = r["policy_params"] or {}
        key = (r["policy"], p.get("max_total_tokens"), p.get("k"), p.get("ignore_nll", False), p.get("tau_low"))
        by[key].append(r)
    out = []
    for key, rs in sorted(by.items(), key=lambda kv: str(kv[0])):
        def mstat(field):
            vals = [r[field] for r in rs if r.get(field) is not None]
            return {"mean": rnd(mean(vals)), "std_across_runs": rnd(statistics.pstdev(vals)) if len(vals) > 1 else 0.0}
        out.append({
            "policy": key[0], "max_total_tokens": key[1], "k": key[2], "ignore_nll": key[3], "tau_low": key[4],
            "n_runs": len(rs), "n_items_per_run": rs[0]["n_items"],
            "accuracy": mstat("accuracy"), "coverage": mstat("coverage"),
            "accuracy_answered": mstat("accuracy_answered"),
            "false_positive_rate_answered": mstat("false_positive_rate_answered"),
            "correct_abstention_rate": mstat("correct_abstention_rate"),
            "completion_tokens_mean": mstat("completion_tokens_mean"),
            "completion_tokens_p95": mstat("completion_tokens_p95"),
            "attempts_mean": mstat("attempts_mean"),
            "rescued_items": mstat("rescued_items"),
            "verifier_time_s_mean": mstat("verifier_time_s_mean"),
            "tpot_s_p50": mstat("tpot_s_p50"),
            "latency_s_mean": mstat("latency_s_mean"), "latency_s_p50": mstat("latency_s_p50"),
            "latency_s_p95": mstat("latency_s_p95"), "ttft_s_p50": mstat("ttft_s_p50"),
        })
    return out

def md_d2(runs, aggs, paired=None):
    L = ["# Resumen D2 (generado por summarize.py)", "", "## Por ejecucion (politica x semilla)", "",
         "| run_id | politica | seed | n | acc | IC95 Wilson acc | cobertura | FP/respondidas | abst. correcta | rescatados | tok medias | lat p50 s | lat p95 s | TTFT p50 s | TPOT p50 s | t verif. media s |",
         "|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in runs:
        ci = r.get("accuracy_wilson95") or ["-", "-"]
        L.append(f"| {r['run_id']} | {r['policy']} | {r['seed']} | {r['n_items']} | {r['accuracy']:.3f} | [{ci[0]}, {ci[1]}] | {r['coverage']:.3f} | "
                 f"{(r['false_positive_rate_answered'] if r['false_positive_rate_answered'] is not None else float('nan')):.3f} | "
                 f"{(r['correct_abstention_rate'] if r['correct_abstention_rate'] is not None else '-')} | {r.get('rescued_items', 0)} | {r['completion_tokens_mean']} | "
                 f"{r['latency_s_p50']} | {r['latency_s_p95']} | {r['ttft_s_p50']} | {r.get('tpot_s_p50')} | {r.get('verifier_time_s_mean')} |")
    L += ["", "## Agregado entre ejecuciones (media +- desv. pob. entre semillas/ejecuciones)", "",
          "| politica | B_tok | k | ignore_nll | ejecuciones | acc (media+-sd) | cobertura | tok medias | lat p50 s | lat p95 s | TPOT p50 s | t verif. media s |",
          "|---|---:|---:|---|---:|---|---:|---:|---:|---:|---:|---:|"]
    for a in aggs:
        acc = a["accuracy"]
        L.append(f"| {a['policy']} | {a['max_total_tokens']} | {a['k']} | {a['ignore_nll']} | {a['n_runs']} | "
                 f"{acc['mean']} +- {acc['std_across_runs']} | {a['coverage']['mean']} | {a['completion_tokens_mean']['mean']} | "
                 f"{a['latency_s_p50']['mean']} | {a['latency_s_p95']['mean']} | {(a.get('tpot_s_p50') or {}).get('mean')} | {(a.get('verifier_time_s_mean') or {}).get('mean')} |")
    if paired:
        L += ["", "## Pares contra Best-of-K (mismos items y semilla; McNemar bilateral exacto sobre strict_pass)", "",
              "| politica | k | vs best_of_k k | pares semilla | b (A pasa, B falla) | c (A falla, B pasa) | delta acc (A-B) | p McNemar |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for p in paired:
            L.append(f"| {p['policy']} | {p['k']} | {p['ref_k']} | {p['paired_runs']} | {p['b']} | {p['c']} | {p['delta_accuracy']:+.4f} | {p['p_mcnemar_exact']} |")
    return "\n".join(L) + "\n"

def summarize_d1(paths):
    rows = []
    for p in paths:
        with open(p, newline="", encoding="utf-8-sig") as f:
            rows.extend(csv.DictReader(f))
    need = {"engine", "engine_version", "model", "quant", "workload", "phase", "shape", "threads", "metric", "unit", "stat", "value", "validity", "source_file"}
    if rows and not need.issubset(rows[0].keys()):
        sys.exit(f"[ABORT] faltan columnas en CSV D1: {sorted(need - set(rows[0].keys()))}")
    groups = defaultdict(list)
    for r in rows:
        try:
            val = float(r["value"])
        except Exception:
            continue
        key = (r["engine"], r["engine_version"], r["model"], r["quant"], r["host_tag"], r["target_hw"],
               r["workload"], r["phase"], r["shape"], r["threads"], r["metric"], r["unit"], r["stat"], r["validity"])
        groups[key].append(val)
    out = []
    for key, vals in sorted(groups.items()):
        d = dict(zip(["engine", "engine_version", "model", "quant", "host_tag", "target_hw", "workload", "phase",
                      "shape", "threads", "metric", "unit", "stat", "validity"], key))
        d.update({"n": len(vals), "mean": rnd(mean(vals)), "p50": rnd(pct(vals, 0.50)), "p95": rnd(pct(vals, 0.95)),
                  "min": rnd(min(vals)), "max": rnd(max(vals))})
        out.append(d)
    L = ["# Resumen D1 (generado por summarize.py)", "",
         "| engine | version | model | quant | host | target | workload | phase | shape | thr | metric | unit | stat | n | media | p50 | p95 | validity |",
         "|---|---|---|---|---|---|---|---|---|---:|---|---|---|---:|---:|---:|---:|---|"]
    for d in out:
        L.append(f"| {d['engine']} | {d['engine_version']} | {d['model']} | {d['quant']} | {d['host_tag']} | {d['target_hw']} | "
                 f"{d['workload']} | {d['phase']} | {d['shape']} | {d['threads']} | {d['metric']} | {d['unit']} | {d['stat']} | "
                 f"{d['n']} | {d['mean']} | {d['p50']} | {d['p95']} | {d['validity']} |")
    return out, "\n".join(L) + "\n"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["d1", "d2"])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--out-md", required=True)
    a = ap.parse_args()
    if a.mode == "d2":
        metas, items = load_d2(a.files)
        runs = []
        for rid, meta in metas.items():
            by_seed = defaultdict(list)
            for r in items.get(rid, []):
                by_seed[r["seed"]].append(r)
            for seed, recs in sorted(by_seed.items()):
                s = summarize_run(meta, recs)
                if s:
                    s["run_id"] = f"{rid}@s{seed}"
                    s["seed"] = seed
                    runs.append(s)
        runs.sort(key=lambda r: r["run_id"])
        aggs = agg_runs(runs)
        # Pares contra best_of_k: mismos items y misma semilla base.
        def pkey(meta):
            p = meta.get("policy_params") or {}
            return (meta.get("policy"), p.get("max_total_tokens"), p.get("k"), p.get("ignore_nll", False), p.get("tau_low"))
        pass_items = {}  # (pkey, seed) -> {item_id: pass}
        for rid, meta in metas.items():
            for rec in items.get(rid, []):
                pass_items.setdefault((pkey(meta), rec["seed"]), {})[rec["item_id"]] = bool(rec["verdict"]["strict_pass"])
        refs = sorted({k[0] for k in pass_items if k[0][0] == "best_of_k"})
        paired = []
        for pk in sorted({k[0] for k in pass_items if k[0][0] != "best_of_k"}):
            for rk in refs:
                b = c = nruns = 0
                for (key, seed), a_items in pass_items.items():
                    if key != pk:
                        continue
                    b_items = pass_items.get((rk, seed))
                    if not b_items or set(b_items) != set(a_items):
                        continue
                    nruns += 1
                    for iid, a_ok in a_items.items():
                        b_ok = b_items[iid]
                        if a_ok and not b_ok:
                            b += 1
                        elif b_ok and not a_ok:
                            c += 1
                if nruns:
                    n_items = sum(len(v) for (key, _), v in pass_items.items() if key == pk)
                    delta = (b - c) / n_items if n_items else 0.0
                    paired.append({"policy": pk[0], "k": pk[2], "ref_k": rk[2], "paired_runs": nruns,
                                   "b": b, "c": c, "delta_accuracy": round(delta, 4), "p_mcnemar_exact": mcnemar_exact(b, c)})
        payload = {"mode": "d2", "runs": runs, "aggregate": aggs, "paired_vs_best_of_k": paired}
        md = md_d2(runs, aggs, paired)
    else:
        rows, md = summarize_d1(a.files)
        payload = {"mode": "d1", "groups": rows}
    os.makedirs(os.path.dirname(os.path.abspath(a.out_json)), exist_ok=True)
    with open(a.out_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    with open(a.out_md, "w", encoding="utf-8") as f:
        f.write(md)
    print(md)

if __name__ == "__main__":
    main()
