/*
 * microbench_d1.c — Manguito (Agente E), RELIC cycle 0.
 * Diagnostico minimo y portable para D1: separa (a) ancho de banda secuencial
 * por tamano de working set (L1/L2/L3/DRAM) y (b) pico FMA teorico del nucleo.
 * NO es un kernel de RELIC ni mide tok/s: solo fija techos locales.
 * Build: gcc -O3 -mavx2 -mfma microbench_d1.c -o microbench_d1 -lm -lpthread
 * Uso:   ./microbench_d1 [reps]
 * Salida: JSON lines (una por medicion) por stdout.
 */
#define _GNU_SOURCE
#include <immintrin.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>

static double now_sec(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9;
}

static int cmp_double(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

__attribute__((noinline)) static uint64_t read_sweep_avx2(const uint8_t *buf, size_t nbytes) {
    size_t nvec = nbytes / 32;
    const __m256i *p = (const __m256i *)buf;
    __m256i a0 = _mm256_setzero_si256(), a1 = a0, a2 = a0, a3 = a0;
    size_t i = 0;
    for (; i + 4 <= nvec; i += 4) {
        a0 = _mm256_add_epi64(a0, _mm256_load_si256(p + i));
        a1 = _mm256_add_epi64(a1, _mm256_load_si256(p + i + 1));
        a2 = _mm256_add_epi64(a2, _mm256_load_si256(p + i + 2));
        a3 = _mm256_add_epi64(a3, _mm256_load_si256(p + i + 3));
    }
    for (; i < nvec; i++) a0 = _mm256_add_epi64(a0, _mm256_load_si256(p + i));
    a0 = _mm256_add_epi64(_mm256_add_epi64(a0, a1), _mm256_add_epi64(a2, a3));
    uint64_t t[4];
    _mm256_storeu_si256((__m256i *)t, a0);
    return t[0] ^ t[1] ^ t[2] ^ t[3];
}

static void bench_bw(size_t bytes, int reps) {
    size_t nbytes = bytes;
    uint8_t *buf = NULL;
    if (posix_memalign((void **)&buf, 64, nbytes) != 0 || !buf) {
        printf("{\"error\":\"alloc\",\"bytes\":%zu}\n", bytes);
        return;
    }
    memset(buf, 0x5A, nbytes);
    /* Trafico minimo por repeticion ~64 MiB para dominar el costo del timer. */
    size_t inner = (64u * 1024u * 1024u + nbytes - 1) / nbytes;
    if (inner < 1) inner = 1;
    volatile uint64_t sink = 0;
    sink ^= read_sweep_avx2(buf, nbytes); /* warmup */
    double *gbps = (double *)malloc((size_t)reps * sizeof(double));
    for (int r = 0; r < reps; r++) {
        double t0 = now_sec();
        uint64_t acc = 0;
        for (size_t k = 0; k < inner; k++) {
            __asm__ volatile("" : : "r"(buf) : "memory"); /* impide hoistear el barrido */
            acc ^= read_sweep_avx2(buf, nbytes);
        }
        double dt = now_sec() - t0;
        sink ^= acc;
        gbps[r] = ((double)nbytes * (double)inner / 1e9) / dt;
    }
    qsort(gbps, (size_t)reps, sizeof(double), cmp_double);
    double p50 = gbps[reps / 2];
    double p05 = gbps[(int)(reps * 0.05) < reps ? (int)(reps * 0.05) : 0];
    double p95 = gbps[(int)(reps * 0.95) < reps ? (int)(reps * 0.95) : reps - 1];
    printf("{\"kind\":\"stream_read\",\"bytes\":%zu,\"reps\":%d,\"bytes_per_rep\":%zu,"
           "\"gbps_p50\":%.3f,\"gbps_p05\":%.3f,\"gbps_p95\":%.3f,\"sink\":%llu}\n",
           bytes, reps, nbytes * inner, p50, p05, p95, (unsigned long long)sink);
    free(gbps);
    free(buf);
}

static void bench_fma_peak(long iters, int reps) {
    double *vals = (double *)malloc((size_t)reps * sizeof(double));
    volatile float sink = 0.0f;
    for (int r = 0; r < reps; r++) {
        __m256 a0 = _mm256_set1_ps(1.0001f), a1 = a0, a2 = a0, a3 = a0;
        __m256 a4 = a0, a5 = a0, a6 = a0, a7 = a0;
        __m256 b = _mm256_set1_ps(0.9999f), c = _mm256_set1_ps(0.0001f);
        double t0 = now_sec();
        for (long i = 0; i < iters; i++) {
            a0 = _mm256_fmadd_ps(a0, b, c); a1 = _mm256_fmadd_ps(a1, b, c);
            a2 = _mm256_fmadd_ps(a2, b, c); a3 = _mm256_fmadd_ps(a3, b, c);
            a4 = _mm256_fmadd_ps(a4, b, c); a5 = _mm256_fmadd_ps(a5, b, c);
            a6 = _mm256_fmadd_ps(a6, b, c); a7 = _mm256_fmadd_ps(a7, b, c);
        }
        double dt = now_sec() - t0;
        __m256 s = _mm256_add_ps(_mm256_add_ps(_mm256_add_ps(a0, a1), _mm256_add_ps(a2, a3)),
                                 _mm256_add_ps(_mm256_add_ps(a4, a5), _mm256_add_ps(a6, a7)));
        float tmp[8];
        _mm256_storeu_ps(tmp, s);
        sink += tmp[0] + tmp[1] + tmp[2] + tmp[3] + tmp[4] + tmp[5] + tmp[6] + tmp[7];
        double flops = (double)iters * 8.0 * 8.0 * 2.0; /* 8 acc x 8 lanes x 2 FLOP/FMA */
        vals[r] = flops / dt / 1e9;
    }
    qsort(vals, (size_t)reps, sizeof(double), cmp_double);
    printf("{\"kind\":\"fma_peak\",\"iters\":%ld,\"reps\":%d,\"gflops_p50\":%.2f,\"gflops_max\":%.2f}\n",
           iters, reps, vals[reps / 2], vals[reps - 1]);
    free(vals);
}

int main(int argc, char **argv) {
    int reps = (argc > 1) ? atoi(argv[1]) : 15;
    if (reps < 5) reps = 5;
    const size_t sizes[] = { 16u * 1024u, 64u * 1024u, 256u * 1024u, 1024u * 1024u,
                             4u * 1024u * 1024u, 16u * 1024u * 1024u,
                             64u * 1024u * 1024u, 256u * 1024u * 1024u };
    for (size_t i = 0; i < sizeof(sizes) / sizeof(sizes[0]); i++) bench_bw(sizes[i], reps);
    bench_fma_peak(4000000L, reps);
    return 0;
}
