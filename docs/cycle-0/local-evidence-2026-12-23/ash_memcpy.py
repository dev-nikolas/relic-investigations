import ctypes as c, hashlib, time, statistics, platform, sys, datetime, winreg, pathlib, json
sha=lambda x:hashlib.sha256(x).hexdigest()
cpu=winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0'),'ProcessorNameString')[0]
lib=c.CDLL('msvcrt.dll')
copy=lib.memcpy
copy.argtypes=[c.c_void_p,c.c_void_p,c.c_size_t]
copy.restype=c.c_void_p
n=128*1024**2
a,b=[c.create_string_buffer(n+64) for _ in range(2)]
x,y=[(c.addressof(v)+63)&~63 for v in (a,b)]
V=c.c_ubyte*n
src,dst=V.from_address(x),V.from_address(y)
c.memmove(x,hashlib.shake_128(b'RELIC-D1').digest(n),n)
h=sha(src)
print('CPU',cpu,platform.platform(),sys.version,datetime.datetime.now().astimezone().isoformat())
print('script_sha256',sha(pathlib.Path(__file__).read_bytes()),'source_sha256',h)
print('msvcrt.memcpy single thread 134217728 bytes aligned 64, 3 warmups, 21 trials, decimal payload GB/s')
for _ in range(3):copy(y,x,n)
print('trial,elapsed_ns,GB_s,destination_sha256')
v=[]
for i in range(21):
 c.memset(y,i,n)
 t=time.perf_counter_ns()
 copy(y,x,n)
 dt=time.perf_counter_ns()-t
 d=sha(dst)
 if d!=h: raise ValueError('copy mismatch')
 v.append(n/dt)
 print(i+1,dt,n/dt,d,sep=',')
if sha(src)!=h:raise ValueError('source changed')
print('PASS median_GB_s',statistics.median(v),'min',min(v),'max',max(v))
