"""Lab 02: 429 Retry Storm vs. Quota Isolation & Full Jitter Backoff.

Demonstrates why blindly retrying every HTTP 429 hammers org-level
insufficient_quota failures forever, and how inspecting the error code,
honoring Retry-After, applying full jitter, and failing over to a separate
billing org / secondary provider stops the storm.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from typing import Any

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from labs.mock_llm import ApiError


def _simulate_endpoint(attempt: int, scenario: str) -> dict[str, Any]:
    if scenario == "quota_exhausted":
        raise ApiError(429, "insufficient_quota", "You exceeded your current quota.")
    if scenario == "transient_rate_limit":
        if attempt < 2:
            raise ApiError(429, "rate_limit_exceeded", "TPM limit reached.", retry_after=1.5)
        return {"ok": True, "provider": "primary"}
    return {"ok": True, "provider": "primary"}


def _broken_call(scenario: str, max_retries: int = 5) -> dict[str, Any]:
    """Blindly retries every 429 without checking error.code or honoring Retry-After."""
    attempts = 0
    total_backoff_s = 0.0
    for attempt in range(max_retries + 1):
        attempts += 1
        try:
            res = _simulate_endpoint(attempt, scenario)
            return {"ok": True, "attempts": attempts, "backoff_s": total_backoff_s, **res}
        except ApiError as err:
            if err.status_code == 429 and attempt < max_retries:
                total_backoff_s += 0.25 * (2**attempt)  # No jitter, ignores Retry-After & code
                continue
            return {"ok": False, "attempts": attempts, "backoff_s": total_backoff_s, "error": err.code}
    return {"ok": False, "attempts": attempts, "backoff_s": total_backoff_s}


def _fixed_call(scenario: str, max_retries: int = 4, rng: random.Random | None = None) -> dict[str, Any]:
    """Fail-fast on insufficient_quota (failover to secondary org/provider), full jitter on transient 429."""
    rng = rng or random.Random(42)
    attempts = 0
    total_backoff_s = 0.0
    for attempt in range(max_retries + 1):
        attempts += 1
        try:
            res = _simulate_endpoint(attempt, scenario)
            return {"ok": True, "attempts": attempts, "backoff_s": round(total_backoff_s, 3), **res}
        except ApiError as err:
            if err.code == "insufficient_quota":
                # Fail fast: another key in the same org shares the same quota wall;
                # route to a separate billing org or secondary provider.
                return {
                    "ok": True,
                    "attempts": attempts,
                    "backoff_s": 0.0,
                    "provider": "secondary_provider_fallback",
                    "failover_reason": err.code,
                }
            if err.status_code in (429, 500, 502, 503) and attempt < max_retries:
                base_wait = min(8.0, 0.5 * (2**attempt))
                jittered = rng.uniform(0.0, base_wait)
                wait_s = max(err.retry_after or 0.0, jittered)
                total_backoff_s += wait_s
                continue
            return {"ok": False, "attempts": attempts, "backoff_s": round(total_backoff_s, 3), "error": err.code}
    return {"ok": False, "attempts": attempts, "backoff_s": round(total_backoff_s, 3)}


def run() -> dict[str, Any]:
    """Compare broken vs. fixed handling across quota exhaustion and transient 429s."""
    broken_quota = _broken_call("quota_exhausted")
    fixed_quota = _fixed_call("quota_exhausted")
    broken_transient = _broken_call("transient_rate_limit")
    fixed_transient = _fixed_call("transient_rate_limit")

    return {
        "lab": "02_429_retry_storm",
        "title": "429 Retry Storm vs. Quota Isolation",
        "broken": {
            "quota_exhausted_attempts": broken_quota["attempts"],
            "quota_exhausted_ok": broken_quota["ok"],
            "transient_honored_retry_after": False,
        },
        "fixed": {
            "quota_exhausted_attempts": fixed_quota["attempts"],
            "quota_exhausted_ok": fixed_quota["ok"],
            "quota_failover_provider": fixed_quota["provider"],
            "transient_attempts": fixed_transient["attempts"],
            "transient_backoff_s": fixed_transient["backoff_s"],
            "transient_honored_retry_after": fixed_transient["backoff_s"] >= 3.0,
        },
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
