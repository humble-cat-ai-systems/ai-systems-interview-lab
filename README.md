# AI Systems Interview Lab (6 Runnable LLM Production Failure Modes)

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

*(Uses Python 3.10+ stdlib only; automatically uses `tiktoken` (`o200k_base`) if installed, otherwise a deterministic ~4 chars/token heuristic.)*

### Sample Output

```text
=== 01_prompt_caching_trap :: Silent Prompt Caching Bust ===
  [BROKEN] total_input_tokens=17185 | cached_tokens=0 | cache_hit_pct=0.0 | cost_usd=0.03437
  [FIXED ] total_input_tokens=17185 | cached_tokens=13312 | cache_hit_pct=77.5 | cost_usd=0.014402
...
=== 06_concurrent_budget_reservation :: Concurrent Budget Reservation & Settlement ===
  [BROKEN] budget_usd=1.0 | workers_dispatched=8 | actual_spent_usd=1.44 | overspent=True
  [FIXED ] budget_usd=1.0 | worst_case_hold_usd=0.25 | workers_dispatched=4 | workers_rejected_safely=4 | actual_spent_usd=0.72 | reserved_remaining_usd=0.0 | overspent=False
```

---

## The 6 Labs

| # | Lab | What Breaks in Production | What the Fix Demonstrates |
| :---: | :--- | :--- | :--- |
| **01** | `labs/01_prompt_caching_trap.py` | Dynamic `timestamp` / `user_id` at the top of a `>=1,024`-token prompt drops prefix cache hits to `0%` | Static instructions + deterministic tool schemas first, variable-length query last (`75%+` cached) |
| **02** | `labs/02_429_retry_storm.py` | Blindly retrying all `429`s hammers org-level `insufficient_quota` forever | Error-code inspection, separate billing org/provider failover, `Retry-After` + positive jitter |
| **03** | `labs/03_bounded_tool_loop.py` | Unbounded `while tool_calls:` loops hang or duplicate side effects on retry | Hard `max_steps` cap, real `ThreadPoolExecutor` per-tool timeout, derived idempotency keys, `refusal`/`incomplete` checks |
| **04** | `labs/04_preflight_token_budget.py` | Counting only conversation text (`system + history + user`) overflows once verbose JSON tool schemas + `max_output_tokens` are included | Full pre-flight budgeting (with message framing) + deterministic oldest-turn trimming |
| **05** | `labs/05_stream_drop_and_truncation.py` | Retrying mid-stream SSE drops restarts answers; `HTTP 200` with `status="incomplete"` or `finish_reason="length"` crashes `json.loads()` | Disarm retry after first content delta; guard both Responses API (`status`) and Chat Completions (`finish_reason`) |
| **06** | `labs/06_concurrent_budget_reservation.py` | Polling a shared org balance across concurrent workers overspends due to settlement races | Atomic pre-dispatch reservation `(in + max_out) * attempts` with short-TTL lease reclamation + settlement |

---

## 50-Question Interview Self-Check

Want to audit your readiness beyond the 6 labs? See **[interview-questions/](interview-questions/README.md)** for 50 Staff/MLE-bar questions split across 5 tracks:
- `interview-questions/01-llm-api-and-agents.md` (8 questions)
- `interview-questions/02-inference-and-kv-cache.md` (8 questions)
- `interview-questions/03-distributed-training-and-hf.md` (7 questions)
- `interview-questions/04-rag-evals-and-system-design.md` (7 questions)
- `interview-questions/05-canonical-ml-fundamentals.md` (20 questions)

---

## Repo Layout

```text
ai-systems-interview-lab/
├── README.md
├── AI_INTERVIEWER_AGENT.md              # Prompt & rubric for Claude Code / Cursor / Antigravity
├── run_lab.py                           # Zero-dependency CLI runner (all labs or 1..6)
├── labs/                                # 6 runnable BROKEN vs. FIXED production failure modes
│   ├── mock_llm.py
│   ├── 01_prompt_caching_trap.py
│   ├── 02_429_retry_storm.py
│   ├── 03_bounded_tool_loop.py
│   ├── 04_preflight_token_budget.py
│   ├── 05_stream_drop_and_truncation.py
│   └── 06_concurrent_budget_reservation.py
├── interview-questions/                 # 50-question self-check peer directory (5 tracks)
│   ├── README.md
│   ├── 01-llm-api-and-agents.md
│   ├── 02-inference-and-kv-cache.md
│   ├── 03-distributed-training-and-hf.md
│   ├── 04-rag-evals-and-system-design.md
│   └── 05-canonical-ml-fundamentals.md
├── tests/
│   └── test_labs.py
└── LICENSE
```

---

## Learn With Your AI Coding Agent

Prefer interactive practice? Open this repo in **Claude Code**, **Cursor**, **Antigravity**, or **Codex** and paste:

> *"Read `AI_INTERVIEWER_AGENT.md` and run a 30-minute mock AI Systems interview with me using the 6 labs."*

Your coding agent will act as a Staff AI Systems Interviewer—hiding the fixes until you diagnose the root cause and defend the production tradeoffs.

---

For longer written breakdowns or an interactive sizing tool, see the [extended interview notes](https://www.educatum.com/interview-questions/) and [LLM VRAM & Roofline calculator](https://www.educatum.com/tools/llm-vram-calculator/).

---

## License

MIT — see [LICENSE](LICENSE).
