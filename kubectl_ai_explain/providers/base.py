"""Provider interface, output parsing, and the built-in mock provider."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod

from ..models import Explanation


class ProviderError(Exception):
    """Raised for provider selection, configuration, or output-parsing failures."""


class LLMProvider(ABC):
    """A pluggable LLM backend. Implementations turn a prompt into raw text."""

    @abstractmethod
    def complete(self, system: str, user: str) -> str:
        """Return the model's raw text response (expected to contain JSON)."""


def parse_explanation(raw: str) -> Explanation:
    """Parse a model's raw response into an Explanation.

    Tolerates prose or ```json fences around the JSON object.
    """
    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ProviderError(f"Model did not return JSON. Got: {raw[:200]!r}")
    try:
        data = json.loads(raw[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ProviderError(f"Could not parse model output as JSON: {exc}") from exc

    return Explanation(
        summary=str(data.get("summary", "")),
        likely_cause=str(data.get("likely_cause", "")),
        evidence=list(data.get("evidence", []) or []),
        suggested_fixes=list(data.get("suggested_fixes", []) or []),
        confidence=str(data.get("confidence", "unknown")),
    )


class MockProvider(LLMProvider):
    """Deterministic provider for tests and no-key demos (`--provider mock`)."""

    def complete(self, system: str, user: str) -> str:
        return json.dumps(
            {
                "summary": "Container is repeatedly crashing shortly after start.",
                "likely_cause": "The application exits with an error on startup "
                "(exit code 1), typically a missing configuration or a "
                "dependency it cannot reach.",
                "evidence": [
                    "Container state is CrashLoopBackOff with a non-zero exit code.",
                    "Restart count is climbing.",
                ],
                "suggested_fixes": [
                    "kubectl logs <pod> --previous   # inspect the crash output",
                    "Verify required env vars / config are set on the deployment.",
                ],
                "confidence": "low",
            }
        )
