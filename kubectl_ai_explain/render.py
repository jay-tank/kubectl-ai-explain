"""Render an Explanation to the terminal (rich) or as JSON."""

from __future__ import annotations

import json
from dataclasses import asdict

from .models import Explanation

_CONFIDENCE_COLOR = {"high": "green", "medium": "yellow", "low": "red"}


def to_json(exp: Explanation) -> str:
    return json.dumps(asdict(exp), indent=2)


def render_text(exp: Explanation, color: bool = True) -> str:
    """Return a formatted, human-readable report as a string.

    All LLM-derived content is escaped with rich.markup.escape() so brackets in
    the model output (e.g. "[ERROR]", "config[db][host]", jsonpath) are printed
    literally rather than being consumed as rich style markup.
    """
    from rich.console import Console
    from rich.markup import escape

    # Render into a string buffer so this function is easy to test and reuse.
    console = Console(record=True, no_color=not color, width=100, force_terminal=color)

    console.print(f"\n[bold]❌ Summary:[/bold] {escape(exp.summary)}")

    conf_color = _CONFIDENCE_COLOR.get(exp.confidence.lower(), "white")
    console.print(
        f"[bold]🔎 Likely cause[/bold] "
        f"([{conf_color}]{escape(exp.confidence)} confidence[/{conf_color}]): "
        f"{escape(exp.likely_cause)}"
    )

    if exp.evidence:
        console.print("\n[bold]📋 Evidence:[/bold]")
        for item in exp.evidence:
            console.print(f"  • {escape(item)}")

    if exp.suggested_fixes:
        console.print("\n[bold]🔧 Suggested fixes:[/bold]")
        for fix in exp.suggested_fixes:
            console.print(f"  [cyan]$[/cyan] {escape(fix)}")

    console.print()
    return console.export_text()
