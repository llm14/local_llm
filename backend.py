"""Shared backend-query and persistence logic for both client.py (run from
the host) and the api/ service (run inside the Docker network, see US-007).

URLs and DB host are env-driven so the same code resolves Ollama/llama.cpp/
Postgres by `localhost` on the host and by service name inside Docker.
"""

import os
import re

import psycopg2
import requests
from dotenv import load_dotenv

# Loads the repo-root .env (LLAMACPP_HF_REPO/LLAMACPP_HF_FILE, see US-008) when
# run on the host; a no-op inside the api container, where Compose already
# sets these as real environment variables and takes precedence either way.
load_dotenv()

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
# /v1/chat/completions (not /completion) so llama.cpp applies the Mistral
# instruct chat template the same way Ollama does implicitly for `mistral` —
# otherwise llama.cpp treats the prompt as raw text to continue rather than
# an instruction to follow, making quantization not the only variable that
# differs between the two backends (see US-007 follow-up).
LLAMACPP_URL = os.environ.get("LLAMACPP_URL", "http://localhost:8080/v1/chat/completions")
MODEL = "mistral"

# Derived from the same LLAMACPP_HF_FILE that tells llama.cpp which GGUF to
# download (see .env, US-008), rather than a second hardcoded label — so
# changing the quantization in one place can't leave this out of sync.
LLAMACPP_HF_FILE = os.environ.get("LLAMACPP_HF_FILE", "mistral-7b-instruct-v0.2.Q8_0.gguf")
_quant_match = re.search(r"(?i)Q\d[A-Z0-9_]*", LLAMACPP_HF_FILE)
LLAMACPP_QUANTIZATION = _quant_match.group(0).upper() if _quant_match else LLAMACPP_HF_FILE

# Keep responses short so timing reflects the same workload on both backends,
# rather than one backend simply generating more tokens than the other. 16 was
# too tight for llama.cpp's chat-completion style, which tends to preface
# answers with an explanatory sentence (e.g. "The capital city of ... is ...")
# even when told not to — it was getting truncated mid-sentence before
# reaching the actual answer, confounding the quantization comparison with a
# verbosity/truncation artifact instead. 32 gives it enough room to finish.
NUM_PREDICT = 32

# Ollama and llama.cpp each fall back to their own default temperature/top_p/
# top_k/seed when a request doesn't set them, and those defaults differ. That
# makes sampling a second confound on top of quantization: a style/wording
# difference between the two backends could come from sampling defaults
# rather than from anything about the model weights or quantization. Pinning
# identical, deterministic sampling here (greedy decoding, fixed seed) removes
# that variable so any remaining behavioral difference is attributable to the
# backend's chat-template/prompt-handling rather than to how it samples.
TEMPERATURE = 0
TOP_P = 1.0
TOP_K = 1
SEED = 42

DB_CONFIG = {
    "host": os.environ.get("POSTGRES_HOST", "localhost"),
    "port": os.environ.get("POSTGRES_PORT", "5432"),
    "user": os.environ.get("POSTGRES_USER", "llm"),
    "password": os.environ.get("POSTGRES_PASSWORD", "llm"),
    "dbname": os.environ.get("POSTGRES_DB", "llm_comparison"),
}


def query_ollama(prompt: str) -> str:
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": NUM_PREDICT,
                "temperature": TEMPERATURE,
                "top_p": TOP_P,
                "top_k": TOP_K,
                "seed": SEED,
            },
        },
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["response"].strip()


def query_llamacpp(prompt: str) -> str:
    response = requests.post(
        LLAMACPP_URL,
        json={
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": NUM_PREDICT,
            "temperature": TEMPERATURE,
            "top_p": TOP_P,
            "top_k": TOP_K,
            "seed": SEED,
        },
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"].strip()


BACKENDS = (
    {"backend": "Ollama", "quantization": "Q4_K_M", "query": query_ollama},
    {"backend": "llama.cpp", "quantization": LLAMACPP_QUANTIZATION, "query": query_llamacpp},
)


def connect_db():
    """Connect to Postgres, returning None (with a warning) if unreachable.

    A missing database shouldn't stop the console comparison from working —
    it only means results for this run won't be persisted.
    """
    try:
        return psycopg2.connect(**DB_CONFIG)
    except psycopg2.OperationalError:
        print(
            "Could not reach Postgres — results won't be persisted "
            "(is `docker compose up -d` running?).\n"
        )
        return None


def save_run(conn, backend: str, quantization: str, task: str, prompt: str, elapsed: float, output: str) -> None:
    if conn is None:
        return
    with conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO runs "
            "(backend, quantization, task, prompt, response_time_seconds, output) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (backend, quantization, task, prompt, elapsed, output),
        )
