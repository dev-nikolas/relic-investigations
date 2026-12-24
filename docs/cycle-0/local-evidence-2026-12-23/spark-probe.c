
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
    uint8_t blk_buf[3 * 2 * 20];
    for (int r = 0; r < 3; r++) {
        for (int b = 0; b < 2; b++) {
            uint8_t *dst = blk_buf + (r * 2 + b) * 20;
            float sc = 0.05f * (float)(r + b + 1);
            memcpy(dst, &sc, 4);
            for (int k = 0; k < 16; k++) dst[4 + k] = (uint8_t)(((r + k) & 0xF) | (((b + k * 3) & 0xF) << 4));
        }
    }
    RelicTernaryMatrix W = { 4, 3, 64, 1.0f, NULL, blk_buf };
    float Xb[4 * 64];
    for (int i = 0; i < 4 * 64; i++) Xb[i] = sinf((float)i * 0.13f);
    float y_ref[4 * 3] = {0}, y_avx[4 * 3] = {0}, y_bat[4 * 3] = {0};
    for (int t = 0; t < 4; t++) {
        RelicQuantizedVec xv = {0}; if(stale) xv.q8_blocks=zero;
        xv.size = 64; xv.quant_x = NULL; xv.float_x = Xb + t * 64; xv.scale_x = 1.0f;
        extern void relic_matvec_q4_0_scalar(const RelicTernaryMatrix*, const RelicQuantizedVec*, float*);
        relic_matvec_q4_0_scalar(&W, &xv, y_ref + t * 3);
        relic_matvec_q4_0_avx2(&W, &xv, y_avx + t * 3);
    }
    relic_matvec_q4_0_batch_avx2(&W, Xb, 4, y_bat, 3);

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
