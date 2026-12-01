"""Compile and execute all 60 Java, C++, and C solutions in coding_60.json against all 360 tests."""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODING_JSON = ROOT / "seed_data" / "coding_60.json"


def norm(txt: str) -> str:
    return "\n".join(ln.rstrip() for ln in (txt or "").strip().splitlines()).strip()


def run_all() -> None:
    probs = json.loads(CODING_JSON.read_text(encoding="utf-8"))
    assert len(probs) == 60
    failures: list[str] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        for idx, p in enumerate(probs, start=1):
            title = p["statement"].splitlines()[0].replace("###", "").strip()
            sols = p["solution_code"]
            tests = p["tests"]

            # 1. Java 25
            jdir = tmp / f"j_{idx}"
            jdir.mkdir()
            (jdir / "Solution.java").write_text(sols["java"], encoding="utf-8")
            cj = subprocess.run(["javac", "Solution.java"], cwd=jdir, capture_output=True, text=True)
            if cj.returncode != 0:
                failures.append(f"[{idx} {title}] JAVA COMPILE ERR:\n{cj.stderr}")
            else:
                for t in tests:
                    rj = subprocess.run(["java", "Solution"], cwd=jdir, input=t["input"], capture_output=True, text=True, timeout=5)
                    if norm(rj.stdout) != norm(t["expected_output"]):
                        failures.append(f"[{idx} {title}] JAVA TEST #{t['test_order']}: expected {t['expected_output']!r} got {rj.stdout!r} err={rj.stderr!r}")

            # 2. C++
            cpp_src = tmp / f"p_{idx}.cpp"
            cpp_exe = tmp / f"p_{idx}_cpp.exe"
            cpp_src.write_text(sols["cpp"], encoding="utf-8")
            ccpp = subprocess.run(["g++", "-std=c++14", "-O2", str(cpp_src), "-o", str(cpp_exe)], capture_output=True, text=True)
            if ccpp.returncode != 0:
                failures.append(f"[{idx} {title}] CPP COMPILE ERR:\n{ccpp.stderr}")
            else:
                for t in tests:
                    rc = subprocess.run([str(cpp_exe)], input=t["input"], capture_output=True, text=True, timeout=5)
                    if norm(rc.stdout) != norm(t["expected_output"]):
                        failures.append(f"[{idx} {title}] CPP TEST #{t['test_order']}: expected {t['expected_output']!r} got {rc.stdout!r}")

            # 3. C
            c_src = tmp / f"p_{idx}.c"
            c_exe = tmp / f"p_{idx}_c.exe"
            c_src.write_text(sols["c"], encoding="utf-8")
            cc = subprocess.run(["gcc", "-std=c11", "-O2", str(c_src), "-o", str(c_exe)], capture_output=True, text=True)
            if cc.returncode != 0:
                failures.append(f"[{idx} {title}] C COMPILE ERR:\n{cc.stderr}")
            else:
                for t in tests:
                    rc = subprocess.run([str(c_exe)], input=t["input"], capture_output=True, text=True, timeout=5)
                    if norm(rc.stdout) != norm(t["expected_output"]):
                        failures.append(f"[{idx} {title}] C TEST #{t['test_order']}: expected {t['expected_output']!r} got {rc.stdout!r}")

    if failures:
        print(f"FAILURES ({len(failures)}):")
        for f in failures[:20]:
            print(f)
        raise SystemExit(1)

    print("ALL 60 PROBLEMS x 3 COMPILED LANGUAGES (Java 25, C++, C) x 6 TESTS = 1080 EXECUTIONS PASSED!")


if __name__ == "__main__":
    run_all()
