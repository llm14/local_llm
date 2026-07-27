# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project purpose

This project tests deploying a local LLM in Docker and consulting it from a minimal Python app — not building a chatbot or product feature.

- **LLM**: Ollama running the Mistral model, in a Docker container, exposing Ollama's HTTP API.
- **Client**: a minimal Python app (no UI) that sends the LLM a piece of text, asks it to count the words in that text, and prints the result.

The goal is to validate the deployment/integration path (container starts, model loads, the Python app can reach it and get back a usable response) — the word-counting task itself is just a simple, verifiable prompt to exercise that path.

## Project status

US-001 done: `docker-compose.yml` provides the Ollama/Mistral container.
US-002 done: `client.py` is the minimal Python client that exercises it.
US-003 done: `client.py` also runs a sentiment classification task alongside
word counting, so prompt/response quality can be evaluated separately from
deployment connectivity.
US-004 done: `docker-compose.yml` also provides a `llama-cpp` service, a
second instance of Mistral 7B Instruct served by llama.cpp at a different,
fixed quantization (Q8_0) than Ollama's (Q4_K_M default), so the two can be
compared under otherwise-identical conditions.
US-005 done: `client.py` sends each task's prompt to both the Ollama and
llama.cpp containers in the same run, timing each request separately, so
latency and output can be compared directly between the two quantizations.
US-006 done: `docker-compose.yml` also provides a `postgres` service, and
`client.py` persists each successful run (timestamp, backend/quantization,
task, prompt, response time, output) into its `runs` table, so comparison
results survive across runs and can be queried later instead of only printed
to the console.
US-007 done: `docker-compose.yml` also provides an `api` service (see `api/`)
that wraps Ollama and llama.cpp and persists each call to Postgres, so
requests made via `postman_collection.json` land in the `runs` table too,
instead of bypassing the database like direct requests to Ollama/llama.cpp
do. Shared query/persistence logic was extracted from `client.py` into
`backend.py`, used by both `client.py` and `api/app.py`.
US-008 done: which GGUF quantization llama.cpp serves is controlled from a
single place — the root `.env` file's `LLAMACPP_HF_REPO`/`LLAMACPP_HF_FILE`,
substituted into `docker-compose.yml`'s `llama-cpp` and `api` services.
`backend.py` derives the `Q8_0`-style label used in persistence/output from
`LLAMACPP_HF_FILE` itself (via regex) instead of a second hardcoded string,
so the two can't drift out of sync. Comparing a different quantization is
now: edit `.env`, `docker compose up -d --force-recreate llama-cpp api`.

## Running the local LLM

```
docker compose up -d
```

This starts five services:
- `ollama` — the long-running Ollama server, healthy once its API responds. Model data persists in the `ollama_data` volume, so `mistral` is only pulled once across restarts.
- `ollama-pull-mistral` — a one-shot init container that waits for `ollama` to be healthy, pulls the `mistral` model into it via the API, then exits (exit code 0).
- `llama-cpp` — a llama.cpp server serving Mistral 7B Instruct at the quantization set in `.env` (`LLAMACPP_HF_REPO`/`LLAMACPP_HF_FILE`, default Q8_0), downloaded from Hugging Face on first start. The download (~7.7GB) is cached in the `llama_cpp_data` volume, so it only happens once across restarts (switching quantization in `.env` triggers a fresh download for the new file); its healthcheck stays unhealthy until the download and model load finish. To compare a different quantization: edit `.env`, then `docker compose up -d --force-recreate llama-cpp api` (see US-008).
- `postgres` — stores every comparison run `client.py` and the `api` service record. Schema is applied on first start from `db/init.sql`; data persists in the `postgres_data` volume.
- `api` — wraps Ollama and llama.cpp over HTTP and persists each call to Postgres, so manual requests (e.g. from `postman_collection.json`) are recorded in `runs` too (see US-007).

Check it's ready:
```
docker compose logs -f ollama-pull-mistral   # watch the Ollama pull finish
docker compose logs -f llama-cpp             # watch the llama.cpp download/load finish
docker compose ps                            # ollama-pull-mistral should show "Exited (0)", llama-cpp, postgres and api "healthy"/"running"
curl http://localhost:11434/api/tags         # confirms mistral is loaded into Ollama
curl http://localhost:8080/health            # confirms llama.cpp's model is loaded and ready
docker compose exec postgres pg_isready -U llm -d llm_comparison  # confirms postgres is ready
curl http://localhost:5000/runs/ollama -X POST -H "Content-Type: application/json" -d "{\"prompt\":\"hello\"}"  # confirms the api service is up and persists to Postgres
```

Tear down: `docker compose down` (add `-v` to also drop the downloaded models and persisted run history).

## Running the Python client

Requires the `ollama` and `llama-cpp` containers up and ready (see above). The
`postgres` container is optional — if it's unreachable, `client.py` prints a
warning and still prints results to the console, it just skips persisting them.

```
pip install -r requirements.txt
python client.py                       # uses the built-in sample text
python client.py "some text to count"  # or pass your own text as args
```

Query persisted results:
```
docker compose exec postgres psql -U llm -d llm_comparison -c "SELECT * FROM runs ORDER BY ts DESC LIMIT 10;"
```

No test suite yet — this is a manual integration check, not a package with unit tests.

## Architecture

- `.env` — single source of truth for which Mistral GGUF quantization
  llama.cpp serves (`LLAMACPP_HF_REPO`/`LLAMACPP_HF_FILE`), substituted into
  `docker-compose.yml`. Committed (not secrets) so `docker compose up` works
  with sensible defaults out of the box — see the `.gitignore` exception next
  to its `.env` entry (see US-008).
- `docker-compose.yml` — Ollama server + one-shot Mistral pull, a llama.cpp
  server running the same base model at a different quantization (fixed at
  build time only in the sense that changing it means recreating the
  container, not editing code — see US-008), a Postgres instance for
  persisting comparison runs, and the `api` service (see below), see above.
- `db/init.sql` — schema for the `runs` table (timestamp, backend,
  quantization, task, prompt, response time, output), applied automatically
  by the `postgres` image on first start.
- `backend.py` — shared query/persistence logic (`query_ollama`,
  `query_llamacpp`, `connect_db`, `save_run`, `BACKENDS`), used by both
  `client.py` (host, `localhost` URLs) and `api/app.py` (Docker network,
  service-name URLs), so the two don't duplicate this logic (see US-007).
  URLs and DB host are env-driven to support both. Loads `.env` itself (via
  `python-dotenv`) so `client.py` picks up `LLAMACPP_HF_FILE` on the host the
  same way Compose injects it into the `api` container; `BACKENDS`'
  llama.cpp entry derives its `quantization` label from that filename via
  regex rather than a separate hardcoded string, so changing `.env` alone is
  enough to keep the label correct everywhere (see US-008).
- `client.py` — single-file script, no package structure. Builds two prompts
  from the same text — word counting (validates the deployment path
  end-to-end, not expected to be reliably correct) and sentiment
  classification (a task Mistral is reliably good at, so its correctness is a
  signal about prompt/response quality rather than just connectivity — see
  US-003) — and sends each one to both backends (`stream: false`/non-streamed,
  so each full response comes back in one JSON body): Ollama's
  `/api/generate` (Q4_K_M) and llama.cpp's `/v1/chat/completions` (Q8_0),
  timing each request independently so the two quantizations can be compared
  under identical conditions (see US-004, US-005). llama.cpp's `/v1/chat/completions`
  is used rather than its raw `/completion` endpoint so it applies the Mistral
  instruct chat template the same way Ollama does implicitly for the `mistral`
  model — `/completion` sends the prompt untemplated, so the model treats it
  as text to continue rather than an instruction to follow, which confounds
  the quantization comparison with a templating difference instead (found
  after US-007; both backends must apply the same template for quantization
  to be the only variable that differs). Every successful result is also
  inserted into Postgres' `runs` table (see US-006) — a database connection
  failure only disables persistence for that run, it doesn't stop the console
  output.
- `api/` — a small Flask service (`app.py`, its own `Dockerfile` and
  `requirements.txt`) that wraps `backend.py`'s query functions behind
  `POST /runs/ollama` and `POST /runs/llamacpp`, persisting each call to
  Postgres the same way `client.py` does. Exists so manual requests made via
  `postman_collection.json` are recorded in `runs` instead of silently
  bypassing the database, which is what happens when Postman calls Ollama/
  llama.cpp directly (see US-007). Built with `context: .` in
  `docker-compose.yml` so its image can also copy in `backend.py`.
- `postman_collection.json` — manual requests for exercising Ollama and
  llama.cpp directly (unpersisted), plus a "Persisted (via API, US-007)"
  folder that routes the same prompts through the `api` service so those
  runs land in Postgres too.
