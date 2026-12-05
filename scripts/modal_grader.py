"""OpenAI-compatible grader LLM on Modal (vLLM on one L40S, scales to zero). Requests need a Modal proxy token.

    modal deploy scripts/modal_grader.py
    # base URL for python -m polyglot.build_valkyrie --judge-base-url: <printed web URL>/v1, --judge-model Qwen/Qwen3.5-9B
"""

import subprocess

import modal

MODEL = "Qwen/Qwen3.5-9B"
PORT = 8000

app = modal.App("polyglot-grader")
image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("vllm", "huggingface_hub[hf_transfer]")
    .env({"HF_HUB_ENABLE_HF_TRANSFER": "1"})
)
weights = modal.Volume.from_name("polyglot-grader-weights", create_if_missing=True)


@app.function(
    image=image,
    gpu="L40S",
    volumes={"/root/.cache/huggingface": weights},
    scaledown_window=300,
    timeout=3600,
    max_containers=1,
)
@modal.concurrent(max_inputs=16)
@modal.web_server(port=PORT, startup_timeout=1200, requires_proxy_auth=True)
def serve():
    subprocess.Popen(
        [
            "vllm", "serve", MODEL,
            "--host", "0.0.0.0", "--port", str(PORT),
            "--served-model-name", MODEL,
            "--max-model-len", "16384",
            "--default-chat-template-kwargs", '{"enable_thinking": false}',
        ]
    )
