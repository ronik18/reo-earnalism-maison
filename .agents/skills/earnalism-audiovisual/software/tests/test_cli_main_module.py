"""Run as `python -m eav.cli`, the CLI is the module `__main__`. A lane module that imports `eav.cli` must get that
same module, or the Stop it raises is not the Stop main() catches and the operator sees a traceback instead of a
STOP line and a Next line (found by a cold-start run of a new title, 16 Dec 2026)."""
import subprocess
import sys
from pathlib import Path

import pytest

SOFTWARE = Path(__file__).resolve().parents[1]


def _run(*args):
    return subprocess.run([sys.executable, "-m", "eav.cli", *args], cwd=SOFTWARE, capture_output=True, text=True,
                          timeout=120)


@pytest.mark.parametrize("args", [("make-quote", "--root"), ("make", "--quote", "--root")])
def test_a_stop_raised_through_a_second_import_is_a_stop_line_not_a_traceback(args, tmp_path):
    out = _run(*args, str(tmp_path))
    text = out.stdout + out.stderr
    assert "Traceback" not in text, text[-600:]
    assert out.returncode == 2
    assert "STOP:" in text and "Next:" in text
