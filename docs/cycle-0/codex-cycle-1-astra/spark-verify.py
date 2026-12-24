import pathlib as p, subprocess as s, hashlib, sys, os
root=p.Path.home()/'Desktop/Proyectos/RELIC-project'
q=root/'src/ops/q4'
bench=root/'tests/integration/test_q4_0_bench.c'
t=bench.read_text()
body=t[t.index('    uint8_t blk_buf'):t.index('    for (int i = 0; i < 12; i++)')]
assert body.count('RelicQuantizedVec xv;')==1
body=body.replace('RelicQuantizedVec xv;', 'RelicQuantizedVec xv = {0}; if(stale) xv.q8_blocks=zero;').replace('relic_matvec(&','relic_matvec_q4_0_avx2(&').replace('relic_matvec_batch(&','relic_matvec_q4_0_batch_avx2(&')
src=p.Path('probe.c')
src.write_text(r"""
#include "matvec_q4_internal.h"
#include <stdio.h>
#include <math.h>
#include <cpuid.h>
int relic_cpu_has_avx2(void){unsigned a,b,c,d;return __get_cpuid_count(7,0,&a,&b,&c,&d)&&!!(b&bit_AVX2);}
int relic_cpu_has_f16c(void){unsigned a,b,c,d;return __get_cpuid(1,&a,&b,&c,&d)&&!!(c&bit_F16C);}
int main(int argc,char**argv){
if(!relic_cpu_has_avx2())return 3;
int stale=argc>1;
RelicQ8_0Block zero[2]={0};
""" + body + r"""
float a=0,b=0,c=0;
for(int i=0;i<12;i++){
if(!isfinite(y_ref[i])||!isfinite(y_avx[i])||!isfinite(y_bat[i]))return 2;
a=fmaxf(a,fabsf(y_ref[i]-y_avx[i]));
b=fmaxf(b,fabsf(y_ref[i]-y_bat[i]));
c=fmaxf(c,fabsf(y_avx[i]-y_bat[i]));
}
printf("stale=%d ref0=%.8f avx0=%.8f bat0=%.8f maxRA=%.9g maxRB=%.9g maxAB=%.9g finite=12\n",stale,y_ref[0],y_avx[0],y_bat[0],a,b,c);
return a>0.08f||b>0.08f||c>1e-4f;
}
""")
files=[q/('matvec_q4_0'+i+'.c') for i in ['','_scalar','_avx2','_batch_avx2','_batch_4x4']]
def sha(f):print(hashlib.sha256(f.read_bytes()).hexdigest(),f)
print(s.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True))
for f in [bench,src,*files,q/'matvec_q4_internal.h',root/'include/relic_tensor.h',p.Path('D1-q4.patch')]:sha(f)
zig=sys.argv[1]
s.run([zig,'version'],check=True)
cmd=[zig,'cc','-O2','-mavx2','-mfma','-mf16c','-I',str(q),str(src),*map(str,files),'-o','probe.exe']
print(s.list2cmdline(cmd),flush=True)
s.run(cmd,check=True)
exe=p.Path('probe.exe').resolve()
sha(exe)
for n in range(21):
 r=s.run([str(exe)]+(['stale'] if n==0 else []),capture_output=True,text=True)
 print(n,r.returncode,r.stdout.strip(),r.stderr.strip())
 if r.returncode!=int(n==0):sys.exit(1)
print('PASS 20/20 corrected, negative control rejected')
