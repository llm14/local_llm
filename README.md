# local_llm

Sandbox for testing local LLM deployment: an Ollama container running Mistral, exercised by a minimal Python client instead of a chatbot.

## Goal

Validate what it takes to deploy a local LLM and consult it from another service:
- **Ollama + Mistral** running in a Docker container, exposing Ollama's API.
- A **minimal Python app** (no UI) that sends it a text, asks it to count the words and classify the sentiment of that text, and prints both results.

The point is testing the deployment/integration path — container comes up, model loads, the app can reach it and get back a usable response — not building a product feature. No chat UI, no persistence, no auth. The sentiment task is a task Mistral is reliably good at, which lets prompt/response quality be judged separately from deployment connectivity.

## Status

Docker Compose deployment and the Python client — the word-count and sentiment tasks, a second llama.cpp/Q8_0 container compared against Ollama/Q4_K_M with per-request timing, and persistence of every run into Postgres — are all in place (US-001 through US-006). See [CLAUDE.md](CLAUDE.md) for architecture notes, [BACKLOG.md](BACKLOG.md) for pending tasks, and [US.md](US.md) for user stories.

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

This also starts a `llama-cpp` container (a second Mistral instance at a different quantization) and a `postgres` container (persists every comparison run) — see [CLAUDE.md](CLAUDE.md) for details on all four services.

### 2. Run the app

```
pip install -r requirements.txt
python client.py
```

This sends a built-in sample text to Mistral, asks it to count the words and classify the sentiment, and prints both results.

### 3. Use it manually

Pass your own text as command-line arguments instead of the sample text:

```
python client.py "however many words you want counted here"
```

You can also talk to Ollama directly, bypassing the Python client, to sanity-check the container on its own:

```
curl http://localhost:11434/api/tags                 # confirms mistral is loaded
curl http://localhost:11434/api/generate -d '{"model": "mistral", "prompt": "Count the words in: the cat sat", "stream": false}'
curl http://localhost:11434/api/generate -d '{"model": "mistral", "prompt": "Classify the sentiment of the following text as exactly one word: Positive, Negative, or Neutral. Text: \"the cat sat\"", "stream": false}'
```

Or import [`postman_collection.json`](postman_collection.json) into Postman for the same requests without a terminal.

### 4. Try it yourself / verify it works

There's no automated test suite yet — this is a manual integration check. To confirm the whole path works end-to-end:

1. Run `docker compose ps` — `ollama` should show `healthy` and `ollama-pull-mistral` should show `Exited (0)`.
2. Run `python client.py` with a short text you can count and judge by hand (e.g. `python client.py "I absolutely loved this, best day ever"`) and check both printed results against your own read.
3. Expect the word count to sometimes be wrong — Mistral isn't reliably good at counting, and that's fine. That check is about the app reaching the container and getting back *a* usable response, not about correctness. The sentiment result, in contrast, should reliably match your own read — Mistral is good at this task, so a wrong sentiment answer is a signal to look at the prompt, not the deployment (this is the point of US-003: separating response quality from connectivity).
4. To confirm failure handling, stop the container (`docker compose stop ollama`) and re-run `python client.py` — it should print a clear "could not reach Ollama" message instead of a stack trace.
5. To confirm persistence, run `python client.py` again, then `docker compose exec postgres psql -U llm -d llm_comparison -c "SELECT ts, backend, quantization, task FROM runs ORDER BY ts DESC LIMIT 10;"` — you should see one row per backend per task from that run.

### Tear down

```
docker compose down       # stop containers, keep the downloaded model
docker compose down -v    # also drop the downloaded model
```
