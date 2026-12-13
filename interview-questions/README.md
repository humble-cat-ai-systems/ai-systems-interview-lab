# AI Systems & ML Interview Questions (50-Question Self-Check)

50 Staff/MLE-bar interview questions split across 5 tracks. Check off a question only if you can explain the **failure mode, exact formula or API behavior, and production tradeoff** without notes.

| Track | File | Focus | Questions |
| :---: | :--- | :--- | :---: |
| **01** | [01-llm-api-and-agents.md](01-llm-api-and-agents.md) | LLM API, Prompt Caching, 429s, Tool Loops & Budgets *(paired with `labs/`)* | 8 |
| **02** | [02-inference-and-kv-cache.md](02-inference-and-kv-cache.md) | KV-Cache, DeepSeek MLA, FlashAttention, PagedAttention & Roofline | 8 |
| **03** | [03-distributed-training-and-hf.md](03-distributed-training-and-hf.md) | FSDP/ZeRO, TP+SP, Safetensors, Packed Quant & Post-Training | 7 |
| **04** | [04-rag-evals-and-system-design.md](04-rag-evals-and-system-design.md) | Hybrid RAG, Chunking, Golden Evals, Prompt Injection & Failover | 7 |
| **05** | [05-canonical-ml-fundamentals.md](05-canonical-ml-fundamentals.md) | Loss Functions, Regularization, Trees, Calibration, Norms & Optimization | 20 |

Pair this folder with:
- `python3 ../run_lab.py` to reproduce the 6 API & budget failure modes locally
- `../AI_INTERVIEWER_AGENT.md` to have your coding agent drill you on any unchecked item
