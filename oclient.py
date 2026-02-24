import os
import requests

# Ollama runs locally, exposes an OpenAI-compatible API on port 11434.
# This is the same server OpenClaw labels as "vllm" in models.json.
OLLAMA_BASE = os.environ.get("OLLAMA_BASE", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:14b")

SYSTEM_PROMPT = """You are a terminal command generation API.
You must ONLY output valid JSON. No explanations, no markdown, no pleasantries.
Your response must be EXACTLY this structure:
{"explanation": "what the command does", "commands": ["cmd1", "cmd2"]}"""


def chat(prompt: str) -> str:
    """
    Calls Ollama directly via its OpenAI-compatible /v1/chat/completions endpoint.
    This bypasses the OpenClaw agent layer which overrides our system prompt.
    """
    url = f"{OLLAMA_BASE}/v1/chat/completions"
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": prompt},
        ],
        "temperature": 0.1,
        "stream": False,
    }

    r = requests.post(url, json=payload, timeout=120)
    r.raise_for_status()
    data = r.json()

    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"Unexpected response from Ollama: {data}") from exc