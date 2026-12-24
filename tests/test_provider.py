"""Contract tests for the Anthropic provider without network access."""

from types import SimpleNamespace

import pytest
from pydantic import TypeAdapter

from practice_relay.config import Settings
from practice_relay.services.ai import schemas
from practice_relay.services.ai.provider import AnthropicProvider, LLMError, get_provider

ALL = [
    schemas.ExtractionOut,
    schemas.BriefOut,
    schemas.DraftOut,
    schemas.ParsedNoteOut,
    schemas.AnswerOut,
]


@pytest.mark.parametrize("schema", ALL, ids=lambda s: s.__name__)
def test_schemas_convert_to_structured_output(schema):
    from anthropic.lib._parse._transform import transformed_json_schema

    out = transformed_json_schema(TypeAdapter(schema))
    assert out["type"] == "object" and out.get("additionalProperties") is False


def fake_response(stop_reason="end_turn", parsed=None):
    return SimpleNamespace(
        stop_reason=stop_reason,
        parsed_output=parsed,
        usage=SimpleNamespace(input_tokens=10, output_tokens=5),
    )


def provider_with(response):
    p = AnthropicProvider("test-key", "claude-opus-5-5", "low", 5)
    calls = []

    def parse(**kwargs):
        calls.append(kwargs)
        return response

    p.client = SimpleNamespace(messages=SimpleNamespace(parse=parse))
    return p, calls


def test_request_shape():
    out = schemas.DraftOut(subject="s", body="b", source_ids=[])
    p, calls = provider_with(fake_response(parsed=out))
    result = p.parse(system="sys", user="hi", schema=schemas.DraftOut)
    assert result.output is out and result.input_tokens == 10
    kw = calls[0]
    assert kw["model"] == "claude-opus-5-5" and kw["output_format"] is schemas.DraftOut
    assert kw["output_config"] == {"effort": "low"} and kw["system"] == "sys"


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_bad_stop_reasons_raise(stop):
    p, _ = provider_with(fake_response(stop_reason=stop))
    with pytest.raises(LLMError):
        p.parse(system="s", user="u", schema=schemas.DraftOut)


def test_no_key_means_rules_mode():
    assert get_provider(Settings(anthropic_api_key=None)) is None
    assert isinstance(get_provider(Settings(anthropic_api_key="k")), AnthropicProvider)


def test_connection_error_becomes_llm_error(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://127.0.0.1:9")  # nothing listens here
    p = AnthropicProvider("test-key", "claude-opus-5-5", "low", 2)
    p.client = p.client.with_options(max_retries=0)
    with pytest.raises(LLMError):
        p.parse(system="s", user="u", schema=schemas.DraftOut)
