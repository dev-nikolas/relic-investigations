#!/usr/bin/env python3
"""Ember (Agent D) - build d2_taskset_v2.jsonl: long-context stratum for D2/H-X2/H-X3.

Why: d2_taskset_v1.jsonl (Ash, frozen) has prompts of 55-192 characters
(median 144) ~= 16-55 tokens, where H-X3's predicted rho_k(L) is flat. v2 adds
16 items with ~1024/1280/1536/2048 tokens of filler around ONE recoverable fact
(needle at start/quarter/middle/end), same four deterministic task types and
the same gold/verifier schema as v1 plus Manguito-harness keys (grader, expected).

Pure stdlib. Deterministic (seeds derived from item id). ASCII only.
NO model was run; token counts are ESTIMATES at 3.5 chars/token (v1 convention).
v1 is untouched. See agent-d-ember-d2-taskset-v2.md for limits.

Usage: python make_d2_taskset_v2.py [--out PATH] [--targets 1024,1280,1536,2048]
"""
from __future__ import annotations
import argparse, hashlib, json, os, random
from datetime import date

TOKENS_PER_CHAR = 3.5
TYPES = ["json_extract", "arith", "format", "factual_closed"]
# per type: (chars_per_token_bucket, split) -> dev gets buckets 0 & 3, test gets 1 & 2
BUCKETS = [(1024, "dev"), (1280, "test"), (1536, "test"), (2048, "dev")]
PLACEMENTS = ["start", "quarter", "middle", "end"]
PLACEMENT_FRAC = {"start": 0.02, "quarter": 0.25, "middle": 0.50, "end": 0.98}

FILLER_NAMES = ["Alba", "Bruno", "Celia", "Dario", "Elena", "Fabio", "Greta", "Hugo",
                "Irene", "Julio", "Klara", "Lorenzo", "Mabel", "Nestor", "Olivia", "Pablo",
                "Rosa", "Saul", "Teresa", "Ulises", "Vera", "Wilmer", "Ximena", "Yago", "Zoe"]
FILLER_CITIES = ["Arlés", "Belmonte", "Cáceres", "Durango", "Écija", "Ferrol", "Gerona", "Huesca",
                 "Ibiza", "Jerez", "Lugo", "Mérida", "Niebla", "Ourense", "Puebla", "Quito",
                 "Ronda", "Soria", "Trujillo", "Úbeda", "Vigo", "Zamora"]


def filler_names_ascii():
    return ["Alba", "Bruno", "Celia", "Dario", "Elena", "Fabio", "Greta", "Hugo",
            "Irene", "Julio", "Klara", "Lorenzo", "Mabel", "Nestor", "Olivia", "Pablo",
            "Rosa", "Saul", "Teresa", "Ulises", "Vera", "Wilmer", "Ximena", "Yago", "Zoe"]


FILLER_CITIES_ASCII = ["Arles", "Belmonte", "Caceres", "Durango", "Ecija", "Ferrol", "Gerona", "Huesca",
                       "Ibiza", "Jerez", "Lugo", "Merida", "Niebla", "Ourense", "Puebla", "Quito",
                       "Ronda", "Soria", "Trujillo", "Ubeda", "Vigo", "Zamora"]


def make_sentence(rng: random.Random) -> str:
    nm = rng.choice(filler_names_ascii())
    city = rng.choice(FILLER_CITIES_ASCII)
    lot = f"L-{rng.randint(1000, 3999)}"
    st = rng.choice(["Norte", "Sur", "Este", "Oeste", "Centro", "Alta", "Baja"])
    n = rng.randint(3, 240)
    w = rng.randint(20, 980)
    act = f"A-{rng.randint(4000, 8999)}"
    dep = rng.choice(["Central", "Norte", "Sur", "Este", "Oeste", "Rio", "Puerto"])
    seal = f"S-{rng.randint(100, 999)}"
    day = rng.randint(1, 28)
    month = rng.randint(1, 12)
    year = rng.choice([2024, 2025, 2026])
    g = f"G-{rng.randint(5000, 9999)}"
    h = rng.randint(1, 47)
    eq = f"E-{rng.randint(100, 899)}"
    val = round(rng.uniform(0.5, 99.5), 1)
    rt = f"R-{rng.randint(10, 99)}"
    dest = rng.choice(["norte", "sur", "este", "oeste", "centro"])
    t = rng.randint(0, 7)
    if t == 0:
        return f"El operario {nm} registro el lote {lot} en la estacion {st} con {n} cajas y un peso de {w} kg."
    if t == 1:
        return f"El acta {act} del deposito {dep} indica {n} envios revisados y sello {seal}."
    if t == 2:
        return f"La guia {g} fue firmada por {nm} el {year:04d}-{month:02d}-{day:02d} en la sede {city}."
    if t == 3:
        return f"El informe de la sede {city} reporta {n} solicitudes y una demora de {h} horas."
    if t == 4:
        return f"El tecnico {nm} calibro el equipo {eq} y anoto la lectura {val} en la hoja {act}."
    if t == 5:
        return f"La ruta {rt} paso por {city} con {n} paquetes y destino {dest}."
    if t == 6:
        return f"El control {act} verifico {n} sellos del deposito {dep} sin observaciones."
    return f"La bitacora del turno de {nm} menciona {n} llamadas atendidas en la sede {city} y {h} minutos de espera."


def build_filler(rng: random.Random, n_chars: int, forbid: list[str]) -> list[str]:
    sents: list[str] = []
    total = 0
    guard = 0
    while total < n_chars and guard < 20000:
        guard += 1
        s = make_sentence(rng)
        if any(f and f in s for f in forbid):
            continue
        sents.append(s)
        total += len(s) + 1
    return sents


def assemble(rng: random.Random, target_sentence: str, question: str, target_tokens: int,
             placement: str, forbid: list[str], forbid_target: list[str]) -> tuple[str, str]:
    target_chars = int(round(target_tokens * TOKENS_PER_CHAR))
    filler_chars = max(200, target_chars - len(target_sentence) - len(question) - 2)
    sents = build_filler(rng, filler_chars, forbid)
    filler = " ".join(sents)
    for f in forbid_target:
        assert f not in filler, f"forbidden {f!r} leaked into filler"
    idx = int(len(sents) * PLACEMENT_FRAC[placement])
    idx = max(0, min(len(sents), idx))
    sents2 = sents[:idx] + [target_sentence] + sents[idx:]
    prompt = " ".join(sents2) + "\n" + question
    assert prompt.count(target_sentence) == 1
    return prompt, filler


def make_json_item(rng: random.Random, name: str, age: int, city: str, active: bool, code: str,
                   target_tokens: int, placement: str) -> tuple[str, str, dict]:
    target = (f"Registro: {name} tiene {age} anos, vive en {city}, estado activo={str(active).lower()}, "
              f"codigo={code}.")
    question = (f"Extrae los datos del registro de {name} y responde SOLO con JSON valido con claves "
                f"name (string), age (int), city (string), active (bool), code (string).")
    prompt, _ = assemble(rng, target, question, target_tokens, placement,
                         forbid=[name, code, city, f"codigo={code}"], forbid_target=[name, code])
    gold = {"name": name, "age": age, "city": city, "active": active, "code": code}
    return prompt, target, gold


def make_arith_item(rng: random.Random, lot_a: str, lot_b: str, a: int, b: int, c: int,
                    target_tokens: int, placement: str) -> tuple[str, str, dict]:
    target = (f"El lote {lot_a} tiene {a} unidades y el lote {lot_b} tiene {b} unidades; "
              f"cada caja empaca exactamente {c} unidades.")
    question = (f"Cuantas cajas completas se pueden llenar con las unidades de los lotes {lot_a} y {lot_b}? "
                f"Usa division entera y responde SOLO con el numero entero.")
    prompt, _ = assemble(rng, target, question, target_tokens, placement,
                         forbid=[lot_a, lot_b], forbid_target=[lot_a, lot_b])
    return prompt, target, {"value": (a + b) // c, "a": a, "b": b, "c": c, "lot_a": lot_a, "lot_b": lot_b}


RULES = {
    "email": "Regla: un email valido tiene exactamente una @, un dominio con al menos un punto y ningun espacio.",
    "phone": "Regla: un telefono valido empieza con + o digito, tiene entre 7 y 15 digitos, y solo contiene digitos, espacios, parentesis, guiones o el signo +.",
    "date": "Regla: una fecha valida usa el formato YYYY-MM-DD y debe existir en el calendario gregoriano.",
}


def make_format_item(rng: random.Random, field: str, kind: str, value: str,
                     target_tokens: int, placement: str) -> tuple[str, str, dict]:
    target = f"En la ficha de control, el campo {field} contiene el valor: {value}."
    question = (f"{RULES[kind]} Segun esa regla, es valido el campo {field} como {kind}? "
                f"Responde SOLO con VALID o INVALID.")
    prompt, _ = assemble(rng, target, question, target_tokens, placement,
                         forbid=[field], forbid_target=[field])
    return prompt, target, {"field": field, "kind": kind, "value": value}


def make_factual_item(rng: random.Random, dock: str, code: str,
                      target_tokens: int, placement: str) -> tuple[str, str, dict]:
    target = f"El codigo de acceso del muelle {dock} es {code}."
    question = f"Cual es el codigo de acceso del muelle {dock}? Responde SOLO con el codigo exacto en mayusculas."
    prompt, _ = assemble(rng, target, question, target_tokens, placement,
                         forbid=[dock, code], forbid_target=[dock, code])
    return prompt, target, {"dock": dock, "code": code}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "d2_taskset_v2.jsonl"))
    args = ap.parse_args()

    items = []
    # deterministic per-item material tables (no reuse of names/codes/lots across items)
    json_material = [
        ("Miriam", 34, "Puebla", True, "K7-4821"),
        ("Rodrigo", 41, "Quito", False, "M2-1907"),
        ("Tomasa", 27, "Vigo", True, "R9-3340"),
        ("Efrain", 52, "Lugo", False, "T4-7055"),
    ]
    arith_material = [("L-7741", "L-8832", 173, 241, 18),
                      ("L-7104", "L-9026", 286, 132, 23),
                      ("L-7360", "L-8119", 317, 208, 25),
                      ("L-7693", "L-8547", 149, 327, 19)]
    format_material = [("F-4917", "date", "2028-02-29"),
                       ("F-5236", "phone", "12-AB-99"),
                       ("F-6108", "email", "lucia.mendez+ofertas@archivo-risco.co"),
                       ("F-6824", "date", "2027-02-29")]
    factual_material = [("Brisa", "TX-4821"),
                        ("Coral", "ZN-1907"),
                        ("Duna", "QV-3340"),
                        ("Faro", "HB-7055")]

    for t_idx, typ in enumerate(TYPES):
        for b_idx, (bucket_tokens, split) in enumerate(BUCKETS):
            placement = PLACEMENTS[(t_idx + b_idx) % 4]
            item_no = t_idx * len(BUCKETS) + b_idx + 1
            item_id = f"d2v2-{item_no:03d}"
            rng = random.Random(20261223 + item_no * 101)
            meta = {"length_bucket": f"L~{bucket_tokens}", "placement": placement, "seed": 20261223 + item_no * 101}
            if typ == "json_extract":
                name, age, city, active, code = json_material[b_idx]
                # vary a little per bucket while keeping material unique
                prompt, target, gold = make_json_item(rng, name, age, city, active, code, bucket_tokens, placement)
                item = {"id": item_id, "type": typ, "prompt": prompt, "gold": {"kind": "json_schema", "value": gold},
                        "verifier": "json_schema", "grader": "strict_json", "expected": gold,
                        "tags": ["long_context", "needle", placement, meta["length_bucket"]],
                        "split": split, "max_tokens": 96, "meta": {**meta, "target_sentence": target}}
            elif typ == "arith":
                lot_a, lot_b, a, b, c = arith_material[b_idx]
                prompt, target, g = make_arith_item(rng, lot_a, lot_b, a, b, c, bucket_tokens, placement)
                ans = (a + b) // c
                assert ans * c <= a + b < (ans + 1) * c
                item = {"id": item_id, "type": typ, "prompt": prompt, "gold": {"kind": "exact_int", "value": ans},
                        "verifier": "exact_int", "grader": "strict_int", "expected": ans,
                        "tags": ["long_context", "needle", placement, meta["length_bucket"]],
                        "split": split, "max_tokens": 16,
                        "meta": {**meta, "target_sentence": target, "a": a, "b": b, "c": c,
                                 "lot_a": lot_a, "lot_b": lot_b}}
            elif typ == "format":
                field, kind, value = format_material[b_idx]
                prompt, target, _ = make_format_item(rng, field, kind, value, bucket_tokens, placement)
                if kind == "email":
                    ok = value.count("@") == 1 and "." in value.split("@")[1] and " " not in value
                elif kind == "phone":
                    digits = sum(ch.isdigit() for ch in value)
                    allowed = set("0123456789 +-()")
                    ok = 7 <= digits <= 15 and value[0] in "+0123456789" and all(ch in allowed for ch in value)
                else:
                    y, m, d = (int(x) for x in value.split("-"))
                    try:
                        date(y, m, d); ok = True
                    except ValueError:
                        ok = False
                ans = "VALID" if ok else "INVALID"
                item = {"id": item_id, "type": typ, "prompt": prompt, "gold": {"kind": "exact_str", "value": ans},
                        "verifier": "exact_str", "grader": "strict_exact_case", "expected": ans,
                        "tags": ["long_context", "needle", placement, meta["length_bucket"]],
                        "split": split, "max_tokens": 8,
                        "meta": {**meta, "target_sentence": target, "field": field, "kind": kind, "value": value}}
            else:
                dock, code = factual_material[b_idx]
                prompt, target, _ = make_factual_item(rng, dock, code, bucket_tokens, placement)
                item = {"id": item_id, "type": typ, "prompt": prompt, "gold": {"kind": "exact_str_normalized", "value": code},
                        "verifier": "exact_str_normalized", "grader": "strict_exact_case", "expected": code,
                        "tags": ["long_context", "needle", placement, meta["length_bucket"], "no_accents_expected"],
                        "split": split, "max_tokens": 16,
                        "meta": {**meta, "target_sentence": target, "dock": dock}}
            chars = len(item["prompt"])
            est = round(chars / TOKENS_PER_CHAR)
            item["prompt_chars"] = chars
            item["approx_tokens"] = est
            item["meta"]["target_tokens_requested"] = bucket_tokens
            items.append(item)

    out = os.path.abspath(args.out)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=True) + "\n")
    manguito_out = os.path.join(os.path.dirname(out), "d2_suite_long_v2_manguito.json")
    cases = [{"id": it["id"], "category": it["type"], "prompt": it["prompt"], "max_tokens": it["max_tokens"],
              "grader": it["grader"], "expected": it["expected"], "tags": it["tags"], "split": it["split"],
              "approx_tokens": it["approx_tokens"]} for it in items]
    with open(manguito_out, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"suite_id": "d2_taskset_v2_long", "source": "d2_taskset_v2.jsonl (Ember / Agente D, cycle 1)",
                   "note": "Long-context stratum only (16 items). v1 (60 short items) stays in d2_taskset_v1.jsonl; use with Manguito d2_eval.py --suite.",
                   "cases": cases}, f, ensure_ascii=False)
        f.write("\n")
    print(f"manguito_suite: {manguito_out} (cases={len(cases)})")

    h = hashlib.sha256(open(out, "rb").read()).hexdigest()
    print(f"file: {out}")
    print(f"items: {len(items)}  sha256: {h}")
    print(f"dev: {sum(1 for i in items if i['split']=='dev')}  test: {sum(1 for i in items if i['split']=='test')}")
    print(f"types: { {t: sum(1 for i in items if i['type']==t) for t in TYPES} }")
    print(f"chars min/median/max: {min(i['prompt_chars'] for i in items)} / {sorted(i['prompt_chars'] for i in items)[len(items)//2]} / {max(i['prompt_chars'] for i in items)}")
    print(f"approx_tokens(3.5 char/tok) min/median/max: {min(i['approx_tokens'] for i in items)} / {sorted(i['approx_tokens'] for i in items)[len(items)//2]} / {max(i['approx_tokens'] for i in items)}")
    print("per item:")
    for it in items:
        ans = it["expected"]
        if isinstance(ans, dict):
            ans_s = "{" + ",".join(f"{k}={ans[k]}" for k in ans) + "}"
        else:
            ans_s = str(ans)
        print(f"  {it['id']} {it['split']:<4} {it['type']:<15} req~{it['meta']['target_tokens_requested']:<5} chars={it['prompt_chars']:<5} approx_tok={it['approx_tokens']:<5} placement={it['meta']['placement']:<7} ans={ans_s}")


if __name__ == "__main__":
    main()
