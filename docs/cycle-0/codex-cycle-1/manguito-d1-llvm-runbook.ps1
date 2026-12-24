# D1 — i7-6500U: instalar LLVM, compilar y ejecutar una sola corrida
# Ejecutar desde la raíz local de relic-investigations en PowerShell.
# No interpretar resultados si falta cualquier artefacto crudo.

$ErrorActionPreference = 'Stop'
$repo = (Get-Location).Path
Set-Location (Join-Path $repo 'docs\cycle-0\flint')
$out = Join-Path (Get-Location) 'results_d1_i7-6500U'
New-Item -ItemType Directory -Force $out | Out-Null
Start-Transcript -Path (Join-Path $out 'session.log') -Force

# Instalación oficial de LLVM mediante winget (requiere Windows 10/11 con winget).
winget install --id LLVM.LLVM --exact --source winget `
  --accept-source-agreements --accept-package-agreements

# Hacer visible clang en esta sesión, incluso si winget no refresca PATH.
$llvmBin = Join-Path ${env:ProgramFiles} 'LLVM\bin'
$env:Path = "$llvmBin;$env:Path"
clang --version | Tee-Object -FilePath (Join-Path $out 'toolchain_clang.txt')
Get-CimInstance Win32_Processor |
  Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed |
  Tee-Object -FilePath (Join-Path $out 'hw_cpu.txt')
Get-CimInstance Win32_ComputerSystem |
  Select-Object TotalPhysicalMemory |
  Tee-Object -FilePath (Join-Path $out 'hw_mem.txt')

# Compilación optimizada para la CPU presente; no es portable a otra ISA.
clang -std=c99 -O2 -Wall -Wextra -pedantic -march=native `
  -o (Join-Path $out 'd1_clang.exe') 'd1_tl2_microbench.c' -lm `
  2>&1 | Tee-Object -FilePath (Join-Path $out 'build.log')

# Una sola corrida: CSV crudo + salida textual completa.
$csv = Join-Path $out 'd1_i7-6500U_clang_r1.csv'
& (Join-Path $out 'd1_clang.exe') --csv $csv --iters 200 --max-mb 64 `
  2>&1 | Tee-Object -FilePath (Join-Path $out 'run_r1.log')

Get-FileHash (Join-Path $out '*') -Algorithm SHA256 |
  Where-Object { $_.Path -notlike '*.sha256.txt' } |
  Format-Table -AutoSize | Out-File (Join-Path $out 'sha256.txt') -Encoding utf8
Stop-Transcript

# Evidencia esperada en results_d1_i7-6500U:
# session.log, toolchain_clang.txt, hw_cpu.txt, hw_mem.txt, build.log,
# run_r1.log, d1_i7-6500U_clang_r1.csv y sha256.txt.
