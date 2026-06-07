"""Tkinter monitor for AutoPlan progress status.

Run:

    E:\anaconda\python.exe -u run_autoplan_monitor_gui.py

This GUI only monitors status files. It does not start real computation.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, scrolledtext


PROJECT_ROOT = Path(__file__).resolve().parent
PROJECT_NAME = "AutoPlan-V1"
LLM_OUTPUT_DIR = PROJECT_ROOT / "LLM_Output"
MATRAD_OUTPUT_DIR = PROJECT_ROOT / "matRad_Output"
STATUS_FILE = MATRAD_OUTPUT_DIR / "autoplan_status.json"
EVENT_LOG_FILE = MATRAD_OUTPUT_DIR / "autoplan_events.log"
REFRESH_MS = 2000


class AutoPlanMonitor(tk.Tk):
    """Simple status-file monitor for AutoPlan."""

    def __init__(self) -> None:
        super().__init__()
        self.title("AutoPlan-V1 Monitor")
        self.geometry("960x640")
        self._vars = {
            "project": tk.StringVar(value=PROJECT_NAME),
            "iteration": tk.StringVar(value="-"),
            "stage": tk.StringVar(value="-"),
            "message": tk.StringVar(value="Waiting for AutoPlan status file..."),
            "status": tk.StringVar(value="-"),
            "current_file": tk.StringVar(value="-"),
            "error_message": tk.StringVar(value="-"),
            "timestamp": tk.StringVar(value="-"),
        }
        self._after_id: str | None = None
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        header = tk.Label(self, text="AutoPlan-V1 Monitor", font=("Segoe UI", 16, "bold"))
        header.pack(anchor="w", padx=12, pady=(12, 6))

        info = tk.Frame(self)
        info.pack(fill="x", padx=12)

        rows = [
            ("Project", "project"),
            ("Timestamp", "timestamp"),
            ("Iteration", "iteration"),
            ("Stage", "stage"),
            ("Status", "status"),
            ("Message", "message"),
            ("Current File", "current_file"),
            ("Error", "error_message"),
        ]
        for row, (label_text, key) in enumerate(rows):
            tk.Label(info, text=f"{label_text}:", width=14, anchor="w").grid(
                row=row, column=0, sticky="nw", pady=2
            )
            tk.Label(info, textvariable=self._vars[key], anchor="w", wraplength=760, justify="left").grid(
                row=row, column=1, sticky="ew", pady=2
            )
        info.columnconfigure(1, weight=1)

        buttons = tk.Frame(self)
        buttons.pack(fill="x", padx=12, pady=10)
        tk.Button(buttons, text="Refresh Now", command=self.refresh).pack(side="left", padx=(0, 8))
        tk.Button(buttons, text="Open LLM_Output Folder", command=lambda: self._open_path(LLM_OUTPUT_DIR)).pack(
            side="left", padx=4
        )
        tk.Button(
            buttons,
            text="Open matRad_Output Folder",
            command=lambda: self._open_path(MATRAD_OUTPUT_DIR),
        ).pack(side="left", padx=4)
        tk.Button(
            buttons,
            text="Open Latest MATLAB stdout",
            command=lambda: self._open_latest("matlab_stdout.txt"),
        ).pack(side="left", padx=4)
        tk.Button(
            buttons,
            text="Open Latest MATLAB stderr",
            command=lambda: self._open_latest("matlab_stderr.txt"),
        ).pack(side="left", padx=4)

        tk.Label(self, text="Recent Events", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12)
        self.events_text = scrolledtext.ScrolledText(self, height=18, wrap="word", state="disabled")
        self.events_text.pack(fill="both", expand=True, padx=12, pady=(4, 12))

    def refresh(self) -> None:
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None
        try:
            self._refresh_status()
            self._refresh_events()
        except Exception as exc:  # keep monitor alive even on partial writes
            self._vars["message"].set("Failed to read AutoPlan status files.")
            self._vars["error_message"].set(str(exc))
        finally:
            self._after_id = self.after(REFRESH_MS, self.refresh)

    def _refresh_status(self) -> None:
        if not STATUS_FILE.exists():
            self._vars["message"].set("Waiting for AutoPlan status file...")
            self._vars["status"].set("waiting")
            return

        with STATUS_FILE.open("r", encoding="utf-8") as file:
            status = json.load(file)
        if not isinstance(status, dict):
            raise ValueError(f"Status file is not a JSON object: {STATUS_FILE}")

        self._vars["timestamp"].set(str(status.get("timestamp", "-")))
        self._vars["iteration"].set(str(status.get("iteration", "-")))
        self._vars["stage"].set(str(status.get("stage", "-")))
        self._vars["message"].set(str(status.get("message", "-")))
        self._vars["status"].set(str(status.get("status", "-")))
        self._vars["current_file"].set(str(status.get("current_file", "-")))
        self._vars["error_message"].set(str(status.get("error_message", "-")))

    def _refresh_events(self) -> None:
        if not EVENT_LOG_FILE.exists():
            text = "Waiting for AutoPlan event log..."
        else:
            all_lines = EVENT_LOG_FILE.read_text(encoding="utf-8").splitlines()
            lines = all_lines[-20:]
            rendered = []
            for line in lines:
                rendered.append(_render_event_line(line))
            text = "\n".join(rendered)

        self.events_text.configure(state="normal")
        self.events_text.delete("1.0", "end")
        self.events_text.insert("1.0", text)
        self.events_text.configure(state="disabled")

    def _open_path(self, path: Path) -> None:
        target = path.resolve()
        if not target.exists():
            messagebox.showwarning("Path not found", str(target))
            return
        os.startfile(target)  # type: ignore[attr-defined]

    def _open_latest(self, filename: str) -> None:
        matches = list(MATRAD_OUTPUT_DIR.rglob(filename))
        if not matches:
            messagebox.showwarning("File not found", f"No {filename} found under {MATRAD_OUTPUT_DIR}.")
            return
        latest = max(matches, key=lambda path: path.stat().st_mtime)
        os.startfile(latest.resolve())  # type: ignore[attr-defined]


def _render_event_line(line: str) -> str:
    try:
        event = json.loads(line)
    except json.JSONDecodeError:
        return line
    if not isinstance(event, dict):
        return line
    timestamp = event.get("timestamp", "-")
    status = event.get("status", "-")
    stage = event.get("stage", "-")
    iteration = event.get("iteration", "-")
    message = event.get("message", "-")
    error = event.get("error_message")
    suffix = ""
    if error:
        suffix = f" | error: {error}"

    return f"[{timestamp}] iter={iteration} {status} {stage}: {message}{suffix}"


def main() -> int:
    app = AutoPlanMonitor()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
