"""Run each lab sequentially and preserve its unmodified stdout as evidence."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence"
LABS = [
    ("langchain", "langchain_lab.py"),
    ("langgraph", "langgraph_lab.py"),
    ("llamaindex", "llamaindex_lab.py"),
    ("crewai", "crewai_lab.py"),
    ("dify", "dify_validate.py"),
    ("litellm", "litellm_lab.py"),
]


def main() -> int:
    EVIDENCE.mkdir(exist_ok=True)
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["ANONYMIZED_TELEMETRY"] = "False"
    env["CREWAI_TELEMETRY_OPT_OUT"] = "true"
    env["CREWAI_TESTING"] = "true"
    env["CREWAI_TRACING_ENABLED"] = "false"
    env["DO_NOT_TRACK"] = "1"
    env["HF_HUB_OFFLINE"] = "1"
    env["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
    env["OTEL_SDK_DISABLED"] = "true"
    env["TRANSFORMERS_OFFLINE"] = "1"
    env["XDG_CACHE_HOME"] = str(ROOT / ".runtime" / "cache")
    env["XDG_DATA_HOME"] = str(ROOT / ".runtime" / "data")
    summaries = []

    for name, filename in LABS:
        print(f"===== RUN {name}: {filename} =====", flush=True)
        log_path = EVIDENCE / f"{name}.log"
        stderr_path = EVIDENCE / f"{name}.stderr.log"
        try:
            completed = subprocess.run(
                [sys.executable, str(ROOT / filename)],
                cwd=ROOT,
                env=env,
                text=True,
                capture_output=True,
                timeout=180,
                check=False,
            )
            stdout = completed.stdout
            stderr = completed.stderr
            returncode = completed.returncode
            timed_out = False
        except subprocess.TimeoutExpired as error:
            stdout = error.stdout or ""
            stderr = error.stderr or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode("utf-8", errors="replace")
            if isinstance(stderr, bytes):
                stderr = stderr.decode("utf-8", errors="replace")
            stderr += "\nrun_all.py: experiment exceeded 180 seconds\n"
            returncode = 124
            timed_out = True

        # The .log file is exactly the child process stdout; no PASS text is injected.
        log_path.write_text(stdout, encoding="utf-8")
        stderr_path.write_text(stderr, encoding="utf-8")
        if stdout:
            print(stdout, end="" if stdout.endswith("\n") else "\n")
        if returncode != 0 and stderr:
            print(f"----- {name} stderr -----\n{stderr}", file=sys.stderr)

        evidence_marker_present = "RESULT: PASS" in stdout
        passed = returncode == 0 and not timed_out and evidence_marker_present
        status = "PASS" if passed else "FAIL"
        print(
            f"===== {status} {name} (exit={returncode}; "
            f"evidence_marker={evidence_marker_present}) =====",
            flush=True,
        )
        summaries.append(
            {
                "name": name,
                "command": f"{Path(sys.executable).name} {filename}",
                "exit_code": returncode,
                "timed_out": timed_out,
                "evidence_marker_present": evidence_marker_present,
                "status": status,
                "stdout_log": f"{name}.log",
                "stdout_sha256": hashlib.sha256(stdout.encode("utf-8")).hexdigest(),
                "stderr_log": f"{name}.stderr.log",
            }
        )

    all_passed = all(item["status"] == "PASS" for item in summaries)
    summary = {
        "status": "PASS" if all_passed else "FAIL",
        "passed": sum(item["status"] == "PASS" for item in summaries),
        "total": len(summaries),
        "experiments": summaries,
        "note": "Dify PASS is structural validation only, never service execution.",
    }
    (EVIDENCE / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"OVERALL: {summary['status']} ({summary['passed']}/{summary['total']}); "
        f"manifest={EVIDENCE / 'summary.json'}"
    )
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
