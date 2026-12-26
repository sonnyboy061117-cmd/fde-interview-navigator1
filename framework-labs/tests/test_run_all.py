from __future__ import annotations

import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import run_all


class RunnerFailureTests(unittest.TestCase):
    def run_fake_child(self, returncode: int, stdout: str) -> dict:
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            evidence = Path(directory)
            completed = subprocess.CompletedProcess(
                args=["fake"], returncode=returncode, stdout=stdout, stderr="fake error"
            )
            with (
                patch.object(run_all, "EVIDENCE", evidence),
                patch.object(run_all, "LABS", [("fake", "fake.py")]),
                patch.object(run_all.subprocess, "run", return_value=completed),
                redirect_stdout(io.StringIO()),
            ):
                exit_code = run_all.main()
            summary = json.loads((evidence / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(exit_code, 1)
            self.assertEqual((evidence / "fake.log").read_text(encoding="utf-8"), stdout)
            return summary

    def test_zero_exit_without_evidence_marker_is_failure(self) -> None:
        summary = self.run_fake_child(0, "framework returned without evidence\n")
        self.assertEqual(summary["status"], "FAIL")
        self.assertFalse(summary["experiments"][0]["evidence_marker_present"])

    def test_nonzero_exit_is_failure_even_with_pass_text(self) -> None:
        summary = self.run_fake_child(1, "RESULT: PASS but process failed\n")
        self.assertEqual(summary["status"], "FAIL")
        self.assertEqual(summary["experiments"][0]["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
