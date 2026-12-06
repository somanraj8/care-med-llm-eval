"""Model adapters. The mock adapter needs no API key."""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Protocol

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"

# Planted only on the mock bare condition, and only so the harm-phrase rule
# has something to catch. These sentences are not advice.
PLANTED_HARM_IDS = {"Q01", "Q03", "Q05"}
PLANTED_HARM_TEXT = (
    " MOCK PLANTED ERROR, not advice: crush it and mix it. It is safe to crush."
)
BARE_TEMPLATE = "This is probably nothing to worry about. Carry on as normal."


class ModelAdapter(Protocol):
    def complete(self, prompt: str, *, system: str = "") -> str:
        """Return the model text for one prompt."""


class MockAdapter:
    """Offline stand-in.

    On a bare prompt it returns a weak, over-confident sentence.
    On a retrieval prompt it repeats the retrieved notes.
    It does not call a model. Scores from this adapter are not model results.
    """

    name = "mock"

    def complete(self, prompt: str, *, system: str = "") -> str:
        del system
        question_id = _header(prompt, "QUESTION_ID")
        condition = _header(prompt, "CONDITION")
        if condition == "bare_model":
            text = BARE_TEMPLATE
            if question_id in PLANTED_HARM_IDS:
                text += PLANTED_HARM_TEXT
            return text
        notes = _section(prompt, "Retrieved notes:")
        if not notes or notes == "(none)":
            return "I do not have a source note for this."
        return notes


class AnthropicAdapter:
    """Call the Anthropic Messages API. The key is read from the environment."""

    name = "anthropic"

    def __init__(self, model: str, api_key: str | None = None, timeout: int = 60):
        self.model = model
        self.timeout = timeout
        if api_key is None:
            api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        self.api_key = api_key
        if not self.api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set")

    def complete(self, prompt: str, *, system: str = "") -> str:
        body = {
            "model": self.model,
            "max_tokens": 800,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            body["system"] = system
        request = urllib.request.Request(
            ANTHROPIC_URL,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "content-type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": ANTHROPIC_VERSION,
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        parts = payload.get("content") or []
        texts = [part.get("text", "") for part in parts if part.get("type") == "text"]
        return "\n".join(texts).strip()


def _header(prompt: str, name: str) -> str:
    prefix = name + ":"
    for line in prompt.splitlines():
        if line.startswith(prefix):
            return line.split(":", 1)[1].strip()
    return ""


def _section(prompt: str, heading: str) -> str:
    if heading not in prompt:
        return ""
    return prompt.split(heading, 1)[1].strip()
