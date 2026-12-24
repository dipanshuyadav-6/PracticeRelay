from practice_relay.services.ai.provider import LLMError, LLMResult


class FakeProvider:
    """Returns canned outputs per schema class name; records every call."""

    name = "fake"
    model = "fake-model"

    def __init__(self, outputs: dict | None = None, fail: bool = False):
        self.outputs = outputs or {}
        self.fail = fail
        self.calls: list[str] = []

    def parse(self, *, system, user, schema, max_tokens=4000):
        self.calls.append(schema.__name__)
        if self.fail:
            raise LLMError("simulated outage")
        out = self.outputs[schema.__name__]
        return LLMResult(out(user) if callable(out) else out, 100, 50)
