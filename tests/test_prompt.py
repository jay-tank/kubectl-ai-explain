from kubectl_ai_explain.models import ContainerStatus, PodDiagnostics
from kubectl_ai_explain.prompt import redact, build_user_prompt


def test_redact_masks_common_secrets():
    assert "hunter2" not in redact("DB_PASSWORD=hunter2")
    assert "***" in redact("DB_PASSWORD=hunter2")
    assert "AKIAIOSFODNN7EXAMPLE" not in redact("key AKIAIOSFODNN7EXAMPLE here")
    assert "abc.def.ghi" not in redact("Authorization: Bearer abc.def.ghi")


def test_redact_leaves_ordinary_text_untouched():
    text = "dial tcp mysql:3306: connect: connection refused"
    assert redact(text) == text


def _pod_with_log(log_text):
    return PodDiagnostics(
        name="my-app",
        namespace="prod",
        phase="Running",
        containers=[
            ContainerStatus(
                name="app", ready=False, restart_count=3,
                state="waiting", reason="CrashLoopBackOff", exit_code=1,
            )
        ],
        events=["Warning BackOff: Back-off restarting failed container (x5)"],
        logs={"app": log_text},
    )


def test_build_user_prompt_includes_key_facts():
    prompt = build_user_prompt(_pod_with_log("connection refused"))
    assert "my-app" in prompt
    assert "prod" in prompt
    assert "CrashLoopBackOff" in prompt
    assert "connection refused" in prompt


def test_build_user_prompt_redacts_and_truncates_logs():
    huge = "SECRET_TOKEN=topsecret\n" + ("x" * 20000)
    prompt = build_user_prompt(_pod_with_log(huge))
    assert "topsecret" not in prompt          # redacted
    assert "truncated" in prompt.lower()       # truncated
    assert len(prompt) < 10000                 # bounded
