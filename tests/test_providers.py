import pytest

from kubectl_ai_explain.models import Explanation
from kubectl_ai_explain.providers.base import parse_explanation, ProviderError
from kubectl_ai_explain.providers import get_provider


def test_parse_explanation_reads_clean_json():
    raw = (
        '{"summary":"crash-looping","likely_cause":"missing env",'
        '"evidence":["exit 1"],"suggested_fixes":["kubectl set env ..."],'
        '"confidence":"high"}'
    )
    exp = parse_explanation(raw)
    assert isinstance(exp, Explanation)
    assert exp.likely_cause == "missing env"
    assert exp.confidence == "high"
    assert exp.suggested_fixes == ["kubectl set env ..."]


def test_parse_explanation_tolerates_fenced_json_with_prose():
    raw = (
        "Sure, here is the diagnosis:\n```json\n"
        '{"summary":"s","likely_cause":"c","evidence":[],'
        '"suggested_fixes":[],"confidence":"low"}\n```\nHope that helps!'
    )
    exp = parse_explanation(raw)
    assert exp.summary == "s"
    assert exp.confidence == "low"


def test_parse_explanation_rejects_non_json():
    with pytest.raises(ProviderError):
        parse_explanation("I could not analyze this pod.")


def test_get_provider_mock_returns_parseable_output():
    provider = get_provider("mock")
    raw = provider.complete("system", "user")
    exp = parse_explanation(raw)
    assert isinstance(exp, Explanation)


def test_get_provider_unknown_raises():
    with pytest.raises(ProviderError):
        get_provider("does-not-exist")
