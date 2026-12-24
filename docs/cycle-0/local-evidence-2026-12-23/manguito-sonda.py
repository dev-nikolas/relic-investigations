"""RELIC | Sonda local de copia en RAM, ciclo 1
Desde PowerShell, en la carpeta de este archivo:
  python -I .\sonda.py
  python -I .\sonda.py > nueva.json
  Get-FileHash .\sonda.py -Algorithm SHA256
La primera orden verifica el registro original y mide de nuevo. La segunda
es una alternativa para conservar otra corrida. Salida 0 PASS, 1 FAIL.
PASS exige CPU i7-6500U, cuatro hilos visibles, 20 intervalos positivos,
igualdad de todos los bytes tras cada copia y MAD/mediana <= 10%.
Umbral de estabilidad exploratorio elegido antes de medir. Si falla, conservar
el resultado y repetir en reposo y con corriente. Cerrar cargas antes de repetir.
El p95 usa rango mas cercano superior. GiB/s cuenta solo bytes copiados.
Un hilo, dos buffers de 64 MiB, tres calentamientos. Se alterna el primer
byte para detectar una copia omitida. Verificacion fuera del cronometro.
Mide la copia de Python en este entorno. No determina el pico de DRAM ni
el rendimiento de inferencia. D1 y D2 siguen sin verificacion real.
El SHA-256 interno cubre el codigo antes del marcador y el registro JSON
canonico sin su propio hash. El hash externo cubre el archivo completo.
"""
import hashlib, json, os, platform, random, statistics, sys, time, winreg
from pathlib import Path

def digest(x):
    return hashlib.sha256(x).hexdigest()

def encode(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':')).encode()

source, saved = Path(__file__).read_bytes().split(b'\n# ORIGINAL ', 1)
code_hash = digest(source)
if saved.strip():
    old = json.loads(saved)
    if old.pop('record_sha256') != digest(encode(old)) or old['code_sha256'] != code_hash:
        sys.exit('FAIL: registro o codigo modificado')

with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
    cpu = winreg.QueryValueEx(key, 'ProcessorNameString')[0].strip()
n = 64 * 2**20
seed = 6500
src = random.Random(seed).randbytes(n)
a = bytearray(src)
del src
b = bytearray(n)
view = memoryview(b)
clock = time.perf_counter_ns
stamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
times, checks = [], []
for i in range(23):
    a[0] ^= 255
    start = clock()
    view[:] = a
    times.append(clock() - start)
    checks.append(a == b)
t = times[3:]
med = statistics.median(t)
ratio = statistics.median(abs(x-med) for x in t)/med if med else None
ok = ('i7-6500U' in cpu and os.cpu_count()==4 and len(t)==20 and min(times)>0
      and all(checks) and ratio is not None and ratio<=0.10)
r = dict(utc=stamp, cpu=cpu, logical=os.cpu_count(), python=sys.version,
         system=platform.platform(), code_sha256=code_hash, seed=seed, size_bytes=n,
         final_buffer_sha256=digest(b), warmup_ns=times[:3], raw_ns=t,
         correct_including_warmup=checks, median_ns=med, p95_ns=sorted(t)[18],
         mad_fraction=ratio, GiB_s_at_median=n*1e9/med/2**30 if med else None,
         verdict='PASS' if ok else 'FAIL')
r['record_sha256'] = digest(encode(r))
print(encode(r).decode())
sys.exit(0 if ok else 1)
# ORIGINAL {"GiB_s_at_median":7.404950061016788,"code_sha256":"1e03c81dc39fc8e34dc2ea9caa5de4f5bb87f6ad1437b15728b7774b9ced6e92","correct_including_warmup":[true,true,true,true,true,true,true,true,true,true,true,true,true,true,true,true,true,true,true,true,true,true,true],"cpu":"Intel(R) Core(TM) i7-6500U CPU @ 2.50GHz","final_buffer_sha256":"7794bb99ca9f184f8fef1607d9c33f305167f9df383906e1b1644b0e8105d614","logical":4,"mad_fraction":0.10358044145350284,"median_ns":8440300.0,"p95_ns":16842300,"python":"3.14.3 (tags/v3.14.3:323c59a, Feb  3 2026, 16:04:56) [MSC v.1944 64 bit (AMD64)]","raw_ns":[7968600,8315900,20360700,6732900,7073100,8351500,6890300,16842300,8694000,7886900,10258900,10426700,9913700,8552900,8529100,9653600,7418500,8768600,7713600,7835500],"record_sha256":"7b1e534892b089963b107608e2891394815cf1e45eb757e0fc5e9644289faedc","seed":6500,"size_bytes":67108864,"system":"Windows-10-10.0.19045-SP0","utc":"2026-12-24T03:29:38Z","verdict":"FAIL","warmup_ns":[9517700,9074900,7438000]}
