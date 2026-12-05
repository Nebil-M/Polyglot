import os
from typing import Tuple

from openai import AsyncOpenAI, OpenAI

GATEWAY_URL = "https://ai-gateway.vercel.sh/v1"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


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


def text_client(model: str) -> Tuple[AsyncOpenAI, str]:
    """Client and model name for a text LLM. `JUDGE_BASE_URL` (+ `JUDGE_API_KEY`) points at any OpenAI-compatible
    server and keeps the model name as given; otherwise `google/...` goes straight to Gemini when `GEMINI_API_KEY` is set."""
    if os.environ.get("JUDGE_BASE_URL"):
        return AsyncOpenAI(api_key=os.environ.get("JUDGE_API_KEY", ""), base_url=os.environ["JUDGE_BASE_URL"]), model
    if model.startswith("google/") and os.environ.get("GEMINI_API_KEY") and not uses_gateway():
        return AsyncOpenAI(api_key=os.environ["GEMINI_API_KEY"], base_url=GEMINI_URL), model.split("/", 1)[1]
    return async_client(), model_id(model)
