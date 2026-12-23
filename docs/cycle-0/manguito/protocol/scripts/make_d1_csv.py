#!/usr/bin/env python3
"""make_d1_csv.py — normaliza los crudos D1 del piloto (host local) a CSV canonico.

Uso: python make_d1_csv.py <workspace>   -> escribe raw/pilot/d1_canonical.csv
El CSV canonico es el contrato de datos D1 descrito en el protocolo.
Cada fila = una estadistica (stat) de una metrica bajo una configuracion.
Los crudos originales NO se alteran.
"""
import csv, json, os, re, sys

HOST = "i7-6500U_2c4t_win10_wsl2_vm"
TARGET = "false"
RUN = "pilot_20261223T2040Z"
COLS = ["run_id", "engine", "engine_version", "model", "quant", "host_tag", "target_hw",
        "workload", "phase", "shape", "threads", "metric", "unit", "stat", "value", "n",
        "source_file", "validity", "notes"]

def main():
    ws = os.path.abspath(sys.argv[1])
    raw = os.path.join(ws, "raw")
    rows = []
    def add(**kw):
        r = {c: "" for c in COLS}
        r.update({"run_id": RUN, "host_tag": HOST, "target_hw": TARGET})
        r.update({k: str(v) for k, v in kw.items()})
        rows.append(r)

    # 1) llama.cpp llama-bench JSON (UTF-8 sin BOM)
    p = os.path.join(raw, "d1_llamabench_qwen15_q4km_pp512_tg64_t2_t4.json")
    if os.path.exists(p):
        for x in json.load(open(p, encoding="utf-8")):
            phase = "pp" if x.get("n_gen", 0) == 0 else "tg"
            shape = f"pp{x['n_prompt']}" if phase == "pp" else f"tg{x['n_gen']}"
            common = dict(engine="llama.cpp", engine_version=f"{x['build_commit']}/build{x['build_number']}",
                          model="Qwen2.5-Coder-1.5B-Instruct", quant="Q4_K_M", workload="llama-bench",
                          phase=phase, shape=shape, threads=x["n_threads"], metric="tok/s", unit="tok/s",
                          source_file=os.path.basename(p), validity="exploratorio_host_ruidoso",
                          notes="host no objetivo; 31GB RAM; VM; alta varianza")
            add(stat="mean", value=round(x["avg_ts"], 4), n=len(x.get("samples_ts", [])), **common)
            add(stat="stddev", value=round(x["stddev_ts"], 4), n=len(x.get("samples_ts", [])), **common)
            for i, v in enumerate(x.get("samples_ts", []), 1):
                add(stat=f"sample_{i}", value=round(v, 4), n=1, **common)

    # 2) RELIC test_tl2_veclut log (1T valido en host 4 vCPU; 6T sobresuscribe -> invalido)
    p = os.path.join(raw, "pilot", "test_test_tl2_veclut.log")
    if os.path.exists(p):
        shape = None
        for line in open(p, encoding="utf-8"):
            m = re.search(r"BENCHMARK \((\d+) x (\d+)", line)
            if m:
                shape = f"{m.group(1)}x{m.group(2)}"
                rows_n, cols_n = int(m.group(1)), int(m.group(2))
                row_stride = ((cols_n + 2) // 3 * 5 + 7) // 8
                w_bytes = rows_n * row_stride
                continue
            m = re.search(r"B=\s*(\d+) \| 1T:\s*([\d.]+) ms \(\s*([\d.]+) GOPS\) \| 6T:\s*([\d.]+) ms \(\s*([\d.]+) GOPS\)", line)
            if m and shape:
                B = int(m.group(1))
                for thr, ms, gops, valid in ((1, float(m.group(2)), float(m.group(3)), "pilot_microbench_sintetico_no_e2e"),
                                             (6, float(m.group(4)), float(m.group(5)), "INVALIDO_host_4vCPU_6hilos_sobresuscribe")):
                    common = dict(engine="RELIC_TL2_VecLUT", engine_version="3f3440e", model="synthetic_TL2",
                                  quant="TL2", workload="matvec_batch", phase=f"B{B}", shape=shape, threads=thr,
                                  source_file="pilot/test_test_tl2_veclut.log", validity=valid,
                                  notes="prueba unitaria RELIC; no es decode end-to-end; GOPS=2*rows*cols*B/t")
                    add(metric="latency", unit="ms", stat="mean", value=ms, n=10 if B <= 4 else 4, **common)
                    add(metric="throughput", unit="GOPS", stat="reported", value=gops, n=10 if B <= 4 else 4, **common)
                    c2 = dict(common)
                    c2["notes"] = f"bytes W={w_bytes} (TL2 5 bits/3 pesos) / tiempo; cota logica, no contador DRAM"
                    add(metric="effective_weight_GBps_if_W_once", unit="GB/s", stat="derived",
                        value=round(w_bytes / (ms / 1000.0) / 1e9, 4), n=10 if B <= 4 else 4, **c2)

    # 3) RELIC bench_dram_read_bw 512 MiB (1T, 2T)
    for thr, fn in ((1, "d1_dram_512_t1.json"), (2, "d1_dram_512_t2.json")):
        p = os.path.join(raw, "pilot", fn) if os.path.exists(os.path.join(raw, "pilot", fn)) else os.path.join(raw, fn)
        if os.path.exists(p):
            x = json.loads(open(p, encoding="utf-8-sig").read().strip())
            common = dict(engine="RELIC_bench_dram_read_bw", engine_version="3f3440e", model="synthetic_512MiB",
                          quant="none", workload="sequential_read", phase="stream", shape="512MiB",
                          threads=x.get("threads", thr), metric="read_bandwidth", unit="GB/s",
                          source_file=fn, validity="pilot_host_ruidoso", notes="AVX2 sum; p05/p50/p95/pico")
            for stat in ("p50", "p05", "p95", "peak"):
                add(stat=stat, value=x.get(f"read_bw_gbps_{stat}"), n=x.get("iters", 11), **common)

    # 4) microbench_d1 propio (curva working-set + FMA)
    p = os.path.join(raw, "d1_microbench_d1_host.jsonl")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            x = json.loads(line)
            if x["kind"] == "stream_read":
                common = dict(engine="manguito_microbench_d1", engine_version="v1_20261223", model="synthetic",
                              quant="none", workload="stream_read_avx2", phase="working_set_sweep",
                              shape=f"{x['bytes']}B", threads=1, metric="read_bandwidth", unit="GB/s",
                              source_file="d1_microbench_d1_host.jsonl", validity="pilot_host_ruidoso",
                              notes=f"buffer={x['bytes']}B; bytes_barrido={x['bytes_per_rep']}")
                for stat in ("p50", "p05", "p95"):
                    add(stat=stat, value=x[f"gbps_{stat}"], n=x["reps"], **common)
            elif x["kind"] == "fma_peak":
                common = dict(engine="manguito_microbench_d1", engine_version="v1_20261223", model="synthetic",
                              quant="none", workload="fma_peak_avx2", phase="compute_peak", shape="regs",
                              threads=1, metric="compute_peak", unit="GFLOP/s",
                              source_file="d1_microbench_d1_host.jsonl", validity="pilot_host_ruidoso",
                              notes="8 acumuladores AVX2 FMA, 1 hilo")
                add(stat="p50", value=x["gflops_p50"], n=x["reps"], **common)
                add(stat="max", value=x["gflops_max"], n=x["reps"], **common)

    out = os.path.join(raw, "pilot", "d1_canonical.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"[make_d1_csv] {len(rows)} filas -> {out}")

if __name__ == "__main__":
    main()
