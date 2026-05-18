"""Minimal matRad path test.

Run:

    python test/test_matrad_path.py

Edit MATLAB_EXE and MATRAD_ROOT below if needed.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from autoplan_core.call_matrad import build_matrad_startup_command


# ============================================================
# USER CONFIGURATION AREA
# ============================================================

MATLAB_EXE = Path(r"E:\Matlab_2025_anzhuang\bin\matlab.exe")
MATRAD_ROOT = Path(r"E:\Matlab_coding\matRad-3.2.2\matRad-3.2.2")

# ============================================================


def main() -> int:
    """Start MATLAB, add matRad to path, and print which('matRad_rc')."""

    print(f"MATLAB_EXE: {MATLAB_EXE}")
    print(f"MATRAD_ROOT: {MATRAD_ROOT}")

    if str(MATLAB_EXE) != "matlab" and not MATLAB_EXE.exists():
        print(f"MATLAB_EXE does not exist: {MATLAB_EXE}")
        print("Please edit MATLAB_EXE in test/test_matrad_path.py.")
        return 1
    if not MATRAD_ROOT.exists():
        print(f"MATRAD_ROOT does not exist: {MATRAD_ROOT}")
        print("Please edit MATRAD_ROOT in test/test_matrad_path.py.")
        return 1

    batch_command = (
        build_matrad_startup_command(MATRAD_ROOT, Path("matlab"))
        + "matrad_file = which('matRad_rc');"
        + "disp(matrad_file);"
        + "if isempty(matrad_file), error('matRad_rc was not found. Check MATRAD_ROOT.'); end"
    )
    command = [str(MATLAB_EXE), "-batch", batch_command]

    print("MATLAB batch command:")
    print(batch_command)
    print("Subprocess command:")
    print(command)

    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
    )

    print(f"Return code: {completed.returncode}")
    print("STDOUT:")
    print(completed.stdout or "")
    print("STDERR:")
    print(completed.stderr or "")

    if completed.returncode != 0:
        print(f"MATLAB returned non-zero code: {completed.returncode}")
        print("Please check:")
        print("1. MATRAD_ROOT is correct.")
        print("2. matRad_rc.m exists under MATRAD_ROOT.")
        print("3. matRad was fully extracted.")
        return completed.returncode

    print("Found matRad_rc.m:")
    print(completed.stdout.strip())
    print("matRad path test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
