"""Minimal client that exercises both local Mistral containers with two tasks.

Validates the deployment path from US-001: sends prompts to Ollama's HTTP API
and prints back the model's responses. Not a chatbot, no persistence.

Runs two tasks on the same text:
- word count: Mistral isn't reliably good at this, so it's a connectivity
  check, not a correctness check.
- sentiment classification: a task Mistral is reliably good at, so its
  correctness is a signal about prompt/response quality rather than just
  whether the container is reachable (see US-003).

Each task is sent to both the Ollama (Q4_K_M) and llama.cpp (Q8_0) containers
within the same run, with the response time for each measured separately, so
latency and output can be compared directly under identical conditions
(see US-005, US-004).
"""

import sys
import time

import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
LLAMACPP_URL = "http://localhost:8080/completion"
MODEL = "mistral"

# Keep responses short so timing reflects the same workload on both backends,
# rather than one backend simply generating more tokens than the other.
NUM_PREDICT = 16

SAMPLE_TEXT = (
    "The quick brown fox jumps over the lazy dog near the old stone bridge."
)


def query_ollama(prompt: str) -> str:
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {"num_predict": NUM_PREDICT},
        },
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["response"].strip()


def query_llamacpp(prompt: str) -> str:
    response = requests.post(
        LLAMACPP_URL,
        json={"prompt": prompt, "n_predict": NUM_PREDICT},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["content"].strip()


BACKENDS = (
    ("Ollama (Q4_K_M)", query_ollama),
    ("llama.cpp (Q8_0)", query_llamacpp),
)


def run_on_all_backends(prompt: str) -> list:
    """Send prompt to every backend, returning (name, output, seconds) triples.

    A backend that isn't reachable yields output=None rather than aborting
    the run, so the other backend's result is still reported.
    """
    results = []
    for name, query in BACKENDS:
        start = time.perf_counter()
        try:
            output = query(prompt)
        except requests.exceptions.ConnectionError:
            output = None
        results.append((name, output, time.perf_counter() - start))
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


def print_task(task_name: str, prompt: str) -> None:
    print(f"--- {task_name} ---")
    for name, output, elapsed in run_on_all_backends(prompt):
        if output is None:
            print(f"{name}: could not reach — is `docker compose up -d` running?")
        else:
            print(f"{name}: {output}  ({elapsed:.2f}s)")
    print()


def main() -> None:
    text = " ".join(sys.argv[1:]) or SAMPLE_TEXT
    print(f"Text: {text}\n")
    print_task("Word count", count_words_prompt(text))
    print_task("Sentiment", sentiment_prompt(text))


if __name__ == "__main__":
    main()
