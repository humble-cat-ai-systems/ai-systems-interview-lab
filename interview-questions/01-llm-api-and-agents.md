# 01 · LLM API, Structured Outputs & Agent Reliability (8 Questions)

- [ ] **1. Why does Prompt Caching silently drop to 0% when dynamic context is placed at the top?** *(See `../labs/01_prompt_caching_trap.py`)*
  *Interviewer signal:* Automatic prefix caching requires an exact `>= 1,024`-token static prefix in 128-token blocks; timestamps, user IDs, or RAG snippets before static instructions/tool schemas bust every block.
- [ ] **2. How do you avoid double-counting `cached_tokens` in billing and cost telemetry?**
  *Interviewer signal:* `cached_tokens` is a subset of `input_tokens` (`prompt_tokens` in Chat Completions), so uncached tokens equal `input_tokens - cached_tokens`.
- [ ] **3. Why does a second API key in the same org still fail on `insufficient_quota` 429s?** *(See `../labs/02_429_retry_storm.py`)*
  *Interviewer signal:* Prepaid credits and tier quotas are org-level; fail fast on `insufficient_quota` and fail over to a separate billing org or secondary provider while reserving `Retry-After` + jitter for transient `429`/`5xx`.
- [ ] **4. Why do `tiktoken` checks on `system + history + user` still trigger context-limit errors?** *(See `../labs/04_preflight_token_budget.py`)*
  *Interviewer signal:* Production payloads also consume tokens for JSON tool definitions, per-message framing, multimodal inputs, and `max_output_tokens` reservation.
- [ ] **5. Why is retrying an SSE stream after 200 tokens dangerous, and what should the UI do instead?** *(See `../labs/05_stream_drop_and_truncation.py`)*
  *Interviewer signal:* Naive retries duplicate or restart the answer mid-sentence; disarm auto-retry after the first content delta, render the partial text, and offer a manual retry.
- [ ] **6. How can `HTTP 200` with Structured Outputs still crash downstream `json.loads()`?** *(See `../labs/05_stream_drop_and_truncation.py`)*
  *Interviewer signal:* Truncation returns `HTTP 200` with `status="incomplete"` (`incomplete_details`) in Responses API or `finish_reason="length"` in Chat Completions—check completion status and `refusal` before parsing.
- [ ] **7. What 4 guardrails keep an agentic `while tool_calls:` loop from burning budget or hanging?** *(See `../labs/03_bounded_tool_loop.py`)*
  *Interviewer signal:* Hard `max_steps` cap, real per-tool execution timeouts, argument-derived idempotency keys for side-effecting tools, and explicit `refusal`/`incomplete` termination.
- [ ] **8. Why does polling a shared org balance fail under 8 concurrent workers?** *(See `../labs/06_concurrent_budget_reservation.py`)*
  *Interviewer signal:* Settlement latency creates a race window; use atomic pre-dispatch reservations `(worst_case_in + max_out) * max_attempts` with short-TTL lease expiry and post-call reconciliation.

---

*Extended write-ups and architecture diagrams: [OpenAI API Interview Guide](https://www.educatum.com/interview-questions/openai-api/).*
