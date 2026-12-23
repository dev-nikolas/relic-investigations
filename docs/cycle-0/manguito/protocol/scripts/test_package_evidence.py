#!/usr/bin/env python3
"""test_package_evidence.py — autotest del empaquetador 03_package_evidence.py.

Verifica en un directorio temporal (no toca `dist/` ni `raw/`):
  1. empaquetado de `raw/` + verificacion posterior;
  2. determinismo (mismos bytes/meta => mismo sha256 del .tar.gz);
  3. rechazo de tar manipulado / sidecar manipulado / miembro extra;
  4. rechazo de secretos en texto (sin imprimir el valor), nombres y extensiones prohibidas;
  5. limite de tamano, exclusiones, symlinks, directorio vacio y --root-name invalido.

Uso: python protocol/scripts/test_package_evidence.py [--out raw/package_selftest/selftest_report.json]
Salida: 0 si todas las pruebas pasan; 1 en caso contrario. No usa red.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import gzip
import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parent.parent
SCRIPT = HERE / "03_package_evidence.py"
PY = sys.executable
IS_WINDOWS = os.name == "nt"


def run(args, timeout=120):
    r = subprocess.run([PY, str(SCRIPT)] + [str(a) for a in args],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       text=True, encoding="utf-8", errors="replace", timeout=timeout)
    return r.returncode, r.stdout, r.stderr


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_bytes(p: Path, data: bytes):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


def make_tar_gz(path: Path, members: dict[str, bytes], mtime: int = 0):
    """Crea un tar.gz minimo con miembros nombre->bytes (para pruebas de verificacion)."""
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=mtime) as gz:
            with tarfile.open(fileobj=gz, mode="w") as tf:
                for name, data in members.items():
                    ti = tarfile.TarInfo(name=name)
                    ti.size = len(data)
                    ti.mtime = 0
                    ti.mode = 0o644
                    tf.addfile(ti, io.BytesIO(data))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Autotest de 03_package_evidence.py")
    ap.add_argument("--out", default=str(WS / "raw" / "package_selftest" / "selftest_report.json"))
    ap.add_argument("--keep", action="store_true", help="no borrar el directorio temporal")
    args = ap.parse_args(argv)

    if not SCRIPT.is_file():
        print(f"[FAIL] no existe {SCRIPT}", file=sys.stderr)
        return 1
    tmp = Path(tempfile.mkdtemp(prefix="manguito_pkg_selftest_"))
    tests = []

    def record(name, ok, detail, skipped=False):
        tests.append({"name": name, "ok": bool(ok), "detail": detail, **({"skipped": True} if skipped else {})})
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
        return ok

    try:
        # ---------- T1/T2: empaquetar raw/, verificar, determinismo ----------
        raw = WS / "raw"
        out_a, out_b = tmp / "a", tmp / "b"
        meta = ["--meta", "selftest=1", "--created-utc", "2026-12-23T00:00:00Z"]
        rc1, so1, se1 = run([raw, "--out-dir", out_a, "--name", "raw_selftest"] + meta)
        tar_a = out_a / "raw_selftest.tar.gz"
        ok = rc1 == 0 and tar_a.is_file()
        record("empaquetar_raw", ok, f"rc={rc1} bytes={tar_a.stat().st_size if tar_a.is_file() else 0}")

        rc2, so2, se2 = run(["--verify", tar_a])
        record("verificar_raw", rc2 == 0 and "[OK]" in so2, f"rc={rc2} out={so2.strip().splitlines()[:1]}")

        for suffix in (".sha256", ".manifest.json"):
            p = Path(str(tar_a) + suffix)
            record(f"sidecar_{suffix}", p.is_file() and p.stat().st_size > 0, f"{p.name} bytes={p.stat().st_size if p.is_file() else 0}")

        rc1b, _, _ = run([raw, "--out-dir", out_b, "--name", "raw_selftest"] + meta)
        tar_b = out_b / "raw_selftest.tar.gz"
        h_a = sha256_file(tar_a) if tar_a.is_file() else ""
        h_b = sha256_file(tar_b) if tar_b.is_file() else ""
        record("determinismo_mismo_sha256", rc1b == 0 and h_a == h_b and bool(h_a), f"sha256={h_a}")

        # Contenido del tar: mtime=0, uid/gid=0, sin rutas absolutas/'..', manifiesto interno presente
        names, bad_meta, manifest_inner = [], [], None
        expected_files = 0
        for dp, dns, fns in os.walk(raw):
            dns[:] = [d for d in dns if d not in {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ipynb_checkpoints"} and not d.startswith(".")]
            for fn in fns:
                if fn.startswith(".") or fn.endswith((".pyc", ".pyo")):
                    continue
                expected_files += 1
        with tarfile.open(tar_a, "r:gz") as tf:
            for m in tf.getmembers():
                names.append(m.name)
                if not m.isfile() or m.mtime != 0 or m.uid != 0 or m.gid != 0:
                    bad_meta.append(m.name)
                if m.name.startswith("/") or ".." in m.name.split("/"):
                    bad_meta.append(m.name)
                if m.name.endswith("/PACKAGE_MANIFEST.json"):
                    manifest_inner = json.loads(tf.extractfile(m).read().decode("utf-8"))
        data_names = [n for n in names if not n.endswith("/PACKAGE_MANIFEST.json")]
        ok = (not bad_meta and manifest_inner is not None and len(data_names) == expected_files
              and len(names) == expected_files + 1 and data_names == sorted(data_names)
              and names[-1].endswith("/PACKAGE_MANIFEST.json")
              and manifest_inner.get("totals", {}).get("files") == expected_files)
        record("contenido_tar_ordenado_y_normalizado", ok,
               f"miembros={len(names)} datos={len(data_names)} esperados={expected_files} bad_meta={bad_meta[:3]} manifiesto_al_final={names[-1].endswith('/PACKAGE_MANIFEST.json')}")

        # ---------- T3: manipulaciones ----------
        tdir = tmp / "tamper"
        tdir.mkdir(parents=True, exist_ok=True)
        for suffix in ("", ".sha256", ".manifest.json"):
            shutil.copyfile(str(tar_a) + suffix, tdir / ("t.tar.gz" + suffix))
        t_tar = tdir / "t.tar.gz"
        blob = bytearray(t_tar.read_bytes())
        mid = len(blob) // 2
        blob[mid] ^= 0xFF
        t_tar.write_bytes(bytes(blob))
        rc, so, se = run(["--verify", t_tar])
        record("rechaza_tar_bytes_alterados", rc == 1 and ("no coincide" in se or "invalido" in se.lower()),
               f"rc={rc} err={se.strip().splitlines()[:1]}")

        # sidecar .sha256 manipulado
        t2 = tmp / "tamper2"
        t2.mkdir(parents=True, exist_ok=True)
        for suffix in ("", ".sha256", ".manifest.json"):
            shutil.copyfile(str(tar_a) + suffix, t2 / ("t.tar.gz" + suffix))
        (t2 / "t.tar.gz.sha256").write_text("0" * 64 + "  t.tar.gz\n", encoding="utf-8")
        rc, so, se = run(["--verify", t2 / "t.tar.gz"])
        record("rechaza_sidecar_sha256_alterado", rc == 1 and "no coincide" in se, f"rc={rc} err={se.strip().splitlines()[:1]}")

        # miembro extra no declarado + ruta traversal: se construye un tar con manifiesto interno valido
        # pero con un archivo extra y otro con '..'; verify debe rechazarlo.
        inner = {
            "manguito_evidence/ok.txt": b"ok\n",
            "manguito_evidence/extra.txt": b"no declarado\n",
            "manguito_evidence/../evil.txt": b"x\n",
        }
        mf = {"schema": "manguito-evidence-manifest-v1", "root_name": "manguito_evidence",
              "totals": {"files": 1, "bytes": 3},
              "files": [{"path": "ok.txt", "bytes": 3, "sha256": hashlib.sha256(b"ok\n").hexdigest()}]}
        inner["manguito_evidence/PACKAGE_MANIFEST.json"] = json.dumps(mf).encode("utf-8")
        e3 = tmp / "tamper3"
        e3.mkdir(parents=True, exist_ok=True)
        make_tar_gz(e3 / "e.tar.gz", inner)
        h = sha256_file(e3 / "e.tar.gz")
        (e3 / "e.tar.gz.sha256").write_text(f"{h}  e.tar.gz\n", encoding="utf-8")
        side = dict(mf, archive={"file": "e.tar.gz", "sha256": h})
        (e3 / "e.tar.gz.manifest.json").write_text(json.dumps(side), encoding="utf-8")
        rc, so, se = run(["--verify", e3 / "e.tar.gz"])
        ok = rc == 1 and ("no declarado" in se) and ("insegura" in se)
        record("rechaza_miembro_extra_y_traversal", ok, f"rc={rc} err={se.strip().splitlines()[:2]}")

        # ---------- T4: secretos (sin imprimir el valor) ----------
        sec = tmp / "sec"
        sec.mkdir(parents=True, exist_ok=True)
        fake_tok = "ghp_" + "A" * 36
        write_bytes(sec / "leak.txt", ("token = " + fake_tok + "\n").encode("utf-8"))
        rc, so, se = run([sec, "--out-dir", tmp / "sec_out", "--name", "sec"])
        leaked = (fake_tok in so) or (fake_tok in se)
        record("rechaza_secreto_sin_mostrarlo", rc == 2 and "github_token" in se and not leaked and not (tmp / "sec_out" / "sec.tar.gz").exists(),
               f"rc={rc} err={se.strip()} valor_impreso={leaked}")
        write_bytes(sec / "leak.txt", b"-----BEGIN " + b"RSA PRIVATE KEY-----\nabc\n")
        rc, so, se = run([sec, "--out-dir", tmp / "sec_out", "--name", "sec"])
        record("rechaza_bloque_clave_privada", rc == 2 and "private_key_block" in se, f"rc={rc} err={se.strip()}")
        (sec / "leak.txt").unlink()
        write_bytes(sec / "id_rsa", b"x")
        rc, so, se = run([sec, "--out-dir", tmp / "sec_out", "--name", "sec"])
        record("rechaza_nombre_sensible", rc == 2 and "nombre sensible" in se, f"rc={rc} err={se.strip()}")
        (sec / "id_rsa").unlink()

        # ---------- T5: extensiones de pesos prohibidas ----------
        write_bytes(sec / "weights.gguf", b"GGUF")
        rc, so, se = run([sec, "--out-dir", tmp / "sec_out", "--name", "sec"])
        record("rechaza_pesos_gguf", rc == 2 and "extension prohibida" in se, f"rc={rc} err={se.strip()}")
        (sec / "weights.gguf").unlink()
        write_bytes(sec / "model.relic", b"RELIC")
        rc, so, se = run([sec, "--out-dir", tmp / "sec_out", "--name", "sec"])
        record("rechaza_pesos_relic", rc == 2 and "extension prohibida" in se, f"rc={rc} err={se.strip()}")
        (sec / "model.relic").unlink()

        # ---------- T6: limite de tamano ----------
        big = tmp / "big"
        write_bytes(big / "grande.dat", b"x" * (2 * 1024 * 1024))
        rc, so, se = run([big, "--out-dir", tmp / "big_out", "--name", "big", "--max-file-mb", "0.5"])
        record("rechaza_archivo_sobre_limite", rc == 1 and "demasiado grande" in se and not (tmp / "big_out" / "big.tar.gz").exists(),
               f"rc={rc} err={se.strip()[:160]}")

        # ---------- T7: exclusiones ----------
        fix = tmp / "fix"
        write_bytes(fix / "ok.txt", b"contenido ok\n")
        write_bytes(fix / "sub" / "skip.log", b"ruido\n")
        rc, so, se = run([fix, "--out-dir", tmp / "fix_out", "--name", "fix", "--exclude", "*.log"])
        side = None
        if rc == 0:
            side = json.loads((tmp / "fix_out" / "fix.tar.gz.manifest.json").read_text(encoding="utf-8"))
        paths = [e["path"] for e in (side or {}).get("files", [])]
        rc_v, so_v, _ = run(["--verify", tmp / "fix_out" / "fix.tar.gz"]) if rc == 0 else (None, "", "")
        record("exclusion_glob_y_verificacion", rc == 0 and paths == ["ok.txt"] and rc_v == 0,
               f"rc={rc} paths={paths} verify_rc={rc_v}")

        # ---------- T8: symlinks ----------
        sym_ok = None
        link_dir = tmp / "sym"
        link_dir.mkdir(parents=True, exist_ok=True)
        write_bytes(link_dir / "real.txt", b"real\n")
        try:
            os.symlink(link_dir / "real.txt", link_dir / "link.txt")
        except (OSError, NotImplementedError) as e:
            sym_ok = None
            record("symlink", True, f"omitido en este SO: no se pudieron crear symlinks sin privilegios ({type(e).__name__}); probar en WSL/Linux", skipped=True)
        if sym_ok is None and os.path.lexists(link_dir / "link.txt") and (link_dir / "link.txt").is_symlink():
            rc, so, se = run([link_dir, "--out-dir", tmp / "sym_out", "--name", "s1"])
            ok_reject = rc == 2 and "symlink" in se
            rc2, so2, se2 = run([link_dir, "--out-dir", tmp / "sym_out", "--name", "s2", "--skip-symlinks"])
            ok_skip = rc2 == 0
            side = json.loads((tmp / "sym_out" / "s2.tar.gz.manifest.json").read_text(encoding="utf-8")) if rc2 == 0 else {}
            ok_skip = ok_skip and [e["path"] for e in side.get("files", [])] == ["real.txt"]
            record("symlink_rechazado_y_omitible", ok_reject and ok_skip, f"reject_rc={rc} skip_rc={rc2}")

        # ---------- T9: directorio vacio y root-name invalido ----------
        empty = tmp / "empty"
        empty.mkdir(parents=True, exist_ok=True)
        rc, so, se = run([empty, "--out-dir", tmp / "e_out", "--name", "e"])
        record("rechaza_directorio_vacio", rc == 1 and "no hay archivos" in se, f"rc={rc} err={se.strip()}")
        rc, so, se = run([fix, "--out-dir", tmp / "bad_out", "--name", "b", "--root-name", "../malo"])
        rc2, so2, se2 = run([fix, "--out-dir", tmp / "bad_out", "--name", "../malo"])
        record("rechaza_root_y_name_invalidos", rc == 2 and rc2 == 2, f"root_rc={rc} name_rc={rc2}")

        # ---------- T10: entradas multiples, --base-dir y rechazo de rutas fuera de la base ----------
        elsewhere = tmp / "otro"
        write_bytes(elsewhere / "x.txt", b"x\n")
        rc, so, se = run([fix / "ok.txt", elsewhere / "x.txt", "--out-dir", tmp / "mix_out", "--name", "mix_bad", "--base-dir", fix])
        ok = rc == 1 and "fuera de --base-dir" in se
        rc_b, so_b, se_b = run([fix / "ok.txt", elsewhere / "x.txt", "--out-dir", tmp / "mix_out", "--name", "mix2", "--base-dir", tmp, "--exclude", "*.log", "--skip-symlinks", "--created-utc", "2026-12-23T00:00:00Z"])
        side = json.loads((tmp / "mix_out" / "mix2.tar.gz.manifest.json").read_text(encoding="utf-8")) if rc_b == 0 else {}
        paths_b = sorted(e["path"] for e in side.get("files", []))
        rc_v, so_v, _ = run(["--verify", tmp / "mix_out" / "mix2.tar.gz"]) if rc_b == 0 else (None, "", "")
        ok = ok and rc_b == 0 and paths_b == ["fix/ok.txt", "otro/x.txt"] and rc_v == 0
        record("entradas_multiples_y_base_dir", ok,
               f"fuera_de_base_rc={rc} multi_rc={rc_b} verify_rc={rc_v} paths={paths_b}")
    finally:
        if not args.keep:
            shutil.rmtree(tmp, ignore_errors=True)
        else:
            print(f"[info] temporal conservado en {tmp}")

    all_ok = all(t["ok"] for t in tests)
    report = {
        "schema": "manguito-packager-selftest-v1",
        "created_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "script": "protocol/scripts/03_package_evidence.py",
        "script_sha256": sha256_file(SCRIPT),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "all_ok": all_ok,
        "passed": sum(1 for t in tests if t["ok"]),
        "total": len(tests),
        "tests": tests,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"[{'OK' if all_ok else 'FAIL'}] {report['passed']}/{report['total']} pruebas; reporte={out}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
