# local_llm

Sandbox for testing local LLM deployment: an Ollama container running Mistral, exercised by a minimal Python client instead of a chatbot.

## Goal

Validate what it takes to deploy a local LLM and consult it from another service:
- **Ollama + Mistral** running in a Docker container, exposing Ollama's API.
- A **minimal Python app** (no UI) that sends it a text, asks it to count the words in that text, and prints the result.

The point is testing the deployment/integration path — container comes up, model loads, the app can reach it and get back a usable response — not building a product feature. No chat UI, no persistence, no auth.

## Status

Not yet implemented. See [CLAUDE.md](CLAUDE.md) for architecture notes, [BACKLOG.md](BACKLOG.md) for pending tasks, and [US.md](US.md) for user stories.
