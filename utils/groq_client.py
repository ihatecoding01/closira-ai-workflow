"""
utils/groq_client.py — Closira AI Workflow
Thin wrapper around the Groq Python SDK. Handles client init, JSON-mode calls,
and graceful error handling so callers never have to deal with SDK internals.
"""

from __future__ import annotations

import json
import re
import sys
from typing import Any

from groq import Groq, APIConnectionError, APIStatusError, RateLimitError

import config


class GroqClientError(RuntimeError):
    """Raised when the Groq API returns an unrecoverable error."""


class GroqClient:
    """Singleton-ish wrapper around the Groq SDK."""

    def __init__(self) -> None:
        if not config.GROQ_API_KEY:
            print(
                "\n[ERROR] GROQ_API_KEY is not set.\n"
                "  1. Copy .env.example to .env\n"
                "  2. Add your key: GROQ_API_KEY=gsk_...\n"
                "  Get a free key at https://console.groq.com\n"
            )
            sys.exit(1)
        self._client = Groq(api_key=config.GROQ_API_KEY)

    # ── Public interface ──────────────────────────────────────────────────────

    def chat(
        self,
        messages: list[dict],
        max_tokens: int | None = None,
        json_mode: bool = True,
        temperature: float | None = None,
    ) -> dict | str:
        """
        Send a chat completion request.

        Parameters
        ----------
        messages    : OpenAI-style message list [{role, content}, ...]
        max_tokens  : override config.MAX_TOKENS
        json_mode   : if True, parse response as JSON and return a dict
        temperature : override config.TEMPERATURE

        Returns
        -------
        dict  if json_mode=True (raises GroqClientError on parse failure)
        str   if json_mode=False
        """
        kwargs: dict[str, Any] = {
            "model": config.MODEL,
            "messages": messages,
            "max_tokens": max_tokens or config.MAX_TOKENS,
            "temperature": temperature if temperature is not None else config.TEMPERATURE,
        }

        # Enable JSON mode for models that support it
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = self._client.chat.completions.create(**kwargs)
        except RateLimitError:
            raise GroqClientError(
                "Rate limit reached. Please wait a moment and try again."
            )
        except APIConnectionError:
            raise GroqClientError(
                "Could not connect to Groq API. Check your internet connection."
            )
        except APIStatusError as exc:
            raise GroqClientError(
                f"Groq API error {exc.status_code}: {exc.message}"
            )

        raw: str = response.choices[0].message.content.strip()

        if not json_mode:
            return raw

        return self._parse_json(raw)

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _parse_json(text: str) -> dict:
        """Strip markdown fences and parse JSON; raise GroqClientError on failure."""
        # Remove ```json ... ``` fences if present
        cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned.strip())

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise GroqClientError(
                f"Model returned invalid JSON: {exc}\nRaw response:\n{text[:400]}"
            )
