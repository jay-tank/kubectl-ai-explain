"""Gather a pod's state from the cluster via kubectl, and parse it.

The parsing functions (`parse_pod_status`, `parse_events`) are pure so they can
be unit-tested against fixtures. The `collect` function wires them to real
kubectl calls.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import Dict, List

from .models import ContainerStatus, PodDiagnostics


class CollectorError(Exception):
    """Raised when we can't gather pod diagnostics (kubectl missing, pod not found, etc.)."""


def parse_pod_status(pod: dict) -> PodDiagnostics:
    """Turn `kubectl get pod -o json` output into a PodDiagnostics (no logs/events yet)."""
    meta = pod.get("metadata", {})
    status = pod.get("status", {})

    containers: List[ContainerStatus] = []
    for cs in status.get("containerStatuses", []):
        state_obj = cs.get("state", {}) or {}
        # state is a single-key dict: waiting | running | terminated
        state_name = next(iter(state_obj), "unknown")
        detail = state_obj.get(state_name, {}) or {}

        exit_code = detail.get("exitCode")
        # For waiting containers (e.g. CrashLoopBackOff) the useful exit code
        # lives in lastState.terminated.
        if exit_code is None:
            last_term = (cs.get("lastState", {}) or {}).get("terminated", {}) or {}
            exit_code = last_term.get("exitCode")

        containers.append(
            ContainerStatus(
                name=cs.get("name", "?"),
                ready=cs.get("ready", False),
                restart_count=cs.get("restartCount", 0),
                state=state_name,
                reason=detail.get("reason"),
                message=detail.get("message"),
                exit_code=exit_code,
            )
        )

    return PodDiagnostics(
        name=meta.get("name", "?"),
        namespace=meta.get("namespace", "default"),
        phase=status.get("phase", "Unknown"),
        containers=containers,
    )


def parse_events(events: dict) -> List[str]:
    """Turn `kubectl get events -o json` output into readable one-liners."""
    lines: List[str] = []
    for item in events.get("items", []):
        etype = item.get("type", "Normal")
        reason = item.get("reason", "")
        message = item.get("message", "")
        count = item.get("count", 1)
        suffix = f" (x{count})" if count and count > 1 else ""
        lines.append(f"{etype} {reason}: {message}{suffix}".strip())
    return lines


# --- real cluster access ---------------------------------------------------

def _kubectl(args: List[str]) -> str:
    if shutil.which("kubectl") is None:
        raise CollectorError(
            "kubectl not found on PATH. Install kubectl and ensure it's configured."
        )
    try:
        result = subprocess.run(
            ["kubectl", *args],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:  # pragma: no cover - defensive
        raise CollectorError(f"Failed to run kubectl: {exc}") from exc

    if result.returncode != 0:
        raise CollectorError(result.stderr.strip() or "kubectl command failed")
    return result.stdout


def collect(
    pod: str,
    namespace: str = "default",
    context: str | None = None,
    container: str | None = None,
    tail: int = 50,
) -> PodDiagnostics:
    """Gather full diagnostics for a pod from the live cluster."""
    base = ["-n", namespace]
    if context:
        base += ["--context", context]

    pod_json = json.loads(_kubectl(["get", "pod", pod, "-o", "json", *base]))
    diag = parse_pod_status(pod_json)

    try:
        events_json = json.loads(
            _kubectl(
                [
                    "get",
                    "events",
                    "--field-selector",
                    f"involvedObject.name={pod}",
                    "-o",
                    "json",
                    *base,
                ]
            )
        )
        diag.events = parse_events(events_json)
    except CollectorError:
        diag.events = []  # events are best-effort

    logs: Dict[str, str] = {}
    container_names = [container] if container else [c.name for c in diag.containers]
    for cname in container_names:
        if not cname:
            continue
        # --previous gets logs from the crashed instance; fall back to current.
        for prev in ("--previous", None):
            args = ["logs", pod, "-c", cname, f"--tail={tail}", *base]
            if prev:
                args.append(prev)
            try:
                out = _kubectl(args)
                if out.strip():
                    logs[cname] = out
                    break
            except CollectorError:
                continue
    diag.logs = logs
    return diag
