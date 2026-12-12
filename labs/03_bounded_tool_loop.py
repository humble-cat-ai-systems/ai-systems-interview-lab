"""Lab 03: Unbounded Agentic Tool Loop vs. Guardrailed Execution.

Demonstrates how an unguarded `while response.tool_calls` loop hangs or burns
budget, and how enforcing max_steps, per-tool timeouts, idempotency keys for
side-effecting tools, and explicit refusal/incomplete handling keeps agents safe.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class _ToolLedger:
    def __init__(self) -> None:
        self.executed_side_effects: list[str] = []
        self._seen_idempotency_keys: set[str] = set()

    def run_tool(self, name: str, args: dict[str, Any], idempotency_key: str | None = None) -> dict[str, Any]:
        if name == "charge_card":
            if idempotency_key and idempotency_key in self._seen_idempotency_keys:
                return {"status": "deduped", "charged": False}
            if idempotency_key:
                self._seen_idempotency_keys.add(idempotency_key)
            self.executed_side_effects.append(args.get("order_id", "unknown"))
            return {"status": "charged", "charged": True}
        if name == "slow_search":
            return {"status": "timeout_error", "timed_out": True}
        return {"status": "ok"}


def _broken_agent_loop(max_sim_turns: int = 20) -> dict[str, Any]:
    """Uncapped loop: keeps calling tools until artificial safety cutoff."""
    ledger = _ToolLedger()
    steps = 0
    while steps < max_sim_turns:
        steps += 1
        # Model keeps asking to charge_card without idempotency key due to ambiguous state
        ledger.run_tool("charge_card", {"order_id": "ord_42"}, idempotency_key=None)
    return {
        "steps_executed": steps,
        "side_effects_count": len(ledger.executed_side_effects),
        "terminated_cleanly": False,
    }


def _fixed_agent_loop(max_steps: int = 6) -> dict[str, Any]:
    """Bounded loop with max_steps, idempotency keys, per-tool timeout guard, and state checks."""
    ledger = _ToolLedger()
    steps = 0
    status = "completed"
    model_responses = [
        {"status": "completed", "refusal": None, "tool_calls": [("charge_card", {"order_id": "ord_42"})]},
        {"status": "completed", "refusal": None, "tool_calls": [("charge_card", {"order_id": "ord_42"})]},  # duplicate retry
        {"status": "completed", "refusal": None, "tool_calls": [("slow_search", {"q": "policy"})]},
        {"status": "incomplete", "refusal": None, "tool_calls": []},
    ]

    for resp in model_responses:
        if steps >= max_steps:
            status = "stopped_max_steps"
            break
        if resp.get("refusal"):
            status = "handled_refusal"
            break
        if resp.get("status") == "incomplete":
            status = "handled_incomplete"
            break
        tool_calls = resp.get("tool_calls") or []
        if not tool_calls:
            status = "completed"
            break
        steps += 1
        for idx, (tool_name, args) in enumerate(tool_calls):
            idem_key = f"ord_42:{tool_name}" if tool_name == "charge_card" else f"step_{steps}_{idx}"
            tool_res = ledger.run_tool(tool_name, args, idempotency_key=idem_key)
            if tool_res.get("timed_out"):
                # Return structured tool timeout error to model instead of hanging
                continue

    return {
        "steps_executed": steps,
        "side_effects_count": len(ledger.executed_side_effects),
        "terminated_cleanly": True,
        "final_status": status,
    }


def run() -> dict[str, Any]:
    """Compare unbounded vs. guardrailed agentic tool loop."""
    return {
        "lab": "03_bounded_tool_loop",
        "title": "Bounded Agentic Tool Loop",
        "broken": _broken_agent_loop(),
        "fixed": _fixed_agent_loop(),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
