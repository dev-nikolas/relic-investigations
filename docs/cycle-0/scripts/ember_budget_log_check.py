#!/usr/bin/env python3
"""Ember (Agent D) - validator + summariser for RELIC budget telemetry logs.

Schema: relic_budget_v1 (one JSON object per line, see
agent-d-ember-budget-telemetry-proposal.md). Pure stdlib.

Usage:
  python ember_budget_log_check.py <log.jsonl> [--md]

Exit code 0 if every line is a valid record, 1 otherwise (errors are printed;
the summary still covers valid records).
"""
from __future__ import annotations
import argparse, json, math, sys
from collections import defaultdict

POLICIES = {"P0_greedy", "P1_best_of_k", "P2_gate", "P3_verifier_first", "prod"}
VERDICTS = {"PASS", "FAIL", "UNKNOWN", "SKIP"}
STOP_REASONS = {"eos", "max_tokens", "grammar_stop", "verifier_pass", "unknown_abort", "budget_exhausted", "error"}
SIGNAL_SOURCES = {"forced", "entropy_gate", "verifier_verdict", "none"}
MODES = {"REFLEX", "DEEP"}


def is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def need(rec: dict, path: str, typ, errs: list) -> object:
    cur = rec
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            errs.append(f"missing {path}")
            return None
        cur = cur[part]
    if typ is int:
        ok = isinstance(cur, int) and not isinstance(cur, bool) and cur >= 0
    elif typ is float:
        ok = is_num(cur)
    elif typ is bool:
        ok = isinstance(cur, bool)
    elif typ is str:
        ok = isinstance(cur, str) and len(cur) > 0
    else:
        ok = isinstance(cur, typ)
    if not ok:
        errs.append(f"bad type at {path}: {type(cur).__name__}={cur!r}")
        return None
    return cur


def validate(rec: dict) -> list[str]:
    e: list[str] = []
    if not isinstance(rec, dict):
        return ["record is not an object"]
    need(rec, "schema", str, e)
    if rec.get("schema") != "relic_budget_v1":
        e.append("schema != relic_budget_v1")
    need(rec, "ts_utc", str, e)
    need(rec, "request_id", str, e)
    p = need(rec, "policy", str, e)
    if p and p not in POLICIES:
        e.append(f"policy not in {sorted(POLICIES)}")
    for f in ("mode.reasoning", "mode.force_mode"):
        need(rec, f, (int, str) if f.endswith("force_mode") else str, e)
    if rec.get("mode", {}).get("reasoning") not in MODES:
        e.append("mode.reasoning not in {REFLEX,DEEP}")
    for f, t in (("env.model", str), ("env.quant", str), ("env.relic_version", str), ("env.host", str),
                 ("env.threads", int), ("env.max_tokens", int), ("env.temperature", float), ("env.top_k", int)):
        need(rec, f, t, e)
    for f, t in (("signals.h0_bits", float), ("signals.margin0", float), ("signals.gate_open", bool)):
        need(rec, f, t, e)
    ssrc = need(rec, "signals.signal_source", str, e)
    if ssrc and ssrc not in SIGNAL_SOURCES:
        e.append(f"signals.signal_source not in {sorted(SIGNAL_SOURCES)}")
    for f in ("budget.max_new_tokens", "budget.max_attempts", "budget.max_verifications", "budget.max_ms"):
        need(rec, f, int, e)
    for f in ("used.new_tokens", "used.attempts", "used.verifications", "used.prefill_reused_max"):
        need(rec, f, int, e)
    dtc = rec.get("used", {}).get("decode_tokens_by_candidate")
    if not isinstance(dtc, list) or not all(isinstance(x, int) and x >= 0 for x in dtc):
        e.append("used.decode_tokens_by_candidate must be list[int>=0]")
    va = need(rec, "verify.available", bool, e)
    for f in ("verify.calls", "verify.verifier_ms"):
        need(rec, f, (int, float) if f.endswith("ms") else int, e)
    verds = rec.get("verify", {}).get("verdicts")
    if not isinstance(verds, list) or not all(v in VERDICTS for v in verds):
        e.append("verify.verdicts must be list of PASS|FAIL|UNKNOWN|SKIP")
    for f in ("verify.verified", "verify.abstained"):
        need(rec, f, bool, e)
    for f in ("runtime.ttft_ms", "runtime.decode_ms", "runtime.total_ms"):
        need(rec, f, float, e)
    need(rec, "runtime.decode_tok_s", float, e)
    need(rec, "runtime.max_gen_steps_hit", bool, e)
    for f, t in (("decode_signals.min_margin", float), ("decode_signals.low_entropy_streak_max", int),
                 ("decode_signals.precision_escalations", int), ("decode_signals.hallucination_probe_alerts", int),
                 ("decode_signals.escalation_budget", int),
                 ("perf.c_gen_ms_per_tok", float), ("perf.c_verify_pass_ms", float), ("perf.rho_k_observed", float),
                 ("speculation.enabled", bool), ("speculation.k_requested", int), ("speculation.k_effective", int),
                 ("speculation.drafted", int), ("speculation.accepted", int), ("speculation.verify_passes", int)):
        need(rec, f, t, e)
    if "early_stop_reason" in rec.get("runtime", {}):
        r = rec["runtime"]["early_stop_reason"]
        if r not in STOP_REASONS:
            e.append(f"runtime.early_stop_reason not in {sorted(STOP_REASONS)}")
    else:
        e.append("missing runtime.early_stop_reason")

    # consistency (only when fields parsed)
    if isinstance(dtc, list) and isinstance(rec.get("used", {}).get("attempts"), int):
        if len(dtc) != rec["used"]["attempts"]:
            e.append("used.attempts != len(decode_tokens_by_candidate)")
    if isinstance(verds, list) and isinstance(rec.get("verify", {}).get("calls"), int):
        if len(verds) != rec["verify"]["calls"]:
            e.append("verify.calls != len(verify.verdicts)")
        if isinstance(rec.get("used", {}).get("verifications"), int) and rec["used"]["verifications"] != rec["verify"]["calls"]:
            e.append("used.verifications != verify.calls")
    v = rec.get("verify", {})
    if v.get("verified") and "PASS" not in (verds or []):
        e.append("verified=true without PASS verdict")
    if v.get("verified") and v.get("abstained"):
        e.append("verified and abstained are both true")
    if v.get("abstained") and not v.get("verified") and not verds:
        e.append("abstained=true requires at least one verdict")
    sp = rec.get("speculation", {})
    if sp.get("enabled") is False and any(sp.get(k, 0) for k in ("drafted", "accepted", "verify_passes")):
        e.append("speculation disabled but nonzero counters")
    if isinstance(dtc, list) and isinstance(rec.get("used", {}).get("new_tokens"), int):
        if dtc and rec["used"]["new_tokens"] != sum(dtc):
            e.append("used.new_tokens != sum(decode_tokens_by_candidate)")
    u, b = rec.get("used", {}), rec.get("budget", {})
    if isinstance(u.get("new_tokens"), int) and isinstance(b.get("max_new_tokens"), int):
        if u["new_tokens"] > b["max_new_tokens"]:
            e.append("used.new_tokens exceeds budget.max_new_tokens")
    return e


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def summarize(records: list[dict]) -> None:
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        groups[r["policy"]].append(r)
    print("\n== Summary by policy (offline replay/summary of the log; not a new measurement) ==")
    hdr = f"{'policy':<20} {'n':>4} {'verified%':>9} {'abstain%':>8} {'mean_att':>8} {'mean_tok':>8} {'mean_ms':>9} {'mean_rho':>9}"
    print(hdr)
    for p in sorted(groups):
        rs = groups[p]
        n = len(rs)
        ver = 100.0 * sum(1 for r in rs if r["verify"]["verified"]) / n
        ab = 100.0 * sum(1 for r in rs if r["verify"]["abstained"]) / n
        print(f"{p:<20} {n:>4} {ver:>8.1f}% {ab:>7.1f}% {mean([r['used']['attempts'] for r in rs]):>8.2f} "
              f"{mean([r['used']['new_tokens'] for r in rs]):>8.1f} {mean([r['runtime']['total_ms'] for r in rs]):>9.1f} "
              f"{mean([r['perf']['rho_k_observed'] for r in rs]):>9.3f}")
    verified = [r for r in records if r["verify"]["verified"]]
    if verified:
        print("\n== Conditional cost when verified (failed-candidate spend) ==")
        retry = [r for r in records if r["used"]["attempts"] >= 2]
        if retry:
            rescue = sum(1 for r in retry if r["verify"]["verified"])
            print(f"attempts>=2: n={len(retry)} rescued(PASS)={rescue} rescue_rate={rescue/len(retry):.1%}")
        first_pass = [r for r in verified if r["used"]["attempts"] == 1]
        print(f"verified at attempt 1: {len(first_pass)}/{len(verified)} ({len(first_pass)/len(verified):.1%})")
    # rho by context band, if ctx present
    bands: dict[str, list[float]] = defaultdict(list)
    for r in records:
        L = r.get("ctx_tokens_est")
        if isinstance(L, (int, float)):
            band = "L<=256" if L <= 256 else "256<L<=512" if L <= 512 else "512<L<=1024" if L <= 1024 else "L>1024"
            bands[band].append(r["perf"]["rho_k_observed"])
    if bands:
        print("\n== rho_k_observed by context band (for H-X3 calibration) ==")
        for b in sorted(bands):
            print(f"{b:<14} n={len(bands[b]):>3} mean_rho={mean(bands[b]):.3f} max_rho={max(bands[b]):.3f}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--md", action="store_true")
    args = ap.parse_args()
    valid: list[dict] = []
    bad = 0
    with open(args.path, encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except Exception as ex:
                print(f"line {ln}: invalid JSON: {ex}")
                bad += 1
                continue
            errs = validate(rec)
            if errs:
                bad += 1
                print(f"line {ln}: INVALID:")
                for x in errs:
                    print("   -", x)
            else:
                valid.append(rec)
    print(f"== {args.path}: valid={len(valid)} invalid={bad} ==")
    if valid:
        summarize(valid)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
