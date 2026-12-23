#!/usr/bin/env python3
"""validate_results.py — valida crudos D2 (JSONL) y D1 (CSV) contra protocol/resultados_schema.json.

Validador minimo en stdlib (no requiere jsonschema): soporta $ref, oneOf, type, const,
enum, required, properties, additionalProperties:false, items, minItems, minimum,
exclusiveMinimum y pattern.

Uso: python protocol/scripts/validate_results.py protocol/resultados_schema.json raw/simulated/*.jsonl raw/pilot/d1_canonical.csv
Salida: una linea por archivo y codigo 0 si todo valida, 1 si hay errores.
"""
import csv, glob, json, os, re, sys

def resolve(ref, root):
    node = root
    for part in ref.lstrip("#/").split("/"):
        node = node[part]
    return node

def check(inst, sch, root, path="$"):
    errs = []
    if "$ref" in sch:
        return check(inst, resolve(sch["$ref"], root), root, path)
    if "oneOf" in sch:
        ok = [check(inst, s, root, path) for s in sch["oneOf"]]
        good = [e for e in ok if not e]
        if len(good) != 1:
            errs.append(f"{path}: oneOf encajo en {len(good)} variantes (esperado 1)")
        return errs
    t = sch.get("type")
    if t is not None:
        types = t if isinstance(t, list) else [t]
        def matches(x, tt):
            if tt == "null": return x is None
            if tt == "boolean": return isinstance(x, bool)
            if tt == "integer": return isinstance(x, int) and not isinstance(x, bool)
            if tt == "number": return isinstance(x, (int, float)) and not isinstance(x, bool)
            if tt == "string": return isinstance(x, str)
            if tt == "array": return isinstance(x, list)
            if tt == "object": return isinstance(x, dict)
            return False
        if not any(matches(inst, tt) for tt in types):
            errs.append(f"{path}: tipo {type(inst).__name__} no permitido {types}")
            return errs
    if "const" in sch and inst != sch["const"]:
        errs.append(f"{path}: {inst!r} != const {sch['const']!r}")
    if "enum" in sch and inst not in sch["enum"]:
        errs.append(f"{path}: {inst!r} no esta en {sch['enum']}")
    if isinstance(inst, dict):
        for r in sch.get("required", []):
            if r not in inst:
                errs.append(f"{path}: falta campo requerido '{r}'")
        props = sch.get("properties", {})
        for k, v in inst.items():
            if k in props:
                errs += check(v, props[k], root, f"{path}.{k}")
            elif sch.get("additionalProperties") is False:
                errs.append(f"{path}: propiedad extra no permitida '{k}'")
    if isinstance(inst, list):
        if len(inst) < sch.get("minItems", 0):
            errs.append(f"{path}: {len(inst)} items < minItems {sch['minItems']}")
        if "items" in sch:
            for i, v in enumerate(inst):
                errs += check(v, sch["items"], root, f"{path}[{i}]")
    if isinstance(inst, (int, float)) and not isinstance(inst, bool):
        if "minimum" in sch and inst < sch["minimum"]:
            errs.append(f"{path}: {inst} < minimo {sch['minimum']}")
        if "exclusiveMinimum" in sch and inst <= sch["exclusiveMinimum"]:
            errs.append(f"{path}: {inst} <= minimo exclusivo {sch['exclusiveMinimum']}")
    if isinstance(inst, str) and "pattern" in sch and not re.fullmatch(sch["pattern"], inst):
        errs.append(f"{path}: '{inst[:40]}' no cumple patron {sch['pattern']}")
    return errs

def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    schema_path = sys.argv[1]
    with open(schema_path, encoding="utf-8") as f:
        schema = json.load(f)
    total_err = 0
    for pattern in sys.argv[2:]:
        for p in sorted(glob.glob(pattern)) or [pattern]:
            errs = []
            if p.lower().endswith(".jsonl"):
                n = 0
                with open(p, encoding="utf-8") as f:
                    for ln, line in enumerate(f, 1):
                        line = line.strip()
                        if not line:
                            continue
                        n += 1
                        try:
                            rec = json.loads(line)
                        except Exception as e:
                            errs.append(f"linea {ln}: JSON invalido: {e}")
                            continue
                        errs += [f"linea {ln}: {e}" for e in check(rec, schema, schema)]
                print(f"[{'OK' if not errs else 'FAIL'}] {p} ({n} registros)")
            elif p.lower().endswith(".csv"):
                with open(p, newline="", encoding="utf-8-sig") as f:
                    r = csv.reader(f)
                    header = next(r, [])
                    rows = sum(1 for _ in r)
                exp = schema["$defs"]["d1_csv_row"]["required"]
                order_ok = header == exp
                if not order_ok:
                    errs.append(f"columnas {header} != esperadas {exp}")
                print(f"[{'OK' if not errs else 'FAIL'}] {p} ({rows} filas, orden de columnas {'OK' if order_ok else 'DISTINTO'})")
            else:
                print(f"[SKIP] {p}: extension no soportada")
            for e in errs[:12]:
                print("   ", e)
            if len(errs) > 12:
                print(f"    ... y {len(errs) - 12} errores mas")
            total_err += len(errs)
    print(f"[validate_results] errores={total_err}")
    sys.exit(1 if total_err else 0)

if __name__ == "__main__":
    main()
