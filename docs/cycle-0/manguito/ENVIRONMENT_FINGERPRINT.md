# Huella de entorno — Track E (Agente E), 2026-12-23 (America/Bogota)

## Host donde se ejecutó el piloto (NO es hardware objetivo)

| Campo | Valor observado |
|---|---|
| CPU (Windows/WSL) | Intel Core i7-6500U @ 2.50 GHz, 2 núcleos / 4 hilos lógicos (VM: flag `hypervisor`) |
| Cachés (WSL `lscpu`) | L1d 64 KiB (2 instancias), L2 512 KiB (2 instancias), L3 4 MiB (1 instancia) |
| RAM | Windows reporta 31.41 GiB; WSL `free -b` ve 16,459,735,040 B (~15.3 GiB) |
| SO Windows | Windows 10 Pro 10.0.19045 |
| SO WSL | Ubuntu 24.04, kernel 6.6.87.2-microsoft-standard-WSL2, x86_64 |
| Compilador usado | gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, sin `make` (no instalado en WSL) |
| Python | Windows 3.14.3 (numpy 2.5.4, torch 2.14.1+cpu); WSL 3.12.3 |
| Windows PowerShell | 5.1.19041.6456 (redirección `>` escribe UTF-16LE: convertir a UTF-8) |
| Reloj/estado | VM compartida; otros agentes del laboratorio trabajando en la misma máquina durante el piloto |

## Brechas frente al hardware objetivo

- Objetivos declarados: i5-9400F (6c/6t), i7-6600U (2c/4t), ARMv8-A baseline, ~8 GiB RAM.
- Este host: i7-6500U (2c/4t, generación anterior al 6600U), 31 GiB, máquina virtual; **no** hay i5-9400F, **no** hay ARMv8-A, **no** hay límite de ~8 GiB.
- Consecuencia: los números del piloto son exploratorios del host y **no** responden D1 ni D2 para el hardware objetivo. En particular, las cifras "6T" del test TL2 se ejecutaron con 6 hilos sobre 4 vCPU y se marcan INVÁLIDAS.

## RELIC (solo lectura)

- Repo fuente: `C:\Users\Nicolas Pachon\Desktop\Proyectos\RELIC-project`
- Rama: `main`; HEAD y commit del snapshot: `3f3440e1fc89cafe53acd34ef51c80869e887c03` ("feat: implement LM head shortlist support and add CPU capability verification docs", 2026-12-23 13:18:36 -0500)
- Árbol: `02cbf9208f7f034706d4e7d74c006522b84ee6cc`; un solo worktree (el principal); no se creó ninguno. `git status --porcelain` estaba vacío cuando se tomó el snapshot (20:37:48Z). **Aviso de cierre (21:10Z):** al volver a comprobar el checkout, el árbol de trabajo mostraba 8 archivos modificados y 1 PDF sin seguimiento, con mtime 20:38:52Z–21:04:33Z, posteriores al snapshot y **ajenos a Track E** (probable trabajo concurrente de Antigravity/Teamwork): `.github/workflows/ci_quality_gate.yml`, `Makefile`, `include/relic_fabric.h`, `src/model/load/gguf_mmap_internal.h`, `src/model/load/gguf_mmap_loader.c`, `src/model/load/gguf_mmap_loader.h`, `tests/unit/model/test_gguf_parse_dense.c`, `tools/build_win.ps1` y `docs/RELIC_Industrial_Military_Audit_2026.pdf`. `HEAD` sigue en `3f3440e`; no se revirtió, editó ni borró nada de eso. El snapshot se generó con `git archive` del commit, así que contiene el árbol comprometido y no esos cambios sin commitear; la copia de compilación salió del snapshot, no del working tree.
- Snapshot: `git archive` → `snapshot_manifest/snapshot.tar` (11,786,240 B), `sha256=ccac4b41a1f4485a36b7d1df987489ce1f7b5ac8734e75e1d1170c6666a5756f`, 549 archivos, 11,306,585 B extraídos; copia de trabajo en `/tmp/Track E_relic/build_copy` (WSL) para compilar; snapshot sellado `a-w`.
- Pesos reales `.relic` en `RELIC-project/models/`: **ausentes**; solo `metadata.json`/`settings.json` y `models/relic/golden_parity.bin` (0.61 MB). `models/qwen-*` no contienen pesos.
- Binarios preexistentes en el repo (`build/release_normal/`): no se usaron como evidencia; se recompiló desde el snapshot.

## llama.cpp (comparador externo del piloto)

- Checkout: `C:\AI-dev\llama.cpp`, commit `cbe28bb3cb0758f0c566a9a3561766821aeb0748` (2026-10-13).
- Binario: `C:\AI-dev\llama.cpp\build\bin\Release\llama-bench.exe`, versión `0.6.0-dev (build 1, commit cbe28bb)`, MSVC 19.50.3727 for x64.
- Modelo: `C:\AI-dev\models\qwen2.5-coder-1.5b-instruct-q4_k_m.gguf`, 1,117,320,768 B, `sha256=CC324AF070C2ECBFD324A30884D2F951A7FF756ABA85CB811A6EC436933BB046`. (llama-bench reporta `model_size=1,111,370,240`; se registran ambos.)
- Este modelo es Q4_K_M de llama.cpp: **no** es Q4_0_4x4 ni TL2 de RELIC; no sirve para comparación cabeza a cabeza contra RELIC.

## Repo público del laboratorio

- `https://github.com/dev-nikolas/relic-investigations`, clonado en `external/relic-investigations` (solo lectura), commit `f8aa489` (2026-12-23 15:45:32 -0500).
- Documentos revisados para la revisión de reproducibilidad: `docs/cycle-0/agent-b-Track B-formulation.md`, `docs/cycle-0/agent-c-Track C-critical-review.md`, `docs/cycle-0/board.md`.

## Observaciones de ruido

- `llama-bench` (pp512/tg64, 3 repeticiones) mostró dispersión alta: tg64 t=2 muestras [1.672, 1.579, 0.423] tok/s; tg64 t=4 [0.802, 2.858, 2.304] tok/s. El host estaba compartido/ruidoso; estos valores no deben usarse como línea base publicable.
- `bench_dram_read_bw` 512 MiB p50: 1T 4.73 GB/s en una primera ejecución y 4.14 GB/s en otra; 2T 8.51 GB/s y 5.53 GB/s. Solo la segunda pareja quedó en `raw/pilot`; la dispersión entre ejecuciones refuerza que el host no es apto para conclusiones finas.
