# RELIC — Agente A (Track A) / Ciclo 1 — D1 matriz de experimentos (BW / acumulación / caché-LUT / descompresión)

**Fecha:** 2026-12-23 (America/Bogota)  
**Autor:** Track A (Agente A)  
**Estado:** entrega incremental (ítem 2). Depende del techo roofline del ítem 1. NO ejecutado (protocolo).  
**Objetivo:** falsar el limitante causal real de TL2/Q4 en CPU (decode/matvec), no solo confirmarlo.

## Cómo leer la matriz
- **Métrica primaria:** decide la hipótesis.
- **Señal esperada:** compatible con la hipótesis.
- **Señal de refutación:** la rompe (o la debilita fuerte).
- **Herramienta:** Linux preferido (`perf`, `likwid-perfctr` si disponible, `powerstat`/`turbostat`/RAPL, `taskset`/`numactl`, microbench C99). En Windows, equivalentes NO VERIFICADOS (VTune/Windows perf counters) — marcar BLOQUEADO si no hay entorno.
- **Coste:** S (<30 min), M (30–120 min), L (>2 h), por máquina, suponiendo binario ya compilado.

## Matriz

| Hipótesis | Métrica primaria | Métricas secundarias | Señal esperada (apoya H) | Señal de refutación (rompe H) | Herramienta | Coste | Precondición / nota |
|---|---|---|---|---|---|---|---|
| **H-BW:** TL2/Q4 está limitado por ancho de banda efectivo / movimiento de datos (pesos dominan). | Bytes leídos de DRAM por token (o por capa) vs BW sostenible; correlación BW↔tok/s. | `perf stat`: LLC-load-misses, cycles, instructions; GB/s observado; CPI; utilización de memoria. | tok/s cae ~proporcional al reducir BW efectiva (menos canales, menor freq memoria, o throttling) y se acerca a `BW_sostenida * AI`. LLC misses altos; CPI alto dominado por stalls de memoria. | tok/s apenas cambia al reducir BW (o cambia mucho menos que BW); o counters muestran pocos misses/DRAM reads y el cuello está en cómputo. | `perf stat -e cycles,instructions,LLC-load-misses,LLC-loads,cache-misses` + microbench matvec Q4 con control de hilos (`taskset`); `likwid-bench`/STREAM para BW sostenible; `intel_pcm`/`pcm-memory` si disponible. | M | Fijar modelo, cuant, hilos, afinidad, governor=`performance`. Registrar BW sostenible antes (STREAM). NO VERIFICADO aquí. |
| **H-ACUM:** el cuello está en acumulación/cómputo (FMA/ALU) tras desquantizar Q4, no en BW. | FLOP/s efectivo vs pico cómputo; IPC; uso de puertos FMA/ALU. | `perf stat` ciclos/uop, `uops_executed.port_*` (Intel), stalls backend bound core. | Alto uso de puertos FMA/ALU, IPC cercano al límite práctico, poca sensibilidad a BW; aumentar freq CPU escala tok/s casi lineal. | Stalls por memoria dominan; puertos FMA ociosos; escalar freq CPU no escala tok/s proporcionalmente. | `perf stat` con eventos de puerto (`uops_dispatched_port.port_0/1/5/6` en Skylake/Coffee Lake; mapear por CPU) o `perf record` + `perf report`; comparar 2 GHz vs turbo fijo. | M | Requiere PMU Intel. En RPi4 eventos difieren (ARM PMU: `inst_retired`, `cpu_cycles`, `LLC`/bus). Validar nombres de evento por `perf list`. |
| **H-CACHE/LUT:** el patrón de acceso (LUT/escamas/bloques Q4_0_4x4) provoca misses/TLB malos o thrashing de caché; una ruta más cache-friendly mejora. | MPKI (misses per kilo-instruction) L1/L2/LLC, dTLB misses, ciclos de stall por miss. | `perf stat -e L1-dcache-load-misses,L1-dcache-loads,dTLB-load-misses,...`; tamaño de working set por capa vs L2/L3. | Working set de capa > L2/L3 provoca misses altos; reordenar bloques (o tiled matvec) reduce misses y mejora tok/s; sensibilidad fuerte a tamaño N. | Misses bajos/estables y aun así lento (entonces BW o cómputo); o mejora al reordenar es nula. | `perf stat` cache/TLB; `likwid-perfctr` grupo `CACHE`/`MEM`; microbench variando N (256..4096) para ver quiebres en L1/L2/L3. | M | Calcular working set teórico: pesos capa + activaciones + acumuladores. Comparar contra L2/L3 de tabla ítem 1. |
| **H-DECOMP:** la descompresión/dequantización Q4 (unpack nibbles, escala, conversión) cuesta más que el matmul útil o introduce stalls. | Ciclos por byte de peso descomprimido; fracción de tiempo en kernel de dequant vs dot; speedup al usar formato ya descomprimido (FP16/FP32) en RAM como control. | Instrucciones por peso; branch misses; vectorization ratio; comparación Q4 vs F16 (mismo N) en bytes/s y en "pesos efectivos/s". | Q4 logra menos FLOP/s efectivos que F16 pese a menor BW, o perf muestra muchas instrucciones escalares de unpack; F16 (más bytes) puede ser igual o más rápido si BW sobra (improbable en decode) o revelar overhead de dequant. | Q4 mejora tok/s vs F16 proporcionalmente al ahorro de bytes (≈4x menos tráfico) => descompresión es barata y BW dominaba. | Microbench A/B: mismo matvec N×N en Q4_0_4x4 vs FP16/FP32; `perf stat` instrucciones/ciclos/LLC-misses; perf record flamegraph (si disponible). | M–L | Control crítico: comparar "tiempo por byte movido" y "tiempo por peso lógico". Aislar kernel de dequant. NO VERIFICADO. |

## Diseño mínimo recomendado (orden de ejecución)
1. **Baseline BW sostenible** (S): STREAM/`mbw`/triad en cada máquina, 1 hilo y N hilos; fijar governor. (Sin esto, el roofline queda en pico teórico.)
2. **Microbench matvec Q4 aislado** (M): N=1024/2048/4096, 1 hilo y máx hilos, medir ns/iter, bytes leídos. Comparar con techo ítem 1.
3. **A/B descompresión** (M): Q4 vs F16 para mismo N. Si Q4 no gana ~ratio de bytes, la descompresión come el ahorro.
4. **Escalado de BW** (M): variar hilos/canales/freq memoria (donde sea posible) para ver pendiente tok/s vs BW.
5. **Counters PMU** (S–M): solo después de 2–3, para explicar causa, no para pescar.

## Criterios de rechazo (previos a medir)
- Rechazar H-BW como dominante si al duplicar/mitigar presión de BW el cambio en tok/s es <15% (umbral provisional, ajustar con ruido medido).
- Rechazar H-ACUM si `IPC efectivo` en kernel está bajo y `memory-bound` >60% (definición por `perf` topdown si está disponible; si no, heurística LLC-miss).
- Rechazar H-DECOMP si Q4 alcanza ≥70% del beneficio teórico de reducción de bytes respecto a F16 en el mismo matvec.
- Rechazar H-CACHE/LUT si variar N alrededor de L2/L3 no produce quiebre visible en ns/peso.

## Riesgos / bloqueos
- No hay ejecución local en los 3 targets en esta sesión: **BLOQUEADO** para números reales.
- PMU events varían por microarquitectura (Skylake/Coffee Lake vs ARM Cortex-A72); confirmar con `perf list` antes de capturar.
- i7-6600U (15W) puede throttlear: registrar `turbostat`/RAPL durante la corrida.
- RPi4: medir temperatura/throttling (`vcgencmd` si disponible) — NO VERIFICADO desde aquí.

## Siguiente (en curso)
Ítem 3: D2 — árbol de decisión práctico (cuándo escalar/verificar/abstenerse) con costos en CPU modesta + casos donde "parar ante errores repetidos" falla. Luego ítem 4: revisar salidas B/C y anotar contradicciones.
