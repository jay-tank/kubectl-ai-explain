"""Build the LLM prompt from pod diagnostics, with best-effort secret redaction."""

from __future__ import annotations

import re

from .models import PodDiagnostics

MAX_LOG_CHARS = 4000  # per container, before truncation

SYSTEM_PROMPT = (
    "You are an expert Kubernetes SRE. Given diagnostics for a single failing "
    "pod (its container statuses, events, and recent logs), determine the most "
    "likely root cause and how to fix it.\n\n"
    "Respond ONLY with a JSON object of this exact shape:\n"
    "{\n"
    '  "summary": "one sentence describing what is wrong",\n'
    '  "likely_cause": "the most probable root cause",\n'
    '  "evidence": ["short bullet strings citing the signals you used"],\n'
    '  "suggested_fixes": ["concrete kubectl/config commands or steps"],\n'
    '  "confidence": "high | medium | low"\n'
    "}\n"
    "Do not include any text outside the JSON. Prefer specific, runnable fixes."
)

# Patterns for best-effort redaction of secrets before sending to an LLM.
_REDACTIONS = [
    # key=value / key: value for sensitive-looking keys
    (re.compile(
        r"(?i)\b([A-Z0-9_]*(?:password|passwd|secret|token|api[_-]?key|access[_-]?key)[A-Z0-9_]*)\s*[=:]\s*\S+"
    ), r"\1=***REDACTED***"),
    # AWS access key IDs
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "***REDACTED_AWS_KEY***"),
    # Bearer tokens
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]+"), "Bearer ***REDACTED***"),
]


def redact(text: str) -> str:
    """Mask common secret patterns. Best-effort — not a guarantee."""
    for pattern, repl in _REDACTIONS:
        text = pattern.sub(repl, text)
    return text


def _truncate(text: str, limit: int = MAX_LOG_CHARS) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "\n...[truncated]"


def build_user_prompt(diag: PodDiagnostics) -> str:
    """Render diagnostics into a compact, redacted, token-bounded prompt."""
    lines = [
        f"Pod: {diag.name}",
        f"Namespace: {diag.namespace}",
        f"Phase: {diag.phase}",
        "",
        "Containers:",
    ]
    for c in diag.containers:
        parts = [f"  - {c.name}: state={c.state}, ready={c.ready}, restarts={c.restart_count}"]
        if c.reason:
            parts.append(f"reason={c.reason}")
        if c.exit_code is not None:
            parts.append(f"exitCode={c.exit_code}")
        if c.message:
            parts.append(f'message="{c.message}"')
        lines.append(", ".join(parts))

    if diag.events:
        lines.append("")
        lines.append("Events:")
        lines.extend(f"  - {e}" for e in diag.events)

    if diag.logs:
        lines.append("")
        lines.append("Recent logs:")
        for cname, log in diag.logs.items():
            lines.append(f"  [{cname}]")
            lines.append(_truncate(redact(log)))

    return "\n".join(lines)
