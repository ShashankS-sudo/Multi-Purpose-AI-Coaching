"""Isolated Code Execution Sandbox Service (OnlineCompiler.io + Local Fallback)."""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any
import requests

from config.loader import get_settings, resolve_secret
from services.db import get_db_connection


def _normalize_output(text: str, rule: str = "exact_match") -> str:
    if rule == "token_match":
        return " ".join(text.strip().split())
    lines = [ln.rstrip() for ln in text.strip().splitlines()]
    return "\n".join(lines).strip()


def _execute_local(
    lang_key: str,
    code: str,
    stdin_input: str = "",
    time_limit_s: int = 5,
) -> dict[str, Any]:
    """Fallback local subprocess runner when ONLINECOMPILER_API_KEY is unset."""
    with tempfile.TemporaryDirectory(prefix="vidhwan_sb_") as tmpdir:
        work = Path(tmpdir)
        try:
            if lang_key == "python":
                src = work / "main.py"
                src.write_text(code, encoding="utf-8")
                cmd = [sys.executable, str(src)]
            elif lang_key == "cpp":
                compiler = shutil.which("g++")
                if not compiler:
                    return {
                        "compiler": "local-g++",
                        "status": "Runtime / Compilation Error",
                        "exit_code": 1,
                        "stdout": "",
                        "stderr": "g++ not installed locally.",
                        "runtime_ms": 0,
                        "memory_kb": 0,
                    }
                src = work / "main.cpp"
                exe = work / "main_bin"
                src.write_text(code, encoding="utf-8")
                comp = subprocess.run(
                    [compiler, "-O2", "-std=c++20", str(src), "-o", str(exe)],
                    capture_output=True,
                    text=True,
                    timeout=max(5, time_limit_s),
                )
                if comp.returncode != 0:
                    return {
                        "compiler": "local-g++",
                        "status": "Runtime / Compilation Error",
                        "exit_code": comp.returncode,
                        "stdout": comp.stdout,
                        "stderr": comp.stderr.strip(),
                        "runtime_ms": 0,
                        "memory_kb": 0,
                    }
                cmd = [str(exe)]
            elif lang_key == "c":
                compiler = shutil.which("gcc") or shutil.which("g++")
                if not compiler:
                    return {
                        "compiler": "local-gcc",
                        "status": "Runtime / Compilation Error",
                        "exit_code": 1,
                        "stdout": "",
                        "stderr": "gcc not installed locally.",
                        "runtime_ms": 0,
                        "memory_kb": 0,
                    }
                src = work / "main.c"
                exe = work / "main_c_bin"
                src.write_text(code, encoding="utf-8")
                comp = subprocess.run(
                    [compiler, "-O2", str(src), "-o", str(exe)],
                    capture_output=True,
                    text=True,
                    timeout=max(5, time_limit_s),
                )
                if comp.returncode != 0:
                    return {
                        "compiler": "local-gcc",
                        "status": "Runtime / Compilation Error",
                        "exit_code": comp.returncode,
                        "stdout": comp.stdout,
                        "stderr": comp.stderr.strip(),
                        "runtime_ms": 0,
                        "memory_kb": 0,
                    }
                cmd = [str(exe)]
            elif lang_key == "java":
                javac = shutil.which("javac")
                java_bin = shutil.which("java")
                if not javac or not java_bin:
                    return {
                        "compiler": "local-java",
                        "status": "Runtime / Compilation Error",
                        "exit_code": 1,
                        "stdout": "",
                        "stderr": "JDK (javac/java) not installed locally.",
                        "runtime_ms": 0,
                        "memory_kb": 0,
                    }
                match = re.search(r"public\s+class\s+(\w+)", code)
                cls_name = match.group(1) if match else "Solution"
                src = work / f"{cls_name}.java"
                src.write_text(code, encoding="utf-8")
                comp = subprocess.run(
                    [javac, str(src)],
                    cwd=str(work),
                    capture_output=True,
                    text=True,
                    timeout=max(8, time_limit_s + 5),
                )
                if comp.returncode != 0:
                    return {
                        "compiler": "local-java",
                        "status": "Runtime / Compilation Error",
                        "exit_code": comp.returncode,
                        "stdout": comp.stdout,
                        "stderr": comp.stderr.strip(),
                        "runtime_ms": 0,
                        "memory_kb": 0,
                    }
                cmd = [java_bin, "-cp", str(work), cls_name]
            else:
                raise ValueError(f"Unsupported local language '{lang_key}'")

            t0 = time.perf_counter()
            run = subprocess.run(
                cmd,
                input=stdin_input,
                cwd=str(work),
                capture_output=True,
                text=True,
                timeout=max(1, time_limit_s),
            )
            elapsed_ms = int(round((time.perf_counter() - t0) * 1000))
            return {
                "compiler": f"local-{lang_key}",
                "status": "Executed" if run.returncode == 0 else "Runtime Error",
                "exit_code": run.returncode,
                "stdout": run.stdout or "",
                "stderr": (run.stderr or "").strip(),
                "runtime_ms": elapsed_ms,
                "memory_kb": 0,
            }
        except subprocess.TimeoutExpired:
            return {
                "compiler": f"local-{lang_key}",
                "status": "Time Limit Exceeded",
                "exit_code": 124,
                "stdout": "",
                "stderr": f"Execution timed out after {time_limit_s}s.",
                "runtime_ms": time_limit_s * 1000,
                "memory_kb": 0,
            }


def execute_code(
    language: str,
    code: str,
    stdin_input: str = "",
    time_limit_s: int | None = None,
) -> dict[str, Any]:
    """Execute code via OnlineCompiler.io, falling back cleanly to local isolated runner."""
    settings = get_settings()
    sb = settings.sandbox
    lang_key = language.lower().strip()
    if lang_key not in sb.compilers:
        raise ValueError(f"Unsupported language '{language}'. Configured: {list(sb.compilers)}")

    limit_s = time_limit_s or sb.default_time_limit_s
    api_key = resolve_secret(sb.api_key_env)
    if not api_key:
        return _execute_local(lang_key=lang_key, code=code, stdin_input=stdin_input, time_limit_s=limit_s)

    url = f"{sb.base_url.rstrip('/')}{sb.sync_endpoint}"
    payload = {
        "compiler": sb.compilers[lang_key],
        "code": code,
        "input": stdin_input,
        "time_limit": time_limit_s or sb.default_time_limit_s,
    }
    headers = {
        "Authorization": api_key,
        "Content-Type": "application/json",
    }

    resp = requests.post(url, json=payload, headers=headers, timeout=sb.request_timeout_s)
    resp.raise_for_status()
    data = resp.json()

    exit_code = data.get("exit_code")
    status_raw = str(data.get("status", "")).lower()
    err_text = (data.get("error") or "").strip()

    if exit_code == 124 or "timeout" in status_raw:
        norm_status = "Time Limit Exceeded"
    elif status_raw == "success" and exit_code == 0:
        norm_status = "Executed"
    elif "compil" in status_raw or (exit_code and err_text and not data.get("output")):
        norm_status = "Runtime / Compilation Error"
    else:
        norm_status = "Runtime Error"

    runtime_ms = int(round(float(data.get("time") or 0) * 1000))
    memory_kb = int(float(data.get("memory") or 0))

    return {
        "compiler": sb.compilers[lang_key],
        "status": norm_status,
        "exit_code": exit_code,
        "stdout": data.get("output") or "",
        "stderr": err_text,
        "runtime_ms": runtime_ms,
        "memory_kb": memory_kb,
    }


def evaluate_problem(
    problem_id: str,
    language: str,
    code: str,
    run_type: str = "sample",
    user_id: str | None = None,
    tenant_id: str | None = None,
) -> dict[str, Any]:
    """
    Run learner code against sample tests (run_type='sample') or sample+hidden tests
    (run_type='submit') stored in Neon DB. Never leaks hidden test inputs/outputs.
    """
    if run_type not in ("sample", "submit"):
        raise ValueError("run_type must be 'sample' or 'submit'")

    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT time_limit_ms, comparison_rule FROM coding_problems WHERE id = %s;",
            (problem_id,),
        )
        prob_row = cur.fetchone()
        if not prob_row:
            raise ValueError(f"Coding problem '{problem_id}' not found")

        time_limit_ms, comparison_rule = prob_row
        time_limit_s = max(1, min(30, (time_limit_ms or 1000) // 1000 + 2))

        if run_type == "sample":
            cur.execute(
                """
                SELECT id, kind, input, expected_output, test_order
                FROM coding_tests
                WHERE problem_id = %s AND kind = 'sample'
                ORDER BY test_order;
                """,
                (problem_id,),
            )
        else:
            cur.execute(
                """
                SELECT id, kind, input, expected_output, test_order
                FROM coding_tests
                WHERE problem_id = %s
                ORDER BY test_order;
                """,
                (problem_id,),
            )
        tests = cur.fetchall()

        results = []
        passed_count = 0
        max_runtime_ms = 0
        max_memory_kb = 0
        overall_status = "Accepted"

        for test_id, kind, test_input, expected_out, order in tests:
            exec_res = execute_code(language=language, code=code, stdin_input=test_input, time_limit_s=time_limit_s)
            max_runtime_ms = max(max_runtime_ms, exec_res["runtime_ms"])
            max_memory_kb = max(max_memory_kb, exec_res["memory_kb"])

            if exec_res["status"] != "Executed":
                case_status = exec_res["status"]
                passed = False
            else:
                got = _normalize_output(exec_res["stdout"], comparison_rule)
                exp = _normalize_output(expected_out, comparison_rule)
                passed = got == exp
                case_status = "Passed" if passed else "Wrong Answer"

            if passed:
                passed_count += 1
            elif overall_status == "Accepted":
                overall_status = case_status

            item: dict[str, Any] = {
                "test_id": str(test_id),
                "test_order": order,
                "kind": kind,
                "status": case_status,
                "passed": passed,
                "runtime_ms": exec_res["runtime_ms"],
                "memory_kb": exec_res["memory_kb"],
            }
            # Only expose details for sample tests; hidden test I/O stays backend-only
            if kind == "sample":
                item["input"] = test_input
                item["expected_output"] = expected_out
                item["actual_output"] = exec_res["stdout"].strip()
                if exec_res["stderr"]:
                    item["stderr"] = exec_res["stderr"]
            results.append(item)

        submission_id = None
        if user_id and tenant_id:
            submission_id = str(uuid.uuid4())
            cur.execute(
                """
                INSERT INTO code_submissions (
                    id, tenant_id, user_id, problem_id, language, code,
                    run_type, status, tests_passed, tests_total, runtime_ms, memory_kb
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                """,
                (
                    submission_id, tenant_id, user_id, problem_id, language, code,
                    run_type, overall_status, passed_count, len(tests), max_runtime_ms, max_memory_kb,
                ),
            )
            cur.executemany(
                """
                INSERT INTO submission_test_results (submission_id, tenant_id, test_id, status, runtime_ms, memory_kb)
                VALUES (%s, %s, %s, %s, %s, %s);
                """,
                [
                    (submission_id, tenant_id, r["test_id"], r["status"], r["runtime_ms"], r["memory_kb"])
                    for r in results
                ],
            )
            conn.commit()

    return {
        "submission_id": submission_id,
        "problem_id": problem_id,
        "language": language,
        "run_type": run_type,
        "status": overall_status,
        "tests_passed": passed_count,
        "tests_total": len(tests),
        "runtime_ms": max_runtime_ms,
        "max_runtime_ms": max_runtime_ms,
        "max_memory_kb": max_memory_kb,
        "results": results,
    }
