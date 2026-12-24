# RELIC — ciclo único: sonda de caché sin compilador

**Idea:** medir en la máquina objetivo una escalera de copias secuenciales con
`System.Buffer.BlockCopy` (PowerShell/.NET, sin C ni modelo), usando buffers de
**256 KiB, 2 MiB, 8 MiB, 32 MiB, 128 MiB y 512 MiB**, diez repeticiones por
tamaño y dos pasadas: primero en frío y luego tras cinco minutos de carga
continua. Registrar mediana, p05/p95 y GB/s.

**Señal que aporta:** el primer quiebre claro de GB/s al aumentar el working set
estima el límite efectivo de caché; la caída entre la primera y la segunda
pasada revela throttling/ruido térmico. Es una falsación barata de dos supuestos
que contaminan D1: tratar el techo DDR4 teórico como techo medido y usar formas
que todavía caben en LLC para afirmar “DRAM-bound”.

**Criterio previo:**

- Si 128–512 MiB estabiliza un techo y la variación temporal es ≤10 %, usar ese
  techo como baseline y repetir cualquier kernel solo con working set por encima
  del quiebre.
- Si hay un quiebre grande entre 8–32 MiB, clasificar resultados pequeños como
  **caché**, no como DRAM.
- Si la pasada caliente cae >15 % o p95/mediana >1.20, declarar el host
  inestable y no promover D1/H-X1 con una sola corrida.

**Costo:** 10–15 minutos, cero descarga, cero uso de external provider, sin cambiar RELIC.
Produce una señal real de la máquina, pero no valida por sí sola ningún kernel ni
ninguna hipótesis de rendimiento.

