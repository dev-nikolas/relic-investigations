/* d1_bench.c - RELIC lab D1 microbench skeleton (C99, portable-ish).
 * Measures sequential read BW and scalar Q4_0-like dot as a proxy.
 * NO RELIC code copied. Compile: gcc -O3 -mavx2 -mfma -std=c99 -o d1_bench d1_bench.c
 * Run: ./d1_bench <N_elems> <reps> <threads_hint>
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>

static double now_sec(void){
#if defined(_WIN32)
    /* fallback: clock() */
    return (double)clock() / (double)CLOCKS_PER_SEC;
#else
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec*1e-9;
#endif
}

typedef struct { float scale; uint8_t q[16]; } q4_block; /* 32 nibbles */

static void fill(q4_block *w, float *x, size_t nblocks){
    unsigned s=12345u;
    for(size_t i=0;i<nblocks;i++){
        w[i].scale = 0.01f + (float)(i%7)*0.001f;
        for(int j=0;j<16;j++){ s = s*1664525u+1013904223u; w[i].q[j]=(uint8_t)(s>>24); }
    }
    for(size_t i=0;i<nblocks*32;i++){ s=s*1664525u+1013904223u; x[i]=((s>>16)&0xff)/255.0f-0.5f; }
}

static float dot_q4_scalar(const q4_block *w, const float *x, size_t nblocks){
    double acc=0.0;
    for(size_t b=0;b<nblocks;b++){
        float sc=w[b].scale; const uint8_t *q=w[b].q; const float *xp=x+b*32;
        for(int j=0;j<16;j++){
            int lo = (q[j] & 0xF) - 8;
            int hi = ((q[j]>>4) & 0xF) - 8;
            acc += (double)sc * lo * xp[j];
            acc += (double)sc * hi * xp[j+16];
        }
    }
    return (float)acc;
}

int main(int argc, char **argv){
    size_t n = argc>1 ? (size_t)strtoull(argv[1],NULL,10) : (size_t)1024*1024;
    int reps = argc>2 ? atoi(argv[2]) : 200;
    size_t nblocks = (n + 31)/32; size_t n_aligned = nblocks*32;
    size_t bytes_w = nblocks*sizeof(q4_block);
    q4_block *w = (q4_block*)malloc(bytes_w);
    float *x = (float*)malloc(n_aligned*sizeof(float));
    if(!w||!x){ fprintf(stderr,"oom\n"); return 2; }
    fill(w,x,nblocks);
    volatile double sink=0.0;
    /* K_mem: sequential read of W_q buffer */
    double t0=now_sec();
    for(int r=0;r<reps;r++){
        const unsigned char *p=(const unsigned char*)w; size_t s=0;
        for(size_t i=0;i<bytes_w;i+=64) s += p[i];
        sink += (double)s;
    }
    double t1=now_sec();
    double sec_mem = t1-t0;
    /* K_q4_scalar */
    t0=now_sec();
    for(int r=0;r<reps;r++) sink += dot_q4_scalar(w,x,nblocks);
    t1=now_sec();
    double sec_q4 = t1-t0;
    double gb_mem = (double)bytes_w*reps/sec_mem/1e9;
    double gb_q4  = (double)bytes_w*reps/sec_q4/1e9;
    double gops_q4 = 2.0*(double)n_aligned*reps/sec_q4/1e9;
    printf("case,bytes,reps,median_ns_approx,gb_s,gops,notes\n");
    printf("K_mem,%zu,%d,%.0f,%.4f,,sequential read W_q\n", bytes_w, reps, sec_mem/reps*1e9, gb_mem);
    printf("K_q4_scalar,%zu,%d,%.0f,%.4f,%.4f,scalar dequant+dot\n", bytes_w, reps, sec_q4/reps*1e9, gb_q4, gops_q4);
    printf("# sink=%.1f n=%zu nblocks=%zu\n", sink, n_aligned, nblocks);
    return 0;
}
