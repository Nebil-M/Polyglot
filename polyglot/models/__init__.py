from polyglot.models.base import ModelAnswer, VoiceModel


def get_model(spec: str) -> VoiceModel:
    """Build a model from `provider[:model_name]`, e.g. `openai_realtime:openai/gpt-realtime-2` or `mock`. A bare gateway ID means realtime."""
    if ":" not in spec and spec != "mock":
        spec = f"openai_realtime:{spec}"
    provider, _, name = spec.partition(":")
    if provider == "openai_realtime":
        from polyglot.models.openai_realtime import OpenAIRealtimeModel

        return OpenAIRealtimeModel(model=name or "openai/gpt-realtime-2")
    if provider == "mock":
        from polyglot.models.mock import MockModel

        return MockModel()
    raise ValueError(f"Unknown model provider: {provider}")


__all__ = ["ModelAnswer", "VoiceModel", "get_model"]
