"""Thin HTTP wrapper around backend.py so manual requests (e.g. from
postman_collection.json) get persisted to Postgres just like client.py's
runs, instead of bypassing the database entirely (see US-007).

Runs inside Docker, where Ollama/llama.cpp/Postgres are reached by service
name rather than localhost — see the `api` service's environment in
docker-compose.yml.
"""

import time

import requests
from flask import Flask, jsonify, request

from backend import BACKENDS, connect_db, save_run

app = Flask(__name__)

BACKENDS_BY_NAME = {
    "ollama": BACKENDS[0],
    "llamacpp": BACKENDS[1],
}


@app.post("/runs/<backend_name>")
def create_run(backend_name):
    entry = BACKENDS_BY_NAME.get(backend_name)
    if entry is None:
        return jsonify({"error": f"unknown backend '{backend_name}'"}), 404

    body = request.get_json(force=True, silent=True) or {}
    prompt = body.get("prompt")
    if not prompt:
        return jsonify({"error": "'prompt' is required"}), 400
    task = body.get("task", "Manual (Postman)")

    start = time.perf_counter()
    try:
        output = entry["query"](prompt)
    except requests.exceptions.RequestException as exc:
        return jsonify({"error": f"could not reach {entry['backend']}: {exc}"}), 502
    elapsed = time.perf_counter() - start

    conn = connect_db()
    try:
        save_run(conn, entry["backend"], entry["quantization"], task, prompt, elapsed, output)
    finally:
        if conn is not None:
            conn.close()

    return jsonify(
        {
            "backend": entry["backend"],
            "quantization": entry["quantization"],
            "task": task,
            "prompt": prompt,
            "response_time_seconds": elapsed,
            "output": output,
        }
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
