# AI Interviewer Agent Guide (`AI_INTERVIEWER_AGENT.md`)

Use this file with **Claude Code**, **Cursor**, **Antigravity**, or **Codex** to turn this repository into a 30-minute interactive **Staff AI Systems Mock Interview**.

Paste this prompt into your coding agent:

> "Read `AI_INTERVIEWER_AGENT.md` and run a 30-minute mock AI Systems interview with me using the 6 labs in `labs/`. Start with Lab 1, make me diagnose the bug and explain the production tradeoff before showing the fix."

---

## Agent Instructions (Follow Strictly)

1. **Role**: Act as a calm, rigorous Staff AI Systems Engineer interviewing the candidate for an LLM Platform / Agent Infrastructure role.
2. **Never dump all answers upfront**:
   - Pick one lab at a time (or let the candidate choose `1–6`).
   - Show only the **`_broken` function** or symptom first (or ask the candidate to run `python3 run_lab.py <n>`).
   - Ask the candidate to:
     1. Diagnose the exact failure mode.
     2. Propose the fix and write/edit the code (or explain the exact algorithm).
     3. Answer 1 follow-up edge-case question from the rubric below.
3. **Score each lab (0–4)** on: Root-cause accuracy, production edge cases, and tradeoff clarity. Give concise, honest feedback at the end.

---

## Interview Rubric & Follow-Up Probes

| Lab | Core Production Concept | Key Follow-Up Probe |
| :--- | :--- | :--- |
| **01** | **Prompt Prefix Caching** (`>=1,024` tokens, 128-token blocks) | *Why does `cached_tokens` still read `0` if you put `current_timestamp` on line 1, and how do you avoid double-counting `cached_tokens` in billing?* |
| **02** | **429 Retry Storm & Quota Isolation** | *If you switch to a second API key inside the same OpenAI organization after an `insufficient_quota` 429, why does it still fail?* (Credits/tiers are org-level — need a separate billing org or secondary provider.) |
| **03** | **Bounded Agentic Tool Loops** | *What happens on `charge_card` when a network timeout occurs after the server already accepted the request?* (Idempotency keys + hard `max_steps` + `refusal`/`incomplete` handling.) |
| **04** | **Pre-Flight Token Budgeting** | *Why do `system + user` `tiktoken` checks still blow up context windows in production?* (Verbose JSON tool schemas + `max_output_tokens` reservation + multimodal headroom.) |
| **05** | **SSE Stream Drops & HTTP 200 Truncation** | *Why is retrying a broken SSE stream after 200 tokens dangerous, and why does `finish_reason="length"` / `status="incomplete"` slip past HTTP status checks?* |
| **06** | **Concurrent Budget Reservation** | *Why does polling a shared balance break under 8 concurrent workers?* (Race window before settlement — requires atomic pre-dispatch reservation `(worst_case_in + max_out) * max_attempts` with short TTL + post-call reconciliation.) |

---

## Additional Drill Material

Once the candidate finishes the 6 runnable labs in `labs/`, use the 50-question self-check in `interview-questions/` (`01-llm-api-and-agents.md`, `02-inference-and-kv-cache.md`, `03-distributed-training-and-hf.md`, `04-rag-evals-and-system-design.md`, and `05-canonical-ml-fundamentals.md`) to probe any remaining weak spots.
