#!/usr/bin/env python3
"""run_mock_smoke.py — regenera la validacion de mecanismo del arnes D2 contra el mock.

ADVERTENCIA: no hay modelo ni inferencia real. Las respuestas y latencias las inventa
mock_server.py; este smoke solo demuestra que d2_eval.py + summarize.py contabilizan
politicas, presupuesto, intentos, verificador, abstencion y FP.

Uso: python protocol/scripts/run_mock_smoke.py
Salida: raw/simulated/d2_smoke_<policy>_k<K>_s1.jsonl, summary_simulated.{json,md}
"""
import json, os, subprocess, sys, time, urllib.request

WS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PY = sys.executable
D2 = os.path.join(WS, "protocol", "d2")
OUT = os.path.join(WS, "raw", "simulated")
PORT = 18081
POLICIES = [("greedy", 1), ("fixed_budget", 1), ("best_of_k", 2), ("adaptive", 2), ("adaptive", 3)]

def wait_health(timeout=15.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=1) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.2)
    return False

def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.startswith("d2_smoke_") and f.endswith(".jsonl"):
            os.unlink(os.path.join(OUT, f))
    suite = os.path.join(D2, "manguito_smoke_v1.json")
    srv = subprocess.Popen([PY, os.path.join(D2, "mock_server.py"), "--suite", suite, "--port", str(PORT)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not wait_health():
            sys.exit("[ABORT] mock_server no respondio /health")
        outs = []
        for policy, k in POLICIES:
            out = os.path.join(OUT, f"d2_smoke_{policy}_k{k}_s1.jsonl")
            cmd = [PY, os.path.join(D2, "d2_eval.py"), "--base-url", f"http://127.0.0.1:{PORT}/v1",
                   "--model", "mock-simulado", "--suite", suite, "--policy", policy, "--k", str(k),
                   "--seeds", "1,2,3,4,5", "--max-total-tokens", "72", "--time-limit-s", "30",
                   "--out", out, "--run-id", f"smoke_{policy}_k{k}"]
            r = subprocess.run(cmd, capture_output=True, text=True)
            print(r.stderr.strip())
            if r.returncode != 0:
                sys.exit(f"[ABORT] d2_eval fallo para {policy}: {r.stdout}\n{r.stderr}")
            outs.append(out)
        meta = {"note": "SIMULADO: salida de mock_server.py, no de un modelo. Solo valida el mecanismo del arnes.",
                "suite": os.path.relpath(suite, WS).replace(os.sep, "/"),
                "mock_server_sha256": None}
        r = subprocess.run([PY, os.path.join(WS, "protocol", "scripts", "summarize.py"), "d2", *outs,
                            "--out-json", os.path.join(OUT, "summary_simulated.json"),
                            "--out-md", os.path.join(OUT, "summary_simulated.md")], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"[ABORT] summarize fallo: {r.stderr}")
        print(r.stdout)
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except Exception:
            srv.kill()

if __name__ == "__main__":
    main()
