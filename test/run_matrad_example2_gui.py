"""Local diagnostic: open MATLAB GUI and run matRad example2 photons.

Run locally with:

    E:\anaconda\python.exe -u test/run_matrad_example2_gui.py

This script is not part of pytest. It opens MATLAB Desktop so users can
visually confirm that matRad example2 runs.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

# Always locate the AutoPlan-V1 project root from this file's real location.
# This avoids accidental outputs like AutoPlan-V1/test/test/... when PyCharm
# sets the working directory to AutoPlan-V1/test.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from autoplan_core.call_matrad import build_matrad_startup_command


# ============================================================
# USER CONFIGURATION AREA
# ============================================================

# MATLAB executable on this workstation.
MATLAB_EXE = Path(r"E:\Matlab_2025_anzhuang\bin\matlab.exe")

# matRad root folder. MATLAB will add this folder recursively and cd into it.
MATRAD_ROOT = Path(r"E:\Matlab_coding\matRad-3.2.2\matRad-3.2.2")

# AutoPlan MATLAB script folder. Use PROJECT_ROOT so the path is independent
# of the current working directory chosen by PowerShell or PyCharm.
MATLAB_SCRIPT_DIR = PROJECT_ROOT / "matlab"

# Diagnostic output folder. Use PROJECT_ROOT so it always writes to:
# AutoPlan-V1/test/matRad_Output/example2_gui
OUTPUT_DIR = PROJECT_ROOT / "test" / "matRad_Output" / "example2_gui"

# True keeps MATLAB Desktop open after the example finishes.
KEEP_MATLAB_OPEN = True

# ============================================================


def main() -> int:
    """Open MATLAB GUI and run matRad's example2 photons script."""

    print("Opening MATLAB GUI for matRad example2 photons.")
    print(f"PROJECT_ROOT: {PROJECT_ROOT}")
    print(f"MATLAB_EXE: {MATLAB_EXE}")
    print(f"MATRAD_ROOT: {MATRAD_ROOT}")
    print(f"MATLAB_SCRIPT_DIR: {MATLAB_SCRIPT_DIR}")
    print(f"OUTPUT_DIR: {OUTPUT_DIR}")
    print(f"KEEP_MATLAB_OPEN: {KEEP_MATLAB_OPEN}")

    if not MATLAB_EXE.exists():
        print(f"MATLAB_EXE does not exist: {MATLAB_EXE}")
        return 1
    if not MATRAD_ROOT.exists():
        print(f"MATRAD_ROOT does not exist: {MATRAD_ROOT}")
        return 1
    if not MATLAB_SCRIPT_DIR.exists():
        print(f"MATLAB_SCRIPT_DIR does not exist: {MATLAB_SCRIPT_DIR}")
        return 1

    # Step 1: Prepare the diagnostic output folder.
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Step 2: Build MATLAB startup and example commands in small pieces.
    startup_command = build_matrad_startup_command(MATRAD_ROOT, MATLAB_SCRIPT_DIR)
    matlab_command_parts: list[str] = []
    matlab_command_parts.append(startup_command)
    matlab_command_parts.append("run('examples/matRad_example2_photons.m');")
    matlab_command_parts.append("disp('matRad example2 GUI run finished.');")
    matlab_command = " ".join(matlab_command_parts)

    if KEEP_MATLAB_OPEN:
        gui_command_parts = ["try;", matlab_command, "catch ME; disp(getReport(ME,'extended')); end;"]
    else:
        gui_command_parts = [
            "try;",
            matlab_command,
            "catch ME; disp(getReport(ME,'extended')); exit(1); end;",
            "exit(0);",
        ]

    gui_command = " ".join(gui_command_parts)

    # Step 3: Save the command before launching MATLAB.
    command = [str(MATLAB_EXE), "-desktop", "-r", gui_command]
    command_path = OUTPUT_DIR / "matlab_gui_command.txt"
    command_path.write_text(
        "Subprocess command:\n"
        f"{command}\n\n"
        "MATLAB command:\n"
        f"{gui_command}\n",
        encoding="utf-8",
    )

    stdout_path = OUTPUT_DIR / "matlab_stdout.txt"
    stderr_path = OUTPUT_DIR / "matlab_stderr.txt"

    # Step 4: Launch MATLAB GUI without waiting for it to close.
    stdout_file = stdout_path.open("w", encoding="utf-8")
    stderr_file = stderr_path.open("w", encoding="utf-8")
    try:
        subprocess.Popen(
            command,
            cwd=str(PROJECT_ROOT),
            stdout=stdout_file,
            stderr=stderr_file,
            text=True,
        )
    finally:
        stdout_file.close()
        stderr_file.close()

    print(f"MATLAB GUI launched. Command saved to: {command_path}")
    print(f"stdout: {stdout_path}")
    print(f"stderr: {stderr_path}")
    if KEEP_MATLAB_OPEN:
        print("MATLAB will remain open; close it manually when finished.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
