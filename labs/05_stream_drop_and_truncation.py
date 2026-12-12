"""Lab 05: Mid-Stream SSE Drops & HTTP 200 Truncation Traps.

Part A: Once an SSE stream has emitted tokens, a naive retry restarts the
generation from scratch (broken UX + double billing). Mark the stream
non-retryable after the first content delta and preserve partial output.

Part B: finish_reason="length" (Chat Completions) or status="incomplete"
(Responses API) both return HTTP 200 with truncated JSON. Checking status/
finish_reason before json.loads() prevents downstream parser crashes.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _simulate_stream_events(drop_after: int = 4) -> list[dict[str, Any]]:
    tokens = ["Prefix ", "caching ", "requires ", "1024 ", "static ", "tokens."]
    events: list[dict[str, Any]] = []
    for idx, tok in enumerate(tokens):
        if idx == drop_after:
            events.append({"type": "error", "error": "connection_reset_mid_stream"})
            break
        events.append({"type": "response.output_text.delta", "delta": tok})
    return events


def _broken_stream_consumer() -> dict[str, Any]:
    """Retries on connection drop even after tokens were streamed, duplicating partial text."""
    rendered = ""
    attempts = 0
    for _ in range(2):
        attempts += 1
        for ev in _simulate_stream_events():
            if ev["type"] == "response.output_text.delta":
                rendered += ev["delta"]
            elif ev["type"] == "error":
                break
    return {
        "attempts": attempts,
        "duplicated_output": rendered.count("Prefix caching") > 1,
        "rendered_preview": rendered,
    }


def _fixed_stream_consumer() -> dict[str, Any]:
    """Disarms automatic retry as soon as first content delta arrives; preserves partial text."""
    rendered = ""
    emitted_first_delta = False
    attempts = 0
    stream_interrupted = False

    while attempts < 2:
        attempts += 1
        for ev in _simulate_stream_events():
            if ev["type"] == "response.output_text.delta":
                emitted_first_delta = True
                rendered += ev["delta"]
            elif ev["type"] == "error":
                stream_interrupted = True
                break
        if emitted_first_delta or not stream_interrupted:
            break

    return {
        "attempts": attempts,
        "duplicated_output": rendered.count("Prefix caching") > 1,
        "preserved_partial": emitted_first_delta and stream_interrupted,
        "rendered_preview": rendered,
    }


def _simulate_http_200_truncated_response() -> dict[str, Any]:
    return {
        "http_status": 200,
        "status": "incomplete",  # Responses API
        "incomplete_details": {"reason": "max_output_tokens"},
        "choices": [{"finish_reason": "length"}],  # Chat Completions equivalent
        "output_text": '{"answer": "Use exponential backoff with full jitter',  # truncated JSON
    }


def _broken_payload_handler(resp: dict[str, Any]) -> dict[str, Any]:
    """Only checks HTTP 200 and blindly calls json.loads()."""
    if resp["http_status"] != 200:
        return {"ok": False, "error": "http_error"}
    try:
        json.loads(resp["output_text"])
        return {"ok": True}
    except json.JSONDecodeError as exc:
        return {"ok": False, "unhandled_json_crash": True, "error": str(exc)}


def _fixed_payload_handler(resp: dict[str, Any]) -> dict[str, Any]:
    """Checks status / incomplete_details / finish_reason before parsing JSON."""
    finish_reason = resp["choices"][0]["finish_reason"]
    if resp.get("status") == "incomplete" or finish_reason == "length":
        reason = resp.get("incomplete_details", {}).get("reason", finish_reason)
        return {"ok": False, "unhandled_json_crash": False, "handled_truncation_cleanly": True, "reason": reason}
    return {"ok": True, "data": json.loads(resp["output_text"])}


def run() -> dict[str, Any]:
    """Compare broken vs. fixed SSE stream drop & HTTP 200 truncation handling."""
    truncated = _simulate_http_200_truncated_response()
    return {
        "lab": "05_stream_drop_and_truncation",
        "title": "SSE Mid-Stream Drop & HTTP 200 Truncation",
        "broken": {
            "stream": _broken_stream_consumer(),
            "truncation": _broken_payload_handler(truncated),
        },
        "fixed": {
            "stream": _fixed_stream_consumer(),
            "truncation": _fixed_payload_handler(truncated),
        },
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
