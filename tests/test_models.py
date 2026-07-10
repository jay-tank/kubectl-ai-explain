from kubectl_ai_explain.models import ContainerStatus, PodDiagnostics, Explanation


def test_container_status_holds_failure_details():
    cs = ContainerStatus(
        name="app",
        ready=False,
        restart_count=7,
        state="waiting",
        reason="CrashLoopBackOff",
        message="back-off restarting failed container",
        exit_code=1,
    )
    assert cs.name == "app"
    assert cs.ready is False
    assert cs.restart_count == 7
    assert cs.reason == "CrashLoopBackOff"


def test_pod_diagnostics_defaults_are_empty_not_none():
    pod = PodDiagnostics(name="my-pod", namespace="default", phase="Running")
    assert pod.containers == []
    assert pod.events == []
    assert pod.logs == {}


def test_explanation_structure():
    exp = Explanation(
        summary="Pod is crash-looping",
        likely_cause="Missing DB_HOST env var",
        evidence=["exit code 1", "logs show connection refused"],
        suggested_fixes=["kubectl set env deployment/my-app DB_HOST=mysql"],
        confidence="high",
    )
    assert exp.confidence == "high"
    assert len(exp.evidence) == 2
    assert exp.suggested_fixes[0].startswith("kubectl")
