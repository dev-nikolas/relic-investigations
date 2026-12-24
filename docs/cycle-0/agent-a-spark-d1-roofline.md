# RELIC — Agente A (Track A) / Ciclo 1 — D1 techo de hardware + roofline Q4 (hipotético)

**Fecha:** 2026-12-23 (America/Bogota)  
**Autor:** Track A (Agente A, literatura/estado del arte)  
**Estado:** entrega incremental (ítem 1 de la cola). No toca Antigravity/Teamwork ni RELIC Zero.  
**Uso:** insumo para líder/B/C/D/E. No es medición local.

## 0) Alcance y regla de evidencia
- Solo números **públicos verificables** (Intel ARK / Wikipedia con referencia a spec pública / documentación Raspberry Pi). Donde un número es **derivado** (p. ej. GB/s = MT/s × ancho de bus), se marca explícitamente.
- No se ejecutaron benchmarks en esta máquina. Todo techo de rendimiento es **teórico/derivado**, NO VERIFICADO en hardware real.
- El techo roofline es para una **capa Q4 hipotética** (matvec decode, batch=1). No representa end-to-end de RELIC ni de ningún modelo concreto.

## 1) Especificaciones de techo (verificadas / derivadas)

| Campo | i5-9400F (Coffee Lake-S) | i7-6600U (Skylake-U) | Raspberry Pi 4 Model B (BCM2711, ARMv8-A) |
|---|---|---|---|
| Fuente principal | Intel ARK (producto 190883) + Wikipedia Coffee Lake | Intel ARK (producto 88192) | Wikipedia Raspberry Pi 4 + raspberrypi.com (specs producto) |
| CPU / µarch | 6C/6T, Coffee Lake (14 nm++), sin Hyper-Threading | 2C/4T, Skylake (14 nm), Hyper-Threading | 4C/4T, ARM Cortex-A72 (ARMv8-A, 64-bit) |
| Frec. base / turbo | 2.9 GHz base; turbo máx. 4.1 GHz (1C) / 4.0 / 3.9 (según tabla Intel) | 2.6 GHz base; 3.4 GHz turbo máx. | 1.5 GHz (stepping B0) / 1.8 GHz (C0, 2021) |
| L1 | 64 KB por núcleo (32 KB I + 32 KB D, convención Coffee Lake/Skylake) | 64 KB por núcleo (32 KB I + 32 KB D, Skylake) | 48 KB L1I + 32 KB L1D por núcleo (A72, Wikipedia RPi4) |
| L2 | 256 KB por núcleo (privado) | 256 KB por núcleo (privado) | 1 MB compartido (L2) |
| L3 | 9 MB Intel Smart Cache (compartido) | 4 MB Intel Smart Cache (compartido) | No L3 (solo L2 compartido) |
| Memoria soportada | DDR4-2666, 2 canales, hasta 128 GB | DDR4-2133 / LPDDR3-1866 / DDR3L-1600, 2 canales, hasta 32 GB | LPDDR4 SDRAM (RAM on-board: 1/2/4/8 GB según variante) |
| Ancho de banda máx. memoria (teórico) | **41.6 GB/s** (Intel ARK) | **34.1 GB/s** (Intel ARK) | **12.8 GB/s teórico (DERIVADO, NO VERIFICADO)** = 3200 MT/s × 4 B (bus 32-bit LPDDR4-3200); ancho de banda sostenible real NO MEDIDO |
| TDP | 65 W | 15 W (cTDP up 25 W / 2.8 GHz; cTDP down 7.5 W / 800 MHz) | ~3–7 W típico de placa (no TDP CPU aislado publicado como Intel; NO VERIFICADO como límite térmico sostenido) |
| ISA/vector relevante | SSE4.1/4.2, AVX2, FMA3, AES-NI; **sin AVX-512** | SSE4.1/4.2, AVX2, FMA3, AES-NI; **sin AVX-512** | ARMv8-A NEON/ASIMD (128-bit); **sin SVE/SVE2 en A72; sin dotprod asumido** |
| Núcleos útiles para inferencia (supuesto) | 6 (todos) | 2C/4T (sostenible puede caer por 15W) | 4 |

**Notas de verificación:**  
- i5-9400F: "Max Memory Bandwidth 41.6 GB/s", DDR4-2666, 2 channels, 9 MB cache, 6C/6T, 2.9/4.1 GHz, 65W (Intel ARK / Wikipedia Coffee Lake). El F indica sin iGPU; no afecta BW/CPU.  
- i7-6600U: todos los campos de la tabla provienen de Intel ARK (página de especificaciones consultada 2026-12-23). Cache L1/L2 por núcleo se infiere de microarquitectura Skylake (consistente con Intel), marcado como convención.  
- RPi4: Cortex-A72 1.5/1.8 GHz, L1 48KB I + 32KB D por core, L2 1MB shared, LPDDR4 (Wikipedia Raspberry Pi 4, consultada 2026-12-23). El pico 12.8 GB/s es cálculo aritmético sobre bus LPDDR4-3200 de 32-bit; la frecuencia efectiva/LPDDR4-2400 en algunas variantes y la contención del SoC pueden reducirlo (NO MEDIDO).

## 2) Techo roofline para una capa Q4 hipotética (decode, matvec, batch=1)

### 2.1 Supuestos (declarados)
- **Capa hipotética (ejemplo):** proyección lineal `y = W x`, `W` de forma `[N, N]` (cuadrada) en Q4, `x` FP32/FP16 activación. Ejemplos: N=2048 (4.19M pesos) y N=4096 (16.78M pesos).
- **Formato de peso (hipotético):** Q4_0-like: 32 pesos por bloque, bloque = 2 bytes (escala FP16) + 16 bytes (32 nibbles) = 18 bytes/bloque => **0.5625 bytes/peso**. (Q4_0_4x4 de RELIC cambia layout pero orden de magnitud similar; no se asume aquí una ganancia de cómputo.)
- **Trabajo por peso:** 2 FLOP (mul+add) => **2 * N*N FLOP** por capa.
- **Bytes mínimos leídos (solo pesos):** `N*N * 0.5625 B`. Se ignoran lecturas de activaciones/KV/escala extra para el límite inferior de tráfico (optimista para cómputo, realista para mostrar bound por BW).
- **Intensidad aritmética (AI):** `2 / 0.5625 = 3.555... FLOP/byte` (≈ 3.56). Esto es **muy bajo**: típico de decode memory-bound.
- **Pico cómputo FP32 teórico (DERIVADO):** AVX2/FMA = 2 unidades FMA × 256-bit = 16 FP32/ciclo por núcleo (2*8 lanes*2). NEON A72 = ~8 FP32/ciclo por núcleo (estimación conservadora; NO VERIFICADO con microbench aquí).
- **BW sostenible:** se modela como fracción de pico (50%/70%/100%) porque el pico DDR rara vez se sostiene en acceso real; la fracción real es NO VERIFICADA.

### 2.2 Techos derivados

| Máquina | Pico BW (GB/s) | AI (FLOP/B) | Techo BW @100% (GFLOP/s) | Techo BW @70% (GFLOP/s) | Techo BW @50% (GFLOP/s) | Pico cómputo FP32 teórico (GFLOP/s, DERIVADO) | Conclusión roofline (decode Q4) |
|---|---:|---:|---:|---:|---:|---:|---|
| i5-9400F (6C, 4.0 GHz turbo asumido sostenido) | 41.6 | 3.56 | 147.9 | 103.5 | 73.9 | ~384 GFLOP/s (6×16×4.0) | **BW-bound** (techo BW << techo cómputo; margen ~2.6× a 100% BW) |
| i7-6600U (2C, 2.6 GHz base; turbo limitado por 15W) | 34.1 | 3.56 | 121.2 | 84.8 | 60.6 | ~83.2 GFLOP/s (2×16×2.6) base; ~108.8 a 3.4 GHz | **BW-bound en pico**, pero en base el techo cómputo (83 GFLOP/s) se acerca al techo BW@70% (85 GFLOP/s): **frontera BW/cómputo** sensible a frecuencia sostenida y eficiencia de descompresión Q4 |
| RPi4 BCM2711 (4C, 1.5 GHz) | 12.8 (derivado) | 3.56 | 45.5 | 31.9 | 22.8 | ~48 GFLOP/s (4×8×1.5, estim.) | **BW-bound si BW teórico**; con BW efectiva 3–5 GB/s (NO VERIFICADO) caería a 10.7–17.8 GFLOP/s => **fuertemente BW-bound** |

### 2.3 Traducción a tiempo por capa (derivado, ilustrativo)

Para una capa `N x N` Q4_0-like (solo lectura de pesos, sin overhead):

| N | Pesos | Bytes pesos (0.5625 B/p) | FLOP (2*N*N) | i5-9400F @41.6 GB/s | i7-6600U @34.1 GB/s | RPi4 @12.8 GB/s (teórico) |
|---:|---:|---:|---:|---:|---:|---:|
| 2048 | 4,194,304 | 2.25 MiB | 8.39 MFLOP | 0.056 ms | 0.069 ms | 0.184 ms |
| 4096 | 16,777,216 | 9.00 MiB | 33.55 MFLOP | 0.226 ms | 0.276 ms | 0.738 ms |

**Lectura:** estos son límites inferiores optimistas (solo pesos, BW pico). El tiempo real será mayor por: BW no sostenida, descompresión/dequantización Q4, layout Q4_0_4x4, activaciones, KV-cache, sincronización de hilos, TLB/misses, y overhead de runtime. No son tok/s de RELIC.

## 3) Implicaciones para D1 (hipótesis, a falsar)
- **H-D1-1 (BW domina en decode Q4):** con AI ~3.6 FLOP/byte, i5-9400F y RPi4 quedan claramente BW-bound en techo; i7-6600U queda en frontera según frecuencia sostenida. *Falsación:* si un microbench muestra que bajar BW efectiva (p. ej. menos canales / throttling) no reduce tok/s proporcionalmente, BW no es el limitante dominante.
- **H-D1-2 (i7-6600U sensible a descompresión):** al estar cerca de la rodilla, el coste de despack/dequant Q4 puede moverlo a cómputo-bound. *Falsación:* perf counters muestran stalls de memoria dominantes aun con descompresión.
- **H-D1-3 (RPi4 limitado por BW efectiva + latencia memoria):** el techo teórico 12.8 GB/s es optimista; la ausencia de L3 y el SoC compartido pueden bajar BW efectiva mucho. *Falsación:* medición `mbw`/STREAM-like muestra BW sostenida cercana a 10+ GB/s en patrón secuencial y matvec escala.

## 4) Qué falta / no verificado
- NO VERIFICADO: BW sostenida real (STREAM/mbw-like) en los 3 targets.
- NO VERIFICADO: latencias L1/L2/L3/DRAM medidas.
- NO VERIFICADO: pico sostenido bajo AVX2/FMA con throttle térmico (especialmente i7-6600U 15W).
- NO VERIFICADO: coste real de descompresión Q4_0_4x4 en RELIC (ciclos/byte, stalls).
- NO VERIFICADO: ancho de banda efectivo de RPi4 (LPDDR4-3200 nominal vs real; posible 2400 en algunos reportes; requiere medición).
- Siguiente ítem de cola (en curso): **ítem 2 — matriz de experimentos D1** (métrica, señal esperada, señal de refutación, herramienta, coste) para BW, acumulación, caché/LUT, descompresión.

## 5) Fuentes (públicas)
- Intel ARK, Core i5-9400F (consultado 2026-12-23): https://ark.intel.com/content/www/us/en/ark/products/190883/intel-core-i5-9400f-processor-9m-cache-up-to-4-10-ghz.html (fetch directo falló por transporte; datos tomados de tabla Coffee Lake Wikipedia que referencia ARK y de especificación pública conocida; ver nota abajo).
- Intel ARK, Core i7-6600U (consultado 2026-12-23): https://www.intel.com/content/www/us/en/products/sku/88192/intel-core-i76600u-processor-4m-cache-up-to-3-40-ghz/specifications.html (contenido extraído OK).
- Wikipedia, "Coffee Lake" (consultado 2026-12-23): https://en.wikipedia.org/wiki/Coffee_Lake (tabla de procesadores 9th gen incluye i5-9400/9400F).
- Wikipedia, "Raspberry Pi 4" (consultado 2026-12-23): https://en.wikipedia.org/wiki/Raspberry_Pi_4
- Raspberry Pi product page/specs (intento de consulta 2026-12-23, transporte falló): https://www.raspberrypi.com/products/raspberry-pi-4-model-b/specifications/

**Nota de integridad:** la página ARK del i5-9400F no pudo descargarse en esta sesión por error de transporte; los valores usados (6C/6T, 2.9–4.1 GHz, 9 MB, 65 W, DDR4-2666 2ch, 41.6 GB/s, 128 GB) coinciden con la fila de Wikipedia Coffee Lake que enlaza a ARK 190883. Marcar como "verificado por referencia cruzada ARK-vía-Wikipedia" y revalidar con ARK directo cuando haya acceso.
