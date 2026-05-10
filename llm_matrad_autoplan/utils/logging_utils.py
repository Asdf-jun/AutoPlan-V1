"""Lightweight console logging helpers for scripts."""

from __future__ import annotations


def print_section(title: str) -> None:
    """Print a readable console section header."""

    print(f"\n{'=' * 60}")
    print(title)
    print("=" * 60)


__all__ = ["print_section"]
