#!/usr/bin/env python3
"""Adaptador mínimo: d2_taskset_v1.jsonl (Ash, JSONL) -> suite JSON para d2_eval.py (Manguito).

NO ejecuta modelos. Solo transforma formato. NO VERIFICADA la compatibilidad semántica
más allá del mapeo de campos (ver nota).

Uso:
  python adapt_ash_d2_to_manguito.py \
    --in d2_taskset_v1.jsonl \
    --out d2_taskset_v1_manguito_suite.json \
    --suite-id d2_taskset_v1_ash_adapted \
    --max-tokens 64

Luego (ejecución real, NO hecha aquí):
  python protocol/d2/d2_eval.py \
    --base-url http://127.0.0.1:8080/v1 \
    --model <MODEL_ID> \
    --suite d2_taskset_v1_manguito_suite.json \
    --suite-sha256 <SHA256_DEL_JSON_GENERADO> \
    --policy greedy --seeds 1 --max-total-tokens 96
"""
import argparse, hashlib, json, os, sys


def map_case(item):
    t = item.get("type")
    verifier = item.get("verifier")
    gold = item.get("gold") or {}
    expected = gold.get("value")
    if t == "json_extract":
        category, grader = "json_extract", "strict_json"
    elif t == "arith":
        category, grader = "arithmetic", "strict_int"
    elif t in ("format", "format_classify"):
        category, grader = "format", "strict_exact_case"
        expected = str(expected)
    elif t in ("factual_closed", "exact"):
        category, grader = "exact", "strict_exact_case"
        expected = str(expected)
    else:
        # fallback conservador: comparación exacta de string
        category, grader = t or "unknown", "strict_exact_case"
        expected = str(expected)
    return {
        "id": item["id"],
        "category": category,
        "grader": grader,
        "prompt": item["prompt"],
        "expected": expected,
        "max_tokens": item.get("max_tokens", 64),
        # metadata preservada (d2_eval.py la ignora; útil para auditoría)
        "split": item.get("split"),
        "tags": item.get("tags", []),
        "verifier_original": verifier,
        "gold_kind": gold.get("kind"),
        "source_type": t,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--suite-id", default="d2_taskset_v1_ash_adapted")
    ap.add_argument("--max-tokens", type=int, default=64)
    ap.add_argument("--include-split", choices=["all", "dev", "test"], default="all")
    args = ap.parse_args()

    items = []
    with open(args.inp, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    if args.include_split != "all":
        items = [i for i in items if i.get("split") == args.include_split]

    cases = []
    for it in items:
        c = map_case(it)
        c["max_tokens"] = args.max_tokens
        cases.append(c)

    suite = {
        "suite_id": args.suite_id,
        "frozen_date": "2026-12-23",
        "status": "ADAPTADO DESDE ASH d2_taskset_v1.jsonl (NO es smoke original Manguito). NO VERIFICADA ejecución end-to-end.",
        "rules": "No ajustar prompts ni equivalencias. Split original preservado en metadata de cada caso. Calibración solo en dev; test sellado.",
        "source_suite": os.path.basename(args.inp),
        "source_sha256": hashlib.sha256(open(args.inp, "rb").read()).hexdigest(),
        "cases": cases,
    }
    raw = json.dumps(suite, ensure_ascii=False, indent=2).encode("utf-8")
    with open(args.out, "wb") as f:
        f.write(raw)
    out_sha = hashlib.sha256(raw).hexdigest()
    sha_path = args.out + ".sha256"
    with open(sha_path, "w", encoding="utf-8") as f:
        f.write(out_sha + "  " + os.path.basename(args.out) + "\n")
    print(f"cases={len(cases)} out={args.out}")
    print(f"sha256={out_sha}")
    print(f"sha256_file={sha_path}")


if __name__ == "__main__":
    main()
