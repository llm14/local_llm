# local_llm

Sandbox for testing local LLM deployment: an Ollama container running Mistral, exercised by a minimal Python client instead of a chatbot.

## Goal

Validate what it takes to deploy a local LLM and consult it from another service:
- **Ollama + Mistral** running in a Docker container, exposing Ollama's API.
- A **minimal Python app** (no UI) that sends it a text, asks it to count the words in that text, and prints the result.

The point is testing the deployment/integration path — container comes up, model loads, the app can reach it and get back a usable response — not building a product feature. No chat UI, no persistence, no auth.

## Status

Docker Compose deployment and the Python client are both in place (US-001, US-002). See [CLAUDE.md](CLAUDE.md) for architecture notes, [BACKLOG.md](BACKLOG.md) for pending tasks, and [US.md](US.md) for user stories.

## Getting started

### 1. Start the container

```
docker compose up -d
```

Wait for the model pull to finish (only happens once, then it's cached in a volume):

```
docker compose logs -f ollama-pull-mistral   # watch the pull finish
docker compose ps                            # ollama-pull-mistral should show "Exited (0)"
```

### 2. Run the app

```
pip install -r requirements.txt
python client.py
```

This sends a built-in sample text to Mistral, asks it to count the words, and prints the result.

### 3. Use it manually

Pass your own text as command-line arguments instead of the sample text:

```
python client.py "however many words you want counted here"
```

You can also talk to Ollama directly, bypassing the Python client, to sanity-check the container on its own:

```
curl http://localhost:11434/api/tags                 # confirms mistral is loaded
curl http://localhost:11434/api/generate -d '{"model": "mistral", "prompt": "Count the words in: the cat sat", "stream": false}'
```

Or import [`postman_collection.json`](postman_collection.json) into Postman for the same two requests without a terminal.

### 4. Try it yourself / verify it works

There's no automated test suite yet — this is a manual integration check. To confirm the whole path works end-to-end:

1. Run `docker compose ps` — `ollama` should show `healthy` and `ollama-pull-mistral` should show `Exited (0)`.
2. Run `python client.py` with a short text you can count by hand (e.g. `python client.py "one two three four five"`) and check the printed count against your own.
3. Expect the count to sometimes be wrong — Mistral isn't reliably good at counting, and that's fine. The check here is that the app reaches the container and gets back *a* usable response, not that the answer is correct (see US-003 for evaluating response quality).
4. To confirm failure handling, stop the container (`docker compose stop ollama`) and re-run `python client.py` — it should print a clear "could not reach Ollama" message instead of a stack trace.

### Tear down

```
docker compose down       # stop containers, keep the downloaded model
docker compose down -v    # also drop the downloaded model
```
