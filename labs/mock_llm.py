"""Deterministic, zero-API-key simulator for LLM API production failure modes.

Models realistic token counting, fixed-stride 128-token prefix cache alignment
(>=1,024 tokens), transient 429 rate limits vs. org-level insufficient_quota
errors, SSE stream drops, HTTP 200 truncation (finish_reason="length" /
status="incomplete"), and shared-org budget contention.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import math
import threading
import time
from typing import Any


def count_tokens(text: str) -> int:
    """Count tokens using tiktoken (o200k_base) when installed, else ~4 chars/token heuristic."""
    try:
        import tiktoken  # type: ignore

        enc = tiktoken.get_encoding("o200k_base")
        return len(enc.encode(text))
    except Exception:
        if not text:
            return 0
        return max(1, math.ceil(len(text) / 4))


def _encode_blocks(prompt_text: str, block_tokens: int = 128) -> tuple[int, list[str]]:
    """Slice prompt into fixed prefix-only blocks so suffix length never shifts early blocks."""
    try:
        import tiktoken  # type: ignore

        enc = tiktoken.get_encoding("o200k_base")
        token_ids = enc.encode(prompt_text)
        total = len(token_ids)
        num_blocks = total // block_tokens
        blocks = [
            ",".join(str(t) for t in token_ids[i * block_tokens : (i + 1) * block_tokens])
            for i in range(num_blocks)
        ]
        return total, blocks
    except Exception:
        total = count_tokens(prompt_text)
        char_stride = block_tokens * 4  # 512 chars ~= 128 tokens
        num_blocks = len(prompt_text) // char_stride
        blocks = [prompt_text[i * char_stride : (i + 1) * char_stride] for i in range(num_blocks)]
        return total, blocks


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
    # GPT-4.1-style pricing: $2.00 / 1M uncached input, $0.50 / 1M cached (75% discount)
    UNCACHED_INPUT_PER_1M = 2.00
    CACHED_INPUT_PER_1M = 0.50

    def __init__(self) -> None:
        self._seen_blocks: set[tuple[int, str]] = set()

    def call(self, prompt_text: str) -> dict[str, Any]:
        total_tokens, blocks = _encode_blocks(prompt_text, self.BLOCK_TOKENS)
        if total_tokens < self.MIN_PREFIX_TOKENS:
            return {
                "input_tokens": total_tokens,
                "cached_tokens": 0,
                "uncached_tokens": total_tokens,
                "cost_usd": round((total_tokens / 1_000_000) * self.UNCACHED_INPUT_PER_1M, 6),
            }

        matched_blocks = 0
        prefix_still_matching = True
        prefix_chain = ""
        for idx, block in enumerate(blocks):
            prefix_chain = hashlib.sha256(f"{prefix_chain}|{block}".encode("utf-8")).hexdigest()
            key = (idx, prefix_chain)
            if key in self._seen_blocks:
                if prefix_still_matching:
                    matched_blocks += 1
            else:
                prefix_still_matching = False
                self._seen_blocks.add(key)

        cached_tokens = (
            matched_blocks * self.BLOCK_TOKENS
            if matched_blocks * self.BLOCK_TOKENS >= self.MIN_PREFIX_TOKENS
            else 0
        )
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
