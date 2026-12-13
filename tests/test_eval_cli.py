import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_evaluation_cli_help_works_with_a_legacy_windows_encoding():
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "cp1252"

    for script in ("run_eval.py", "score.py"):
        result = subprocess.run(
            [sys.executable, str(ROOT / "eval" / script), "--help"],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )

        assert result.returncode == 0, result.stderr
        assert "usage:" in result.stdout
