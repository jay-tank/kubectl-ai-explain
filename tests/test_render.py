import json

from kubectl_ai_explain.models import Explanation
from kubectl_ai_explain.render import to_json, render_text


def _exp():
    return Explanation(
        summary="Container is crash-looping.",
        likely_cause="Missing DB_HOST env var.",
        evidence=["exit code 1", "connection refused in logs"],
        suggested_fixes=["kubectl set env deployment/app DB_HOST=mysql"],
        confidence="high",
    )


def test_to_json_is_valid_and_roundtrips_fields():
    data = json.loads(to_json(_exp()))
    assert data["likely_cause"] == "Missing DB_HOST env var."
    assert data["confidence"] == "high"
    assert data["suggested_fixes"] == ["kubectl set env deployment/app DB_HOST=mysql"]


def test_render_text_preserves_brackets_in_llm_output():
    # rich treats [..] as markup; LLM output with brackets must survive verbatim.
    exp = Explanation(
        summary="Log shows [ERROR] markers.",
        likely_cause="Env config[db][host] is unset.",
        evidence=["[error] connection refused"],
        suggested_fixes=["kubectl get po -o jsonpath='{.status}'", "check config[database]"],
        confidence="high",
    )
    out = render_text(exp, color=False)
    assert "[ERROR]" in out
    assert "config[db][host]" in out
    assert "[error] connection refused" in out
    assert "check config[database]" in out


def test_render_text_contains_all_sections():
    out = render_text(_exp(), color=False)
    assert "Container is crash-looping." in out
    assert "Missing DB_HOST env var." in out
    assert "connection refused in logs" in out
    assert "kubectl set env deployment/app DB_HOST=mysql" in out
    assert "high" in out.lower()
