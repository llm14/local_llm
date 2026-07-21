# User Stories

This file holds the project's user stories to give structured requirements to the work being done.

- **US-001**: As a developer, I want a Docker Compose setup that starts a container running Ollama with the Mistral model, so that I have a local LLM up and reachable before building anything that consults it.
- **US-002**: As a developer, I want a minimal Python app that sends a text to the local Ollama/Mistral container and prints back a summary, so that I can validate the local LLM deployment works end-to-end (container up, model loaded, app can reach it and get a usable response).
- **US-003**: As a developer, I want the Python app to also run a task the LLM is reliably good at (e.g. sentiment classification), so that I can evaluate prompt/response quality separately from deployment connectivity.
