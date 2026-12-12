"""Lab 01: Silent Prompt Caching Trap (>=1,024 tokens, 128-token prefix blocks).

Demonstrates how placing dynamic variables (timestamps, request IDs, RAG snippets)
at the top of a system/developer prompt silently drops cache hits to 0%, and how
moving static instructions + tool schemas to the front recovers 75%+ cached tokens.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from labs.mock_llm import PrefixCacheSimulator

STATIC_POLICY = " ".join(
    [
        "You are a production AI systems assistant. Follow strict JSON schema outputs, "
        "cite verified repository paths, never invent API fields, validate all tool arguments "
        "before dispatch, and enforce deterministic fallback behavior on transient errors."
    ]
    * 45
)

TOOL_SCHEMAS = json.dumps(
    [
        {
            "name": "lookup_order",
            "description": "Fetch order status by order_id",
            "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]},
        },
        {
            "name": "issue_refund",
            "description": "Issue idempotent refund for a verified order",
            "parameters": {
                "type": "object",
                "properties": {"order_id": {"type": "string"}, "idempotency_key": {"type": "string"}},
                "required": ["order_id", "idempotency_key"],
            },
        },
    ]
    * 6
)


def run() -> dict[str, Any]:
    """Compare broken (dynamic-first) vs. fixed (static-prefix-first) caching over 5 requests."""
    broken_sim = PrefixCacheSimulator()
    fixed_sim = PrefixCacheSimulator()

    broken_cost = 0.0
    broken_cached = 0
    broken_input = 0

    fixed_cost = 0.0
    fixed_cached = 0
    fixed_input = 0

    for i in range(5):
        dynamic_ctx = f"request_id=req_{i} timestamp=2026-12-12T10:0{i}:00Z user_id=usr_{100 + i} query=Check order {900 + i}"

        # BROKEN: dynamic metadata at the top busts every 128-token prefix block
        broken_prompt = f"{dynamic_ctx}\n\n{STATIC_POLICY}\n\nTOOLS:\n{TOOL_SCHEMAS}"
        b_res = broken_sim.call(broken_prompt)
        broken_cost += b_res["cost_usd"]
        broken_cached += b_res["cached_tokens"]
        broken_input += b_res["input_tokens"]

        # FIXED: static policy + tool schemas first; dynamic query appended last
        fixed_prompt = f"{STATIC_POLICY}\n\nTOOLS:\n{TOOL_SCHEMAS}\n\n{dynamic_ctx}"
        f_res = fixed_sim.call(fixed_prompt)
        fixed_cost += f_res["cost_usd"]
        fixed_cached += f_res["cached_tokens"]
        fixed_input += f_res["input_tokens"]

    return {
        "lab": "01_prompt_caching_trap",
        "title": "Silent Prompt Caching Bust",
        "broken": {
            "total_input_tokens": broken_input,
            "cached_tokens": broken_cached,
            "cache_hit_pct": round((broken_cached / max(1, broken_input)) * 100, 1),
            "cost_usd": round(broken_cost, 6),
        },
        "fixed": {
            "total_input_tokens": fixed_input,
            "cached_tokens": fixed_cached,
            "cache_hit_pct": round((fixed_cached / max(1, fixed_input)) * 100, 1),
            "cost_usd": round(fixed_cost, 6),
        },
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
