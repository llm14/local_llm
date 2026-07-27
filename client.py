"""Minimal client that exercises both local Mistral containers with two tasks.

Validates the deployment path from US-001: sends prompts to Ollama's HTTP API
and prints back the model's responses. Not a chatbot.

Runs two tasks on the same text:
- word count: Mistral isn't reliably good at this, so it's a connectivity
  check, not a correctness check.
- sentiment classification: a task Mistral is reliably good at, so its
  correctness is a signal about prompt/response quality rather than just
  whether the container is reachable (see US-003).

Each task is sent to both the Ollama (Q4_K_M) and llama.cpp (Q8_0) containers
within the same run, with the response time for each measured separately, so
latency and output can be compared directly under identical conditions (see
US-005, US-004). Every successful result is also persisted to Postgres so
comparisons across runs can be queried later instead of only printed to the
console (see US-006). Query/persistence logic lives in backend.py, shared
with the api/ service so manual Postman requests persist too (see US-007).
"""

import sys
import time

import requests

from backend import BACKENDS, connect_db, save_run

SAMPLE_TEXT = (
    "The quick brown fox jumps over the lazy dog near the old stone bridge."
)


def run_on_all_backends(conn, task_name: str, prompt: str) -> list:
    """Send prompt to every backend, persisting and returning each result.

    A backend that isn't reachable yields output=None rather than aborting
    the run, so the other backend's result is still reported (and only
    successful results are persisted).
    """
    results = []
    for entry in BACKENDS:
        start = time.perf_counter()
        try:
            output = entry["query"](prompt)
        except requests.exceptions.ConnectionError:
            output = None
        elapsed = time.perf_counter() - start
        if output is not None:
            save_run(conn, entry["backend"], entry["quantization"], task_name, prompt, elapsed, output)
        results.append((entry["backend"], entry["quantization"], output, elapsed))
    return results


def count_words_prompt(text: str) -> str:
    return (
        "Count the number of words in the following text. "
        "Respond with only the number, nothing else.\n\n"
        f'Text: "{text}"'
    )


def sentiment_prompt(text: str) -> str:
    return (
        "Classify the sentiment of the following text as exactly one word: "
        "Positive, Negative, or Neutral. Respond with only that word, nothing else.\n\n"
        f'Text: "{text}"'
    )


def print_task(conn, task_name: str, prompt: str) -> None:
    print(f"--- {task_name} ---")
    for backend, quantization, output, elapsed in run_on_all_backends(conn, task_name, prompt):
        label = f"{backend} ({quantization})"
        if output is None:
            print(f"{label}: could not reach — is `docker compose up -d` running?")
        else:
            print(f"{label}: {output}  ({elapsed:.2f}s)")
    print()


def main() -> None:
    text = " ".join(sys.argv[1:]) or SAMPLE_TEXT
    print(f"Text: {text}\n")
    conn = connect_db()
    try:
        print_task(conn, "Word count", count_words_prompt(text))
        print_task(conn, "Sentiment", sentiment_prompt(text))
    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    main()
