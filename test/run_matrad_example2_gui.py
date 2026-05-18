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

# __file__此文件路径，resolve()绝对路径，parents父路径
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from autoplan_core.call_matrad import build_matrad_startup_command


# ============================================================
# USER CONFIGURATION AREA
# ============================================================
# python中全大写通常表示配置项或者常量，r表示原始字符串，防止与反义字符混淆
# current_director = E:\Matlab_coding\AutoPlan-V1

MATLAB_EXE = Path(r"E:\Matlab_2025_anzhuang\bin\matlab.exe")
MATRAD_ROOT = Path(r"E:\Matlab_coding\matRad-3.2.2\matRad-3.2.2")
MATLAB_SCRIPT_DIR = Path("matlab")
OUTPUT_DIR = Path("test/matRad_Output/example2_gui")
KEEP_MATLAB_OPEN = True

# ============================================================


def main() -> int:
    # f 表示格式化字符串（允许在字符串中嵌入表达式），大括号里面变量会被替换为实际值
    print("Opening MATLAB GUI for matRad example2 photons.")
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

# path.mkdir：创建目录，parents=True代表自动创建中间目录，即使不存在
# exist_ok=True表示目录已存在也不报错
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    startup_command = build_matrad_startup_command(MATRAD_ROOT, MATLAB_SCRIPT_DIR)
    matlab_command = (
        startup_command
        + "run('examples/matRad_example2_photons.m');"
        + "disp('matRad example2 GUI run finished.');"
    )
    if KEEP_MATLAB_OPEN:
        gui_command = (
            "try; "
            f"{matlab_command} "
            "catch ME; disp(getReport(ME,'extended')); end;"
        )
    else:
        gui_command = (
            "try; "
            f"{matlab_command} "
            "catch ME; disp(getReport(ME,'extended')); exit(1); end; exit(0);"
        )

    command = [str(MATLAB_EXE), "-desktop", "-r", gui_command]
    command_path = OUTPUT_DIR / "matlab_gui_command.txt"
    command_path.write_text(
        "Subprocess command:\n"
        f"{command}\n\n"
        "MATLAB command:\n"
        f"{gui_command}\n",
        encoding="utf-8",
    )

# stdout：matlab的标准输出写入
# stderr_path：matlab的错误输出写入

    stdout_path = OUTPUT_DIR / "matlab_stdout.txt"
    stderr_path = OUTPUT_DIR / "matlab_stderr.txt"
    stdout_file = stdout_path.open("w", encoding="utf-8")
    stderr_file = stderr_path.open("w", encoding="utf-8")

    subprocess.Popen(command, stdout=stdout_file, stderr=stderr_file, text=True)

    print(f"MATLAB GUI launched. Command saved to: {command_path}")
    print(f"stdout: {stdout_path}")
    print(f"stderr: {stderr_path}")
    if KEEP_MATLAB_OPEN:
        print("MATLAB will remain open; close it manually when finished.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
