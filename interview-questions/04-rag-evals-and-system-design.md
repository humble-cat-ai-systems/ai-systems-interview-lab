# 04 · RAG, Retrieval, Evals & Production System Design (7 Questions)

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

---

*Extended notes: [Engineering AI Agents Notes](https://www.educatum.com/learn/engineering-ai-agents/) · [Top AI Companies Guides](https://www.educatum.com/interview-questions/top-ai-companies/).*
