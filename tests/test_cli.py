import json

import pytest

from kubectl_ai_explain import cli
from kubectl_ai_explain.collector import CollectorError
from kubectl_ai_explain.models import ContainerStatus, PodDiagnostics


@pytest.fixture
def fake_diag(monkeypatch):
    diag = PodDiagnostics(
        name="my-pod",
        namespace="default",
        phase="Running",
        containers=[
            ContainerStatus(
                name="app", ready=False, restart_count=5,
                state="waiting", reason="CrashLoopBackOff", exit_code=1,
            )
        ],
        events=["Warning BackOff: back-off restarting (x5)"],
        logs={"app": "SECRET_TOKEN=abc123\nconnection refused"},
    )
    monkeypatch.setattr(cli, "collect", lambda **kwargs: diag)
    return diag


def test_cli_diagnoses_with_mock_provider(fake_diag, capsys):
    code = cli.main(["my-pod", "--provider", "mock", "--no-color"])
    out = capsys.readouterr().out
    assert code == 0
    assert "crashing" in out.lower()          # from the mock explanation
    assert "Suggested fixes" in out


def test_cli_json_output_is_valid(fake_diag, capsys):
    code = cli.main(["my-pod", "--provider", "mock", "--json"])
    out = capsys.readouterr().out
    assert code == 0
    data = json.loads(out)
    assert "likely_cause" in data and "confidence" in data


def test_cli_dry_run_prints_redacted_prompt_and_skips_provider(fake_diag, capsys):
    # --dry-run must NOT need a provider and must redact secrets
    code = cli.main(["my-pod", "--dry-run"])
    out = capsys.readouterr().out
    assert code == 0
    assert "Pod: my-pod" in out
    assert "CrashLoopBackOff" in out
    assert "abc123" not in out  # secret redacted before it would be sent


def test_cli_reports_collector_error(monkeypatch, capsys):
    def boom(**kwargs):
        raise CollectorError("pod \"nope\" not found")
    monkeypatch.setattr(cli, "collect", boom)

    code = cli.main(["nope", "--provider", "mock"])
    err = capsys.readouterr().err
    assert code != 0
    assert "not found" in err
