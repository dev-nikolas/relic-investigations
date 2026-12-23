#!/usr/bin/env python3
"""02_build_snapshot.py — compila el snapshot AISLADO y ejecuta pruebas seleccionadas.

Uso (WSL/Linux):  python3 02_build_snapshot.py <snapshot_dir> <build_dir> <logs_dir> [--build-only]
No toca el checkout original: todo objeto/binario/log queda bajo <build_dir>/<logs_dir>.
Flags replicados de tools/_build_release_normal.py (base -O3 -std=c11; AVX2 solo en *_avx2.c).
"""
import os, sys, subprocess, time, shutil
from concurrent.futures import ThreadPoolExecutor

BASE = ["-D_GNU_SOURCE", "-O3", "-std=c11", "-Wall", "-Wextra", "-Iinclude", "-Isrc",
        "-D_CRT_SECURE_NO_WARNINGS"]
AVX = ["-mavx2", "-mfma", "-mf16c"]
TESTS = [
    "tests/unit/ops/test_tl2_veclut.c",
    "tests/unit/ops/test_kernels.c",
    "tests/integration/test_q4_0_bench.c",
    "tests/integration/test_roofline_and_kv_invariance.c",
]

def run(cmd, cwd=None, timeout=None):
    return subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, timeout=timeout)

def main():
    snap = os.path.abspath(sys.argv[1])
    build = os.path.abspath(sys.argv[2])
    logs = os.path.abspath(sys.argv[3])
    build_only = "--build-only" in sys.argv
    os.makedirs(build, exist_ok=True)
    os.makedirs(logs, exist_ok=True)
    cc = os.environ.get("CC", "gcc")
    ver = run([cc, "--version"]).stdout.splitlines()[0]
    print(f"[build] cc={ver}")

    srcs = []
    for dp, _, fs in os.walk(os.path.join(snap, "src")):
        for f in fs:
            if f.endswith(".c") and f != "gguf_plan_bench.c":
                srcs.append(os.path.relpath(os.path.join(dp, f), snap).replace("\\", "/"))
    srcs.sort()
    cli = [s for s in srcs if s.startswith("src/cli/")]
    core = [s for s in srcs if not s.startswith("src/cli/") and not s.endswith("server_http_dll.c")]
    print(f"[build] core={len(core)} cli={len(cli)}")

    def compile_one(s):
        obj = os.path.join(build, s.replace("/", "_")[:-2] + ".o")
        flags = BASE + (AVX if s.endswith("_avx2.c") else [])
        r = run([cc] + flags + ["-c", s, "-o", obj], cwd=snap)
        return s, obj, r.returncode, r.stdout

    t0 = time.time()
    objs = {}
    failed = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for s, obj, rc, out in ex.map(compile_one, core + cli):
            if rc != 0:
                failed.append((s, out))
            else:
                objs[s] = obj
    if failed:
        for s, out in failed[:5]:
            print("[FAIL COMPILE]", s, "\n", out[:800])
        sys.exit(1)
    lib = os.path.join(build, "librelic_core.a")
    if os.path.exists(lib):
        os.remove(lib)
    r = run(["ar", "rcs", lib] + [objs[s] for s in core])
    if r.returncode != 0:
        print("[FAIL AR]", r.stdout); sys.exit(1)
    exe = os.path.join(build, "relic_cli")
    r = run([cc] + BASE + [objs[s] for s in cli] + [lib, "-o", exe, "-lm", "-lpthread"], cwd=snap)
    if r.returncode != 0:
        print("[FAIL LINK CLI]", r.stdout[:1200]); sys.exit(1)
    print(f"[build] ok in {time.time()-t0:.1f}s  lib={lib} cli={exe}")

    # DRAM BW standalone (fuente del snapshot; binario y logs fuera del snapshot)
    dram_bin = os.path.join(build, "bench_dram_read_bw")
    r = run([cc, "-O3", "-mavx2", "-mfma", os.path.join(snap, "scripts/bench_dram_read_bw.c"), "-o", dram_bin, "-lm", "-lpthread"], cwd=snap)
    if r.returncode != 0:
        print("[FAIL DRAM BUILD]", r.stdout[:800])
    else:
        print(f"[build] dram_bin={dram_bin}")
    if build_only:
        return

    for t in TESTS:
        name = os.path.basename(t)[:-2]
        binp = os.path.join(build, "test_" + name)
        r = run([cc] + BASE + [os.path.join(snap, t), lib, "-o", binp, "-lm", "-lpthread"], cwd=snap)
        log = os.path.join(logs, f"test_{name}.log")
        if r.returncode != 0:
            open(log, "w", encoding="utf-8").write("[BUILD FAIL]\n" + r.stdout)
            print(f"[TEST {name}] BUILD FAIL")
            continue
        try:
            t1 = time.time()
            r2 = run([binp], cwd=snap, timeout=240)
            dt = time.time() - t1
            open(log, "w", encoding="utf-8").write(r2.stdout)
            print(f"[TEST {name}] rc={r2.returncode} wall={dt:.1f}s log={log}")
            if r2.returncode != 0:
                print(r2.stdout[-600:])
        except subprocess.TimeoutExpired as e:
            open(log, "w", encoding="utf-8").write("[TIMEOUT 240s]\n" + (e.stdout or ""))
            print(f"[TEST {name}] TIMEOUT")

if __name__ == "__main__":
    main()
