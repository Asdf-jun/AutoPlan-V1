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

    matlab_exe_is_on_system_path = False
    if str(MATLAB_EXE) == "matlab":
        matlab_exe_is_on_system_path = True

    if not matlab_exe_is_on_system_path:
        if not MATLAB_EXE.exists():
            print(f"MATLAB_EXE does not exist: {MATLAB_EXE}")
            print("Please edit MATLAB_EXE in test/test_matrad_path.py.")
            return 1

    if not MATRAD_ROOT.exists():
        print(f"MATRAD_ROOT does not exist: {MATRAD_ROOT}")
        print("Please edit MATRAD_ROOT in test/test_matrad_path.py.")
        return 1

    command_parts: list[str] = []
    command_parts.append(build_matrad_startup_command(MATRAD_ROOT, PROJECT_ROOT / "matlab"))
    command_parts.append("matrad_file = which('matRad_rc');")
    command_parts.append("disp(matrad_file);")
    command_parts.append("if isempty(matrad_file), error('matRad_rc was not found. Check MATRAD_ROOT.'); end")
    batch_command = " ".join(command_parts)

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

    stdout_text = completed.stdout
    if stdout_text is None:
        stdout_text = ""

    stderr_text = completed.stderr
    if stderr_text is None:
        stderr_text = ""

    print("STDOUT:")
    print(stdout_text)
    print("STDERR:")
    print(stderr_text)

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
