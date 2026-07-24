# Backlog

This file collects loose ideas, tasks, and things not to forget while working on this project.

- Explore production-grade serving engines (vLLM, TGI, llama.cpp) as an alternative to Ollama — higher-throughput GPU serving (continuous batching, PagedAttention) or CPU/edge-friendly quantized formats (GGUF, AWQ, GPTQ).
- Add a second container running llama.cpp's server against a mounted GGUF file, alongside the existing Ollama container, and extend `client.py` to hit both with the same prompts. Ollama already wraps llama.cpp and can load other quant variants too (via alternate library tags or a custom Modelfile), but each requires picking a tag or authoring a Modelfile per variant, whereas llama.cpp's server just takes a `--model` path — so use the llama.cpp container to swap between explicit quantization levels (e.g. Q4_K_M, Q5_K_M, Q8_0, F16) of Mistral more directly, comparing output quality, latency, and resource usage across quant levels, not just against Ollama.
- Explore evaluation/observability tooling (Langfuse, LangSmith, promptfoo) to replace the manual eyeball-check from US-003 with structured eval suites, prompt versioning, and tracing across many calls.
- Explore an API-gateway/abstraction layer (LiteLLM, or Ollama's OpenAI-compatible `/v1/chat/completions` endpoint) to write client code once against the OpenAI SDK shape and swap between local and hosted models via config.
- check if in the context of this project would be usefull to check cybersecurity problems in this local models
