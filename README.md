# AI Systems Interview Lab (6 Runnable LLM Production Failure Modes)

> **Full 21-question OpenAI API coding & system design guide, architecture diagrams & 300+ AI/ML interview questions:** https://www.educatum.com/interview-questions/openai-api/
>
> **Free LLM VRAM, KV-Cache & Decode Roofline Calculator:** https://www.educatum.com/tools/llm-vram-calculator/

After putting together a set of production OpenAI API & LLM systems interview questions, I noticed most engineers trip over the exact same 6 production failure modes—and reading static snippets isn't enough to internalize them.

So I built 6 small, deterministic, **zero-API-key** Python labs where you can run the **BROKEN** vs. **FIXED** implementations side by side in under 2 seconds.

---

## 30-Second Quickstart (Python 3.10+, Zero Dependencies)

```bash
git clone https://github.com/humble-cat-ai-systems/ai-systems-interview-lab.git
cd ai-systems-interview-lab
python3 run_lab.py
```

Run a single lab:

```bash
python3 run_lab.py 1
```

Run the test suite:

```bash
python3 -m unittest discover -s tests -v
```

*(Uses Python 3.10+ stdlib only; automatically uses `tiktoken` for token counts if installed, otherwise a deterministic ~4 chars/token heuristic.)*

---

## The 6 Labs

| # | Lab | What Breaks in Production | What the Fix Demonstrates |
| :---: | :--- | :--- | :--- |
| **01** | `labs/01_prompt_caching_trap.py` | Dynamic `timestamp` / `user_id` at the top of a `>=1,024`-token prompt drops prefix cache hits to `0%` | Static instructions + tool schemas first, dynamic context last (`75%+` cached) |
| **02** | `labs/02_429_retry_storm.py` | Blindly retrying all `429`s hammers org-level `insufficient_quota` forever | Error-code inspection, separate billing org/provider failover, `Retry-After` + full jitter |
| **03** | `labs/03_bounded_tool_loop.py` | Unbounded `while tool_calls:` loops burn budget or duplicate side effects on retry | Hard `max_steps` cap, per-tool timeouts, idempotency keys, `refusal`/`incomplete` checks |
| **04** | `labs/04_preflight_token_budget.py` | Counting only `system + user` overflows once verbose JSON tool schemas + `max_output_tokens` are included | Full pre-flight budgeting + deterministic oldest-turn trimming |
| **05** | `labs/05_stream_drop_and_truncation.py` | Retrying mid-stream SSE drops restarts answers; `HTTP 200` with `finish_reason="length"` crashes `json.loads()` | Disarm retry after first content delta; guard `status="incomplete"` / `finish_reason="length"` |
| **06** | `labs/06_concurrent_budget_reservation.py` | Polling a shared org balance across concurrent workers overspends due to settlement races | Atomic pre-dispatch reservation `(in + max_out) * attempts` + post-call reconciliation |

---

## Learn With Your AI Coding Agent

Prefer interactive practice? Open this repo in **Claude Code**, **Cursor**, **Antigravity**, or **Codex** and paste:

> *"Read `AI_INTERVIEWER_AGENT.md` and run a 30-minute mock AI Systems interview with me using the 6 labs."*

Your coding agent will act as a Staff AI Systems Interviewer—hiding the fixes until you diagnose the root cause and defend the production tradeoffs.

---

## License

MIT — see [LICENSE](LICENSE).
