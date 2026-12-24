# RELIC · Control local Q4 sin recompilar
2026-12-23T22:30:38.6268772-05:00 · C:\Users\Nicolas Pachon\Desktop\Proyectos\RELIC-project · HEAD 3f3440e1fc89cafe53acd34ef51c80869e887c03
Equipo Intel(R) Core(TM) i7-6500U CPU @ 2.50GHz

Ejecuté los dos binarios locales desde la raíz. Para repetir en PowerShell, ejecutar .\bin\test_kernels.exe y .\bin\test_gguf_dequant_q4_0.exe y consultar LASTEXITCODE después de cada uno. Comparar SHA256 antes de atribuir cambios.

## test_kernels · salida 0
SHA256 B6019C1DDC21DC100301E5D5AED2241241BB9207C19FD4B79B283EE14C7F44FF
~~~
=== TEST: KERNELS MATVEC TERNARIOS E INT8 (SCALAR VS AVX2) ===
  - Backend activo detectado: X86_64_AVX2_FMA_F16C (256-bit SIMD)
  - Max diff Ternario 2-bit (Scalar vs AVX2): 0.000000000e+00
  - Q4_0_FP16 (18B) & Q4_0_FP16_4X4 (72B) Scalar/AVX2/2x4-Batch parity: OK
  - AVX2 FWHT Orthogonality & Outlier Dispersion (D=2048 & I=11008): OK
[PASS] test_kernels completado.
~~~
## test_gguf_dequant_q4_0 · salida 0
SHA256 3A559DFB33672C36F54AD50E60B1F3BC231A8D830B443FBFD94CDB3BC16333E2
~~~
=== TEST: GGUF Q4_0 dequant oracle (P1) ===
  Formula: d=fp16(block[0:2]), v[i]=d*((qs[i]&0xF)-8), v[i+16]=d*((qs[i]>>4)-8)
[PASS] test_gguf_dequant_q4_0
~~~
## Interpretación
El cero impreso corresponde al ternario. Q4 solo informa OK. En tests/unit/ops/test_kernels.c hay 80 posiciones y tolerancia absoluta 0,08 entre escalar y despacho 4x4, y 1e-5 entre individual y lote. La otra prueba revisa la decodificación GGUF. No se certificó que estos ejecutables correspondan a HEAD ni que las aserciones estén activas.

D1 sigue NO VERIFICADA. La discrepancia del piloto comunicado (2,924886 frente a ~0) requiere repetir exactamente sus bytes, escalas y activaciones en ambas rutas. Estos controles no identifican la causa. No se midieron calidad ni p95 de D2.
