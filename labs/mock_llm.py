"""Deterministic, zero-API-key simulator for LLM API production failure modes.

Models realistic token counting, 128-token prefix cache alignment (>=1,024 tokens),
transient 429 rate limits vs. org-level insufficient_quota errors, SSE stream drops,
HTTP 200 truncation (finish_reason="length" / status="incomplete"), and shared-org
budget contention.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import math
import threading
import time
from typing import Any


def count_tokens(text: str) -> int:
    """Count tokens using tiktoken when installed, otherwise a deterministic ~4 chars/token heuristic."""
    try:
        import tiktoken  # type: ignore

        enc = tiktoken.get_encoding("o200k_base")
        return len(enc.encode(text))
    except Exception:
        if not text:
            return 0
        return max(1, math.ceil(len(text) / 4))


class ApiError(Exception):
    """Simulated HTTP API error matching OpenAI API error codes."""

    def __init__(self, status_code: int, code: str, message: str, retry_after: float | None = None) -> None:
        super().__init__(f"HTTP {status_code} ({code}): {message}")
        self.status_code = status_code
        self.code = code
        self.message = message
        self.retry_after = retry_after


class PrefixCacheSimulator:
    """Simulates automatic prompt prefix caching (>=1,024 tokens, 128-token blocks)."""

    MIN_PREFIX_TOKENS = 1024
    BLOCK_TOKENS = 128
    UNCACHED_INPUT_PER_1M = 2.50
    CACHED_INPUT_PER_1M = 0.625  # 75% discount on cached input tokens

    def __init__(self) -> None:
        self._seen_blocks: set[tuple[int, str]] = set()

    def call(self, prompt_text: str) -> dict[str, Any]:
        words = prompt_text.split()
        total_tokens = count_tokens(prompt_text)
        if total_tokens < self.MIN_PREFIX_TOKENS:
            return {
                "input_tokens": total_tokens,
                "cached_tokens": 0,
                "uncached_tokens": total_tokens,
                "cost_usd": (total_tokens / 1_000_000) * self.UNCACHED_INPUT_PER_1M,
            }

        # Approximate 128-token block hashes over proportional word slices
        num_blocks = total_tokens // self.BLOCK_TOKENS
        words_per_block = max(1, len(words) // max(1, num_blocks))
        matched_blocks = 0
        prefix_chain = ""
        for idx in range(num_blocks):
            chunk = " ".join(words[idx * words_per_block : (idx + 1) * words_per_block])
            prefix_chain = hashlib.sha256(f"{prefix_chain}|{chunk}".encode("utf-8")).hexdigest()
            key = (idx, prefix_chain)
            if key in self._seen_blocks:
                matched_blocks += 1
            else:
                self._seen_blocks.add(key)

        cached_tokens = matched_blocks * self.BLOCK_TOKENS if matched_blocks * self.BLOCK_TOKENS >= self.MIN_PREFIX_TOKENS else 0
        cached_tokens = min(cached_tokens, total_tokens)
        uncached_tokens = total_tokens - cached_tokens
        cost_usd = (
            (uncached_tokens / 1_000_000) * self.UNCACHED_INPUT_PER_1M
            + (cached_tokens / 1_000_000) * self.CACHED_INPUT_PER_1M
        )
        return {
            "input_tokens": total_tokens,
            "cached_tokens": cached_tokens,
            "uncached_tokens": uncached_tokens,
            "cost_usd": round(cost_usd, 6),
        }


@dataclass
class SimulatedOrgLedger:
    """Thread-safe simulated prepaid org ledger with artificial race window for naive polling."""

    budget_usd: float
    spent_usd: float = 0.0
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def remaining_naive(self) -> float:
        # Read without reserving — concurrent workers all see stale balance
        return self.budget_usd - self.spent_usd

    def settle_direct(self, amount_usd: float) -> None:
        time.sleep(0.004)  # Realistic network/inference latency before billing settles
        with self._lock:
            self.spent_usd += amount_usd
