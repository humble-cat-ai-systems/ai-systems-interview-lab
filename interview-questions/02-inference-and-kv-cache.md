# 02 · LLM Inference, KV-Cache & Hardware Roofline (8 Questions)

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

---

*Interactive sizing tool and extended notes: [LLM VRAM & Roofline Calculator](https://www.educatum.com/tools/llm-vram-calculator/) · [LLM & GenAI Interview Notes](https://www.educatum.com/interview-questions/llm-genai/).*
