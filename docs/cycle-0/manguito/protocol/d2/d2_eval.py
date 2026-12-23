#!/usr/bin/env python3
"""d2_eval.py — evaluador D2 (presupuesto de razonamiento) para servidor local OpenAI-compatible.

Uso minimo:
  python d2_eval.py --base-url http://127.0.0.1:8080/v1 --model qwen2.5-coder-1.5b \
      --suite ../frozen_suite_v1.json --policy adaptive --seeds 1,2,3,4,5 \
      --max-total-tokens 256 --time-limit-s 120 --out raw/d2_adaptive_s1.jsonl

Politicas: greedy | fixed_budget | best_of_k | adaptive.
- Mismos limites por item: max_total_tokens (completion tokens), max_attempts, time_limit_s.
- Semillas fijadas por intento: seed = seed_base + 1000*policy_idx + attempt_idx (se registran).
- Log crudo JSONL: una linea por (politica, semilla, item) + linea meta por ejecucion.
- El verificador determinista es el grader estricto de la suite (tareas cerradas).
  Para tareas abiertas sin verificador, NO usar este harness sin adaptador; ver protocolo.

Los graders strict_int/strict_json/strict_exact_case/python_exec son una adaptacion
del scorer de RELIC-project benchmarks/run_frozen_eval.py (commit 3f3440e, licencia MIT;
ver LICENSE del repo). No se modifica la suite ni sus equivalencias.
python_exec esta DESACTIVADO por defecto (--allow-code-exec) porque ejecuta codigo del
modelo: solo habilitarlo dentro de un contenedor/VM desechable sin red.
"""
import argparse, ast, datetime, hashlib, json, os, re, statistics, subprocess, sys, tempfile, time
import urllib.request, urllib.error

# ----------------------------- graders (adaptados de RELIC) -----------------------------
def _strict_json_equal(a, b):
    if type(a) is not type(b):
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
            return abs(float(a) - float(b)) < 1e-6
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_strict_json_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_strict_json_equal(x, y) for x, y in zip(a, b))
    return a == b

def _extract_final_int(text):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return ""
    last = lines[-1]
    if "=" in last:
        last = last.rsplit("=", 1)[-1]
    elif ":" in last:
        last = last.rsplit(":", 1)[-1]
    nums = re.findall(r"-?\d+", last)
    return nums[-1] if nums else ""

def _extract_last_json(text):
    cleaned = text.strip()
    try:
        return json.loads(cleaned), True
    except Exception:
        pass
    m = re.findall(r"```(?:json)?\s*\n(.*?)```", cleaned, flags=re.DOTALL)
    if m:
        try:
            return json.loads(m[-1].strip()), False
        except Exception:
            pass
    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        end = cleaned.rfind(close_ch)
        if end != -1:
            start = cleaned.find(open_ch)
            if start != -1 and start < end:
                try:
                    return json.loads(cleaned[start:end + 1]), False
                except Exception:
                    pass
    return None, False

def grade_case(case, raw_response, allow_code_exec=False):
    """Devuelve (semantic_ok, format_ok, final_answer, error)."""
    gr = case["grader"]
    exp = case["expected"]
    has_artifact = ("<think>" in raw_response) or ("</think>" in raw_response)
    cleaned = re.sub(r"<think>.*?</think>", "", raw_response, flags=re.DOTALL).strip()
    cleaned = re.sub(r"</?think>", "", cleaned).strip()
    if gr == "strict_int":
        final_ans = _extract_final_int(cleaned)
        sem_ok = (final_ans == str(exp))
        fmt_ok = (not has_artifact) and bool(re.fullmatch(r"-?\d+", cleaned))
        return sem_ok, fmt_ok, final_ans, ("" if (sem_ok and fmt_ok) else ("artifact" if has_artifact else ("format_only" if sem_ok else "wrong_int")))
    if gr == "strict_json":
        obj, was_raw = _extract_last_json(cleaned)
        sem_ok = (obj is not None) and _strict_json_equal(obj, exp)
        fmt_ok = (not has_artifact) and was_raw and (obj is not None)
        ans = json.dumps(obj, ensure_ascii=False) if obj is not None else ""
        return sem_ok, fmt_ok, ans, ("" if (sem_ok and fmt_ok) else ("artifact" if has_artifact else ("format_or_json" if not fmt_ok else "json_mismatch")))
    if gr == "strict_exact_case":
        lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
        final_ans = lines[-1].strip("`\"' ") if lines else ""
        sem_ok = (final_ans == str(exp))
        fmt_ok = (not has_artifact) and ("\n" not in cleaned) and (cleaned == str(exp))
        return sem_ok, fmt_ok, final_ans, ("" if (sem_ok and fmt_ok) else ("artifact" if has_artifact else ("format_only" if sem_ok else "exact_mismatch")))
    if gr == "python_exec":
        if not allow_code_exec:
            return False, False, "", "code_exec_disabled"
        m = re.search(r"```(?:python)?\s*\n(.*?)```", cleaned, flags=re.DOTALL)
        code = m.group(1).strip() if m else cleaned
        if "def " not in code:
            return False, False, "", "no_def"
        try:
            ast.parse(code)
        except SyntaxError:
            return False, False, code[:100], "syntax_error"
        fmt_ok = (not has_artifact) and ((len((cleaned[:m.start()] + cleaned[m.end():]).strip()) == 0) if m else True)
        tf_path = None
        try:
            with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
                tf.write(code + "\n\n" + str(exp) + "\n")
                tf_path = tf.name
            proc = subprocess.run([sys.executable, "-I", tf_path], capture_output=True, text=True, timeout=5)
            sem_ok = (proc.returncode == 0)
            err = "" if (sem_ok and fmt_ok) else (proc.stderr.strip().splitlines()[-1] if (not sem_ok and proc.stderr) else "format_prose")
            return sem_ok, fmt_ok, code.splitlines()[0], err
        except subprocess.TimeoutExpired:
            return False, fmt_ok, code.splitlines()[0], "timeout"
        finally:
            if tf_path and os.path.exists(tf_path):
                os.unlink(tf_path)
    return False, False, "", "unknown_grader"

# ----------------------------- cliente OpenAI streaming -----------------------------
def chat_stream(base_url, model, prompt, max_tokens, temperature, top_p, seed, timeout_s, attempt_idx=0):
    url = base_url.rstrip("/") + "/chat/completions"
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": int(max_tokens),
        "temperature": float(temperature),
        "top_p": float(top_p),
        "seed": int(seed),
        "stream": True,
        "stream_options": {"include_usage": True},
        "logprobs": True,
        "top_logprobs": 2,
    }
    # Cabecera propia, ignorada por servidores OpenAI reales: permite al mock saber el
    # numero de intento sin mantener estado entre peticiones (los servidores reales no la usan).
    headers = {"Content-Type": "application/json", "Accept": "text/event-stream, application/json",
               "X-Manguito-Attempt": str(int(attempt_idx))}
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers)
    t0 = time.perf_counter()
    ttft = None
    text_parts, lp_entries = [], []
    usage, timings, finish_reason = None, None, None
    err = None
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            ctype = resp.headers.get("Content-Type", "")
            if "text/event-stream" not in ctype:
                obj = json.loads(resp.read().decode("utf-8"))
                choice = (obj.get("choices") or [{}])[0]
                content = (choice.get("message") or {}).get("content") or ""
                if content:
                    ttft = time.perf_counter() - t0
                text_parts.append(content)
                lp_entries.extend(((choice.get("logprobs") or {}).get("content") or []))
                usage, timings, finish_reason = obj.get("usage"), obj.get("timings"), choice.get("finish_reason")
            else:
                for raw in resp:
                    line = raw.decode("utf-8", errors="replace").strip()
                    if not line.startswith("data:"):
                        continue
                    payload = line[5:].strip()
                    if payload == "[DONE]":
                        break
                    obj = json.loads(payload)
                    if obj.get("error"):
                        err = str(obj["error"])[:500]
                        break
                    choices = obj.get("choices") or []
                    if choices:
                        choice = choices[0]
                        delta = choice.get("delta") or {}
                        content = delta.get("content")
                        if content:
                            if ttft is None:
                                ttft = time.perf_counter() - t0
                            text_parts.append(content)
                        if choice.get("finish_reason"):
                            finish_reason = choice.get("finish_reason")
                        lp = choice.get("logprobs") or {}
                        if lp.get("content"):
                            lp_entries.extend(lp["content"])
                    if obj.get("usage"):
                        usage = obj["usage"]
                    if obj.get("timings"):
                        timings = obj["timings"]
    except Exception as e:
        err = f"{type(e).__name__}: {e}"[:500]
    latency = time.perf_counter() - t0
    text = "".join(text_parts)
    lps = [e.get("logprob") for e in lp_entries if isinstance(e, dict) and isinstance(e.get("logprob"), (int, float))]
    mean_nll = (sum(-float(x) for x in lps) / len(lps)) if lps else None
    margins = []
    for e in lp_entries:
        if not isinstance(e, dict):
            continue
        top = e.get("top_logprobs") or []
        vals = sorted([float(t.get("logprob")) for t in top if isinstance(t, dict) and isinstance(t.get("logprob"), (int, float))], reverse=True)
        if len(vals) >= 2:
            margins.append(vals[0] - vals[1])
    mean_margin = (sum(margins) / len(margins)) if margins else None
    usage = usage or {}
    completion_tokens = usage.get("completion_tokens")
    prompt_tokens = usage.get("prompt_tokens")
    est_tokens = None
    if completion_tokens is None:
        if timings and isinstance(timings.get("predicted_n"), (int, float)):
            completion_tokens = int(timings["predicted_n"])
        else:
            completion_tokens = len(lp_entries) if lp_entries else len(text.split())
            est_tokens = True
    if prompt_tokens is None and timings and isinstance(timings.get("prompt_n"), (int, float)):
        prompt_tokens = int(timings["prompt_n"])
    return {
        "response_text": text, "finish_reason": finish_reason, "error": err,
        "latency_s": round(latency, 6), "ttft_s": round(ttft, 6) if ttft is not None else None,
        "tpot_s": round((latency - ttft) / max(1, completion_tokens - 1), 6) if (ttft is not None and completion_tokens and completion_tokens > 1) else None,
        "completion_tokens": int(completion_tokens) if completion_tokens is not None else 0,
        "prompt_tokens": int(prompt_tokens) if prompt_tokens is not None else None,
        "tokens_estimated": bool(est_tokens), "usage_raw": usage or None, "timings_raw": timings or None,
        "mean_nll": round(mean_nll, 6) if mean_nll is not None else None,
        "mean_margin": round(mean_margin, 6) if mean_margin is not None else None,
        "logprob_tokens": len(lps), "seed": int(seed), "temperature": float(temperature), "max_tokens": int(max_tokens),
    }

# ----------------------------- politicas -----------------------------
def choose_best(attempts):
    """Elige intento: primer verificado; si ninguno, menor mean_nll; si no hay senal, el ultimo."""
    for a in attempts:
        if a["semantic_ok"] and a["format_ok"]:
            return a
    scored = [a for a in attempts if a["mean_nll"] is not None]
    if scored:
        return min(scored, key=lambda a: a["mean_nll"])
    return attempts[-1]

def run_item(policy, case, cfg, seed_base, policy_idx):
    B = cfg.max_total_tokens
    t_start = time.perf_counter()
    attempts = []
    abstained = False
    temp = float(cfg.temperature)
    seed = int(seed_base + 1000 * policy_idx)
    def budget_left_tokens():
        return B - sum(a["completion_tokens"] for a in attempts)
    def time_left():
        return cfg.time_limit_s - (time.perf_counter() - t_start)

    if policy == "greedy":
        caps = [min(int(case.get("max_tokens", B)), B)]
        temps = [0.0]
    elif policy == "fixed_budget":
        caps = [B]
        temps = [0.0]
    elif policy == "best_of_k":
        k = max(1, int(cfg.k))
        each = max(1, B // k)
        caps = [min(int(case.get("max_tokens", each)), each)] * k
        temps = [temp] * k
    elif policy == "adaptive":
        caps = []
        temps = []
    else:
        raise ValueError(policy)

    if policy != "adaptive":
        for i, cap in enumerate(caps):
            rem_t, rem_time = budget_left_tokens(), time_left()
            if rem_t <= 0 or rem_time <= 0:
                break
            cap = min(cap, rem_t)
            r = chat_stream(cfg.base_url, cfg.model, case["prompt"], cap, temps[i], cfg.top_p,
                            seed + i, min(cfg.request_timeout_s, max(1.0, rem_time)), attempt_idx=i)
            t_grade0 = time.perf_counter()
            sem, fmt, ans, err = grade_case(case, r["response_text"], cfg.allow_code_exec)
            grade_s = time.perf_counter() - t_grade0
            r.update({"attempt_idx": i, "semantic_ok": sem, "format_ok": fmt, "final_answer": ans, "grade_error": err,
                      "grade_time_s": round(grade_s, 6)})
            attempts.append(r)
        if not attempts:
            abstained = True
    else:
        k = max(1, int(cfg.k))
        first_cap = min(int(case.get("max_tokens", B)), B)
        for i in range(k):
            rem_t, rem_time = budget_left_tokens(), time_left()
            if rem_t <= 0 or rem_time <= 0:
                break
            # intento 0: greedy hasta min(task max_tokens, B); intentos extra: muestreo con cap mitad del restante (>=1)
            cap = min(first_cap, rem_t) if i == 0 else max(1, min(rem_t, max(8, rem_t // max(1, k - i))))
            this_temp = 0.0 if i == 0 else temp
            r = chat_stream(cfg.base_url, cfg.model, case["prompt"], cap, this_temp, cfg.top_p,
                            seed + i, min(cfg.request_timeout_s, max(1.0, rem_time)), attempt_idx=i)
            t_grade0 = time.perf_counter()
            sem, fmt, ans, err = grade_case(case, r["response_text"], cfg.allow_code_exec)
            grade_s = time.perf_counter() - t_grade0
            r.update({"attempt_idx": i, "semantic_ok": sem, "format_ok": fmt, "final_answer": ans, "grade_error": err,
                      "grade_time_s": round(grade_s, 6)})
            attempts.append(r)
            verified = (sem and fmt)
            nll = r["mean_nll"]
            confident = (nll is not None and nll <= cfg.tau_low)
            if verified and (confident or cfg.ignore_nll):
                break
            if cfg.abstain_on_fail and not verified and i == k - 1:
                pass  # se decide abajo
            # si verificado pero poca confianza: se permite un intento extra; nunca se descarta un verificado
            if i == k - 1:
                break
        if not attempts:
            abstained = True
        else:
            any_verified = any(a["semantic_ok"] and a["format_ok"] for a in attempts)
            abstained = (not any_verified) and cfg.abstain_on_fail

    if abstained:
        chosen = None
    elif policy == "best_of_k":
        chosen = choose_best(attempts)
    elif policy == "adaptive":
        verified = [a for a in attempts if a["semantic_ok"] and a["format_ok"]]
        chosen = verified[0] if verified else None
    else:
        chosen = attempts[-1] if attempts else None
    latency_total = time.perf_counter() - t_start
    return attempts, chosen, abstained, latency_total

# ----------------------------- main -----------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--suite", required=True)
    ap.add_argument("--suite-sha256", default=None, help="si se da, aborta si el hash no coincide")
    ap.add_argument("--policy", choices=["greedy", "fixed_budget", "best_of_k", "adaptive"], required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", default="1", help="lista de semillas base separadas por coma")
    ap.add_argument("--max-total-tokens", type=int, default=256)
    ap.add_argument("--max-attempts", type=int, default=None, help="default: 1 greedy/fixed; k para best_of_k/adaptive")
    ap.add_argument("--k", type=int, default=2)
    ap.add_argument("--time-limit-s", type=float, default=120.0)
    ap.add_argument("--request-timeout-s", type=float, default=120.0)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--tau-low", type=float, default=0.5, help="umbral NLL medio (calibrar SOLO en dev)")
    ap.add_argument("--ignore-nll", action="store_true", help="ablacion: sin senal de incertidumbre")
    ap.add_argument("--no-abstain", action="store_true", help="adaptive acepta el mejor intento aunque no verifique")
    ap.add_argument("--allow-code-exec", action="store_true")
    ap.add_argument("--limit", type=int, default=None, help="solo humo: primeros N items (marca partial=true)")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--policy-idx", type=int, default=0)
    cfg = ap.parse_args()
    if cfg.max_attempts is not None:
        cfg.k = cfg.max_attempts if cfg.policy in ("best_of_k", "adaptive") else 1
    cfg.abstain_on_fail = not cfg.no_abstain

    with open(cfg.suite, "rb") as f:
        raw = f.read()
    suite_sha = hashlib.sha256(raw).hexdigest()
    if cfg.suite_sha256 and suite_sha.lower() != cfg.suite_sha256.lower():
        sys.exit(f"[ABORT] suite sha256 {suite_sha} != esperado {cfg.suite_sha256}")
    suite = json.loads(raw.decode("utf-8"))
    cases = suite["cases"]
    partial = False
    if cfg.limit is not None:
        cases = cases[: cfg.limit]
        partial = True
    seeds = [int(s.strip()) for s in cfg.seeds.split(",") if s.strip()]
    run_id = cfg.run_id or f"{suite.get('suite_id', 'suite')}__{cfg.policy}__B{cfg.max_total_tokens}__{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    os.makedirs(os.path.dirname(os.path.abspath(cfg.out)), exist_ok=True)
    meta = {
        "type": "run_meta", "run_id": run_id, "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "suite_id": suite.get("suite_id"), "suite_file": os.path.basename(cfg.suite), "suite_sha256": suite_sha,
        "suite_n_total": len(suite["cases"]), "suite_n_run": len(cases), "partial": partial,
        "policy": cfg.policy, "policy_params": {"k": cfg.k, "tau_low": cfg.tau_low, "ignore_nll": cfg.ignore_nll,
            "abstain_on_fail": cfg.abstain_on_fail, "temperature": cfg.temperature, "top_p": cfg.top_p,
            "max_total_tokens": cfg.max_total_tokens, "time_limit_s": cfg.time_limit_s},
        "model": cfg.model, "base_url": cfg.base_url, "seeds": seeds, "grader_source": "RELIC benchmarks/run_frozen_eval.py @3f3440e (adaptado)",
        "allow_code_exec": cfg.allow_code_exec,
    }
    with open(cfg.out, "w", encoding="utf-8") as f:
        f.write(json.dumps(meta, ensure_ascii=False) + "\n")
        for seed in seeds:
            for ci, case in enumerate(cases):
                attempts, chosen, abstained, latency_total = run_item(cfg.policy, case, cfg, seed, cfg.policy_idx)
                chosen_ok = bool(chosen and chosen["semantic_ok"] and chosen["format_ok"])
                any_verified = any(a["semantic_ok"] and a["format_ok"] for a in attempts)
                rec = {
                    "type": "item", "run_id": run_id, "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "policy": cfg.policy, "seed": seed, "item_idx": ci, "item_id": case["id"], "category": case.get("category"),
                    "attempts": attempts,
                    "budget": {
                        "completion_tokens": sum(a["completion_tokens"] for a in attempts),
                        "prompt_tokens": sum(a["prompt_tokens"] or 0 for a in attempts),
                        "n_attempts": len(attempts), "verifier_calls": len(attempts),
                        "verifier_time_s": round(sum(a.get("grade_time_s") or 0.0 for a in attempts), 6),
                    },
                    "verdict": {
                        "abstained": abstained, "strict_pass": (not abstained) and chosen_ok,
                        "answered": not abstained,
                        "semantic_ok": bool((not abstained) and chosen and chosen["semantic_ok"]),
                        "format_ok": bool((not abstained) and chosen and chosen["format_ok"]),
                        "final_answer": chosen["final_answer"] if chosen else None,
                        "grade_error": chosen["grade_error"] if chosen else "abstained",
                        "any_attempt_verified": any_verified,
                        "false_positive": (not abstained) and (not chosen_ok),
                    },
                    "latency_total_s": round(latency_total, 6),
                    "ttft_first_s": attempts[0]["ttft_s"] if attempts else None,
                    "final_attempt_idx": chosen["attempt_idx"] if chosen else None,
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        sys.stderr.write(f"[d2_eval] wrote {cfg.out} ({len(cases)} items x {len(seeds)} seeds, policy={cfg.policy}, suite_sha256={suite_sha[:12]})\n")
        if len(seeds) != 5 and cfg.policy == "adaptive":
            sys.stderr.write("[d2_eval] AVISO: el protocolo pide >=5 semillas para afirmaciones sobre adaptive.\n")

if __name__ == "__main__":
    main()
