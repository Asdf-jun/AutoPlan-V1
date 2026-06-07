"""Minimal MATLAB startup test.

Run:

    python test/test_matlab_startup.py

Edit MATLAB_EXE below if MATLAB is installed in a different location.
"""

from __future__ import annotations

import subprocess
from pathlib import Path


# ============================================================
# USER CONFIGURATION AREA
# ============================================================

MATLAB_EXE = Path(r"E:\Matlab_2025_anzhuang\bin\matlab.exe")

# ============================================================


def main() -> int:
    """Start MATLAB once and print stdout/stderr for diagnosis."""

    print(f"MATLAB_EXE: {MATLAB_EXE}")

    matlab_exe_is_on_system_path = False
    if str(MATLAB_EXE) == "matlab":
        matlab_exe_is_on_system_path = True

    if not matlab_exe_is_on_system_path:
        if not MATLAB_EXE.exists():
            print(f"MATLAB_EXE does not exist: {MATLAB_EXE}")
            print("Please edit MATLAB_EXE in test/test_matlab_startup.py.")
            return 1

    command = [str(MATLAB_EXE), "-batch", "disp('MATLAB startup test passed')"]
    print("Subprocess command:")
    print(command)

    completed = subprocess.run(command, capture_output=True, text=True)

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
        print("Please check whether MATLAB_EXE points to a valid matlab.exe.")
        return completed.returncode

    print("MATLAB startup test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
