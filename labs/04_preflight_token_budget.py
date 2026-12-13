"""Lab 04: Pre-Flight Token Budgeting (Tool Schemas + Output Reservation).

Demonstrates why counting only conversation text (system + history + user) blows
past the context window once verbose JSON tool schemas, per-message framing, and
max_output_tokens are included, and how deterministic oldest-turn history
trimming prevents context overflow under both tiktoken and heuristic tokenizers.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from labs.mock_llm import count_tokens

CONTEXT_WINDOW = 8192
MAX_OUTPUT_TOKENS = 1500
SAFETY_HEADROOM = 256
PER_MESSAGE_FRAMING_TOKENS = 4

DEVELOPER_PROMPT = "You are a helpful AI systems assistant. Answer concisely using verified tool outputs."

VERBOSE_TOOL_SCHEMAS = json.dumps(
    [
        {
            "type": "function",
            "name": f"enterprise_telemetry_query_{i}",
            "description": (
                "Query production cluster telemetry, audit logs, billing records, KV-cache utilization, "
                "and deployment health across regions with optional trace span expansion."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "cluster_id": {"type": "string", "description": "Target production cluster identifier"},
                    "window_minutes": {"type": "integer", "description": "Lookback window in minutes"},
                    "include_traces": {"type": "boolean", "description": "Include distributed trace spans"},
                    "region_filter": {"type": "string", "description": "Optional cloud region filter"},
                },
                "required": ["cluster_id"],
            },
        }
        for i in range(30)
    ]
)

HISTORY_TURNS = [
    f"Turn {i}: " + ("Discuss KV-cache memory fragmentation, paged attention blocks, and prefix alignment. " * 24)
    for i in range(10)
]
USER_MESSAGE = "Summarize the current cluster latency bottlenecks and suggest 3 fixes."


def _total_wire_tokens(history: list[str]) -> int:
    msg_count = 2 + len(history)
    return (
        count_tokens(DEVELOPER_PROMPT)
        + count_tokens(VERBOSE_TOOL_SCHEMAS)
        + sum(count_tokens(t) for t in history)
        + count_tokens(USER_MESSAGE)
        + msg_count * PER_MESSAGE_FRAMING_TOKENS
    )


def run() -> dict[str, Any]:
    """Compare naive (conversation text only) vs. full pre-flight budgeting + trimming."""
    naive_counted = (
        count_tokens(DEVELOPER_PROMPT)
        + sum(count_tokens(t) for t in HISTORY_TURNS)
        + count_tokens(USER_MESSAGE)
    )
    actual_wire_broken = _total_wire_tokens(HISTORY_TURNS)
    broken_total_with_output = actual_wire_broken + MAX_OUTPUT_TOKENS
    broken_overflow = broken_total_with_output > CONTEXT_WINDOW

    # FIXED: budget developer + tool_schemas + user + framing + max_output_tokens + safety_headroom first
    fixed_overhead = (
        count_tokens(DEVELOPER_PROMPT)
        + count_tokens(VERBOSE_TOOL_SCHEMAS)
        + count_tokens(USER_MESSAGE)
        + 2 * PER_MESSAGE_FRAMING_TOKENS
        + MAX_OUTPUT_TOKENS
        + SAFETY_HEADROOM
    )
    if fixed_overhead > CONTEXT_WINDOW:
        raise ValueError(f"Static prompt + tool schemas + output reservation ({fixed_overhead}) exceed window ({CONTEXT_WINDOW})")

    remaining_for_history = CONTEXT_WINDOW - fixed_overhead

    kept_history: list[str] = []
    used_history_tokens = 0
    for turn in reversed(HISTORY_TURNS):
        t_tok = count_tokens(turn) + PER_MESSAGE_FRAMING_TOKENS
        if used_history_tokens + t_tok <= remaining_for_history:
            kept_history.append(turn)
            used_history_tokens += t_tok
        else:
            break
    kept_history.reverse()

    fixed_wire = _total_wire_tokens(kept_history)
    fixed_total_with_output = fixed_wire + MAX_OUTPUT_TOKENS

    return {
        "lab": "04_preflight_token_budget",
        "title": "Pre-Flight Token Budget w/ Tool Schemas",
        "context_window": CONTEXT_WINDOW,
        "broken": {
            "naive_estimated_tokens": naive_counted,
            "actual_wire_plus_max_output": broken_total_with_output,
            "overflow_tokens": max(0, broken_total_with_output - CONTEXT_WINDOW),
            "context_overflow_error": broken_overflow,
        },
        "fixed": {
            "tool_schema_tokens": count_tokens(VERBOSE_TOOL_SCHEMAS),
            "history_turns_kept": len(kept_history),
            "history_turns_dropped": len(HISTORY_TURNS) - len(kept_history),
            "actual_wire_plus_max_output": fixed_total_with_output,
            "headroom_remaining": CONTEXT_WINDOW - fixed_total_with_output,
            "context_overflow_error": fixed_total_with_output > CONTEXT_WINDOW,
        },
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
