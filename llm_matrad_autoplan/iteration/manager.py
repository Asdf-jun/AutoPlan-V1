"""Small helpers for naming and creating iteration output folders."""

from __future__ import annotations

from pathlib import Path

from ..io.io_utils import ensure_dir


def iteration_name(iteration: int) -> str:
    """Return the standard folder name for an iteration number."""

    if iteration < 1:
        raise ValueError("iteration must be >= 1.")
    return f"iteration_{iteration:03d}"


def iteration_dir(output_dir: str | Path, iteration: int) -> Path:
    """Create and return the standard iteration output directory."""

    return ensure_dir(Path(output_dir) / iteration_name(iteration))


__all__ = ["iteration_dir", "iteration_name"]
