# RELIC — Track C: bloqueo prioritario (un ciclo)

**Repositorio:** `github.com/dev-nikolas/relic-investigations` (`docs/cycle-0`).  
**Veredicto:** **sin avance relevante; hallazgos no verificados**.

## Único bloqueo a resolver primero

Obtener una corrida reproducible en un **host objetivo real**, con el artefacto
RELIC/Q4/TL2 ejecutable y una prueba de corrección aprobada. Sin esto no se
pueden interpretar D1 ni transferir sus resultados a H-X1/H-X3; los modelos,
smokes sintéticos y resultados cross-host solo sirven para priorizar.

## Evidencia

- `agent-c-Track C-review-v2.md:10`: no hubo benchmark, build ni ejecución de RELIC;
  todo el rendimiento queda **NO VERIFICADO**.
- `agent-c-Track C-review-Track D-d.md:76`: D1-C (medir el techo real primero) es
  prioridad alta; sin el mismo host/modelo/quant/hilos/longitud, D1-A/B no se
  interpretan.
- `agent-a-Track A-agenda-ciclo1.md:29-31`: los gates obligatorios son host
  confirmado, corrección Q4/TL2 y baseline de ancho de banda medido.

## Criterio de aceptación

El bloqueo queda resuelto únicamente si un reporte reproducible contiene:

1. fingerprint del host objetivo real (sin VM sobre-suscrita), modelo/quant,
   hilos, longitud y versión/flags;
2. Q4/TL2 de referencia pasa `max_abs_err` y/o igualdad de ids greedy; si falla,
   se detiene la medición de velocidad;
3. `GB/s_stream` y `GB/s_kernel` del mismo buffer/layout, al menos 3 repeticiones
   con p50/p05/p95, más bytes reales;
4. estado explícito por campo: `MEDIDO`, `NO VERIFICADO`, `INVÁLIDO` o
   `BLOQUEADO`.

Hasta entonces: no promover “BW domina”, mejoras de kernel, ni H-X1/H-X3.
