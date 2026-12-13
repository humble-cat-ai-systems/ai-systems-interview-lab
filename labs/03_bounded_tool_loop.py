"""Lab 03: Unbounded Agentic Tool Loop vs. Guardrailed Execution.

Demonstrates how an unguarded `while response.tool_calls` loop hangs or burns
budget, and how enforcing max_steps, real per-tool timeouts (ThreadPoolExecutor),
argument-derived idempotency keys, and explicit refusal/incomplete checks keeps
agents safe.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class _ToolLedger:
    def __init__(self) -> None:
        self.executed_side_effects: list[str] = []
        self._seen_idempotency_keys: set[str] = set()

    def _dispatch_raw(self, name: str, args: dict[str, Any], idempotency_key: str | None) -> dict[str, Any]:
        if name == "charge_card":
            if idempotency_key and idempotency_key in self._seen_idempotency_keys:
                return {"status": "deduped", "charged": False}
            if idempotency_key:
                self._seen_idempotency_keys.add(idempotency_key)
            self.executed_side_effects.append(str(args.get("order_id", "unknown")))
            return {"status": "charged", "charged": True}
        if name == "slow_search":
            time.sleep(0.12)  # Simulates hanging downstream dependency
            return {"status": "ok", "results": []}
        return {"status": "ok"}

    def run_tool(
        self,
        name: str,
        args: dict[str, Any],
        idempotency_key: str | None = None,
        timeout_s: float | None = None,
    ) -> dict[str, Any]:
        if timeout_s is None:
            return self._dispatch_raw(name, args, idempotency_key)

        pool = ThreadPoolExecutor(max_workers=1)
        future = pool.submit(self._dispatch_raw, name, args, idempotency_key)
        try:
            return future.result(timeout=timeout_s)
        except FuturesTimeoutError:
            return {"status": "timeout_error", "timed_out": True, "timeout_s": timeout_s}
        finally:
            pool.shutdown(wait=False, cancel_futures=True)


def _derive_idempotency_key(tool_name: str, args: dict[str, Any]) -> str:
    canonical = json.dumps(args, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]
    order_part = args.get("order_id", digest)
    return f"{tool_name}:{order_part}:{digest}"


def _broken_agent_loop(max_sim_turns: int = 20) -> dict[str, Any]:
    """Uncapped loop: keeps calling tools until artificial safety cutoff."""
    ledger = _ToolLedger()
    steps = 0
    while steps < max_sim_turns:
        steps += 1
        ledger.run_tool("charge_card", {"order_id": "ord_42"}, idempotency_key=None)
    return {
        "steps_executed": steps,
        "side_effects_count": len(ledger.executed_side_effects),
        "terminated_cleanly": False,
    }


def _fixed_agent_loop(max_steps: int = 4, model_responses: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Bounded loop with max_steps, real per-tool timeout, derived idempotency keys, and state guards."""
    ledger = _ToolLedger()
    steps = 0
    timed_out_tools = 0
    status = "completed"

    responses = model_responses or [
        {"status": "completed", "refusal": None, "tool_calls": [("charge_card", {"order_id": "ord_42"})]},
        {"status": "completed", "refusal": None, "tool_calls": [("charge_card", {"order_id": "ord_42"})]},
        {"status": "completed", "refusal": None, "tool_calls": [("charge_card", {"order_id": "ord_99"})]},
        {"status": "completed", "refusal": None, "tool_calls": [("slow_search", {"q": "refund policy"})]},
        {"status": "completed", "refusal": None, "tool_calls": [("slow_search", {"q": "would exceed max_steps"})]},
    ]

    for resp in responses:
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
        if steps >= max_steps:
            status = "stopped_max_steps"
            break
        steps += 1
        for tool_name, args in tool_calls:
            idem_key = _derive_idempotency_key(tool_name, args)
            tool_res = ledger.run_tool(tool_name, args, idempotency_key=idem_key, timeout_s=0.03)
            if tool_res.get("timed_out"):
                timed_out_tools += 1

    return {
        "steps_executed": steps,
        "side_effects_count": len(ledger.executed_side_effects),
        "timed_out_tools_caught": timed_out_tools,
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
