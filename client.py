"""Minimal client that exercises the local Ollama/Mistral container with two tasks.

Validates the deployment path from US-001: sends prompts to Ollama's HTTP API
and prints back the model's responses. Not a chatbot, no persistence.

Runs two tasks on the same text:
- word count: Mistral isn't reliably good at this, so it's a connectivity
  check, not a correctness check.
- sentiment classification: a task Mistral is reliably good at, so its
  correctness is a signal about prompt/response quality rather than just
  whether the container is reachable (see US-003).
"""

import sys

import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "mistral"

SAMPLE_TEXT = (
    "The quick brown fox jumps over the lazy dog near the old stone bridge."
)


def generate(prompt: str) -> str:
    response = requests.post(
        OLLAMA_URL,
        json={"model": MODEL, "prompt": prompt, "stream": False},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["response"].strip()


def count_words(text: str) -> str:
    prompt = (
        "Count the number of words in the following text. "
        "Respond with only the number, nothing else.\n\n"
        f'Text: "{text}"'
    )
    return generate(prompt)


def classify_sentiment(text: str) -> str:
    prompt = (
        "Classify the sentiment of the following text as exactly one word: "
        "Positive, Negative, or Neutral. Respond with only that word, nothing else.\n\n"
        f'Text: "{text}"'
    )
    return generate(prompt)


def main() -> None:
    text = " ".join(sys.argv[1:]) or SAMPLE_TEXT
    print(f"Text: {text}")
    try:
        word_count = count_words(text)
        sentiment = classify_sentiment(text)
    except requests.exceptions.ConnectionError:
        print(
            "Could not reach Ollama at "
            f"{OLLAMA_URL} — is `docker compose up -d` running?"
        )
        sys.exit(1)
    print(f"Mistral's word count: {word_count}")
    print(f"Mistral's sentiment: {sentiment}")


if __name__ == "__main__":
    main()
