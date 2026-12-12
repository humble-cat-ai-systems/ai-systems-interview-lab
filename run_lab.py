#!/usr/bin/env python3
"""Zero-dependency CLI runner for all 6 AI Systems & OpenAI API production labs."""

from __future__ import annotations

import importlib
import sys
from typing import Any

LAB_MODULES = [
    ("1", "labs.01_prompt_caching_trap"),
    ("2", "labs.02_429_retry_storm"),
    ("3", "labs.03_bounded_tool_loop"),
    ("4", "labs.04_preflight_token_budget"),
    ("5", "labs.05_stream_drop_and_truncation"),
    ("6", "labs.06_concurrent_budget_reservation"),
]


def _print_result(res: dict[str, Any]) -> None:
    print(f"\n=== {res['lab']} :: {res['title']} ===")
    print(f"  BROKEN -> {res['broken']}")
    print(f"  FIXED  -> {res['fixed']}")


def main(argv: list[str]) -> int:
    target = argv[1] if len(argv) > 1 else None
    selected = [m for num, m in LAB_MODULES if target is None or target == num]
    if not selected:
        print("Usage: python3 run_lab.py [1|2|3|4|5|6]", file=sys.stderr)
        return 2

    for mod_name in selected:
        mod = importlib.import_module(mod_name)
        _print_result(mod.run())

    print("\nAll selected labs completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
