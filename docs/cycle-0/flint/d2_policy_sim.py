#!/usr/bin/env python3
"""
d2_policy_sim.py — RELIC lab (Agent B / Flint)
Simulación de política D2 (S1/S2) sobre trazas sintéticas.

Objetivo: comparar una política de presupuesto fijo (S1) contra una política
adaptativa simple (S2) que decide aceptar/verificar/escalar/abstenerse usando
señales baratas. NO usa modelos reales; es un harness de decisión para razonar
sobre D2 (cuándo gastar cómputo extra sin perjudicar latencia/precisión).

Estado: NO VALIDADO contra trazas reales de RELIC/LLM (simulación sintética).
Sin dependencias externas.

Uso:
    python d2_policy_sim.py --seed 42 --n 2000 --out d2_results.csv

Modelo sintético (declarado, simple):
- Cada ítem tiene dificultad d en [0,1] y una respuesta correcta y*.
- Un "intento" produce (respuesta, confianza, costo_tokens).
- La confianza correlaciona con corrección pero es ruidosa (señal barata).
- S1: Best-of-K fijo (K intentos) y elige por mayor confianza (o voto).
- S2: política adaptativa con umbrales:
    - accept: confianza alta en intento 1
    - verify: confianza media -> generar 2do intento y comparar
    - escalate: desacuerdo/ambigüedad -> hasta K_max intentos
    - abstain: confianza baja persistente o conflicto no resuelto (opcional)

Métricas reportadas: exactitud, tasa de abstención, tokens medios, p50/p95 tokens,
conteos por acción. Baseline y política se evalúan sobre la MISMA traza.
"""
from __future__ import annotations

import argparse
import csv
import math
import random
from dataclasses import dataclass, asdict
from typing import List, Dict, Tuple, Optional


@dataclass
class Attempt:
    answer: int          # respuesta discreta (0..A-1)
    correct: bool
    confidence: float    # 0..1, señal barata (ruidosa)
    tokens: int          # costo del intento
    latency_ms: float    # costo proxy (opcional)


@dataclass
class Item:
    item_id: int
    difficulty: float    # 0 fácil .. 1 difícil
    gold: int
    attempts: List[Attempt]  # pool pre-generado (misma fuente para S1/S2)


@dataclass
class Decision:
    policy: str
    item_id: int
    action_path: str     # e.g. "accept" / "verify->accept" / "escalate->accept"
    final_answer: Optional[int]
    correct: bool
    abstained: bool
    tokens_used: int
    latency_ms: float
    attempts_used: int
    verification_tokens: int = 0
    verification_ms: float = 0.0


def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def gen_attempt(rng: random.Random, gold: int, difficulty: float, n_choices: int,
                base_tokens: int, token_jitter: int) -> Attempt:
    """Genera un intento sintético. La probabilidad de acierto cae con dificultad."""
    # Probabilidad base: fácil 0.98, difícil 0.35 (ajustable).
    p_correct = 0.98 - 0.63 * difficulty
    p_correct = clamp(p_correct, 0.05, 0.99)
    is_correct = rng.random() < p_correct
    if is_correct:
        answer = gold
    else:
        # respuesta incorrecta plausible (no gold)
        answer = rng.randrange(n_choices - 1)
        if answer >= gold:
            answer += 1
    # Confianza: correlacionada con corrección pero ruidosa.
    if is_correct:
        conf = clamp(rng.gauss(0.78 - 0.25 * difficulty, 0.12), 0.0, 1.0)
    else:
        conf = clamp(rng.gauss(0.45 - 0.10 * difficulty, 0.18), 0.0, 1.0)
    tokens = max(8, int(rng.gauss(base_tokens * (0.8 + 0.6 * difficulty), token_jitter)))
    latency = tokens * (0.8 + 0.4 * rng.random())  # proxy ms/token
    return Attempt(answer=answer, correct=is_correct, confidence=conf,
                   tokens=tokens, latency_ms=latency)


def make_trace(rng: random.Random, n: int, max_attempts: int, n_choices: int = 4) -> List[Item]:
    items: List[Item] = []
    for i in range(n):
        # mezcla de dificultades: muchos fáciles, algunos difíciles (cola realista)
        r = rng.random()
        if r < 0.45:
            difficulty = rng.uniform(0.0, 0.25)   # fácil
        elif r < 0.80:
            difficulty = rng.uniform(0.25, 0.60)  # medio
        else:
            difficulty = rng.uniform(0.60, 1.0)   # difícil
        gold = rng.randrange(n_choices)
        attempts = [gen_attempt(rng, gold, difficulty, n_choices, base_tokens=64, token_jitter=18)
                    for _ in range(max_attempts)]
        items.append(Item(item_id=i, difficulty=difficulty, gold=gold, attempts=attempts))
    return items


# --------------------------- Políticas --------------------------------------

def policy_s1_fixed_best_of_k(item: Item, k: int) -> Decision:
    """S1: presupuesto fijo. Genera k intentos y elige el de mayor confianza;
    desempate por voto mayoritario (simple). No se abstiene."""
    k = max(1, min(k, len(item.attempts)))
    used = item.attempts[:k]
    # voto por respuesta con suma de confianza
    scores: Dict[int, float] = {}
    counts: Dict[int, int] = {}
    for a in used:
        scores[a.answer] = scores.get(a.answer, 0.0) + a.confidence
        counts[a.answer] = counts.get(a.answer, 0) + 1
    # elegir por (conteo, score)
    best = max(scores.keys(), key=lambda ans: (counts[ans], scores[ans]))
    tokens = sum(a.tokens for a in used)
    latency = sum(a.latency_ms for a in used)
    correct = (best == item.gold)
    return Decision(
        policy=f"S1_fixed_k={k}", item_id=item.item_id, action_path=f"fixed_k={k}",
        final_answer=best, correct=correct, abstained=False,
        tokens_used=tokens, latency_ms=latency, attempts_used=k,
    )


def policy_s2_adaptive(item: Item, k_max: int,
                       t_accept: float = 0.78,
                       t_verify: float = 0.55,
                       t_abstain: float = 0.35,
                       verification_cost_tokens: int = 0,
                       verification_cost_ms: float = 0.0) -> Decision:
    """S2: política adaptativa simple (señales baratas).
    - conf >= t_accept -> accept (1 intento)
    - t_verify <= conf < t_accept -> verify (2do intento; si concuerdan o alta conf, accept)
    - conf < t_verify -> escalate hasta k_max buscando acuerdo/conf suficiente
    - si tras escalar no hay acuerdo suficiente y conf sigue baja -> abstain
    Los umbrales son PRE-REGISTRABLES; aquí se exponen como args.

    verification_cost_tokens/ms: coste explícito del verificador determinista
    (H4). Se aplica cada vez que se ejecuta una verificación/comparación
    (rama verify y cada ronda de escalado que compara candidatos). 0 = verificador
    barato (default); >0 modela verificador caro.
    """
    k_max = max(2, min(k_max, len(item.attempts)))
    used: List[Attempt] = []
    path: List[str] = []
    verif_tokens = 0
    verif_ms = 0.0

    def add_verification_cost() -> None:
        nonlocal verif_tokens, verif_ms
        verif_tokens += max(0, int(verification_cost_tokens))
        verif_ms += max(0.0, float(verification_cost_ms))

    def finish(action: str, ans: Optional[int], abstained: bool) -> Decision:
        path.append(action)
        tokens = sum(a.tokens for a in used) + verif_tokens
        latency = sum(a.latency_ms for a in used) + verif_ms
        correct = (ans == item.gold) if ans is not None else False
        return Decision(
            policy="S2_adaptive", item_id=item.item_id, action_path="->".join(path),
            final_answer=ans, correct=correct, abstained=abstained,
            tokens_used=tokens, latency_ms=latency, attempts_used=len(used),
            verification_tokens=verif_tokens, verification_ms=verif_ms,
        )

    # intento 1
    a1 = item.attempts[0]
    used.append(a1)
    if a1.confidence >= t_accept:
        return finish("accept", a1.answer, False)

    if a1.confidence >= t_verify:
        # verify: un segundo intento + coste de verificación (comparación)
        path.append("verify")
        a2 = item.attempts[1]
        used.append(a2)
        add_verification_cost()  # comparar a1 vs a2
        if a2.answer == a1.answer:
            return finish("accept_agree", a1.answer, False)
        # desacuerdo: elegir el de mayor confianza si es claro
        best = a1 if a1.confidence >= a2.confidence else a2
        other = a2 if best is a1 else a1
        if best.confidence >= t_accept and (best.confidence - other.confidence) >= 0.10:
            return finish("accept_higher_conf", best.answer, False)
        # si aún ambiguo, escalar
        path.append("escalate")
    else:
        path.append("escalate")

    # escalate: intentos restantes buscando acuerdo mayoritario / confianza
    while len(used) < k_max:
        used.append(item.attempts[len(used)])
        add_verification_cost()  # comparación/verificación en cada ronda de escalado
        # evaluar acuerdo
        scores: Dict[int, float] = {}
        counts: Dict[int, int] = {}
        for a in used:
            scores[a.answer] = scores.get(a.answer, 0.0) + a.confidence
            counts[a.answer] = counts.get(a.answer, 0) + 1
        best_ans = max(scores.keys(), key=lambda ans: (counts[ans], scores[ans]))
        best_count = counts[best_ans]
        best_score = scores[best_ans] / best_count
        # aceptar si mayoría clara o confianza acumulada suficiente
        if best_count >= 2 and best_count >= math.ceil(len(used) * 0.6):
            return finish("accept_majority", best_ans, False)
        if best_score >= t_accept and best_count >= 2:
            return finish("accept_conf_majority", best_ans, False)
        # seguir escalando

    # agotado presupuesto: abstener si señal pobre, si no elegir mejor disponible
    scores = {}
    counts = {}
    for a in used:
        scores[a.answer] = scores.get(a.answer, 0.0) + a.confidence
        counts[a.answer] = counts.get(a.answer, 0) + 1
    best_ans = max(scores.keys(), key=lambda ans: (counts[ans], scores[ans]))
    avg_conf = scores[best_ans] / counts[best_ans]
    if avg_conf < t_abstain and counts[best_ans] < 2:
        return finish("abstain", None, True)
    return finish("accept_fallback", best_ans, False)


def policy_s3_cost_aware(item: Item, k_max: int,
                         t_accept: float = 0.78,
                         t_verify: float = 0.55,
                         t_abstain: float = 0.35,
                         verification_cost_tokens: int = 0,
                         verification_cost_ms: float = 0.0,
                         value_correct_tokens: float = 120.0) -> Decision:
    """S3: verificador/presupuesto consciente del coste (H4).
    Regla: no escalar si coste_esperado > ganancia_esperada.
    - coste_esperado = tokens_esperados_siguiente_intento + coste_verificacion
    - ganancia_esperada = p_gain * value_correct_tokens
      donde p_gain = clamp(t_accept - conf_mejor, 0, 1) es proxy de mejora esperada.
    value_correct_tokens es el "valor" en tokens de acertar (parámetro explícito).
    Esto hace que con verificador caro (vcost alto) se escale menos.
    """
    k_max = max(2, min(k_max, len(item.attempts)))
    used: List[Attempt] = []
    path: List[str] = []
    verif_tokens = 0
    verif_ms = 0.0

    def add_verification_cost() -> None:
        nonlocal verif_tokens, verif_ms
        verif_tokens += max(0, int(verification_cost_tokens))
        verif_ms += max(0.0, float(verification_cost_ms))

    def finish(action: str, ans: Optional[int], abstained: bool) -> Decision:
        path.append(action)
        tokens = sum(a.tokens for a in used) + verif_tokens
        latency = sum(a.latency_ms for a in used) + verif_ms
        correct = (ans == item.gold) if ans is not None else False
        return Decision(
            policy="S3_cost_aware", item_id=item.item_id, action_path="->".join(path),
            final_answer=ans, correct=correct, abstained=abstained,
            tokens_used=tokens, latency_ms=latency, attempts_used=len(used),
            verification_tokens=verif_tokens, verification_ms=verif_ms,
        )

    def best_current() -> tuple[int, float, int]:
        scores: Dict[int, float] = {}
        counts: Dict[int, int] = {}
        for a in used:
            scores[a.answer] = scores.get(a.answer, 0.0) + a.confidence
            counts[a.answer] = counts.get(a.answer, 0) + 1
        best_ans = max(scores.keys(), key=lambda ans: (counts[ans], scores[ans]))
        avg_conf = scores[best_ans] / counts[best_ans]
        return best_ans, avg_conf, counts[best_ans]

    def should_escalate(conf_best: float) -> bool:
        # Proxy de coste esperado del siguiente paso
        avg_tokens = (sum(a.tokens for a in used) / len(used)) if used else 64.0
        expected_cost = avg_tokens + max(0, int(verification_cost_tokens))
        # Proxy de ganancia esperada: brecha de confianza * valor de acertar
        p_gain = clamp(t_accept - conf_best, 0.0, 1.0)
        expected_gain = p_gain * max(0.0, float(value_correct_tokens))
        return expected_gain > expected_cost

    # intento 1
    a1 = item.attempts[0]
    used.append(a1)
    if a1.confidence >= t_accept:
        return finish("accept", a1.answer, False)

    # decidir verify/escalate con consciencia de coste
    if a1.confidence >= t_verify:
        if not should_escalate(a1.confidence):
            return finish("accept_cost_stop", a1.answer, False)
        path.append("verify")
        a2 = item.attempts[1]
        used.append(a2)
        add_verification_cost()
        if a2.answer == a1.answer:
            return finish("accept_agree", a1.answer, False)
        best = a1 if a1.confidence >= a2.confidence else a2
        other = a2 if best is a1 else a1
        if best.confidence >= t_accept and (best.confidence - other.confidence) >= 0.10:
            return finish("accept_higher_conf", best.answer, False)
        # considerar escalar
        if not should_escalate(max(a1.confidence, a2.confidence)):
            return finish("accept_cost_stop", best.answer, False)
        path.append("escalate")
    else:
        if not should_escalate(a1.confidence):
            # señal baja pero escalar es caro: abstener si muy baja, si no aceptar
            if a1.confidence < t_abstain:
                return finish("abstain_cost", None, True)
            return finish("accept_cost_stop", a1.answer, False)
        path.append("escalate")

    while len(used) < k_max:
        best_ans, avg_conf, best_count = best_current()
        if not should_escalate(avg_conf):
            if avg_conf < t_abstain and best_count < 2:
                return finish("abstain_cost", None, True)
            return finish("accept_cost_stop", best_ans, False)
        used.append(item.attempts[len(used)])
        add_verification_cost()
        scores: Dict[int, float] = {}
        counts: Dict[int, int] = {}
        for a in used:
            scores[a.answer] = scores.get(a.answer, 0.0) + a.confidence
            counts[a.answer] = counts.get(a.answer, 0) + 1
        best_ans = max(scores.keys(), key=lambda ans: (counts[ans], scores[ans]))
        best_count = counts[best_ans]
        best_score = scores[best_ans] / best_count
        if best_count >= 2 and best_count >= math.ceil(len(used) * 0.6):
            return finish("accept_majority", best_ans, False)
        if best_score >= t_accept and best_count >= 2:
            return finish("accept_conf_majority", best_ans, False)

    best_ans, avg_conf, best_count = best_current()
    if avg_conf < t_abstain and best_count < 2:
        return finish("abstain", None, True)
    return finish("accept_fallback", best_ans, False)


# --------------------------- Métricas ---------------------------------------

def percentile(values: List[float], p: float) -> float:
    if not values:
        return 0.0
    vs = sorted(values)
    if len(vs) == 1:
        return float(vs[0])
    # interpolación lineal
    k = (p / 100.0) * (len(vs) - 1)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return float(vs[int(k)])
    return float(vs[f] * (c - k) + vs[c] * (k - f))


def summarize(decisions: List[Decision]) -> Dict[str, object]:
    n = len(decisions)
    correct = sum(1 for d in decisions if d.correct)
    abstained = sum(1 for d in decisions if d.abstained)
    answered = n - abstained
    tokens = [float(d.tokens_used) for d in decisions]
    lat = [float(d.latency_ms) for d in decisions]
    verif_tokens = [float(getattr(d, "verification_tokens", 0)) for d in decisions]
    acc = correct / n if n else 0.0
    # exactitud sobre respondidas (útil cuando hay abstención)
    acc_answered = correct / answered if answered else 0.0
    # conteo de acciones
    actions: Dict[str, int] = {}
    for d in decisions:
        # acción raíz
        root = d.action_path.split("->")[0]
        actions[root] = actions.get(root, 0) + 1
    return {
        "policy": decisions[0].policy if decisions else "",
        "n": n,
        "correct": correct,
        "abstained": abstained,
        "answered": answered,
        "accuracy": acc,
        "accuracy_answered": acc_answered,
        "abstain_rate": abstained / n if n else 0.0,
        "mean_tokens": sum(tokens) / n if n else 0.0,
        "p50_tokens": percentile(tokens, 50),
        "p95_tokens": percentile(tokens, 95),
        "mean_latency_ms": sum(lat) / n if n else 0.0,
        "p50_latency_ms": percentile(lat, 50),
        "p95_latency_ms": percentile(lat, 95),
        "mean_verification_tokens": sum(verif_tokens) / n if n else 0.0,
        "actions": actions,
    }


def print_summary(s: Dict[str, object]) -> None:
    print(f"== {s['policy']} ==")
    print(f"  n={s['n']} correct={s['correct']} abstained={s['abstained']} answered={s['answered']}")
    print(f"  accuracy={s['accuracy']:.4f}  accuracy_answered={s['accuracy_answered']:.4f}  abstain_rate={s['abstain_rate']:.4f}")
    print(f"  mean_tokens={s['mean_tokens']:.2f}  p50_tokens={s['p50_tokens']:.2f}  p95_tokens={s['p95_tokens']:.2f}")
    print(f"  mean_latency_ms={s['mean_latency_ms']:.2f}  p50_latency_ms={s['p50_latency_ms']:.2f}  p95_latency_ms={s['p95_latency_ms']:.2f}")
    print(f"  mean_verification_tokens={s.get('mean_verification_tokens', 0.0):.2f}")
    print(f"  actions={s['actions']}")


# --------------------------- Main -------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description="Simula políticas D2 (S1/S2) sobre trazas sintéticas.")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=2000, help="número de ítems sintéticos")
    ap.add_argument("--k-fixed", type=int, default=3, help="K para S1 Best-of-K fijo")
    ap.add_argument("--k-max", type=int, default=5, help="máximo intentos para S2")
    ap.add_argument("--t-accept", type=float, default=0.78)
    ap.add_argument("--t-verify", type=float, default=0.55)
    ap.add_argument("--t-abstain", type=float, default=0.35)
    ap.add_argument("--verification-cost-tokens", type=int, default=0,
                    help="coste de verificador por comparación (H4). 0=barato")
    ap.add_argument("--verification-cost-ms", type=float, default=0.0,
                    help="coste ms del verificador por comparación")
    ap.add_argument("--value-correct-tokens", type=float, default=120.0,
                    help="valor (tokens equiv.) de acertar para S3 cost-aware")
    ap.add_argument("--policy", choices=["s1", "s2", "s3", "all"], default="all")
    ap.add_argument("--out", default="", help="CSV de decisiones (opcional)")
    ap.add_argument("--out-summary", default="", help="CSV de resumen (opcional)")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    max_attempts = max(args.k_fixed, args.k_max)
    items = make_trace(rng, n=args.n, max_attempts=max_attempts, n_choices=4)

    # Evaluar políticas sobre la MISMA traza (comparación justa)
    dec_s1 = [policy_s1_fixed_best_of_k(it, k=args.k_fixed) for it in items]
    dec_s2 = [policy_s2_adaptive(it, k_max=args.k_max,
                                 t_accept=args.t_accept,
                                 t_verify=args.t_verify,
                                 t_abstain=args.t_abstain,
                                 verification_cost_tokens=args.verification_cost_tokens,
                                 verification_cost_ms=args.verification_cost_ms) for it in items]
    dec_s3 = [policy_s3_cost_aware(it, k_max=args.k_max,
                                   t_accept=args.t_accept,
                                   t_verify=args.t_verify,
                                   t_abstain=args.t_abstain,
                                   verification_cost_tokens=args.verification_cost_tokens,
                                   verification_cost_ms=args.verification_cost_ms,
                                   value_correct_tokens=args.value_correct_tokens) for it in items]

    s1 = summarize(dec_s1)
    s2 = summarize(dec_s2)
    s3 = summarize(dec_s3)

    selected = {"s1": [s1], "s2": [s2], "s3": [s3], "all": [s1, s2, s3]}[args.policy]
    selected_decs = {"s1": dec_s1, "s2": dec_s2, "s3": dec_s3, "all": dec_s1 + dec_s2 + dec_s3}[args.policy]

    print("# D2 policy simulation (synthetic traces) — NO VALIDADO contra trazas reales")
    print(f"# seed={args.seed} n={args.n} k_fixed={args.k_fixed} k_max={args.k_max} "
          f"t_accept={args.t_accept} t_verify={args.t_verify} t_abstain={args.t_abstain} "
          f"verification_cost_tokens={args.verification_cost_tokens} verification_cost_ms={args.verification_cost_ms} "
          f"value_correct_tokens={args.value_correct_tokens} policy={args.policy}")
    for s in selected:
        print_summary(s)

    # Deltas contra S1
    for name, s in [("S2", s2), ("S3", s3)]:
        if args.policy in ("all", name.lower(), "s1"):
            print(f"== delta {name}-S1 ==")
            print(f"  accuracy_delta={s['accuracy'] - s1['accuracy']:+.4f}")
            print(f"  mean_tokens_delta={s['mean_tokens'] - s1['mean_tokens']:+.2f}")
            print(f"  p95_tokens_delta={s['p95_tokens'] - s1['p95_tokens']:+.2f}")
            print(f"  abstain_rate_delta={s['abstain_rate'] - s1['abstain_rate']:+.4f}")

    if args.out:
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(asdict(dec_s1[0]).keys()))
            w.writeheader()
            for d in selected_decs:
                w.writerow(asdict(d))
        print(f"# decisions_csv={args.out}")

    if args.out_summary:
        with open(args.out_summary, "w", newline="", encoding="utf-8") as f:
            fields = ["policy", "n", "correct", "abstained", "answered", "accuracy",
                      "accuracy_answered", "abstain_rate", "mean_tokens", "p50_tokens",
                      "p95_tokens", "mean_latency_ms", "p50_latency_ms", "p95_latency_ms",
                      "mean_verification_tokens", "actions"]
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for s in selected:
                row = dict(s)
                row["actions"] = str(s["actions"])
                w.writerow(row)
        print(f"# summary_csv={args.out_summary}")

    print("# NOTA: resultado sintético. Para validar D2/H2 hace falta traza real (logprobs,")
    print("# tareas, latencia/tokens medidos) y comparación justa contra Best-of-K/greedy.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
