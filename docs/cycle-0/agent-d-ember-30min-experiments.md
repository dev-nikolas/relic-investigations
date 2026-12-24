# Ciclo 0 — Agente D (Track D): experimentos de 30 minutos por hipótesis, con criterio de rechazo

**Regla:** cada experimento cabe en **30 minutos de reloj** en el host de desarrollo (i7-6500U, 2C/4T, Python 3.14; **sin pesos `.relic`/`.gguf` locales** → los experimentos son de **replay/sensibilidad sobre artefactos ya versionados**, no nuevas corridas de modelo). Si el líder consigue un host con pesos (i5-9400F o i7-6600U), cada uno trae un "pase a vivo" de 1–2 h al final.
**Pre-registro:** umbrales escritos antes de mirar resultados; sin tuning sobre test (Track C, veto D2). **Todo resultado de replay es `NO VERIFICADO` como medición de modelo**; es evidencia sobre los artefactos.

---

## E-D1 — "Presupuesto del verificador": sensibilidad de `r*` a `ρ_k` y `δ` (para H-X1)

**Pregunta:** ¿la decisión de especular/gastar es sensible al coste de verificación `ρ_k = c_ver(k)/c_gen` que produce el kernel D1, o la aceptación `r` lo explica todo?

**Entradas (solo lectura):**
- `RELIC-project/benchmarks/results/wave3_speedup_and_roofline_audit.json` (i7-6600U, Qwen2.5-Coder-1.5B, 65 tok): B1=15.562 tok/s, SAM=13.767, draft_0.5B_B_tile_4=10.164.
- `RELIC-project/benchmarks/results/dram_bw_and_manifest_baseline.json` (i7-6500U): streaming read p50=13.762 GB/s; 868.26 MB activos Q4 de 1.5B.
- `scripts/ember_rho_sensitivity.py` (no necesita red ni pesos).

**Guion (30 min):**
- **0–3 min:** ejecutar `python scripts/ember_rho_sensitivity.py --repo <ruta RELIC-project>`; guardar salida en `cycle-0/results/Track D-e-d1.txt`.
- **3–12 min:** fijar `δ` con la razón de tamaño draft/target (0.5B/1.5B ≈ 0.33; rango de sensibilidad 0.25–0.40) y leer la tabla `r*(ρ, k)` para k=2,3,4. Anotar el desplazamiento `r*(ρ=1.30) − r*(ρ=1.00)`.
- **12–22 min:** derivar la tasa de aceptación implícita en wave3: con `S_obs = SAM/B1 = 0.885`, resolver `E(r,k)/(kδ+ρ) = 0.885` para `k∈{2,3,4}` y `ρ∈{1.0,1.15,1.3,1.5}`; reportar el rango de `(r, ρ)` compatible. Contrastar con la fracción de casos de la traza/BoK donde `r ≥ r*` (si no hay log de aceptación, reportar solo el rango que voltearía la decisión y marcarlo `BLOQUEADO`).
- **22–30 min:** veredicto y acta de 10 líneas: ¿hay una ventana `(r, ρ)` donde una reducción de `ρ` de 1.30→1.00 cambie "no gastar" por "gastar"? ¿qué `ρ` crítica haría falta para que SAM igualara a B1 (`S=1`)?

**Métricas:** `ρ_k`, `δ`, `r*_k`, shift de `r*`, `r` implícita de wave3, `GB/s` lógicos B1 vs streaming.

**Criterio de rechazo pre-registrado (H-X1 REFUTADA si se cumple cualquiera):**
1. el desplazamiento de `r*` al pasar de `ρ=1.30` a `ρ=1.00` es **<0.05** para todo `k∈{2,3,4}` y `δ∈[0.25,0.40]`;
2. o la `r` implícita de wave3 (`S_obs=0.885`) queda por debajo de `r*(ρ=1.0)` para todo `k` plausible → el muro es aceptación, no `ρ`;
3. o `ρ` no puede moverse ≥15% con cambios de kernel/layout (requiere medición en vivo; en este host se declara `BLOQUEADO`, no se aprueba por defecto).

**H-X1 APOYADA (pasa a vivo) si:** shift de `r*` ≥0.08 en algún `k` y la `r` implícita cae dentro de la ventana `[r*(ρ=1.0), r*(ρ=1.30)]`.

**Pase a vivo (1–2 h, si hay host con pesos):** mismo modelo/cuantización/host; medir `c_gen` (B=1) y `c_ver(k)` (batch k+1) para Q4_0_4X4 actual vs variante single-pass/tiled; ≥5 repeticiones, mediana e IQR; 1 y 2/6 hilos; calidad = diff de logits 0 / pass@1 congelado. `ρ` medida (no modelada) y `r` observada en 20 prompts; contraste con `wave3`. **Límite:** el harness debe incluir lm_head+atención o reportar el sesgo (matvec sola subestima `ρ_real`).

**Amenazas a la validez:** hosts distintos (6600U vs 6500U), `c_d` no medido (se usa rango), SAM de wave3 puede no corresponder exactamente a `k=3` (draft_k=4→3 por B_tile=4 `[LEÍDO]`), y la `r` no está en los artefactos → todo intervalo es modelo, no medición.

---

## E-D2 — "Replay verifier-first" sobre 40 trazas y 4 brazos BoK (para H-X2)

**Pregunta:** con los datos ya versionados, ¿la puerta de entropía del primer token aporta algo que no aporte ya el veredicto del verificador tras el candidato 0, y cuánto ahorra gastar solo tras FAIL verificado?

**Entradas (solo lectura):**
- `benchmarks/results/real_logit_traces.jsonl` (40 trazas: h, margen, veredicto, categoría).
- `benchmarks/results/bok_k1_greedy.json`, `bok_k1_repair2.json`, `bok_k1_retry2.json`, `bok_k4_reff.json` (20 casos paired c/u).
- `scripts/ember_replay_verifier_first.py`.

**Guion (30 min):**
- **0–3 min:** `python scripts/ember_replay_verifier_first.py --repo <ruta RELIC-project>` y guardar en `cycle-0/results/Track D-e-d2.txt`.
- **3–10 min:** P0–P3 sobre los 20 casos con outcome real por brazo: P0 greedy; P1 Best-of-4 fijo (`k4_reff`); P2 puerta de entropía (DEEP si h≥2.2 o margen<0.12 → k=4; si no, greedy); P3 verifier-first con el brazo `k1_repair2` (proxy: PASS→parar; FAIL→reparar; UNKNOWN→no gastar/abstenerse). Reportar pass, tokens decode medios, wall (cabecera de cada JSON), intentos medios.
- **10–18 min:** AUC de h y de −margen para (a) PASS en código (20 trazas), (b) recuperación fail→pass (flips de `repair2` vs greedy, 20 casos): pos = 4–5 flip, neg = resto; reportar con n y advertir inestabilidad. Contar cuántos casos abre la puerta de entropía en código (esperado 0/20) y en total (1/40, `es_reason_02` UNKNOWN).
- **18–25 min:** contabilidad de abstención: 21/40 trazas UNKNOWN (20/20 en español) quedarían sin gasto bajo P3; reportar cobertura y qué se pierde (sin outcome de reparación en español → `BLOQUEADO`, no inventar).
- **25–30 min:** veredicto y acta; anotar explícitamente que `verdict` de la traza y `strict_pass` de BoK no están emparejados (ver caveat).

**Métricas:** pass@1 por política, tokens decode medios, wall total, intentos medios, AUC, tasa de puerta abierta, cobertura/abstención.

**Criterio de rechazo pre-registrado (H-X2 REFUTADA si se cumple cualquiera):**
1. P3 pierde **≥2 casos PASS** frente a P1 (Best-of-4 fijo) en los 20 casos;
2. o P3 no ahorra **≥15%** de tokens medios frente a P1 (referencia actual: 268.9 vs 471.6 = −43%, ya favorable);
3. o AUC de h (o −margen) para predecir recuperación es **≥0.65** (la señal de primer token sí aporta y no debe degradarse);
4. o la puerta de entropía abre casos donde hay ganancia comprobada de DEEP sobre REFLEX (dato hoy inexistente → `BLOQUEADO`).

**H-X2 APOYADA (pasa a réplica en holdout) si:** P3 ≥ P1 − 1 PASS, ahorro ≥30%, y AUC(h) en [0.35, 0.65]. Con los artefactos actuales: P3 proxy 8/20 vs P1 6/20, tokens −43%, puerta de entropía 1/40 (y ese 1 es UNKNOWN) → señal direccional a favor, **sin significancia** (n=20, un run, McNemar p≈0.38–0.60).

**Caveats obligatorios al citar resultados:**
- n=20 por brazo, un solo run; `bok_functional_audit.json` da McNemar p≈0.375–0.60 → no significativo.
- `verdict` de la traza ≠ `strict_pass` del brazo greedy en varios ids (p. ej. `code_07` FAIL vs True; `code_04` PASS vs False): son runs/candidatos distintos; no emparejar sin confirmar generación.
- 21/40 UNKNOWN se concentran en las 20 tareas `spanish_real`; en `code_python` hubo 1/20 → el beneficio de abstenerse es específico de tareas sin verificador.
- Coste del verificador no está desglosado en los JSON → hay que pedirlo a Track E/ENV o medirlo (`[BLOQUEADO]` aquí).

**Pase a réplica (2–4 h, si hay host con pesos):** holdout congelado nuevo de ≥60 tareas de código con evaluador ejecutable + ≥20 abiertas; 5 semillas o 5 runs; calibrar umbrales en dev y reportar solo test; medir pass@1 estricto, tokens, p50/p95, FP de abstención; presupuesto máximo igual para todas las políticas. Condiciones a declarar: modelo, cuantización, hardware, versión RELIC, longitud, batch, hilos y calidad (regla del tablero).

---

## Tabla de decisión rápida (después de los 30 min)

| Resultado E-D1 | Lectura para H-X1 | Siguiente paso |
|---|---|---|
| shift `r*` ≥0.08 y `r` implícita dentro de la ventana | Sensible al kernel → acoplamiento plausible | Pase a vivo: medir `ρ_k` actual vs single-pass en i5-9400F/i7-6600U |
| shift <0.05 o `r` implícita < `r*(ρ=1.0)` | No acoplado / manda aceptación | Cerrar H-X1; D2 se juega con señal y aceptación, D1 por su cuenta |

| Resultado E-D2 | Lectura para H-X2 | Siguiente paso |
|---|---|---|
| P3 ≥ P1−1, ahorro ≥30%, AUC(h)<0.65 | Señal en capa decode; puerta de primer token no ayuda en código | Réplica en holdout n≥60 con 5 semillas (Track E/Track B) |
| P3 pierde ≥2 PASS o AUC(h)≥0.65 | Entropía del primer token sí informa o el fallo no es recuperable | Mantener puerta de entropía; reformular política (no gastar tras FAIL a ciegas) |

**Regla común:** si a los 30 min falta un dato o el artefacto no está, se marca `BLOQUEADO` con la línea exacta que falta — no se rellena con supuestos.
