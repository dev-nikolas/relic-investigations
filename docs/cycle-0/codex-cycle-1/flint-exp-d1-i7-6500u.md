# Experimento de un ciclo — D1 en i7-6500U

**Decisión:** ejecutar el microbenchmark C99 aislado de `docs/cycle-0/Track B/d1_tl2_microbench.c` en el i7-6500U real. Es el experimento más barato que puede desbloquear evidencia local de D1; no requiere external provider ni datos del modelo.

## Pregunta y alcance

¿El régimen de movimiento de datos explica mejor el coste que el dot FP32 escalar en esta CPU, para tamaños que cruzan L2/L3/DRAM?

Esto valida únicamente el diagnóstico de techo de tráfico (`memcpy` vs dot vs Q4-like). El kernel `dot_q4_like_stub` **no es TL2 real**, por lo que un resultado positivo no autoriza afirmar que TL2 sea memory-bound.

## Protocolo reproducible

Desde `docs/cycle-0/Track B` en una copia experimental:

```powershell
# Solo si clang no existe; registrar la versión instalada.
winget install --id LLVM.LLVM --exact --accept-source-agreements --accept-package-agreements
$env:Path = "C:\Program Files\LLVM\bin;$env:Path"
clang --version | Tee-Object results_d1_i7-6500U\toolchain.txt

New-Item results_d1_i7-6500U -ItemType Directory -Force | Out-Null
clang -std=c99 -O2 -Wall -Wextra -pedantic -march=native `
  -o d1_i7_6500U.exe d1_tl2_microbench.c -lm

1..3 | ForEach-Object {
  .\d1_i7_6500U.exe --csv "results_d1_i7-6500U\d1_r$_.csv" --iters 200 --max-mb 64
}
Get-CimInstance Win32_Processor |
  Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed |
  Out-File -Encoding utf8 results_d1_i7-6500U\hw_cpu.txt
Get-FileHash results_d1_i7-6500U\d1_r*.csv -Algorithm SHA256 |
  Out-File -Encoding utf8 results_d1_i7-6500U\hashes_sha256.txt
```

Registrar también Windows, RAM, plan de energía, compilador/flags y cualquier carga térmica. No mezclar corridas con distinto `--iters`, `--max-mb` o flags.

## Gate antes de interpretar

- **PASS de ejecución:** 3 CSV válidos, hashes guardados, CPU confirmada como i7-6500U, y checksums consistentes entre repeticiones dentro de la tolerancia del harness.
- **Señal compatible con H1:** para el tamaño `>L3`, el Q4-like alcanza al menos `0.70 ×` el GB/s de `memcpy`, su tiempo queda dentro de `1.20 ×` del techo de tráfico y el coste crece aproximadamente con bytes.
- **Señal contra H1:** Q4-like queda por debajo de `0.40 ×` del GB/s de `memcpy` y tarda más de `1.50 ×` el techo, sin que el efecto se explique por una corrida anómala.
- En cualquier otro caso: **INCONCLUSA**. Sin CSV crudo: **NO VERIFICADA**.

## Resultado esperado y siguiente decisión

El resultado puede desbloquear el diagnóstico de régimen en el i7-6500U, pero no sustituye el gate del i5-9400F ni prueba el kernel TL2 de RELIC. Si el gate pasa, conservar los CSV como evidencia local y priorizar después una comparación con el kernel TL2 real; si falla o queda inconcluso, no promover H1.

**Costo:** una instalación opcional y tres corridas locales; sin servicios pagos, GPU ni cambios en Antigravity/Teamwork.
