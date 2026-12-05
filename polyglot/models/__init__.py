from polyglot.models.base import CallResult, VoiceModel

PROVIDERS = ("openai_realtime", "openai_audio", "gemini_live", "elevenlabs_agent", "deepgram_agent", "text_control", "mock")


def get_model(spec: str) -> VoiceModel:
    """Build a model from `provider[:model_name]`, e.g. `openai_realtime:gpt-realtime-2`, `openai_audio:gpt-audio-1.5`, `gemini_live:gemini-4-live`, `elevenlabs_agent:gemini-3.8-flash`, `elevenlabs_agent:eleven_realtime_v1_max`, `deepgram_agent:gpt-4.1-mini`, `text_control:gemini-3.8-live` or `mock`. A bare gateway ID means realtime."""
    if ":" not in spec and spec not in PROVIDERS:
        spec = f"openai_realtime:{spec}"
    provider, _, name = spec.partition(":")
    if provider == "openai_realtime":
        from polyglot.models.openai_realtime import OpenAIRealtimeModel

        return OpenAIRealtimeModel(model=name or "openai/gpt-realtime-2")
    if provider == "openai_audio":
        from polyglot.models.openai_audio import OpenAIAudioModel

        return OpenAIAudioModel(model=name or "gpt-audio-1.5")
    if provider == "gemini_live":
        from polyglot.models.gemini_live import GeminiLiveModel

        return GeminiLiveModel(model=name or "gemini-4-live")
    if provider == "elevenlabs_agent":
        from polyglot.models.elevenlabs_agent import ElevenLabsAgentModel

        return ElevenLabsAgentModel(llm=name or "gemini-3.8-flash")
    if provider == "deepgram_agent":
        from polyglot.models.deepgram_agent import DeepgramAgentModel

        return DeepgramAgentModel(llm=name or "gpt-4.1-mini")
    if provider == "text_control":
        from polyglot.models.gemini_text import GeminiTextControl

        return GeminiTextControl(model=name or "gemini-3.8-live")
    if provider == "mock":
        from polyglot.models.mock import MockModel

        return MockModel()
    raise ValueError(f"Unknown model provider: {provider}")


__all__ = ["CallResult", "VoiceModel", "get_model"]
