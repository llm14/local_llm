# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project purpose

This project tests deploying a local LLM in Docker and consulting it from a minimal Python app — not building a chatbot or product feature.

- **LLM**: Ollama running the Mistral model, in a Docker container, exposing Ollama's HTTP API.
- **Client**: a minimal Python app (no UI) that sends the LLM a piece of text, asks it to count the words in that text, and prints the result.

The goal is to validate the deployment/integration path (container starts, model loads, the Python app can reach it and get back a usable response) — the word-counting task itself is just a simple, verifiable prompt to exercise that path.

## Project status

US-001 done: `docker-compose.yml` provides the Ollama/Mistral container. No Python client yet.

## Running the local LLM

```
docker compose up -d
```

This starts two services:
- `ollama` — the long-running Ollama server, healthy once its API responds. Model data persists in the `ollama_data` volume, so `mistral` is only pulled once across restarts.
- `ollama-pull-mistral` — a one-shot init container that waits for `ollama` to be healthy, pulls the `mistral` model into it via the API, then exits (exit code 0).

Check it's ready:
```
docker compose logs -f ollama-pull-mistral   # watch the pull finish
docker compose ps                            # ollama-pull-mistral should show "Exited (0)"
curl http://localhost:11434/api/tags         # confirms mistral is loaded
```

Tear down: `docker compose down` (add `-v` to also drop the downloaded model).

When code is added to this repository, update this file with:
- Build, lint, and test commands (including how to run a single test)
- How to run the Python client locally
- High-level architecture and structure
