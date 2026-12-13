"""Lab 05: Mid-Stream SSE Drops & HTTP 200 Truncation Traps.

Part A: Once an SSE stream has emitted tokens, a naive retry restarts the
generation from scratch (broken UX + double billing). Mark the stream
non-retryable after the first content delta and preserve partial output.

Part B: status="incomplete" (Responses API, no `choices` key) and
finish_reason="length" (Chat Completions) both return HTTP 200 with truncated
JSON. Guarding both schemas before json.loads() prevents downstream crashes.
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
        stream_interrupted = False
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


def _simulate_responses_api_truncated() -> dict[str, Any]:
    return {
        "http_status": 200,
        "status": "incomplete",
        "incomplete_details": {"reason": "max_output_tokens"},
        "output_text": '{"answer": "Use exponential backoff with full jitter',
    }


def _simulate_chat_completions_truncated() -> dict[str, Any]:
    return {
        "http_status": 200,
        "choices": [
            {
                "finish_reason": "length",
                "message": {"content": '{"answer": "Use exponential backoff with full jitter'},
            }
        ],
    }


def _extract_text(resp: dict[str, Any]) -> str:
    if "output_text" in resp:
        return str(resp["output_text"])
    choices = resp.get("choices") or []
    if choices:
        return str((choices[0].get("message") or {}).get("content", ""))
    return ""


def _broken_payload_handler(resp: dict[str, Any]) -> dict[str, Any]:
    """Only checks HTTP 200 and blindly calls json.loads()."""
    if resp.get("http_status") != 200:
        return {"ok": False, "error": "http_error"}
    try:
        json.loads(_extract_text(resp))
        return {"ok": True}
    except json.JSONDecodeError as exc:
        return {"ok": False, "unhandled_json_crash": True, "error": str(exc)}


def _fixed_payload_handler(resp: dict[str, Any]) -> dict[str, Any]:
    """Safely inspects Responses API (`status`) and Chat Completions (`finish_reason`) before json.loads()."""
    choices = resp.get("choices") or []
    finish_reason = choices[0].get("finish_reason") if choices else None

    if resp.get("status") == "incomplete" or finish_reason == "length":
        reason = (resp.get("incomplete_details") or {}).get("reason", finish_reason)
        return {"ok": False, "unhandled_json_crash": False, "handled_truncation_cleanly": True, "reason": reason}

    return {"ok": True, "data": json.loads(_extract_text(resp))}


def run() -> dict[str, Any]:
    """Compare broken vs. fixed SSE stream drop & HTTP 200 truncation handling."""
    responses_trunc = _simulate_responses_api_truncated()
    chat_trunc = _simulate_chat_completions_truncated()
    return {
        "lab": "05_stream_drop_and_truncation",
        "title": "SSE Mid-Stream Drop & HTTP 200 Truncation",
        "broken": {
            "stream": _broken_stream_consumer(),
            "responses_truncation": _broken_payload_handler(responses_trunc),
            "chat_truncation": _broken_payload_handler(chat_trunc),
        },
        "fixed": {
            "stream": _fixed_stream_consumer(),
            "responses_truncation": _fixed_payload_handler(responses_trunc),
            "chat_truncation": _fixed_payload_handler(chat_trunc),
        },
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
