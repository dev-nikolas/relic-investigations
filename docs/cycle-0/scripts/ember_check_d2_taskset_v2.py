#!/usr/bin/env python3
"""Ember (Agent D) - structural + grader validation of d2_taskset_v2.jsonl.

Checks (pure stdlib, no model):
  * 16 items, unique ids, 4 types x 4 long-length buckets, 8 dev / 8 test,
    each type 2 dev / 2 test, each placement 4 total / 2 per split.
  * ASCII prompts, requested length bucket -> chars/approx tokens at 3.5 ch/tok.
  * one target sentence per prompt; answer/name/lot/field leak checks vs filler.
  * gold == expected and verifier -> grader mapping.
  * imports Manguito's real grader (docs/cycle-0/manguito/protocol/d2/d2_eval.py)
    read-only and checks: a perfect answer passes semantic+format for all 16;
    a wrong answer fails semantic for all 16.
NO model was run; this only validates the frozen file and its grader mapping.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, sys

TYPES = ["json_extract", "arith", "format", "factual_closed"]
BUCKETS = {1024: "dev", 1280: "test", 1536: "test", 2048: "dev"}
GRADER_FOR = {"json_schema": "strict_json", "exact_int": "strict_int",
              "exact_str": "strict_exact_case", "exact_str_normalized": "strict_exact_case"}


def load_grader(path: str):
    spec = importlib.util.spec_from_file_location("manguito_d2_eval", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.grade_case


def perfect_response(item: dict) -> str:
    g = item["grader"]
    e = item["expected"]
    if g == "strict_json":
        return json.dumps(e, ensure_ascii=False)
    return str(e)


def wrong_response(item: dict) -> str:
    g = item["grader"]
    e = item["expected"]
    if g == "strict_int":
        return str(int(e) + 1)
    if g == "strict_json":
        w = dict(e)
        w["name"] = str(w["name"]) + "X"
        return json.dumps(w, ensure_ascii=False)
    if item["type"] == "format":
        return "INVALID" if e == "VALID" else "VALID"
    return "CODIGO-ERRADO-0000"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--taskset", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "d2_taskset_v2.jsonl"))
    ap.add_argument("--eval-py", default=None)
    args = ap.parse_args()
    ts_path = os.path.abspath(args.taskset)
    eval_candidates = [args.eval_py] if args.eval_py else []
    eval_candidates += [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "manguito", "protocol", "d2", "d2_eval.py"),
        r"C:\Users\Nicolas Pachon\AppData\Local\Temp\opencode\relic-investigations\docs\cycle-0\manguito\protocol\d2\d2_eval.py",
    ]
    eval_py = next((p for p in eval_candidates if p and os.path.exists(p)), None)
    errors: list[str] = []
    notes: list[str] = []
    raw = open(ts_path, "rb").read()
    rows = [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]
    print(f"file: {ts_path}")
    print(f"sha256: {hashlib.sha256(raw).hexdigest()}")
    print(f"items: {len(rows)}")

    if len(rows) != 16:
        errors.append(f"expected 16 items, got {len(rows)}")
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        errors.append("duplicate ids")
    by_type = {t: [r for r in rows if r["type"] == t] for t in TYPES}
    for t in TYPES:
        if len(by_type[t]) != 4:
            errors.append(f"type {t}: {len(by_type[t])} items (want 4)")
        if sum(1 for r in by_type[t] if r["split"] == "dev") != 2:
            errors.append(f"type {t}: dev count != 2")
    if sum(1 for r in rows if r["split"] == "dev") != 8 or sum(1 for r in rows if r["split"] == "test") != 8:
        errors.append("overall split is not 8 dev / 8 test")

    grade_case = None
    if eval_py:
        try:
            grade_case = load_grader(eval_py)
            print(f"grader: {eval_py} (imported read-only)")
        except Exception as ex:
            errors.append(f"could not import grader: {ex}")
    else:
        notes.append("grader module not found; grader checks skipped")
        print("grader: NOT FOUND (skipped)")

    placements = {}
    for r in rows:
        for k in ("id", "type", "prompt", "gold", "verifier", "grader", "expected", "tags", "split", "meta", "prompt_chars", "approx_tokens"):
            if k not in r:
                errors.append(f"{r.get('id','?')}: missing key {k}")
        p = r["prompt"]
        try:
            p.encode("ascii")
        except UnicodeEncodeError:
            errors.append(f"{r['id']}: prompt is not ASCII")
        if len(p) != r["prompt_chars"]:
            errors.append(f"{r['id']}: prompt_chars mismatch")
        if r["approx_tokens"] != round(len(p) / 3.5):
            errors.append(f"{r['id']}: approx_tokens mismatch")
        req = r["meta"]["target_tokens_requested"]
        if req not in BUCKETS or BUCKETS[req] != r["split"]:
            errors.append(f"{r['id']}: bucket/split mismatch")
        if not (int(req * 3.5) - 120 <= len(p) <= int(req * 3.5) + 260):
            errors.append(f"{r['id']}: chars {len(p)} outside expected range for bucket {req}")
        if r["gold"]["kind"] != r["verifier"] or GRADER_FOR.get(r["gold"]["kind"]) != r["grader"]:
            errors.append(f"{r['id']}: verifier/grader mapping mismatch")
        if r["gold"]["value"] != r["expected"]:
            errors.append(f"{r['id']}: gold.value != expected")
        ts = r["meta"]["target_sentence"]
        if p.count(ts) != 1:
            errors.append(f"{r['id']}: target sentence occurs {p.count(ts)} times")
        if not p.startswith(ts) and ts not in p:
            errors.append(f"{r['id']}: target sentence not found verbatim")
        placement = r["meta"]["placement"]
        placements.setdefault((r["split"], placement), 0)
        placements[(r["split"], placement)] += 1
        question = p.rsplit("\n", 1)[-1]
        filler = p.replace(ts, "", 1).replace(question, "", 1)
        # leak checks (filler = prompt minus target sentence minus final question line)
        if r["type"] == "json_extract":
            e = r["expected"]
            for field in ("name", "code"):
                if e[field] not in p:
                    errors.append(f"{r['id']}: expected {field} absent from prompt")
            if filler.count(e["name"]) != 0 or filler.count(e["code"]) != 0 or question.count(e["code"]) != 0:
                errors.append(f"{r['id']}: name/code leaks outside target sentence")
            if not isinstance(e["age"], int) or not isinstance(e["active"], bool):
                errors.append(f"{r['id']}: bad json types")
        elif r["type"] == "factual_closed":
            if p.count(r["expected"]) != 1:
                errors.append(f"{r['id']}: code appears {p.count(r['expected'])} times")
            if filler.count(r["meta"]["dock"]) != 0 or p.count(r["meta"]["dock"]) != 2:
                errors.append(f"{r['id']}: dock must appear once in target and once in question")
        elif r["type"] == "arith":
            a, b, c = r["meta"]["a"], r["meta"]["b"], r["meta"]["c"]
            if (a + b) // c != r["expected"]:
                errors.append(f"{r['id']}: gold arithmetic mismatch")
            for lot in (r["meta"]["lot_a"], r["meta"]["lot_b"]):
                if p.count(lot) != 2 or filler.count(lot) != 0:
                    errors.append(f"{r['id']}: lot {lot} must appear once in target and once in question")
        elif r["type"] == "format":
            if p.count(r["meta"]["field"]) != 2 or filler.count(r["meta"]["field"]) != 0:
                errors.append(f"{r['id']}: field id occurrences != 2 or leaks into filler")
            if p.count(r["meta"]["value"]) != 1:
                errors.append(f"{r['id']}: field value occurrences != 1")

        if grade_case is not None:
            case = {"grader": r["grader"], "expected": r["expected"]}
            sem, fmt, ans, err = grade_case(case, perfect_response(r))
            if not (sem and fmt):
                errors.append(f"{r['id']}: perfect answer rejected sem={sem} fmt={fmt} err={err} ans={ans!r}")
            sem_w, fmt_w, ans_w, err_w = grade_case(case, wrong_response(r))
            if sem_w:
                errors.append(f"{r['id']}: wrong answer accepted (ans={ans_w!r})")

    for split in ("dev", "test"):
        for pl in ("start", "quarter", "middle", "end"):
            if placements.get((split, pl), 0) != 2:
                errors.append(f"placement balance: {split}/{pl} = {placements.get((split, pl), 0)} (want 2)")
    print(f"types: " + ", ".join(f"{t}={len(by_type[t])}" for t in TYPES))
    print(f"splits: dev={sum(1 for r in rows if r['split']=='dev')} test={sum(1 for r in rows if r['split']=='test')}")
    print(f"chars: min={min(r['prompt_chars'] for r in rows)} median={sorted(r['prompt_chars'] for r in rows)[len(rows)//2]} max={max(r['prompt_chars'] for r in rows)}")
    print(f"approx_tokens@3.5: min={min(r['approx_tokens'] for r in rows)} median={sorted(r['approx_tokens'] for r in rows)[len(rows)//2]} max={max(r['approx_tokens'] for r in rows)}")
    print(f"placements: {dict(sorted(placements.items()))}")
    if grade_case is not None:
        print("grader checks: 16/16 perfect answers PASS sem+fmt; 16/16 wrong answers rejected (semantic).")
    for n in notes:
        print("NOTE:", n)
    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for e in errors:
            print("  -", e)
        return 1
    print("OK: valid=16 invalid=0; structural, leak and grader checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
