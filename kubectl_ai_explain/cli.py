"""Command-line entry point: kubectl ai-explain <pod>."""

from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

from . import __version__
from .collector import CollectorError, collect
from .prompt import SYSTEM_PROMPT, build_user_prompt
from .providers import ProviderError, get_provider
from .providers.base import parse_explanation
from .render import render_text, to_json


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="kubectl-ai-explain",
        description="Diagnose a failing Kubernetes pod with an LLM — root cause + suggested fix.",
    )
    p.add_argument("pod", help="Name of the pod to diagnose")
    p.add_argument("-n", "--namespace", default="default", help="Namespace (default: default)")
    p.add_argument("--container", help="Limit to a single container")
    p.add_argument("--context", help="kubectl context to use")
    p.add_argument("--tail", type=int, default=50, help="Log lines per container (default: 50)")
    p.add_argument(
        "--provider",
        default=os.getenv("AI_EXPLAIN_PROVIDER", "claude"),
        help="LLM provider: claude | openai | ollama | mock (default: claude)",
    )
    p.add_argument("--model", help="Model override (else provider default or $AI_EXPLAIN_MODEL)")
    p.add_argument("--json", action="store_true", help="Output raw JSON instead of a report")
    p.add_argument("--no-color", action="store_true", help="Disable colored output")
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the (redacted) prompt that would be sent to the LLM, then exit",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = _build_parser().parse_args(argv)

    # 1. Gather diagnostics from the cluster.
    try:
        diag = collect(
            pod=args.pod,
            namespace=args.namespace,
            context=args.context,
            container=args.container,
            tail=args.tail,
        )
    except CollectorError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    # 2. Build the (redacted, bounded) prompt.
    user_prompt = build_user_prompt(diag)

    if args.dry_run:
        print("--- system ---")
        print(SYSTEM_PROMPT)
        print("\n--- user (redacted) ---")
        print(user_prompt)
        return 0

    # 3. Ask the LLM.
    try:
        provider = get_provider(args.provider, model=args.model)
        raw = provider.complete(SYSTEM_PROMPT, user_prompt)
        explanation = parse_explanation(raw)
    except ProviderError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    # 4. Render.
    if args.json:
        print(to_json(explanation))
    else:
        print(render_text(explanation, color=not args.no_color), end="")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
