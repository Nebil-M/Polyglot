import os

from openai import AsyncOpenAI, OpenAI

GATEWAY_URL = "https://ai-gateway.vercel.sh/v1"


def _settings() -> dict:
    """OpenAI if `OPENAI_API_KEY` is set, then Vercel AI Gateway, then Valkyrie's Model Gateway."""
    if os.environ.get("OPENAI_API_KEY"):
        return {}
    if os.environ.get("AI_GATEWAY_API_KEY"):
        return {
            "api_key": os.environ["AI_GATEWAY_API_KEY"],
            "base_url": os.environ.get("AI_GATEWAY_URL", GATEWAY_URL),
        }
    if os.environ.get("MODEL_GATEWAY_URL") and os.environ.get("MODEL_GATEWAY_API_KEY"):
        return {"api_key": os.environ["MODEL_GATEWAY_API_KEY"], "base_url": os.environ["MODEL_GATEWAY_URL"]}
    return {}


def uses_gateway() -> bool:
    return "base_url" in _settings()


def model_id(name: str) -> str:
    """Gateway model IDs are `provider/model`; OpenAI's own API takes the bare name."""
    if uses_gateway():
        return name if "/" in name else f"openai/{name}"
    return name.split("/", 1)[1] if name.startswith("openai/") else name


def async_client() -> AsyncOpenAI:
    return AsyncOpenAI(**_settings())


def sync_client() -> OpenAI:
    return OpenAI(**_settings())
