"""Data structures passed between the collector, providers, and renderer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ContainerStatus:
    """State of a single container within a pod."""

    name: str
    ready: bool
    restart_count: int
    state: str  # "waiting" | "running" | "terminated"
    reason: Optional[str] = None
    message: Optional[str] = None
    exit_code: Optional[int] = None


@dataclass
class PodDiagnostics:
    """Everything we gathered about a pod, ready to hand to an LLM."""

    name: str
    namespace: str
    phase: str
    containers: List[ContainerStatus] = field(default_factory=list)
    events: List[str] = field(default_factory=list)
    logs: Dict[str, str] = field(default_factory=dict)


@dataclass
class Explanation:
    """The structured result an LLM produces for a diagnosis."""

    summary: str
    likely_cause: str
    evidence: List[str] = field(default_factory=list)
    suggested_fixes: List[str] = field(default_factory=list)
    confidence: str = "unknown"  # "high" | "medium" | "low" | "unknown"
