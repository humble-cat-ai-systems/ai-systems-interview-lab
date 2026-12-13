# 30-Question AI Systems Interview Self-Check

Use this checklist before an AI / ML Systems or LLM Platform round. Check off a question only if you can explain the **failure mode, exact formula or API behavior, and production tradeoff** without notes.

Pair it with:
- `python3 run_lab.py` (to test the 6 core API/budget failure modes locally)
- `AI_INTERVIEWER_AGENT.md` (to have your coding agent drill you on any unchecked item)

---

## Track 1: LLM API, Structured Outputs & Agent Reliability (8 Questions)

- [ ] **1. Why does Prompt Caching silently drop to 0% when dynamic context is placed at the top?**
  *Interviewer signal:* Automatic prefix caching requires an exact `>= 1,024`-token static prefix in 128-token blocks; timestamps, user IDs, or RAG snippets before static instructions/tool schemas bust every block.
- [ ] **2. How do you avoid double-counting `cached_tokens` in billing and cost telemetry?**
  *Interviewer signal:* `cached_tokens` is a subset of `input_tokens` (`prompt_tokens` in Chat Completions), so uncached tokens equal `input_tokens - cached_tokens`.
- [ ] **3. Why does a second API key in the same org still fail on `insufficient_quota` 429s?**
  *Interviewer signal:* Prepaid credits and tier quotas are org-level; fail fast on `insufficient_quota` and fail over to a separate billing org or secondary provider while reserving `Retry-After` + jitter for transient `429`/`5xx`.
- [ ] **4. Why do `tiktoken` checks on `system + history + user` still trigger context-limit errors?**
  *Interviewer signal:* Production payloads also consume tokens for JSON tool definitions, per-message framing, multimodal inputs, and `max_output_tokens` reservation.
- [ ] **5. Why is retrying an SSE stream after 200 tokens dangerous, and what should the UI do instead?**
  *Interviewer signal:* Naive retries duplicate or restart the answer mid-sentence; disarm auto-retry after the first content delta, render the partial text, and offer a manual retry.
- [ ] **6. How can `HTTP 200` with Structured Outputs still crash downstream `json.loads()`?**
  *Interviewer signal:* Truncation returns `HTTP 200` with `status="incomplete"` (`incomplete_details`) in Responses API or `finish_reason="length"` in Chat Completions—check completion status and `refusal` before parsing.
- [ ] **7. What 4 guardrails keep an agentic `while tool_calls:` loop from burning budget or hanging?**
  *Interviewer signal:* Hard `max_steps` cap, real per-tool execution timeouts, argument-derived idempotency keys for side-effecting tools, and explicit `refusal`/`incomplete` termination.
- [ ] **8. Why does polling a shared org balance fail under 8 concurrent workers?**
  *Interviewer signal:* Settlement latency creates a race window; use atomic pre-dispatch reservations `(worst_case_in + max_out) * max_attempts` with short-TTL lease expiry and post-call reconciliation.

> **Full 21-question OpenAI API coding & system design guide (with Python patterns & architecture diagrams):** https://www.educatum.com/interview-questions/openai-api/

---

## Track 2: LLM Inference, KV-Cache & Hardware Roofline (8 Questions)

- [ ] **9. Why does a 32B `Q4_K_M` model (~18.6 GiB weights) OOM on a 24 GB GPU at 32K context?**
  *Interviewer signal:* FP16 KV-cache adds ~8 GiB at 32K (batch=1) plus ~1.5 GiB CUDA/runtime workspace buffers, pushing total memory past ~23.9 GiB usable VRAM.
- [ ] **10. Why do you subtract `ECC/OS` reserves and use binary GiB (`2^30`) instead of `10^9`?**
  *Interviewer signal:* A 7.4% GiB-vs-GB mismatch plus driver/ECC reserves (`~0.5–12 GiB` depending on GPU) and macOS `~75%` wired GPU limits (`>= 48 GB` Apple Silicon) explain most "should have fit" OOMs.
- [ ] **11. How does DeepSeek MLA cut KV-cache memory by ~50×+ compared to MHA?**
  *Interviewer signal:* Projects K/V into a shared compressed latent vector (`d_c = 512`) plus a decoupled RoPE key (`d_rope = 64`), storing `576` scalars/layer/token instead of separate K and V heads.
- [ ] **12. Why does pure Tensor Parallelism (`TP > 1`) replicate MLA KV-cache across ranks?**
  *Interviewer signal:* MLA has a single shared latent head, so splitting attention heads across `TP` GPUs replicates the latent KV per rank unless paired with DP-Attention + Expert Parallelism (EP).
- [ ] **13. Why is single-stream (`B = 1`) autoregressive decode memory-bandwidth bound, and when does it flip?**
  *Interviewer signal:* Arithmetic intensity at `B = 1` is ~`2 FLOPs/byte` (well below GPU ridge points); scaling batch size `B` amortizes weight loads until compute-bound, while MoE `B > 1` routes to more unique experts (`N(1 - (1 - k/N)^B)`).
- [ ] **14. How does FlashAttention cut HBM traffic without changing mathematical attention outputs?**
  *Interviewer signal:* Tiles `Q, K, V` into on-chip SRAM and uses online softmax rescaling so the `N x N` attention matrix is never materialized in HBM.
- [ ] **15. What specific bottleneck does PagedAttention solve in vLLM?**
  *Interviewer signal:* Eliminates internal/external KV-cache fragmentation via fixed-size non-contiguous KV blocks and a block table, raising effective batch concurrency and enabling prefix sharing.
- [ ] **16. When does speculative decoding stop helping (or even hurt) throughput?**
  *Interviewer signal:* Great when memory-bandwidth bound with high draft acceptance rate; loses speedup at high batch sizes (compute-bound) or when target verification cost outweighs draft savings.

> **Interactive VRAM, KV-Cache & Decode Roofline Calculator (NVIDIA, AMD & Apple Silicon) + Deep Dives:** https://www.educatum.com/tools/llm-vram-calculator/ · https://www.educatum.com/interview-questions/llm-genai/

---

## Track 3: Distributed Training, HF Stack & Post-Training (7 Questions)

- [ ] **17. Why does mixed-precision BF16 AdamW full fine-tuning need ~16+ bytes per trainable parameter before activations?**
  *Interviewer signal:* `2` B BF16 weights + `2` B grads + `4` B FP32 master weights + `8` B AdamW momentum/variance (`m, v`), before activation checkpoints.
- [ ] **18. Compare ZeRO-1, ZeRO-2, ZeRO-3 / FSDP — what communication collectives run per step?**
  *Interviewer signal:* ZeRO-3/FSDP shards params, grads, and optimizer states, trading an extra `All-Gather` in forward/backward and `Reduce-Scatter` for grads against per-GPU memory.
- [ ] **19. What is the exact communication volume of Tensor Parallelism + Sequence Parallelism per Transformer layer?**
  *Interviewer signal:* `2 All-Gather` + `2 Reduce-Scatter` across activations (plus `All-Reduce` if without SP), requiring high-bandwidth intra-node NVLink/Infinity Fabric rather than PCIe/Ethernet.
- [ ] **20. How do `transformers` `device_map="auto"`, `accelerate`, and FSDP differ in scaling behavior?**
  *Interviewer signal:* Naive pipeline splitting (`device_map="auto"`) leaves GPUs idle sequentially; FSDP/DDP replicates/shards across ranks for true data-parallel throughput.
- [ ] **21. Why does `safetensors` loading beat `pickle` in production serving and training?**
  *Interviewer signal:* Zero-copy `mmap`, deterministic tensor header layout, and no arbitrary code execution (`__reduce__`) on untrusted checkpoints.
- [ ] **22. Why do packed `INT4`/`AWQ`/`GPTQ` checkpoints confuse naive parameter-count estimators?**
  *Interviewer signal:* Packing 8×4-bit weights into `int32` (or 2× into `uint8`) shrinks stored tensor element counts by `2×–8×`, underreporting true parameter counts if read naively.
- [ ] **23. Compare SFT, DPO, and GRPO/PPO — when does each break in post-training?**
  *Interviewer signal:* SFT struggles with preference margins/negatives; DPO is sensitive to out-of-distribution drift (`beta` tuning, no online reward); GRPO/PPO need verifiable rewards or a calibrated reward model to prevent reward hacking.

> **Hugging Face Stack, Distributed Training & ML Systems Interview Questions:** https://www.educatum.com/interview-questions/by-company/hugging-face/

---

## Track 4: RAG, Retrieval, Evals & Production System Design (7 Questions)

- [ ] **24. Why does pure dense-vector RAG fail on exact error codes, SKUs, and acronyms?**
  *Interviewer signal:* Bi-encoders compress exact lexical tokens into smooth embeddings; pair BM25 lexical search with dense retrieval via Reciprocal Rank Fusion (RRF) + cross-encoder reranking.
- [ ] **25. How do you design an eval gate that catches prompt/model regressions before production?**
  *Interviewer signal:* Separate golden offline regression sets (run via Batch API for 50% cost savings) from online canary telemetry, and track structured-output refusal/truncation rates alongside task accuracy.
- [ ] **26. What breaks when chunking technical docs strictly by fixed 512-token windows?**
  *Interviewer signal:* Splits code blocks, tables, and section headers from their context; use structure-aware chunking with parent-document expansion or contextual headers.
- [ ] **27. How do you debug a RAG pipeline when answer quality drops — retrieval vs. generation?**
  *Interviewer signal:* Measure `Recall@k` / `MRR` on ground-truth chunks separately from faithfulness/groundedness on retrieved context so you don't tune prompts to fix a broken retriever.
- [ ] **28. How do you prevent prompt injection in an agent with write/billing tools?**
  *Interviewer signal:* Isolate untrusted retrieved text from developer instructions, enforce least-privilege tool schemas, validate arguments server-side, and require human confirmation or policy checks on destructive actions.
- [ ] **29. When should an offline workload use the Batch API instead of real-time endpoints?**
  *Interviewer signal:* Evals, backfills, and document enrichment that tolerate a 24h SLA get a flat 50% discount and stay completely isolated from real-time RPM/TPM rate limits.
- [ ] **30. How do you design multi-region LLM failover without breaking prompt caching or compliance?**
  *Interviewer signal:* Route sticky tenant traffic to a primary region/provider to keep prefix caches warm, and fail over on `insufficient_quota` or sustained `5xx` to a secondary billing org or provider with compatible schemas.

> **Engineering AI Agents (CS329Z) & Top AI Companies Interview Guides:** https://www.educatum.com/learn/engineering-ai-agents/ · https://www.educatum.com/interview-questions/top-ai-companies/
