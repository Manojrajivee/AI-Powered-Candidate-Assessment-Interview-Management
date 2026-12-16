"""Judge0 API client with local/sandboxed Python fallback when Judge0 is unconfigured."""

import subprocess
import sys
import tempfile
import time
import os

import requests

from config import Config

JUDGE0_LANGUAGE_IDS = {
    "c": 50,
    "cpp": 54,
    "java": 62,
    "python": 71,
}


def _judge0_is_configured() -> bool:
    if "rapidapi.com" in Config.JUDGE0_API_URL:
        return bool(Config.JUDGE0_API_KEY)
    return bool(Config.JUDGE0_API_URL)


def _execute_with_judge0(language: str, source_code: str, stdin_data: str) -> dict:
    language_id = JUDGE0_LANGUAGE_IDS.get(language.lower())
    if not language_id:
        return {"passed": False, "stdout": "", "stderr": f"Unsupported language: {language}", "time": None, "status": "Invalid Language", "mode": "judge0"}

    headers = {"Content-Type": "application/json"}
    if Config.JUDGE0_API_KEY:
        headers["X-RapidAPI-Key"] = Config.JUDGE0_API_KEY
        headers["X-RapidAPI-Host"] = Config.JUDGE0_API_HOST

    payload = {
        "language_id": language_id,
        "source_code": source_code,
        "stdin": stdin_data,
    }

    url = f"{Config.JUDGE0_API_URL}/submissions?base64_encoded=false&wait=true"
    resp = requests.post(url, json=payload, headers=headers, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    # Poll if Judge0 returned only a token (status 1=In Queue, 2=Processing)
    token = data.get("token")
    attempts = 0
    while data.get("status", {}).get("id") in (1, 2) and token and attempts < 8:
        time.sleep(0.75)
        poll_resp = requests.get(
            f"{Config.JUDGE0_API_URL}/submissions/{token}?base64_encoded=false",
            headers=headers,
            timeout=15,
        )
        poll_resp.raise_for_status()
        data = poll_resp.json()
        attempts += 1

    stdout = (data.get("stdout") or "").strip()
    stderr = (data.get("stderr") or data.get("compile_output") or data.get("message") or "").strip()
    status_desc = data.get("status", {}).get("description", "Completed")
    return {
        "stdout": stdout,
        "stderr": stderr,
        "time": data.get("time"),
        "memory": data.get("memory"),
        "status": status_desc,
        "mode": "judge0",
    }


def _execute_local_fallback(language: str, source_code: str, stdin_data: str) -> dict:
    """Execute Python locally for development/testing when Judge0 API key is not configured."""
    lang = language.lower()
    if lang == "python":
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
            tmp.write(source_code)
            tmp_path = tmp.name
        try:
            start = time.perf_counter()
            proc = subprocess.run(
                [sys.executable, tmp_path],
                input=stdin_data,
                capture_output=True,
                text=True,
                timeout=3,
            )
            elapsed = round(time.perf_counter() - start, 3)
            return {
                "stdout": (proc.stdout or "").strip(),
                "stderr": (proc.stderr or "").strip(),
                "time": str(elapsed),
                "memory": None,
                "status": "Accepted" if proc.returncode == 0 else "Runtime Error",
                "mode": "local_python_fallback",
            }
        except subprocess.TimeoutExpired:
            return {
                "stdout": "",
                "stderr": "Time Limit Exceeded (3s local fallback limit)",
                "time": "3.000",
                "memory": None,
                "status": "Time Limit Exceeded",
                "mode": "local_python_fallback",
            }
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    return {
        "stdout": "",
        "stderr": (
            f"Judge0 API key is not configured for compiling {lang.upper()} remotely. "
            "Set JUDGE0_API_KEY in backend/.env (or run a self-hosted Judge0 CE instance) "
            "for live C/C++/Java execution, or test immediately with Python."
        ),
        "time": None,
        "memory": None,
        "status": "Judge0 Key Required",
        "mode": "fallback_unconfigured",
    }


def evaluate_test_cases(language: str, source_code: str, test_cases: list) -> dict:
    """Run source code against a list of test cases and summarize pass/fail metrics."""
    results = []
    passed_count = 0
    mode = "judge0" if _judge0_is_configured() else "local_fallback"

    for idx, tc in enumerate(test_cases, start=1):
        stdin_data = tc.get("input", "")
        expected = (tc.get("expected_output") or "").strip()

        try:
            if _judge0_is_configured():
                exec_res = _execute_with_judge0(language, source_code, stdin_data)
            else:
                exec_res = _execute_local_fallback(language, source_code, stdin_data)
        except Exception as exc:
            exec_res = {
                "stdout": "",
                "stderr": f"Judge0 execution error: {exc}",
                "time": None,
                "memory": None,
                "status": "Execution Error",
                "mode": mode,
            }

        mode = exec_res.get("mode", mode)
        actual = (exec_res.get("stdout") or "").strip()
        passed = actual == expected and not exec_res.get("stderr")
        if passed:
            passed_count += 1

        results.append({
            "test_case": idx,
            "input": stdin_data,
            "expected_output": expected,
            "actual_output": actual,
            "stderr": exec_res.get("stderr", ""),
            "passed": passed,
            "status": "Passed" if passed else exec_res.get("status", "Wrong Answer"),
            "time": exec_res.get("time"),
            "memory": exec_res.get("memory"),
        })

    total = len(test_cases)
    score_percent = round((passed_count / total) * 100, 2) if total else 0.0
    return {
        "passed_test_cases": passed_count,
        "total_test_cases": total,
        "score_percent": score_percent,
        "execution_mode": mode,
        "results": results,
    }
