import json
from pathlib import Path

from kubectl_ai_explain.collector import parse_pod_status, parse_events

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name):
    return json.loads((FIXTURES / name).read_text())


def test_parse_pod_status_extracts_crashloop_container():
    pod = parse_pod_status(_load("pod_crashloop.json"))

    assert pod.name == "my-app-6b9c7d"
    assert pod.namespace == "default"
    assert pod.phase == "Running"
    assert len(pod.containers) == 1

    c = pod.containers[0]
    assert c.name == "app"
    assert c.ready is False
    assert c.restart_count == 7
    assert c.state == "waiting"
    assert c.reason == "CrashLoopBackOff"
    # exit code comes from lastState.terminated when the container is waiting
    assert c.exit_code == 1


def test_parse_events_keeps_warnings_with_counts():
    events = parse_events(_load("events.json"))

    # both events represented, warning clearly marked, count surfaced
    assert any("BackOff" in e and "Warning" in e for e in events)
    assert any("x5" in e or "(5)" in e for e in events)
    assert len(events) == 2
