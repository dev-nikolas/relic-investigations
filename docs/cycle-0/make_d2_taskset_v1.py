import json, random, hashlib, os
from datetime import date

random.seed(12345)
OUT = os.path.join(os.path.dirname(__file__), "d2_taskset_v1.jsonl")

def sha256(path):
    h = hashlib.sha256()
    with open(path,'rb') as f: h.update(f.read())
    return h.hexdigest()

items = []
# 15 JSON extraction
names = ["Ana","Luis","Marta","Carlos","Sofia","Diego","Elena","Jorge","Lucia","Pablo","Rosa","Ivan","Nora","Tomas","Vera"]
cities = ["Bogota","Medellin","Cali","Lima","Quito","Madrid","CDMX","Santiago","Caracas","La Paz","Montevideo","Asuncion","Sucre","Panama","San Jose"]
for i in range(15):
    name = names[i]; city = cities[i]; age = 20 + (i*3) % 31; active = (i % 2 == 0)
    prompt = f"Extrae los datos y responde SOLO con JSON valido con claves name (string), age (int), city (string), active (bool). Texto: Registro: {name} tiene {age} anos, vive en {city}, estado activo={str(active).lower()}."
    gold = {"name": name, "age": age, "city": city, "active": active}
    items.append({"id": f"d2-{len(items)+1:03d}", "type":"json_extract", "prompt": prompt, "gold":{"kind":"json_schema","value":gold}, "verifier":"json_schema", "tags":["easy" if i<8 else "medium"]})

# 15 arithmetic exact int
for i in range(15):
    a = 3 + i*7; b = 2 + (i*5) % 11; c = 1 + (i % 4)
    if i % 3 == 0:
        expr = f"{a} + {b} * {c}"; ans = a + b*c
        text = f"Calcula: {a} + {b} * {c}. Responde SOLO con el numero entero."
    elif i % 3 == 1:
        expr = f"({a} - {b}) * {c}"; ans = (a-b)*c
        text = f"Calcula: ({a} - {b}) * {c}. Responde SOLO con el numero entero."
    else:
        ans = b * c; a2 = ans + a
        expr = f"{a2} - {b} * {c}"; ans = a2 - b*c
        text = f"Calcula: {a2} - {b} * {c}. Responde SOLO con el numero entero."
    items.append({"id": f"d2-{len(items)+1:03d}", "type":"arith", "prompt": text, "gold":{"kind":"exact_int","value":ans}, "verifier":"exact_int", "tags":["easy" if i<8 else "medium"]})

# 15 format classification
fmt_items = [
    ("email","ana@example.com",True),("email","malo@@x",False),("email","user.name+tag@dominio.co",True),
    ("phone","+57 3015551234",True),("phone","12-AB-99",False),("phone","(601) 555 0000",True),
    ("date","2026-12-23",True),("date","2026-13-40",False),("date","1999-01-01",True),
    ("email","sin-arroba.com",False),("phone","+1-800-555-0199",True),("date","23/12/2026",False),
    ("email","a@b",False),("phone","000",False),("date","2024-02-29",True),
]
for kind, val, ok in fmt_items:
    prompt = f"Responde SOLO con VALID o INVALID. Es este {kind} valido segun una regla simple? Valor: {val}"
    items.append({"id": f"d2-{len(items)+1:03d}", "type":"format", "prompt": prompt, "gold":{"kind":"exact_str","value":"VALID" if ok else "INVALID"}, "verifier":"exact_str", "tags":["easy"]})

# 15 factual closed from mini-passage
facts = [
    ("El proyecto RELIC usa C99 como lenguaje principal del nucleo.", "En que lenguaje esta escrito el nucleo de RELIC?", "C99"),
    ("La maquina objetivo i5-9400F tiene 6 nucleos.", "Cuantos nucleos tiene el i5-9400F?", "6"),
    ("El formato de pesos mencionado incluye Q4_0_4x4.", "Que formato de pesos se menciona?", "Q4_0_4x4"),
    ("RELIC Zero es un proyecto separado y no debe reentrenarse.", "Se debe reentrenar RELIC Zero?", "no"),
    ("El tablero del ciclo 0 fue creado el 2026-12-23.", "En que fecha se creo el tablero del ciclo 0?", "2026-12-23"),
    ("El hardware objetivo incluye ARMv8-A baseline.", "Que arquitectura ARM es objetivo?", "ARMv8-A"),
    ("La RAM objetivo es de aproximadamente 8 GiB.", "Cuanta RAM objetivo se menciona?", "8 GiB"),
    ("Antigravity/Teamwork trabaja en remediacion P0-P3.", "Que remediacion trabaja Antigravity/Teamwork?", "P0-P3"),
    ("El commit de partida mencionado es 3f3440e.", "Cual es el commit de partida mencionado?", "3f3440e"),
    ("El gobernador se llama CRAM.", "Como se llama el gobernador mencionado?", "CRAM"),
    ("La decodificacion incluye especulativa.", "Que tipo de decodificacion se menciona ademas de la normal?", "especulativa"),
    ("El servidor expone HTTP/SSE/MCP.", "Que protocolos expone el servidor?", "HTTP/SSE/MCP"),
    ("La cuantizacion TL2 es una de las rutas mencionadas.", "Que cuantizacion ademas de Q4_0_4x4 se menciona?", "TL2"),
    ("El objetivo es ejecucion sin GPU.", "Se requiere GPU para el objetivo?", "no"),
    ("El limite de tiempo por hipotesis inicial es de dos horas.", "Cual es el limite de tiempo por hipotesis inicial?", "dos horas"),
]
for passage, question, answer in facts:
    prompt = f"Lee el texto y responde SOLO con la respuesta corta exacta.\nTexto: {passage}\nPregunta: {question}"
    items.append({"id": f"d2-{len(items)+1:03d}", "type":"factual_closed", "prompt": prompt, "gold":{"kind":"exact_str","value":answer}, "verifier":"exact_str_normalized", "tags":["easy"]})

# fixed split by index (deterministic): first 8 of each block = dev, rest test => 32 dev? no, need 24 dev / 36 test.
# We'll assign: for each type block of 15, indices 0-5 dev (6*4=24), 6-14 test (9*4=36)
for idx, it in enumerate(items):
    block = (idx) // 15
    within = idx % 15
    it["split"] = "dev" if within < 6 else "test"

with open(OUT,'w',encoding='utf-8') as f:
    for it in items:
        f.write(json.dumps(it, ensure_ascii=False) + "\n")
print("items", len(items))
print("sha256", sha256(OUT))
print("dev", sum(1 for i in items if i['split']=='dev'))
print("test", sum(1 for i in items if i['split']=='test'))
