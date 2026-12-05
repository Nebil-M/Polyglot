"""Stream PCM audio through ElevenLabs' OpenAI-compatible Realtime API."""

import asyncio
import json
import time
from contextlib import AsyncExitStack, asynccontextmanager

import httpx
from websockets.asyncio.client import connect as websocket_connect
from websockets.exceptions import ConnectionClosed, InvalidStatus

from polyglot.interrupt.openai_realtime import PCM_FORMAT, RealtimeError, Session, api_error


DEFAULT_MODEL = "eleven_realtime_v1_max"
CLIENT_SECRET_URL = "https://api.elevenlabs.io/v1/convai/realtime/client_secrets"
WEBSOCKET_URL = "wss://api.elevenlabs.io/v1/convai/realtime"
CLIENT_SECRET_LIFETIME = 120


def error_message(body):
    """Extract diagnostic messages without including echoed request fields."""
    if not isinstance(body, dict):
        return ""
    detail = body.get("detail", body.get("error", body))
    if isinstance(detail, list):
        messages = []
        for issue in detail[:3]:
            if isinstance(issue, dict) and "msg" in issue:
                path = ".".join(map(str, issue.get("loc", ())))
                messages.append(f"{path}: {issue['msg']}" if path else str(issue["msg"]))
        detail = "; ".join(messages)
    if isinstance(detail, dict):
        detail = detail.get("message", detail.get("status", detail.get("code", "")))
    return str(detail)[:350] if isinstance(detail, str) else ""


async def mint_client_secret(api_key, model, instructions, tools):
    configuration = {
        "type": "realtime",
        "model": model,
        "instructions": instructions,
        "output_modalities": ["audio"],
        "tools": [{"type": "function", **tool} for tool in tools],
        "tool_choice": "auto",
        "audio": {
            "input": {
                "format": PCM_FORMAT,
                "turn_detection": {
                    "type": "semantic_vad",
                    "eagerness": "medium",
                    "create_response": True,
                    "interrupt_response": True,
                },
            },
            "output": {"format": {"type": "audio/pcm"}, "voice": "brian"},
        },
    }
    async with httpx.AsyncClient(timeout=20, follow_redirects=False) as client:
        response = await client.post(
            CLIENT_SECRET_URL,
            headers={"xi-api-key": api_key},
            json={
                "session": configuration,
                "expires_after": {"anchor": "created_at", "seconds": CLIENT_SECRET_LIFETIME},
            },
        )
    if not response.is_success:
        try:
            message = error_message(response.json())
        except ValueError:
            message = ""
        raise RealtimeError(f"ElevenLabs client-secret request returned HTTP {response.status_code}. {message}".rstrip())
    try:
        data = response.json()
        secret = data["value"]
        expires_at = data["expires_at"]
    except (KeyError, TypeError, ValueError):
        raise RealtimeError("ElevenLabs returned an invalid Realtime client-secret response.") from None
    if not isinstance(secret, str) or not secret or not isinstance(expires_at, (int, float)):
        raise RealtimeError("ElevenLabs returned an invalid Realtime client-secret response.")
    if expires_at <= time.time() + 5:
        raise RealtimeError("ElevenLabs Realtime client secret expires too soon to open the socket.")
    return secret


@asynccontextmanager
async def connect(api_key, model, instructions, tools):
    secret = ""
    try:
        secret = await mint_client_secret(api_key, model, instructions, tools)
        async with AsyncExitStack() as stack:
            try:
                socket = await stack.enter_async_context(websocket_connect(
                    WEBSOCKET_URL,
                    additional_headers={"Authorization": f"Bearer {secret}"},
                    open_timeout=20,
                ))
            except InvalidStatus as error:
                if error.response.status_code not in {401, 403}:
                    raise
                # The documented browser transport passes the same ephemeral
                # credential in a WebSocket subprotocol instead of a header.
                socket = await stack.enter_async_context(websocket_connect(
                    WEBSOCKET_URL,
                    subprotocols=["realtime", f"openai-insecure-api-key.{secret}"],
                    open_timeout=20,
                ))

            while True:
                event = json.loads(await asyncio.wait_for(socket.recv(), timeout=20))
                if event["type"] in {"session.created", "session.updated"}:
                    negotiated_model = event.get("session", {}).get("model")
                    if negotiated_model and negotiated_model != model:
                        raise RealtimeError("ElevenLabs started a different model than requested.")
                    break
                if event["type"] == "error":
                    raise api_error(event["error"])
            yield Session(socket)
    except (httpx.RequestError, RealtimeError, ConnectionClosed, InvalidStatus) as error:
        message = str(error).replace("OpenAI Realtime", "ElevenLabs Realtime")
        if isinstance(error, InvalidStatus):
            status = error.response.status_code
            try:
                detail = error_message(json.loads(error.response.body))
            except (TypeError, ValueError):
                detail = ""
            message = f"ElevenLabs Realtime WebSocket handshake returned HTTP {status}. {detail}".rstrip()
        for credential in (secret, api_key):
            if credential:
                message = message.replace(credential, "[redacted]")
        raise RealtimeError(message) from None
