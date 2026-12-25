"""Call the local Ollama model and parse its structured output.

No cloud inference is used. Everything runs against http://localhost:11434.
"""

import json

import requests
from pydantic import ValidationError

from .prompts import SYSTEM_PROMPT, build_user_prompt
from .schemas import ExtractionResult

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:1.5b"
TIMEOUT_SECONDS = 600


class LlmError(RuntimeError):
    """Raised when the local model cannot be reached or returns bad output."""


def extract(note: str) -> ExtractionResult:
    """Ask the local model to extract structured facts from ``note``."""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": build_user_prompt(note)},
                ],
                "format": "json",
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_predict": 256,
                    "num_ctx": 2048,
                    "num_thread": 2,
                },
            },
            timeout=TIMEOUT_SECONDS,
        )
    except requests.exceptions.ReadTimeout as exc:
        raise LlmError(
            "The local model timed out. This machine is slow; "
            "please try again."
        ) from exc
    except requests.RequestException as exc:
        raise LlmError(
            "Could not reach the local Ollama server. "
            "Start it with `ollama serve` and pull the model with "
            "`ollama pull qwen2.5:1.5b`."
        ) from exc
    if response.status_code != 200:
        raise LlmError(
            f"Local model returned HTTP {response.status_code}: "
            f"{response.text[:200]}"
        )
    try:
        content = response.json()["message"]["content"]
        data = json.loads(content)
    except (KeyError, ValueError, TypeError) as exc:
        raise LlmError(f"Local model returned output that is not JSON: {exc}") from exc
    try:
        return ExtractionResult.model_validate(data)
    except ValidationError as exc:
        raise LlmError(f"Local model output failed validation: {exc}") from exc


def ping() -> str:
    """Return a short reply from the local model, for the health check."""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "messages": [{"role": "user", "content": "Reply with: OK"}],
                "stream": False,
            },
            timeout=60,
        )
    except requests.RequestException as exc:
        raise LlmError(f"Could not reach the local Ollama server: {exc}") from exc
    if response.status_code != 200:
        raise LlmError(f"Local model returned HTTP {response.status_code}")
    return response.json()["message"]["content"].strip()
