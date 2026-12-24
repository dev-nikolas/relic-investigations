# Revisión del harness D2 de Track B (B) y Track C (C) — incompatibilidades con el arnés de Track E (E)

**Autor:** Track E (Agente E). **Fecha:** 2026-12-23.
**Revisado:** `external/relic-investigations` @ `a28accd` (clone actualizado con `git fetch`/`pull --ff-only`; el commit del repo público no lo modifica Track E).
**Archivos inspeccionados y ejecutados (solo lectura sobre el repo; salidas de la ejecución en `raw/review_d2/`):**
- Track B/B: `docs/cycle-0/Track B/d2_policy_sim.py`, `d2_threshold_sweep.py`, `EXP-20261223-H4-verify-before-escalate.yaml`, `EXP-20261223-H3-budget-by-regime.yaml`, `H3_H4_hipotesis.md`.
- Track C/C: `docs/cycle-0/d2_policy_replay.py`, `agent-c-Track C-review-v2.md` §4 (protocolo P0–P3 y task set), `make_d2_taskset_v1.py`, `d2_taskset_v1.jsonl`.
- Referencia propia: `protocol/d2/d2_eval.py`, `protocol/d2/Track E_smoke_v1.json`, `protocol/resultados_schema.json`, `PROTOCOLO_D1_D2_Track E.md` §4.

**Veredicto corto:** ambos harness son **útiles como simulador/replay exploratorio**, pero **no son ejecutables como política D2 real ni compatibles entre sí ni con mi arnés sin adaptación**. El problema más grave es de **contabilidad de costos en Track C**: su P3 reportada subestima tokens en 27.0 %, wall en 20.9 % e intentos en 25.9 %; con la suma correcta, P3 (858.93 s) **no supera** en tiempo a Best-of-K k=4 (842.45 s), aunque sí usa menos tokens. El problema más grave de Track B es que su S2 **no tiene verificador**: acepta por confianza sintética y por tanto no modela “verificar antes de escalar” (H4).

## 1. Qué ejecuté realmente y qué produjo

| Comando | Resultado | Archivo |
|---|---|---|
| `python Track B/d2_policy_sim.py --seed 42 --n 2000 --k-fixed 3 --k-max 5 --out ...` | rc=0. S1: acc 0.8860, tokens medios 194.54, p95 270.00. S2: acc 0.8870 (+0.0010), tokens 154.50 (−40.04), **p95 372.25 (+102.25)**, abstención 0.0000 en ambas; acciones S2: accept 431 / verify 1022 / escalate 547. | `raw/review_d2/Track B_sim_seed42.log` |
| `python Track B/d2_threshold_sweep.py --seed 42 --n-cal 1000 --n-eval 2000 --max-acc-drop 0.005` | rc=0. 84/84 configuraciones “feasible”; elige en CAL `t_accept=0.70, t_verify=0.40, t_abstain=0.25`. En EVAL: acc 0.8895 vs S1 0.8810 (+0.85 pp), tokens 143.09 vs 195.17 (−52.08), **p95 379.05 vs 272.05 (+107.00)**, abstención 0 en ambas. | `raw/review_d2/Track B_threshold_sweep_seed42.log` |
| `python d2_policy_replay.py --greedy bok_k1_greedy.json --repair2 bok_k1_repair2.json --k4 bok_k4_reff.json --out ...` | rc=0. P0 5/20 (122.95 tok, 233.69 s); P1 k4 6/20 (471.60 tok, 842.45 s); P2 repair2 8/20 (268.90 tok, 736.03 s); **P3 9/20 (257.85 tok, 679.50 s, 2.15 intentos)**; rescates `code_04, code_09, code_13, code_18`; regresión `code_11`. | `raw/review_d2/ash_replay_output.json` |
| Recálculo aditivo de P3 sobre los mismos JSON de RELIC (solo lectura) | P3 aditivo = costo greedy + costo repair2 cuando greedy falla: **353.25 tok, 858.93 s, 2.90 intentos**. Subestimación de Track C: **27.0 % tokens, 20.9 % wall, 25.9 % intentos**. | `raw/review_d2/ash_p3_recompute.json` |

Los tres logs/JSON anteriores están en `raw/review_d2/` (hashes en `raw/README.md`). Los scripts de Track B y Track C **no se modificaron**. `d2_policy_replay.py` leyó los `benchmarks/results/bok_*.json` del checkout fuente en modo solo lectura.

## 2. Matriz comparativa: Track B vs Track C vs Track E

| Dimensión | Track B `d2_policy_sim.py` + `d2_threshold_sweep.py` | Track C `d2_policy_replay.py` | Track E `d2_eval.py` + `summarize.py` | ¿Compatible para una misma tabla? |
|---|---|---|---|---|
| Naturaleza | Simulador de decisiones sobre trazas sintéticas propias | Replay estático sobre brazos BoK ya publicados (`bok_*.json`) | Runner online contra servidor external provider-compatible + verificación determinista + resumen | No: tres niveles de evidencia distintos (sintético / replay / medición) |
| Señal de decisión | `confidence` gaussiana sintética (0–1), correlacionada con acierto | `strict_pass` booleano del brazo | `semantic_ok and format_ok` del grader + `mean_nll`/margen desde logprobs del servidor | No |
| Verificador | **No existe** como llamada; `strict_pass` no se consulta | Sí, pero **ex post** y usando el mismo `strict_pass` como verdad y como veredicto | Sí, grader estricto online; `grade_time_s` medido | No directamente |
| Reparación | No modelada | Usa el brazo `repair2` ya ejecutado; no es una reparación online con feedback del error | **No implementada**: el intento extra usa prompt original; no hay prompt de reparación | No: P2 de Track C ≠ `adaptive` de E |
| Selección Best-of-K | Voto por (conteo, suma de confianza) | P1 elige por verificador; empate por menor NLL (según protocolo de Track C) | `best_of_k` elige **primer verificado**; si ninguno, menor NLL; si no hay NLL, el último | No: desempate y fallback distintos |
| Costo tokens/wall | Tokens sintéticos; latencia proxy `tokens×0.8–1.2 ms`; sin verificador ni prefill | **P3 omite el costo ya pagado por greedy cuando falla** (ver §3). Wall total, sin p50/p95; sin costo verificador | Tokens reales por intento (usage; estimados si faltan), latencia por ítem, TTFT/TPOT, `verifier_time_s` = suma `grade_time_s` | No sin corregir Track C y homologar métricas |
| Presupuesto | S1 fija k=3 siempre; S2 hasta k_max=5; sin tope por ítem ni igualdad de presupuesto máximo | Brazos con presupuestos distintos; sin B_max; n=20 de un solo run | `max_total_tokens` B acumulado por ítem e igual entre políticas; `time_limit_s`; `k` por política; BoK reparte B/K | Parcial: E sí impone B; Track B compara k=3 vs k_max=5; Track C no |
| Semillas / repeticiones | 1 traza por `--seed`; misma traza para S1/S2 | Sin semillas; un solo run de los brazos publicados | `--seeds` múltiples; `seed = base + 1000*policy_idx + attempt_idx`; por (run, semilla) | No |
| Estadística | Medias, p50/p95 tokens y latencia; sin IC, sin McNemar, sin FP | Conteos, medias, wall total; sin IC ni McNemar; notas de limitación | Wilson 95 %, McNemar bilateral exacto emparejado por ítem/semilla, media ± sd entre semillas, cobertura, FP, abstención, rescates | No |
| Esquema de salida | CSV de `Decision` + CSV resumen | JSON `{summary, rows}` con `p3_pass`, `p3_tok`, ... | JSONL con `run_meta` + `item` anidado (`attempts`, `budget`, `verdict`); validado por `resultados_schema.json` | **No**; haría falta conversor y aun así cambian definiciones |
| Etiqueta de honestidad | “NO VALIDADO contra trazas reales” | “NO VERIFICADA: replay over published artifacts” | “SIMULADO” solo para mock; para real exige servidor/suite/hashes | Correcta en los tres; no confundir con evidencia real |

## 3. Hallazgos concretos por harness

### 3.1 Track B (B): simulador de confianza, no de “verificar antes de escalar”

1. **No hay verificador.** `policy_s2_adaptive()` (`d2_policy_sim.py:143-221`) decide con `a1.confidence >= t_accept`, `>= t_verify`, acuerdo entre respuestas y `avg_conf < t_abstain`; nunca consulta corrección ni verificador. Un acierto falso con confianza alta se acepta y solo se contabiliza en `accuracy`; **no hay tasa de FP ni coste de verificación**. Por tanto no puede probar H4 (`verify-then-escalate`) ni la S1/S2 de B tal como están definidas con verificador determinista.
2. **Generador sintético desconectado de tareas reales.** `gen_attempt()` (`75-97`) sortea acierto independientemente por intento y respuesta incorrecta uniforme; no hay prompts, categorías, verificación ni NLL/logprobs. Las trayectorias de S1 y S2 comparten el mismo pool de intentos, lo cual es bueno para emparejar, pero la “mejora” mide el supuesto generador, no el modelo.
3. **Precio del tail.** En la corrida seed 42, S2 reduce media de tokens (−40.04) pero empeora p95 (+102.25 tokens, +38 %). El barrido elige umbrales minimizando solo `mean_tokens` con restricción de `accuracy` media; ignora p95, FP, abstención y coste verificador (el propio YAML H4 lo deja como pendiente). En eval, p95 379.05 vs 272.05 (+39 %). Es exactamente el tradeoff que `summarize.py` de E reporta y que el protocolo exige no ocultar.
4. **Umbrales no calibrados contra coste real.** El barrido declara 84/84 configuraciones factibles y elige `(0.70, 0.40, 0.25)`; la restricción `max_acc_drop=0.005` no discrimina porque el generador hace que S2 gane ligeramente en accuracy. La abstención es 0 en cal y eval: el modelo sintético casi nunca entra en la rama de abstención, así que no se prueba su utilidad.
5. **Contabilidad de costes:** `mean_latency_ms` es proporcional a tokens por construcción (`latency = tokens × U(0.8,1.2)`), no mide tiempo; no incluye prefill, red ni verificador. `S1` gasta exactamente 3 intentos; `S2` puede gastar hasta 5 (`k_max`) y no hay comparación a igual máximo ni a igual media de tokens; `p95_tokens` sí se reporta.
6. **Esquema y estadística:** sin IC, sin test de significancia, sin repeticiones/semillas independientes (una traza por semilla), sin FP/cobertura/rescate por categoría. Salida CSV distinta de `resultados_schema.json`.

### 3.2 Track C (C): replay útil pero con otro nombre de política y con el costo de P3 mal contabilizado

0. **Colisión de nombres entre protocolo y script.** En `agent-c-Track C-review-v2.md` §D2.1, **P1** es Best-of-K con `k=3`, **P2** es gate con reparación condicional (si el fallo es reparable: 1 repair con feedback del error; si no: 1 reintento muestreado; máximo 2 generaciones) y **P3** es *stop-on-repeat*. En cambio `d2_policy_replay.py` etiqueta como `policy_P3_verifier_first_per_case` una política distinta (proxy de P2: si `greedy.strict_pass` aceptar greedy; si no, tomar el resultado del brazo `repair2`), y su `policy_P1_k4_fixed` usa **k=4** (`bok_k4_reff.json`), no k=3. Es decir: `P3` del replay ≠ `P3` del protocolo de Track C; el replay de hecho aproxima P2. No mezclar etiquetas al citar.

1. **Subestimación de P3 (bloqueante para cualquier conclusión de ahorro).** En `d2_policy_replay.py:45-48`, si `greedy.strict_pass` es falso, asigna `p3_pass/p3_tok/p3_wall/p3_attempts` directamente desde `repair2`. Pero P3 en la vida real **ya gastó el intento greedy** antes de saber que falló. La fórmula aditiva correcta es `costo(P3) = costo(greedy) + costo(repair2)` para los 15 ítems donde greedy falla. Recálculo sobre los mismos JSON:

| Métrica P3 (n=20) | Reportado por Track C | Aditivo correcto | Diferencia |
|---|---:|---:|---:|
| Ítems pass | 9/20 | 9/20 | 0 |
| Tokens medios | 257.85 | **353.25** | −27.0 % |
| Wall total (s) | 679.50 | **858.93** | −20.9 % |
| Intentos medios | 2.15 | **2.90** | −25.9 % |

Con la suma correcta, P3 usa menos tokens que P1 k4 (353.25 vs 471.60; −25.1 %) pero **más wall** (858.93 vs 842.45 s; +1.9 %) y sus 9/20 passes siguen sujetos a que el brazo `repair2` sea la acción de reparación real, que no se ejecutó aquí. Cualquier tabla que muestre “P3 679.5 s” debe corregirse antes de decidir.

2. **Replay no es política ejecutable.** `repair2` es un brazo ya generado con su propio prompt/historial; el replay no construye la secuencia `greedy → verifier FAIL → repair prompt → repair2`. El propio archivo lo admite en `notes` (“traces not paired”, “UNKNOWN not representable”, “Cost of verifier not included”). No hay **UNKNOWN** (el verificador real de RELIC puede emitirlo): con `strict_pass` booleano no se puede abstener ni medir FP de abstención.
3. **Mismo campo como veredicto y verdad.** `strict_pass` se usa como resultado del verificador y como criterio de acierto; no hay verificación independiente de corrección, así que un falso positivo del verificador contaría como acierto.
4. **Métricas ausentes:** sin p50/p95 de latencia (solo wall total), sin TTFT/TPOT, sin IC, sin McNemar, sin semillas/repeticiones, sin cobertura/FP/abstención/rescate formal (lista rescates/regresiones sí), sin costo de verificador. No impone presupuesto B_max ni compara a igual presupuesto: P0/P1/P2/P3 son brazos con gasto distinto.
5. **Regresión visible pero no decisión:** `code_11` pasa en greedy y falla en repair2 (1 regresión); P3 la oculta porque se detiene en el pass de greedy. El propio script lo anota; no hay regla de aleatoriedad/seed para decidir si se acepta repair2 tras fail.

### 3.3 `d2_taskset_v1` (diseñado por Track C, generado por `make_d2_taskset_v1.py`): no entra directo en `d2_eval.py`

Hash del archivo: `ef8c4843141a16fd98055bbea3caea5b646d47b093d8d5c794748b036cdfc270` (18,400 B); 60 ítems: 24 dev / 36 test; 15 por tipo (`json_extract`, `arith`, `format`, `factual_closed`); 6 dev + 9 test por tipo. Incompatibilidades duras:

| Aspecto | `d2_taskset_v1.jsonl` | Lo que espera `d2_eval.py` / `protocol/resultados_schema.json` | Consecuencia |
|---|---|---|---|
| Formato | JSONL: un objeto por línea | Un único JSON `{suite_id, cases:[...]}` | `json.load` falla o no hay `cases`; requiere adaptador |
| Campos | `id,type,prompt,gold:{kind,value},verifier,tags,split` | `id,category,grader,prompt,expected[,max_tokens]` | `type→category`, `gold.value→expected`, `verifier→grader`; `tags`/`split` se pierden si no se agregan |
| Graders | `json_schema`, `exact_int`, `exact_str`, `exact_str_normalized` | `strict_json`, `strict_int`, `strict_exact_case`, `python_exec` (adaptados de RELIC) | `json_schema→strict_json` y `exact_int→strict_int` son directos; `exact_str→strict_exact_case` directo; **`exact_str_normalized` no existe en `d2_eval.py` ni se define su normalización en el generador** (¿casefold? ¿trim? ¿tildes?) → si se mapea a `strict_exact_case` cambia la regla de corrección y los resultados |
| Split | campo `split` por ítem | no hay filtro de split; `--limit` es solo prefijo y marca `partial=true` | Hay que derivar dos suites (`dev` y `test`) con hashes propios y correr `test` solo una vez; además el test original ya es público, así que **no es confirmatorio** |
| Tamaño | 36 test | Para Δ≥−1 pp se necesita muestra mucho mayor; 1 ítem = 2.78 pp | El criterio de aceptación de B no se puede resolver con 36 ítems (se pierde 0 o ≥2.78 pp) |
| Contenido | 15 `factual_closed` con la respuesta literal en el pasaje; 15 `format` y 15 `arith` muy fáciles | Tareas de razonamiento para medir presupuesto adaptativo | Riesgo de techo (greedy cerca de 100 %): poca varianza para que el ahorro adaptativo sea informativo; reportar por tipo y no generalizar a razonamiento |
| `max_tokens` | ausente | `min(case.get("max_tokens", B), B)` | Todos los ítems usan B=96/256; pre-registrar B y revisar truncamientos |

### 3.4 Incompatibilidades de definición entre Track C y Track E (aunque se adapte el archivo)

- **P0 greedy:** compatible (T=0, un intento, mismo tope).
- **P1 Best-of-K:** Track C dice k=3, elegir por verificador y, si varios pasan, menor NLL; si ninguno, primera respuesta o abstención. El replay usa k=4. Mi `best_of_k` elige **primer verificado** (no menor NLL) y si ninguno usa menor NLL (no primera respuesta); `k` se pasa por CLI. No son la misma política hasta alinear `choose_best()` y la regla de abstención.
- **P2 gate con reparación:** Track C define 1 repair con feedback del error si falla y es reparable, o 1 retry muestreado (seed=2) si no; máximo 2 generaciones; `unverified` si no verificable. El replay usa `repair2` incondicional como proxy de la reparación (sin clasificar reparable/no reparable ni pasar el error del verificador). Mi `adaptive` no tiene prompt de reparación ni rama `unverified`: hace intento 0 greedy, y si falla o si pasa con baja confianza hace otro muestreo con el prompt original (hasta K), y abstiene si ninguno verifica. **No implementa P2.**
- **P3 stop-on-repeat:** no existe en mi `d2_eval.py` ni en el replay (el `P3` del replay es el proxy de P2 descrito arriba).
- **S2 de B (asignación `k(x)` por tipo de tarea):** no existe en ninguno de los tres harness (tampoco en Track B/Track C); `adaptive` de E es S1 con umbral NLL, no S2.
- **Semillas:** Track C no fija semillas por ítem; Track B usa una semilla para la traza; E usa `base + 1000*policy_idx + attempt_idx`. Para comparar contra los brazos BoK de RELIC habría que conocer/registrar las semillas exactas de esos brazos (no están en el replay).

## 4. Incompatibilidades con el protocolo de B / criterios de aceptación

1. **Comparaciones a igual coste:** B exige Δexactitud ≥ −1 pp **y** ≥10 % menos tokens (o p50 menor) **y** FP no sube >2 pp frente a Best-of-K fijo a igual presupuesto medio. Ni Track B ni Track C imponen B_max común ni igualdad de presupuesto; Track C además subestima el costo de P3. Con la corrección, P3 ya no gana en wall a P1 k4.
2. **Ablaciones obligatorias:** “sin verificador, sin NLL, siempre-escalar/nunca-escalar”. Track B no tiene verificador; Track C no puede correr sin verificador porque su señal es el verificador; E tiene `--ignore-nll` y `--no-abstain`, pero **no** tiene rama “sin verificador” (el verificador es el grader online; `--no-abstain` no lo apaga) ni “siempre-escalar” explícita. Para las ablaciones de H4 haría falta un modo `verifier=off` (o usar una suite sin grader como brazo separado) y un brazo K_max fijo con la misma selección.
3. **Tau_low/tau_high:** B/NLL habla de dos umbrales; mi `d2_eval.py` solo tiene `--tau-low` y lo usa tras un intento verificado para decidir si pide uno extra; no hay `tau_high` ni precedencia definida entre `tau_high` y `v=pass`. Track B tiene `t_accept/t_verify/t_abstain` sobre confianza sintética, que no son NLL. No traducir sin calibrar en dev.
4. **Coste del verificador:** Track C lo omite (nota explícita), Track B lo omite, mi arnés lo registra como `grade_time_s`/`verifier_time_s` (grader local; para `python_exec` en arena habría que sumar el tiempo real del sandbox que hoy está deshabilitado). La comparación “verificador barato vs generación cara” (H4) no se puede sostener sin ese término.
5. **Fuga de umbrales:** Track B sí separa cal/eval (bien), pero ambos sintéticos; mi protocolo exige calibrar `tau_low` solo en dev sellado y congelar `config_d2.json`; Track C no define dev/test en el replay. `d2_taskset_v1` tiene split dev/test, pero está publicado y es fácil de sobreajustar; usarlo como test confirmatorio sería fuga.

## 5. Qué hacer para compatibilizar (prioridad sugerida)

| Prioridad | Acción | Quién | Criterio de hecho |
|---|---|---|---|
| **P0** | Corregir contabilidad P3 de Track C: sumar costo greedy + repair2 cuando greedy falla; recalcular tabla y notas; no publicar 679.5 s como costo de P3 | Track C / líder | `p3_tok/p3_wall/p3_attempts` aditivos; tabla revisada |
| **P0** | Fijar un solo esquema de salida (`protocol/resultados_schema.json`) y etiquetar cada artefacto como `SIMULADO` / `REPLAY` / `MEDIDO` | Líder | Ningún resumen mezcla orígenes sin etiqueta |
| **P0** | Antes de correr D2 real, congelar una suite test sellada (idealmente ≥200 ítems, o aceptar explícitamente que 36 es piloto) y el `config_d2.json` con hashes | Líder / Track C | Hash de suite y config publicados antes de ejecutar; `tau_low` calibrado en dev |
| **P1** | Adaptador `d2_taskset_v1.jsonl → suites E` (`dev`/`test`), definiendo `exact_str_normalized` (p. ej. `casefold` + colapsar espacios; documentarlo y congelarlo) y preservando `source_sha256`; correr con `exact_str_normalized` implementado en `d2_eval.py` | Track E (si el líder lo pide) / Track C | Suites derivadas con sha256, `validate_results.py` OK, misma regla de corrección en dev y test |
| **P1** | Alinear definiciones de políticas: `best_of_k` (primer verificado vs menor NLL) y `repair2`/`adaptive` (prompt de reparación real) o declarar que solo se compara la política realmente implementada | Track E + Track C | Documento de política con pseudocódigo y hash de versión; tests unitarios de selección |
| **P1** | Añadir a Track B `verification_cost_tokens` (y/o ms) y `verifier` PASS/FAIL independiente de la confianza; reportar p95, FP, cobertura y abstención; calibrar en CAL y evaluar en EVAL | Track B | H4 puede rechazarse si la ventaja desaparece con C_verif realista o si p95 empeora |
| **P2** | Coste de verificador real en E (`python_exec` en arena) y registro de tiempos de arena; modo `verifier=off` para ablación | Track E / infra | `verifier_time_s` incluye sandbox; ablación “sin verificador” ejecutable |
| **P2** | `tau_high` + precedencia con `v=pass`; S2 por tipo de tarea y parada por acuerdo | Track E / líder | Especificado y probado antes de test |

## 6. Conclusión

- **Track B** aporta un marco de simulación claro y un split cal/eval correcto, pero su S2 **no verifica** y su latencia es un proxy; sus números (incluidos los de mi corrida seed 42) sirven para razonar sobre el tradeoff media/p95 y calibrar diseño, **no** como evidencia de H2/H4.
- **Track C** aporta el único replay por caso sobre artefactos reales publicados y visibiliza rescates/regresiones; pero su P3 está **subestimada en 27 % de tokens y 21 % de wall**, no incluye UNKNOWN, verificador ni presupuesto común, y con la corrección P3 no domina a k4 en wall. Es un resultado **REPLAY, NO VERIFICADO**, no una política lista para integrar.
- **Mi arnés** (`d2_eval.py`) es el único que mide inferencia real, coste de verificador, NLL y ablaciones NLL/abstención, pero hoy le faltan (i) adaptador y grader normalizado para `d2_taskset_v1`, (ii) reparación real, (iii) `tau_high`, (iv) modo sin verificador, (v) S2, y (vi) servidor/modelo real y test sellado. Tampoco ganó nada con ocultarlo: corregí en esta revisión un bug propio de `--no-abstain` (antes marcaba `answered=true` con `final_answer=null`; ahora elige el mejor intento no verificado y el smoke se regeneró).

Nada de lo anterior modifica Antigravity/Teamwork ni RELIC Zero. Los datos de entrada de Track C/RELIC se leyeron de solo lectura; las salidas de revisión quedaron en `raw/review_d2/` y se empaquetan con `03_package_evidence.py` (que excluye pesos y secretos por defecto).
