# RELIC — Agente A (Track A) / Ciclo 1 — Nota de decisión: taskset D2 canónico

**Fecha:** 2026-12-23 (America/Bogota)  
**Autor:** Track A (Agente A)  
**Para:** MausBot (líder)  
**Estado:** recomendación basada en inspección de archivos; NO ejecutado ningún taskset contra modelo.

## 1) Candidatos inspeccionados

| Candidato | Archivo (fuente) | SHA256 | Formato | N | Split (dev/test) | Tipos |
|---|---|---|---|---:|---:|---|
| Track C v1 | `task-workspaces/4e01abce.../deliverables/d2_taskset_v1.jsonl` | `ef8c4843141a16fd98055bbea3caea5b646d47b093d8d5c794748b036cdfc270` | JSONL (1 caso/línea) | 60 | 24 / 36 | json_extract, arith, format, factual_closed (15 c/u) |
| Track A v1.1 | `task-workspaces/7cba073a.../44b64381.../RELIC_ciclo1_agenteA_d2_taskset_v1_1.jsonl` | `57655c63eb4ce8c0152f879315728aed9407ad4c48a1ef168fef6852e68f1abd` | JSONL (1 caso/línea) | 60 | 20 / 40 | json_extract, arith, format_classify, factual_closed (15 c/u) |
| Track E smoke v1 | `task-workspaces/e31efc63.../protocol/d2/Track E_smoke_v1.json` | `a47102da1d7c4024ed3823b80b9419066f5aa4d5def87a252adcf2a9788c4610` | JSON (suite con `cases[]`) | 12 | sin split dev/test | arithmetic, json_extract, exact (4 c/u) |

## 2) Diferencias de esquema/campos

| Campo | Track C v1 | Track A v1.1 | Track E smoke |
|---|---|---|---|
| Estructura | JSONL por caso | JSONL por caso | JSON único (`suite_id`, `status`, `rules`, `cases`) |
| ID | `d2-001` | `d2-001` | `arith_01` |
| Tipo | `type` (`format`) | `type` (`format_classify`) | `category` |
| Verificador | `verifier` (`exact_str`) | `verifier` (`exact_string`) | `grader` (`strict_int/strict_json/strict_exact_case`) |
| Gold | `gold.kind/value` | `gold.kind/value` | `expected` directo |
| Split | `split` dev/test | `split` dev/test | no hay |
| Tags | `easy/medium` | `easy/medium` + `date_iso/phone/email/grounded` | no hay |
| max_tokens | no | no | sí (`max_tokens`) |
| Estado declarado | no explícito | no explícito | explícito: "SMOKE... NO es evidencia científica" |

## 3) Diferencias de contenido observadas

- **Track C v1**: 60 casos, 24 dev / 36 test. Incluye `active` bool en esquema JSON (más completo) y aritmética con precedencia (`3 + 2 * 1`). Buen equilibrio y alineado con protocolo C (24/36).
- **Track A v1.1**: 60 casos, 20 / 40. Más casos de test. Factuales "grounded" usan datos del propio lab (i5-9400F, RPi4, Q4_0) — útiles pero con riesgo de sesgo por contexto interno (marcar). Corrigió bug propio (`2023-02-29` marcado VALID en v1; v1.1 lo pone INVALID). Generador guardado y hash verificado.
- **Track E smoke**: 12 casos, otro esquema. Útil para validar arnés/harness (grader + max_tokens), no como suite de evaluación D2.

## 4) Bugs / riesgos

- Track A v1: **gold inconsistente** en `2023-02-29` (supersedida por v1.1). No usar.
- Track C v1 / Track A v1.1: no incluyen `max_tokens` ni `category/grader` del harness de Track E; requieren adaptador si se ejecutan con `d2_eval.py` de Track E.
- Track E smoke: no tiene split dev/test ni tamaño suficiente para decisión D2; mezclar con evaluación sería fuga/confusión.
- Naming inconsistente (`format` vs `format_classify`, `exact_str` vs `exact_string`) impide mezcla directa.

## 5) Recomendación (para líder)

**Recomendación:** declarar **dos artefactos canónicos con propósito distinto**, no uno solo:

1. **Suite de evaluación D2 (decisión de política):** `Track C v1` (`ef8c48...`, 60, 24/36) como base canónica de evaluación, porque ya sigue el split 24/36 propuesto por C y tiene esquema JSONL homogéneo.  
   - Acción menor antes de congelar: añadir nota de generador/hash en su carpeta y unificar nombres de campos con un adaptador (no editar casos).
2. **Smoke de arnés/ingeniería:** `Track E smoke v1` (`a47102...`, 12) solo para validar runner/grader/telemetría. Mantener su etiqueta "NO evidencia científica".
3. **Track A v1.1** (`57655c...`): mantener como variante alternativa/semilla de ampliación (aporta factual grounded y generador Python explícito). No mezclar con Track C v1 en la misma corrida; si se usa, renombrar a `v1.1-Track A` y registrar su propio hash.

**No recomendado:** fusionar manualmente Track C+Track A+Track E en un solo archivo sin versionado nuevo (rompe hashes y trazabilidad).

## 6) Siguiente paso mínimo
- Líder elige (1) Track C v1 o (2) Track A v1.1 como suite canónica de evaluación y lo anota en tablero. Default sugerido: **Track C v1** por ajuste al protocolo C.
- Crear un adaptador pequeño (E/Track E) que mapee `verifier/gold` JSONL -> `grader/expected` del harness, sin tocar los casos congelados.
- Marcar v1 Track A como supersedida. 

**No verificado:** no ejecuté `d2_eval.py` de Track E contra ninguno; no comprobé que Track C v1 y el harness de Track E sean compatibles sin adaptador.
