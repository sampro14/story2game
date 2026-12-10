from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any

import anthropic
import httpx2
import pytest
from pydantic import BaseModel

from story2game.config import LLMSettings
from story2game.llm import LLMOutputError, LLMRefusalError, LLMRequest
from story2game.llm.anthropic_provider import FALLBACK_BETA, AnthropicProvider
from story2game.llm.replay import FixtureNotFoundError, ReplayProvider
from story2game.schemas import StoryBible


class Pick(BaseModel):
    n: int


def message(*, parsed: Any = None, text: str = "", stop: str = "end_turn") -> SimpleNamespace:
    return SimpleNamespace(
        parsed_output=parsed,
        stop_reason=stop,
        stop_details=None,
        model="claude-opus-5-5",
        content=[SimpleNamespace(type="text", text=text)],
        usage=SimpleNamespace(input_tokens=10, output_tokens=5),
    )


@dataclass
class FakeMessages:
    replies: list[Any]
    calls: list[dict[str, Any]] = field(default_factory=list)

    @contextmanager
    def stream(self, **kwargs: Any) -> Iterator[SimpleNamespace]:
        self.calls.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        yield SimpleNamespace(get_final_message=lambda: reply)


def provider(replies: list[Any]) -> tuple[AnthropicProvider, FakeMessages]:
    fake = FakeMessages(replies)
    client = SimpleNamespace(beta=SimpleNamespace(messages=fake))
    return AnthropicProvider(LLMSettings(), client=client), fake  # type: ignore[arg-type]


def req(**kw: Any) -> LLMRequest[Pick]:
    return LLMRequest(key="t", system="sys", prompt="p", schema=Pick, **kw)


def bad_request() -> anthropic.BadRequestError:
    response = httpx2.Response(400, request=httpx2.Request("POST", "https://api.test"))
    return anthropic.BadRequestError("schema not supported", response=response, body=None)


def test_structured_output_request_shape() -> None:
    llm, fake = provider([message(parsed=Pick(n=3))])
    assert llm.generate(req()) == Pick(n=3)
    call = fake.calls[0]
    assert call["model"] == "claude-opus-5-5"
    assert call["output_format"] is Pick
    assert call["output_config"] == {"effort": "high"}
    assert call["betas"] == [FALLBACK_BETA] and call["fallbacks"] == "default"
    assert llm.usage.calls == 1 and llm.usage.output_tokens == 5


def test_fast_role_uses_small_model_without_fallbacks() -> None:
    llm, fake = provider([message(parsed=Pick(n=1))])
    llm.generate(req(role="fast"))
    assert fake.calls[0]["model"] == "claude-haiku-5-5"
    assert "fallbacks" not in fake.calls[0]


def test_refusal_and_truncation_raise() -> None:
    llm, _ = provider([message(stop="refusal"), message(stop="max_tokens")])
    with pytest.raises(LLMRefusalError):
        llm.generate(req())
    with pytest.raises(LLMOutputError):
        llm.generate(req())


def test_schema_rejection_falls_back_to_prompted_json_with_repair() -> None:
    llm, fake = provider(
        [bad_request(), message(text='{"n": "x"}'), message(text='```json\n{"n": 7}\n```')]
    )
    assert llm.generate(req()) == Pick(n=7)
    assert "JSON Schema" in fake.calls[1]["system"]
    assert "failed validation" in fake.calls[2]["messages"][-1]["content"]
    # The schema is remembered as unsupported: next call skips structured output.
    fake.replies.append(message(text='{"n": 1}'))
    assert llm.generate(req()) == Pick(n=1)
    assert "output_format" not in fake.calls[3]


def test_replay_provider_prefers_attempt_specific_fixture(example_dir: Any) -> None:
    llm = ReplayProvider(LLMSettings(), example_dir / "fixtures")
    bible = llm.generate(LLMRequest(key="ingest", system="", prompt="", schema=StoryBible))
    assert bible.title == "Pay by Friday"
    from story2game.schemas import RecallRewrite

    first = llm.generate(LLMRequest(key="recall.e2s1", system="", prompt="", schema=RecallRewrite))
    second = llm.generate(
        LLMRequest(key="recall.e2s1", system="", prompt="", schema=RecallRewrite, attempt=2)
    )
    assert first != second
    assert llm.calls[-2:] == ["recall.e2s1@1.json", "recall.e2s1.json"]
    with pytest.raises(FixtureNotFoundError):
        llm.generate(LLMRequest(key="nope", system="", prompt="", schema=Pick))
