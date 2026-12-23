/*
 * d1_tl2_microbench.c — RELIC lab (Agent B / Flint)
 * Esqueleto C99 portable para microbench D1 (S1): ancho de banda memcpy por
 * tamaño, dot escalar de referencia, y harness de medición (mediana/p95).
 *
 * PROPÓSITO: medir el régimen (BW/memoria vs cómputo) en la CPU real antes de
 * concluir sobre TL2/Q4. NO es una medida de RELIC; es un harness aislado.
 * Estado: NO VERIFICADO en hardware objetivo (no ejecutado aquí).
 *
 * Compilar (POSIX):  cc -std=c99 -O2 -Wall -Wextra -pedantic -o d1_bench d1_tl2_microbench.c
 * Compilar (MSVC):   cl /O2 /W4 /Tc d1_tl2_microbench.c
 * Ejecutar:          ./d1_bench --csv out.csv
 *
 * Notas de honestidad:
 * - "dot escalar de referencia" es FP32 escalar (baseline de corrección/coste).
 * - El hook dot_q4_stub modela tráfico de bytes tipo Q4 (2 pesos por byte)
 *   pero NO reproduce el kernel TL2 real; sirve para separar tráfico vs cómputo.
 * - Resultados dependen de: CPU, RAM, gobernor, hilos, temperatura, SO, flags.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stddef.h>
#include <math.h>

#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#else
#include <time.h>
#endif

/* ----------------------------- Config ----------------------------------- */
enum { D1_WARMUP = 3 };
static const size_t D1_SIZES[] = {
    4 * 1024, 16 * 1024, 64 * 1024, 256 * 1024,
    1024 * 1024, 4 * 1024 * 1024, 16 * 1024 * 1024, 64 * 1024 * 1024
};
static const size_t D1_NSIZES = sizeof(D1_SIZES) / sizeof(D1_SIZES[0]);

typedef struct {
    double median_ns;
    double p95_ns;
    double min_ns;
    double max_ns;
    size_t samples;
} d1_stats_t;

typedef struct {
    size_t bytes;
    double gb_s_median;
    double gb_s_p95;
    double ns_per_elem_median; /* para dot: ns por elemento */
    double checksum;            /* evita dead-code elimination */
} d1_row_t;

/* ----------------------------- Tiempo ----------------------------------- */
static double d1_now_ns(void) {
#if defined(_WIN32)
    static LARGE_INTEGER freq;
    LARGE_INTEGER counter;
    if (freq.QuadPart == 0) {
        QueryPerformanceFrequency(&freq);
    }
    QueryPerformanceCounter(&counter);
    return (double)counter.QuadPart * 1e9 / (double)freq.QuadPart;
#else
    struct timespec ts;
#if defined(CLOCK_MONOTONIC)
    clock_gettime(CLOCK_MONOTONIC, &ts);
#else
    clock_gettime(CLOCK_REALTIME, &ts);
#endif
    return (double)ts.tv_sec * 1e9 + (double)ts.tv_nsec;
#endif
}

/* ----------------------------- Util ------------------------------------- */
static int d1_cmp_double(const void *a, const void *b) {
    double da = *(const double *)a;
    double db = *(const double *)b;
    if (da < db) return -1;
    if (da > db) return 1;
    return 0;
}

static d1_stats_t d1_summarize(double *samples, size_t n) {
    d1_stats_t s;
    size_t idx95;
    s.samples = n;
    s.min_ns = 0.0;
    s.max_ns = 0.0;
    s.median_ns = 0.0;
    s.p95_ns = 0.0;
    if (n == 0) return s;
    qsort(samples, n, sizeof(double), d1_cmp_double);
    s.min_ns = samples[0];
    s.max_ns = samples[n - 1];
    if (n % 2 == 1) {
        s.median_ns = samples[n / 2];
    } else {
        s.median_ns = 0.5 * (samples[n / 2 - 1] + samples[n / 2]);
    }
    idx95 = (size_t)ceil(0.95 * (double)n) - 1;
    if (idx95 >= n) idx95 = n - 1;
    s.p95_ns = samples[idx95];
    return s;
}

/* Evita que el compilador elimine el trabajo. */
static volatile double g_d1_sink = 0.0;
static void d1_sink(double x) {
    g_d1_sink += x;
    if (g_d1_sink == 1.23456789e300) { /* nunca cierto, pero observable */
        printf("sink=%g\n", g_d1_sink);
    }
}

static void *d1_alloc(size_t bytes) {
    void *p = NULL;
#if defined(_WIN32)
    p = _aligned_malloc(bytes, 64);
    if (p) memset(p, 0, bytes);
#else
    if (posix_memalign(&p, 64, bytes) != 0) p = NULL;
    else memset(p, 0, bytes);
#endif
    return p;
}

static void d1_free(void *p) {
#if defined(_WIN32)
    _aligned_free(p);
#else
    free(p);
#endif
}

/* -------------------------- Kernels de referencia ----------------------- */

/* Dot FP32 escalar de referencia (correctitud). */
static double dot_scalar_ref(const float *a, const float *b, size_t n) {
    double acc = 0.0;
    size_t i;
    for (i = 0; i < n; i++) {
        acc += (double)a[i] * (double)b[i];
    }
    return acc;
}

/*
 * Stub "Q4-like": modela lectura de 1 byte por 2 pesos (nibble) + una escala
 * por bloque. NO es el formato TL2 real de RELIC ni reproduce su acumulación.
 * Objetivo: comparar régimen de tráfico (bytes leídos) vs dot FP32.
 *
 * packed: n/2 bytes (2 valores de 4 bits por byte), n debe ser par.
 * scales: un float por bloque de block_elems elementos.
 */
static double dot_q4_like_stub(const uint8_t *packed, const float *scales,
                               const float *b, size_t n, size_t block_elems) {
    double acc = 0.0;
    size_t i;
    if (block_elems == 0) block_elems = 32;
    for (i = 0; i < n; i += 2) {
        uint8_t byte = packed[i / 2];
        int v0 = (int)(byte & 0x0Fu) - 8;
        int v1 = (int)((byte >> 4) & 0x0Fu) - 8;
        float s = scales[i / block_elems];
        acc += (double)(v0 * s) * (double)b[i];
        if (i + 1 < n) {
            acc += (double)(v1 * s) * (double)b[i + 1];
        }
    }
    return acc;
}

/* ----------------------------- Benchmarks ------------------------------- */

static d1_stats_t bench_memcpy(size_t bytes, size_t iters) {
    double *samples = (double *)malloc(iters * sizeof(double));
    unsigned char *src = (unsigned char *)d1_alloc(bytes);
    unsigned char *dst = (unsigned char *)d1_alloc(bytes);
    d1_stats_t st;
    size_t i;
    if (!samples || !src || !dst) {
        fprintf(stderr, "alloc failed for memcpy bytes=%zu\n", bytes);
        if (samples) free(samples);
        if (src) d1_free(src);
        if (dst) d1_free(dst);
        st.samples = 0; st.median_ns = st.p95_ns = st.min_ns = st.max_ns = 0.0;
        return st;
    }
    for (i = 0; i < bytes; i++) src[i] = (unsigned char)(i * 131u + 7u);

    for (i = 0; i < D1_WARMUP; i++) {
        memcpy(dst, src, bytes);
        d1_sink((double)dst[i % bytes]);
    }
    for (i = 0; i < iters; i++) {
        double t0 = d1_now_ns();
        memcpy(dst, src, bytes);
        double t1 = d1_now_ns();
        samples[i] = t1 - t0;
        d1_sink((double)dst[(i * 131) % bytes]);
    }
    st = d1_summarize(samples, iters);
    free(samples);
    d1_free(src);
    d1_free(dst);
    return st;
}

static d1_stats_t bench_dot_scalar(size_t n, size_t iters) {
    double *samples = (double *)malloc(iters * sizeof(double));
    float *a = (float *)d1_alloc(n * sizeof(float));
    float *b = (float *)d1_alloc(n * sizeof(float));
    d1_stats_t st;
    size_t i;
    if (!samples || !a || !b) {
        fprintf(stderr, "alloc failed for dot n=%zu\n", n);
        if (samples) free(samples);
        if (a) d1_free(a);
        if (b) d1_free(b);
        st.samples = 0; st.median_ns = st.p95_ns = st.min_ns = st.max_ns = 0.0;
        return st;
    }
    for (i = 0; i < n; i++) {
        a[i] = (float)((i % 97) - 48) / 17.0f;
        b[i] = (float)((i % 89) - 44) / 13.0f;
    }
    for (i = 0; i < D1_WARMUP; i++) d1_sink(dot_scalar_ref(a, b, n));
    for (i = 0; i < iters; i++) {
        double t0 = d1_now_ns();
        double r = dot_scalar_ref(a, b, n);
        double t1 = d1_now_ns();
        samples[i] = t1 - t0;
        d1_sink(r);
    }
    st = d1_summarize(samples, iters);
    free(samples);
    d1_free(a);
    d1_free(b);
    return st;
}

static d1_stats_t bench_dot_q4_stub(size_t n, size_t iters) {
    /* n debe ser par; modela n pesos empaquetados en n/2 bytes + escalas. */
    double *samples;
    uint8_t *packed;
    float *scales;
    float *b;
    d1_stats_t st;
    size_t i;
    size_t block = 32;
    size_t n_scales;
    size_t packed_bytes;

    if (n % 2 != 0) n += 1;
    n_scales = (n + block - 1) / block;
    packed_bytes = n / 2;

    samples = (double *)malloc(iters * sizeof(double));
    packed = (uint8_t *)d1_alloc(packed_bytes);
    scales = (float *)d1_alloc(n_scales * sizeof(float));
    b = (float *)d1_alloc(n * sizeof(float));
    if (!samples || !packed || !scales || !b) {
        fprintf(stderr, "alloc failed for q4 stub n=%zu\n", n);
        if (samples) free(samples);
        if (packed) d1_free(packed);
        if (scales) d1_free(scales);
        if (b) d1_free(b);
        st.samples = 0; st.median_ns = st.p95_ns = st.min_ns = st.max_ns = 0.0;
        return st;
    }
    for (i = 0; i < packed_bytes; i++) packed[i] = (uint8_t)((i * 17u) ^ 0xA5u);
    for (i = 0; i < n_scales; i++) scales[i] = 0.0125f * (float)(1 + (i % 5));
    for (i = 0; i < n; i++) b[i] = (float)((i % 89) - 44) / 13.0f;

    for (i = 0; i < D1_WARMUP; i++) d1_sink(dot_q4_like_stub(packed, scales, b, n, block));
    for (i = 0; i < iters; i++) {
        double t0 = d1_now_ns();
        double r = dot_q4_like_stub(packed, scales, b, n, block);
        double t1 = d1_now_ns();
        samples[i] = t1 - t0;
        d1_sink(r);
    }
    st = d1_summarize(samples, iters);
    free(samples);
    d1_free(packed);
    d1_free(scales);
    d1_free(b);
    return st;
}

/* ----------------------------- Reporte ---------------------------------- */

static void print_header(FILE *out) {
    fprintf(out,
            "kind,bytes,elems,iters,median_ns,p95_ns,gb_s_median,gb_s_p95,ns_per_elem_median,checksum\n");
}

static void report_memcpy(FILE *out, size_t bytes, size_t iters) {
    d1_stats_t st = bench_memcpy(bytes, iters);
    double gb_med = (st.median_ns > 0) ? ((double)bytes / st.median_ns) : 0.0; /* bytes/ns = GB/s */
    double gb_p95 = (st.p95_ns > 0) ? ((double)bytes / st.p95_ns) : 0.0;
    fprintf(out, "memcpy,%zu,%zu,%zu,%.3f,%.3f,%.6f,%.6f,%.6f,%.17g\n",
            bytes, (size_t)0, iters, st.median_ns, st.p95_ns, gb_med, gb_p95, 0.0, g_d1_sink);
}

static void report_dot(FILE *out, const char *kind, size_t bytes_read_model, size_t n, size_t iters, d1_stats_t st) {
    /* bytes_read_model: bytes de modelo leídos (para estimar GB/s de tráfico de pesos). */
    double gb_med = (st.median_ns > 0) ? ((double)bytes_read_model / st.median_ns) : 0.0;
    double gb_p95 = (st.p95_ns > 0) ? ((double)bytes_read_model / st.p95_ns) : 0.0;
    double ns_elem = (n > 0) ? (st.median_ns / (double)n) : 0.0;
    fprintf(out, "%s,%zu,%zu,%zu,%.3f,%.3f,%.6f,%.6f,%.6f,%.17g\n",
            kind, bytes_read_model, n, iters, st.median_ns, st.p95_ns, gb_med, gb_p95, ns_elem, g_d1_sink);
}

/* ----------------------------- Main ------------------------------------- */

static void usage(const char *argv0) {
    fprintf(stderr,
            "Uso: %s [--csv FILE] [--iters N] [--max-mb N]\n"
            "  --csv FILE   escribe CSV (además de stdout)\n"
            "  --iters N    iteraciones por punto (default 200, mínimo 20)\n"
            "  --max-mb N   tamaño máximo en MiB (default 64)\n",
            argv0);
}

int main(int argc, char **argv) {
    const char *csv_path = NULL;
    size_t iters = 200;
    size_t max_bytes = 64 * 1024 * 1024;
    FILE *csv = NULL;
    size_t i;
    int argi;

    for (argi = 1; argi < argc; argi++) {
        if (strcmp(argv[argi], "--csv") == 0 && argi + 1 < argc) {
            csv_path = argv[++argi];
        } else if (strcmp(argv[argi], "--iters") == 0 && argi + 1 < argc) {
            iters = (size_t)strtoul(argv[++argi], NULL, 10);
            if (iters < 20) iters = 20;
        } else if (strcmp(argv[argi], "--max-mb") == 0 && argi + 1 < argc) {
            unsigned long mb = strtoul(argv[++argi], NULL, 10);
            if (mb < 1) mb = 1;
            max_bytes = (size_t)mb * 1024 * 1024;
        } else if (strcmp(argv[argi], "--help") == 0 || strcmp(argv[argi], "-h") == 0) {
            usage(argv[0]);
            return 0;
        } else {
            usage(argv[0]);
            return 2;
        }
    }

    if (csv_path) {
        csv = fopen(csv_path, "w");
        if (!csv) {
            perror("fopen csv");
            return 1;
        }
    }

    printf("# D1 TL2/Q4 microbench skeleton (NO VERIFICADO en HW objetivo)\n");
    printf("# iters=%zu warmup=%d max_bytes=%zu\n", iters, D1_WARMUP, max_bytes);
    printf("# columnas: kind,bytes,elems,iters,median_ns,p95_ns,gb_s_median,gb_s_p95,ns_per_elem_median,checksum\n");

    print_header(stdout);
    if (csv) print_header(csv);

    /* 1) Memcpy BW por tamaño */
    for (i = 0; i < D1_NSIZES; i++) {
        size_t bytes = D1_SIZES[i];
        d1_stats_t st;
        if (bytes > max_bytes) continue;
        st = bench_memcpy(bytes, iters);
        {
            double gb_med = (st.median_ns > 0) ? ((double)bytes / st.median_ns) : 0.0;
            double gb_p95 = (st.p95_ns > 0) ? ((double)bytes / st.p95_ns) : 0.0;
            fprintf(stdout, "memcpy,%zu,0,%zu,%.3f,%.3f,%.6f,%.6f,0.000000,%.17g\n",
                    bytes, iters, st.median_ns, st.p95_ns, gb_med, gb_p95, g_d1_sink);
            if (csv) fprintf(csv, "memcpy,%zu,0,%zu,%.3f,%.3f,%.6f,%.6f,0.000000,%.17g\n",
                             bytes, iters, st.median_ns, st.p95_ns, gb_med, gb_p95, g_d1_sink);
        }
    }

    /* 2) Dot escalar FP32 de referencia (bytes leídos = 2*n*sizeof(float)) */
    for (i = 0; i < D1_NSIZES; i++) {
        size_t bytes = D1_SIZES[i];
        size_t n;
        d1_stats_t st;
        if (bytes > max_bytes) continue;
        n = bytes / sizeof(float); /* usa "bytes" como tamaño de vector A */
        if (n < 8) continue;
        st = bench_dot_scalar(n, iters);
        /* Modelo de tráfico: lee a[n] + b[n] = 2*n*4 bytes */
        report_dot(stdout, "dot_scalar_f32", 2 * n * sizeof(float), n, iters, st);
        if (csv) report_dot(csv, "dot_scalar_f32", 2 * n * sizeof(float), n, iters, st);
    }

    /* 3) Dot Q4-like stub (tráfico modelo: n/2 bytes packed + scales + b[n]) */
    for (i = 0; i < D1_NSIZES; i++) {
        size_t bytes = D1_SIZES[i];
        size_t n;
        size_t packed_bytes;
        size_t scale_bytes;
        size_t b_bytes;
        d1_stats_t st;
        if (bytes > max_bytes) continue;
        n = bytes / sizeof(float); /* mismo n para comparar */
        if (n < 8) continue;
        if (n % 2 != 0) n += 1;
        packed_bytes = n / 2;
        scale_bytes = ((n + 31) / 32) * sizeof(float);
        b_bytes = n * sizeof(float);
        st = bench_dot_q4_stub(n, iters);
        report_dot(stdout, "dot_q4_like_stub", packed_bytes + scale_bytes + b_bytes, n, iters, st);
        if (csv) report_dot(csv, "dot_q4_like_stub", packed_bytes + scale_bytes + b_bytes, n, iters, st);
    }

    if (csv) {
        fclose(csv);
        fprintf(stderr, "CSV escrito en: %s\n", csv_path);
    }

    printf("# NOTA: compara GB/s efectivo vs memcpy y ns/elem; si dot_q4_like_stub ~ memcpy(bound),\n");
    printf("# el régimen es BW/memoria. Validar en HW objetivo con contadores (perf/VTune/pcm) antes de concluir.\n");
    return 0;
}
