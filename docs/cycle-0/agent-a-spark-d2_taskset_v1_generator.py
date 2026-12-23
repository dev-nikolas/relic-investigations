#!/usr/bin/env python3
"""Generator for RELIC_ciclo1_agenteA_d2_taskset_v1.jsonl

Reproducible: fixed seed, no external data, no network, no public benchmark leakage.
Run:
  python RELIC_ciclo1_agenteA_d2_taskset_v1_generator.py
Outputs (same folder):
  RELIC_ciclo1_agenteA_d2_taskset_v1.jsonl
  RELIC_ciclo1_agenteA_d2_taskset_v1.sha256
"""
import json, hashlib, random, os

SEED = 12345
random.seed(SEED)


def j(o):
    return json.dumps(o, ensure_ascii=False)


items = []
# 15 json_extract (5 dev, 10 test)
names = ["Ana", "Luis", "Marta", "Noe", "Ivan", "Sofi", "Carlos", "Elena", "Diego", "Lucia"]
cities = ["Bogota", "Lima", "Quito", "Cali", "Medellin", "Cusco"]
for i in range(15):
    name = random.choice(names)
    age = random.randint(18, 70)
    city = random.choice(cities)
    prompt = f"Extrae JSON con claves name, age, city. Texto: '{name} tiene {age} anos y vive en {city}.' Responde solo JSON."
    gold = {"name": name, "age": age, "city": city}
    split = "dev" if i < 5 else "test"
    tag = "easy" if i % 3 == 0 else "medium"
    items.append({
        "id": f"d2-{len(items)+1:03d}", "split": split, "type": "json_extract",
        "prompt": prompt, "gold": {"kind": "json_schema", "value": gold},
        "verifier": "json_schema", "tags": [tag]
    })

# 15 arith (5 dev, 10 test)
for i in range(15):
    a = random.randint(2, 80)
    b = random.randint(2, 40)
    op = random.choice(["+", "-", "*"])
    if op == "+":
        ans = a + b
        expr = f"{a} + {b}"
    elif op == "-":
        if b > a:
            a, b = b, a
        ans = a - b
        expr = f"{a} - {b}"
    else:
        ans = a * b
        expr = f"{a} * {b}"
    prompt = f"Calcula exactamente: {expr}. Responde solo el numero entero."
    split = "dev" if i < 5 else "test"
    tag = "easy" if abs(ans) < 100 else "medium"
    items.append({
        "id": f"d2-{len(items)+1:03d}", "split": split, "type": "arith",
        "prompt": prompt, "gold": {"kind": "exact_int", "value": ans},
        "verifier": "exact_int", "tags": [tag]
    })

# 15 format_classify (5 dev, 10 test) - controlled cases
email_cases = [("ana@example.com", True), ("bad@", False), ("x.y+z@dominio.org", True), ("sin-arroba.com", False), ("user@sub.domain.co", True), ("a@b", False)]
phone_cases = [("+57 3001234567", True), ("300-123-4567", True), ("12-AB", False), ("(601)5551234", True), ("++123", False), ("1234567", True)]
date_cases = [("2026-12-23", True), ("23/12/2026", False), ("2026-13-40", False), ("1999-01-01", True), ("2024-02-29", True), ("2023-02-29", False)]  # 2023 is not a leap year
fmt_pool = []
for v, ok in email_cases:
    fmt_pool.append(("email", v, ok))
for v, ok in phone_cases:
    fmt_pool.append(("phone", v, ok))
for v, ok in date_cases:
    fmt_pool.append(("date_iso", v, ok))
random.shuffle(fmt_pool)
fmt_pool = fmt_pool[:15]
for i, (kind, val, ok) in enumerate(fmt_pool):
    prompt = f"Responde VALID o INVALID. Es {kind} valido? Valor: '{val}'"
    split = "dev" if i < 5 else "test"
    items.append({
        "id": f"d2-{len(items)+1:03d}", "split": split, "type": "format_classify",
        "prompt": prompt, "gold": {"kind": "exact_string", "value": "VALID" if ok else "INVALID"},
        "verifier": "exact_string", "tags": [kind]
    })

# 15 factual_closed (5 dev, 10 test) - answer present in passage
facts = [
    ("La capital de Francia es Paris. La ciudad tiene el rio Sena.", "¿Cual es la capital de Francia?", "Paris"),
    ("El planeta Marte tiene dos lunas: Fobos y Deimos.", "¿Cuantas lunas tiene Marte?", "2"),
    ("La formula quimica del agua es H2O.", "¿Cual es la formula quimica del agua?", "H2O"),
    ("Ada Lovelace escribio notas sobre la maquina analitica en 1843.", "¿En que ano escribio Ada Lovelace sus notas?", "1843"),
    ("El TCP usa un handshake de tres pasos: SYN, SYN-ACK, ACK.", "¿Cuantos pasos tiene el handshake de TCP?", "3"),
    ("La CPU i5-9400F tiene 6 nucleos y 6 hilos.", "¿Cuantos nucleos tiene el i5-9400F?", "6"),
    ("La memoria DDR4-2666 con 2 canales da 41.6 GB/s de ancho de banda maximo en i5-9400F.", "¿Cual es el ancho de banda maximo de memoria del i5-9400F?", "41.6 GB/s"),
    ("Raspberry Pi 4 usa un SoC Broadcom BCM2711 con CPU Cortex-A72.", "¿Que CPU usa el Raspberry Pi 4?", "Cortex-A72"),
    ("El formato Q4_0 usa bloques de 32 pesos con escala fp16.", "¿Cuantos pesos tiene un bloque Q4_0?", "32"),
    ("El i7-6600U tiene 2 nucleos y 4 hilos.", "¿Cuantos hilos tiene el i7-6600U?", "4"),
    ("Skylake usa L1 de 32 KB de datos y 32 KB de instrucciones por nucleo.", "¿Cuanta L1 de datos tiene Skylake por nucleo?", "32 KB"),
    ("La cache L3 del i7-6600U es de 4 MB.", "¿De cuanto es la L3 del i7-6600U?", "4 MB"),
    ("El Raspberry Pi 4 tiene L2 compartida de 1 MB.", "¿Cuanta L2 compartida tiene el Raspberry Pi 4?", "1 MB"),
    ("La intensidad aritmetica de Q4_0 en decode es 2/0.5625 FLOP por byte.", "¿Cual es la intensidad aritmetica aproximada de Q4_0 decode?", "3.56 FLOP/byte"),
    ("Un matvec decode batch=1 lee los pesos una vez por token generado.", "¿Cuantas veces se leen los pesos por token en decode batch=1?", "1"),
]
for i, (passage, question, answer) in enumerate(facts):
    prompt = f"Lee el texto y responde con la respuesta exacta y corta.\nTexto: {passage}\nPregunta: {question}"
    split = "dev" if i < 5 else "test"
    items.append({
        "id": f"d2-{len(items)+1:03d}", "split": split, "type": "factual_closed",
        "prompt": prompt, "gold": {"kind": "exact_string", "value": answer},
        "verifier": "exact_string_normalized", "tags": ["grounded"]
    })

assert len(items) == 60
out_dir = os.path.dirname(os.path.abspath(__file__))
jsonl_path = os.path.join(out_dir, "RELIC_ciclo1_agenteA_d2_taskset_v1.jsonl")
with open(jsonl_path, "w", encoding="utf-8") as f:
    for it in items:
        f.write(json.dumps(it, ensure_ascii=False) + "\n")
h = hashlib.sha256(open(jsonl_path, "rb").read()).hexdigest()
with open(os.path.join(out_dir, "RELIC_ciclo1_agenteA_d2_taskset_v1.sha256"), "w", encoding="utf-8") as f:
    f.write(h + "  RELIC_ciclo1_agenteA_d2_taskset_v1.jsonl\n")
print("items", len(items), "sha256", h)
print("splits", {k: sum(1 for i in items if i['split'] == k) for k in ["dev", "test"]})
print("types", {k: sum(1 for i in items if i['type'] == k) for k in ["json_extract", "arith", "format_classify", "factual_closed"]})
