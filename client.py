"""Minimal client that asks the local Ollama/Mistral container to count words.

Validates the deployment path from US-001: sends a prompt to Ollama's HTTP
API and prints back the model's response. Not a chatbot, no persistence.
"""

import sys

import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "mistral"

SAMPLE_TEXT = (
    "The quick brown fox jumps over the lazy dog near the old stone bridge."
)


def count_words(text: str) -> str:
    prompt = (
        "Count the number of words in the following text. "
        "Respond with only the number, nothing else.\n\n"
        f'Text: "{text}"'
    )
    response = requests.post(
        OLLAMA_URL,
        json={"model": MODEL, "prompt": prompt, "stream": False},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["response"].strip()


def main() -> None:
    text = " ".join(sys.argv[1:]) or SAMPLE_TEXT
    print(f"Text: {text}")
    try:
        result = count_words(text)
    except requests.exceptions.ConnectionError:
        print(
            "Could not reach Ollama at "
            f"{OLLAMA_URL} — is `docker compose up -d` running?"
        )
        sys.exit(1)
    print(f"Mistral's word count: {result}")


if __name__ == "__main__":
    main()
