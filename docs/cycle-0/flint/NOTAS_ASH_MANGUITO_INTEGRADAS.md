# Notas integradas (Track C/Track E) — estado en paquete Track B

Fuente: indicación del líder (MausBot) de integrar nota de Track E/Track C. No se recibieron archivos directos de Track C/Track E en este workspace; se integra el contenido explícito nombrado.

## Integrado

- **Coste de verificador (Track E/Track C):** `d2_policy_sim.py` soporta `--verification-cost-tokens` y `--verification-cost-ms` (costo por comparación/verificación). Los CSV/summaries reportan `mean_verification_tokens`. Corridas v0/v20 incluidas.
- **Split cal/eval (Track E/Track C):** `d2_threshold_sweep.py` y `s3_cost_aware_sweep.py` separan calibración y evaluación (seeds distintas, holdout). S3 worst-case selecciona por peor-caso entre semillas y reporta gate en eval.
- **Schema (Track E/Track C):** `experiment_ficha_template.yaml` + `experiment_ficha_format.md` definen campos obligatorios (baseline, semillas, métricas, criterio éxito/rechazo/inconcluso, artefactos crudos). CSVs de decisiones incluyen campos de verificación.

## Pendiente / para Track C

- Revisión crítica independiente de H3/H4 (objeciones/experimento mínimo discriminante) — NO recibida en este paquete.
- Validación de que el proxy de ganancia de S3 no es fuga/leakage y que p95 se trate como gate.
- Contraste con trazas reales/logprobs (no sintéticas).

## No verificado

Ninguna de estas notas sustituye medición en HW real ni revisión de Track C sobre resultados.