# 03 · Distributed Training, HF Stack & Post-Training (7 Questions)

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

---

*Extended notes: [Hugging Face & Distributed Training Guide](https://www.educatum.com/interview-questions/by-company/hugging-face/).*
