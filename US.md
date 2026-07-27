# User Stories

This file holds the project's user stories to give structured requirements to the work being done.

- **US-001**: As a developer, I want a Docker Compose setup that starts a container running Ollama with the Mistral model, so that I have a local LLM up and reachable before building anything that consults it.
- **US-002**: As a developer, I want a minimal Python app that sends a text to the local Ollama/Mistral container and prints back a summary, so that I can validate the local LLM deployment works end-to-end (container up, model loaded, app can reach it and get a usable response).
- **US-003**: As a developer, I want the Python app to also run a task the LLM is reliably good at (e.g. sentiment classification), so that I can evaluate prompt/response quality separately from deployment connectivity.
- **US-004**: As a developer, I want each container to load a fixed, specific Mistral quantization defined in `docker-compose.yml` — Ollama running `mistral` (Q4_K_M) and llama.cpp running the Q8_0 GGUF — so that every comparison run uses a known, reproducible model configuration with a meaningful quantization contrast.
- **US-005**: As a developer, I want the Python client to send the same prompt to both the Ollama and llama.cpp containers within the same run and measure each one's response time, so that I can directly compare latency and output between quantizations under identical conditions.
- **US-006**: As a developer, I want a containerized PostgreSQL database (added to `docker-compose.yml`) that stores each run's timestamp, container/quantization, prompt, response time, and output, so that comparison results persist across runs and can be queried later instead of only printed to the console.
- **US-007**: As a developer, I want a small containerized API service that wraps the Ollama and llama.cpp backends and persists each call to Postgres, so that manual requests made via `postman_collection.json` are recorded in the `runs` table just like requests made through `client.py`, instead of silently bypassing persistence.
- **US-008**: As a developer, I want the easiest possible way to change which quantization llama.cpp serves, so that I can compare Mistral quantizations other than the fixed Q8_0 without editing multiple files or rebuilding by hand.
