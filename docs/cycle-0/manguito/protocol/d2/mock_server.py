#!/usr/bin/env python3
"""mock_server.py — servidor OpenAI-compatible SIMULADO para probar el mecanismo de d2_eval.py.

NO es un modelo: no hay inferencia ni calidad medida. Sirve para validar contabilidad de
presupuesto, politicas, streaming, logprobs, JSONL y resumen sin GPU/modelo.
Comportamiento por item (determinista y SIN estado entre peticiones), segun temperatura
y la cabecera X-Manguito-Attempt (numero de intento; los servidores reales la ignoran):
  - temperatura == 0: correcto salvo hardA/hardB (siempre incorrectos).
  - temperatura > 0: hardA acierta desde el intento 1; hardB acierta desde el intento 2;
    el resto siempre acierta. NLL simulada: -0.08 si acierta, -1.8 si falla.
Uso: python mock_server.py --suite manguito_smoke_v1.json --port 18081
"""
import argparse, json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def answer_for(case, correct):
    gr, exp = case["grader"], case["expected"]
    if gr == "strict_int":
        return str(exp if correct else int(exp) + 1)
    if gr == "strict_json":
        if correct:
            return json.dumps(exp, ensure_ascii=False)
        bad = dict(exp)
        for k, v in bad.items():
            if isinstance(v, bool): bad[k] = not v
            elif isinstance(v, (int, float)) and not isinstance(v, bool): bad[k] = v + 1
            elif isinstance(v, str): bad[k] = v + "X"
            break
        return json.dumps(bad, ensure_ascii=False)
    return str(exp) if correct else "00:00"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", required=True)
    ap.add_argument("--port", type=int, default=18081)
    ap.add_argument("--hard-a", default="arith_04,json_03")
    ap.add_argument("--hard-b", default="json_04,exact_04")
    ap.add_argument("--delay-ms", type=float, default=8.0)
    args = ap.parse_args()
    suite = json.load(open(args.suite, encoding="utf-8"))
    cases = suite["cases"]
    hard_a, hard_b = set(args.hard_a.split(",")), set(args.hard_b.split(","))

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a): pass
        def _send(self, code, body, ctype="application/json"):
            data = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code); self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
        def do_GET(self):
            if self.path.rstrip("/") == "/health":
                self._send(200, '{"status":"ok","mock":true}')
            else:
                self._send(404, '{"error":"not found"}')
        def do_POST(self):
            if not self.path.rstrip("/").endswith("/chat/completions"):
                self._send(404, '{"error":"not found"}'); return
            n = int(self.headers.get("Content-Length", "0"))
            try:
                req = json.loads(self.rfile.read(n).decode("utf-8"))
            except Exception:
                self._send(400, '{"error":"bad json"}'); return
            prompt = next((m.get("content", "") for m in req.get("messages", []) if m.get("role") == "user"), "")
            case = next((c for c in cases if c["prompt"] == prompt or c["id"] in prompt), None)
            if case is None:
                ans, lp = "desconocido", -3.0
            else:
                temp = float(req.get("temperature", 0.0))
                att = int(self.headers.get("X-Manguito-Attempt", "0") or "0")
                cid = case["id"]
                if cid not in (hard_a | hard_b):
                    correct = True
                elif temp <= 0.0:
                    correct = False
                elif cid in hard_a:
                    correct = att >= 1
                else:  # hard_b
                    correct = att >= 2
                ans = answer_for(case, correct)
                lp = -0.08 if correct else -1.8
            pt = max(1, len(prompt) // 4)
            time.sleep(args.delay_ms / 1000.0)
            if not req.get("stream", False):
                body = {"choices": [{"message": {"role": "assistant", "content": ans}, "finish_reason": "stop",
                                     "logprobs": {"content": [{"token": ans, "logprob": lp, "top_logprobs": [{"token": ans, "logprob": lp}, {"token": "otro", "logprob": lp - 1.2}]}]}}],
                        "usage": {"prompt_tokens": pt, "completion_tokens": 1, "total_tokens": pt + 1}}
                self._send(200, json.dumps(body)); return
            chunks = [
                {"choices": [{"delta": {"role": "assistant", "content": ""}}]},
                {"choices": [{"delta": {"content": ans}, "finish_reason": "stop",
                              "logprobs": {"content": [{"token": ans, "logprob": lp, "top_logprobs": [{"token": ans, "logprob": lp}, {"token": "otro", "logprob": lp - 1.2}]}]}}]},
                {"choices": [], "usage": {"prompt_tokens": pt, "completion_tokens": 1, "total_tokens": pt + 1},
                 "timings": {"prompt_n": pt, "predicted_n": 1}},
            ]
            payload = "".join("data: " + json.dumps(c, ensure_ascii=False) + "\n\n" for c in chunks) + "data: [DONE]\n\n"
            data = payload.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), H)
    print(f"[mock] listening on http://127.0.0.1:{args.port}/v1 (suite={suite.get('suite_id')}, HARD_A={sorted(hard_a)}, HARD_B={sorted(hard_b)})", flush=True)
    srv.serve_forever()

if __name__ == "__main__":
    main()
